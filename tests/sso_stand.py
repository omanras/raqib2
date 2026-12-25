"""Helpers of ADR-0022's tests; not a test module. Keys made at the tests' run by the pinned cryptography library,
tokens signed by its primitives (the tests' side of the road, never the console's), and a stand-in OpenID Connect
provider of the tests' own: discovery, keys and a token endpoint over TLS on the loopback, with a certificate made
for the test and trusted through the setting's own trust (never by turning a check off). Nothing here is a real
provider: Microsoft Entra ID, Okta, Keycloak, Google, AD FS, Auth0 and every other are NOT measured.
"""

import base64
import datetime
import hashlib
import http.server
import ipaddress
import json
import socketserver
import ssl
import threading
import time
import urllib.parse

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.x509.oid import NameOID

import server_fixtures as fx

CLIENT = "raqib2-console"
SECRET = "a-made-up-client-secret-0000"
SUB = "made-up-subject-0001"


def b64(raw):
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def text_b64(obj):
    return b64(json.dumps(obj, separators=(",", ":")).encode("utf-8"))


def rsa_key(bits=2048):
    return rsa.generate_private_key(public_exponent=65537, key_size=bits)


def ec_key(curve=None):
    return ec.generate_private_key(curve or ec.SECP256R1())


def number_b64(n, size=None):
    size = size or (n.bit_length() + 7) // 8
    return b64(n.to_bytes(size, "big"))


def jwk_of(private, kid, **more):
    """The public half of a key as a keys document holds it (RFC 7517)."""
    public = private.public_key().public_numbers()
    if isinstance(private, rsa.RSAPrivateKey):
        out = {"kty": "RSA", "kid": kid, "n": number_b64(public.n), "e": number_b64(public.e)}
    else:
        size = (private.curve.key_size + 7) // 8
        out = {"kty": "EC", "kid": kid, "crv": {256: "P-256", 384: "P-384"}[private.curve.key_size],
               "x": number_b64(public.x, size), "y": number_b64(public.y, size)}
    out.update(more)
    return out


def signed(private, header, claims, raw_header=None, raw_claims=None):
    """A token signed by the library: RS256 over an RSA key, ES256 (r||s) over an EC key."""
    head = raw_header if raw_header is not None else text_b64(header)
    body = raw_claims if raw_claims is not None else text_b64(claims)
    data = (head + "." + body).encode("ascii")
    if isinstance(private, rsa.RSAPrivateKey):
        signature = private.sign(data, padding.PKCS1v15(), hashes.SHA256())
    else:
        r, s = decode_dss_signature(private.sign(data, ec.ECDSA(hashes.SHA256())))
        signature = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return head + "." + body + "." + b64(signature)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def claims_of(issuer, nonce, now, **more):
    out = {"iss": issuer, "aud": CLIENT, "sub": SUB, "exp": int(now) + 300, "iat": int(now), "nonce": nonce}
    out.update(more)
    return {k: v for k, v in out.items() if v is not None}


def certificates(folder):
    """An authority of the test's own and a certificate of the loopback signed by it: (authority's PEM, cert file,
    key file)."""
    now = datetime.datetime.now(datetime.timezone.utc)
    ca_key = ec.generate_private_key(ec.SECP256R1())
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "raqib2 tests provider authority")])
    ca = (x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name).public_key(ca_key.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(minutes=5))
          .not_valid_after(now + datetime.timedelta(days=1))
          .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
          .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
          .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
          .sign(ca_key, hashes.SHA256()))
    key = ec.generate_private_key(ec.SECP256R1())
    cert = (x509.CertificateBuilder()
            .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "provider")])).issuer_name(ca_name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(minutes=5)).not_valid_after(now + datetime.timedelta(days=1))
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),
                           critical=False)
            .add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
            .sign(ca_key, hashes.SHA256()))
    (folder / "provider-cert.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (folder / "provider-key.pem").write_bytes(key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    return (ca.public_bytes(serialization.Encoding.PEM).decode("ascii"), str(folder / "provider-cert.pem"),
            str(folder / "provider-key.pem"))


class Served(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


class Provider:
    """A stand-in provider over TLS on the loopback. Its discovery, keys and token endpoint answer as the test sets
    (self.document, self.keys_document, self.claims, self.answers); codes are issued by give() as the browser's side
    would get them, each once; every request is kept (self.seen: method, path, its body and Authorization)."""

    def __init__(self, folder, signer="rsa", silent=None):
        self.trust, cert, key = certificates(folder)
        self.rsa, self.ec = rsa_key(), ec_key()
        self.kid = {"rsa": "rsa-one", "ec": "ec-one"}
        self.signer = signer
        self.seen, self.codes, self.answers, self.tokens = [], {}, {}, []
        self.now = time.time   # the tests set the console's clock here, so that iat and exp follow it
        self.secret = SECRET   # the client's secret the token endpoint checks, by Basic or posted
        self.silent = silent or set()   # paths answered by holding the connection and saying nothing
        self.lock = threading.Lock()
        self.release = threading.Event()
        provider = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                provider.answer(self, "GET", b"")

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                provider.answer(self, "POST", body)

            def log_message(self, *args):
                pass

        self.server = Served(("127.0.0.1", 0), Handler)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        self.server.socket = context.wrap_socket(self.server.socket, server_side=True)
        self.port = self.server.server_address[1]
        self.issuer = "https://127.0.0.1:%d/realm" % self.port
        self.document = {"issuer": self.issuer, "authorization_endpoint": self.issuer + "/authorize",
                         "token_endpoint": self.issuer + "/token", "jwks_uri": self.issuer + "/keys",
                         "id_token_signing_alg_values_supported": ["RS256", "ES256"],
                         "code_challenge_methods_supported": ["S256"],
                         "token_endpoint_auth_methods_supported": ["client_secret_basic", "client_secret_post"],
                         "authorization_response_iss_parameter_supported": True}
        self.keys_document = {"keys": [jwk_of(self.rsa, self.kid["rsa"], use="sig", alg="RS256"),
                                       jwk_of(self.ec, self.kid["ec"], use="sig")]}
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        self.thread.start()

    def close(self):
        self.release.set()
        self.server.shutdown()
        self.server.server_close()

    def count(self, path):
        return sum(1 for s in self.seen if s["path"] == path)

    def give(self, query, **claims):
        """The browser's side: what the authorization endpoint would send back for the start's query - a code, the
        state and iss - the token to be issued for it made from claims (the nonce and the challenge kept)."""
        code = "code-%d-%s" % (len(self.codes), b64(hashlib.sha256(repr(sorted(query.items())).encode()).digest())[:8])
        with self.lock:
            self.codes[code] = {"nonce": query.get("nonce"), "challenge": query.get("code_challenge"),
                                "redirect": query.get("redirect_uri"), "claims": claims}
        return {"code": code, "state": query.get("state"), "iss": self.issuer}

    def token_for(self, nonce, **claims):
        made = claims_of(self.issuer, nonce, self.now())
        made.update(claims)
        made = {k: v for k, v in made.items() if v is not None}
        private = self.rsa if self.signer == "rsa" else self.ec
        header = {"alg": "RS256" if self.signer == "rsa" else "ES256", "kid": self.kid[self.signer], "typ": "JWT"}
        token = signed(private, header, made)
        self.tokens.append(token)
        return token

    def answer(self, handler, method, body):
        path = handler.path
        self.seen.append({"method": method, "path": path.split("?")[0], "body": body,
                          "authorization": handler.headers.get("Authorization")})
        if path.split("?")[0] in self.silent:
            fx.let_go_at_its_end(handler.connection)   # ADR-0028 C-3: on Windows, once the caller ended it
            self.release.wait(30)
            return
        if path in self.answers:
            status, data, more = self.answers[path]
            self._send(handler, status, data, more)
            return
        if method == "GET" and path == "/realm/.well-known/openid-configuration":
            self._send(handler, 200, json.dumps(self.document).encode())
        elif method == "GET" and path == "/realm/keys":
            self._send(handler, 200, json.dumps(self.keys_document).encode())
        elif method == "POST" and path == "/realm/token":
            form = dict(urllib.parse.parse_qsl(body.decode("ascii")))
            pair = "%s:%s" % (urllib.parse.quote(CLIENT, safe=""), urllib.parse.quote(self.secret, safe=""))
            basic = handler.headers.get("Authorization") == "Basic " + base64.b64encode(pair.encode()).decode()
            posted = form.get("client_id") == CLIENT and form.get("client_secret") == self.secret
            if not (basic or posted):   # A-15 (F-17): the client's authentication, each form, checked
                self._send(handler, 401, b'{"error":"invalid_client"}')
                return
            with self.lock:
                held = self.codes.pop(form.get("code"), None)
            verifier = form.get("code_verifier", "")
            made = b64(hashlib.sha256(verifier.encode("ascii")).digest())
            if held is None or made != held["challenge"] or form.get("redirect_uri") != held["redirect"]:
                self._send(handler, 400, b'{"error":"invalid_grant"}')
                return
            token = self.token_for(held["nonce"], **held["claims"])
            self._send(handler, 200, json.dumps({"id_token": token, "access_token": "not-kept",
                                                 "token_type": "Bearer"}).encode())
        else:
            self._send(handler, 404, b"{}")

    @staticmethod
    def _send(handler, status, data, more=None):
        handler.send_response(status)
        for name, value in (more or {}).items():
            handler.send_header(name, value)
        handler.send_header("Content-Type", "application/json")
        handler.send_header("Content-Length", str(len(data)))
        handler.end_headers()
        handler.wfile.write(data)
