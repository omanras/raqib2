"""ADR-0022 decisions 9 and 10, Amendment A-4: the ID token's reader, alone - RFC 7515's printed examples A.2 (RS256)
and A.3 (ES256) verified as printed by the reader's own function of signature, one byte changed in each part refused;
every refusal by a test, each claim at the edge of its skew taken and one past it refused. Tokens beside them are signed
by keys made at the tests' run."""

import json

import pytest
import sso_stand as stand
from raqib2.server import sso, store

ISSUER = "https://sign-in.example/realm"
NOW = 1_800_000_000
NONCE = "a-made-up-nonce"


# RFC 7515 Appendix A.2 and A.3 as printed (docs/review/2026-12-14-P9.1-rfc7515-examples.md), each line of a value
# joined with nothing between
RFC_PAYLOAD = "eyJpc3MiOiJqb2UiLA0KICJleHAiOjEzMDA4MTkzODAsDQogImh0dHA6Ly9leGFtcGxlLmNvbS9pc19yb290Ijp0cnVlfQ"
A2_HEADER = "eyJhbGciOiJSUzI1NiJ9"
A2_N = ("ofgWCuLjybRlzo0tZWJjNiuSfb4p4fAkd_wWJcyQoTbji9k0l8W26mPddxHmfHQp-Vaw-4qPCJrcS2mJPMEzP1Pt0Bm4d4Ql"
        "L-yRT-SFd2lZS-pCgNMsD1W_YpRPEwOWvG6b32690r2jZ47soMZo9wGzjb_7OMg0LOL-bSf63kpaSHSXndS5z5rexMdbBYUs"
        "LA9e-KXBdQOS-UTo7WTBEMa2R2CapHg665xsmtdVMTBQY4uDZlxvb3qCo5ZwKh9kG4LT6_I5IhlJH7aGhyxXFvUK-DWNmoud"
        "F8NAco9_h9iaGNj8q2ethFkMLs91kzk2PAcDTW9gb54h4FRWyuXpoQ")
A2_SIGNATURE = ("cC4hiUPoj9Eetdgtv3hF80EGrhuB__dzERat0XF9g2VtQgr9PJbu3XOiZj5RZmh7AAuHIm4Bh-0Qc_lF5YKt_O8W2Fp5jujG"
                "bds9uJdbF9CUAr7t1dnZcAcQjbKBYNX4BAynRFdiuB--f_nZLgrnbyTyWzO75vRK5h6xBArLIARNPvkSjtQBMHlb1L07Qe7K"
                "0GarZRmB_eSN9383LcOLn6_dO--xi12jzDwusC-eOkHWEsqtFZESc6BfI7noOPqvhJ1phCnvWh6IeYI2w9QOYEUipUTI8np6"
                "LbgGY9Fs98rqVt5AXLIhWkWywlVmtVrBp0igcN_IoypGlUPQGe77Rw")
A3_HEADER = "eyJhbGciOiJFUzI1NiJ9"
A3_X, A3_Y = "f83OJ3D2xF1Bg8vub9tLe1gHMzV76e8Tus9uPHvRVEU", "x_FEzRu9m36HLN_tue659LNpXW6pCyStikYjKIWI5a0"
A3_SIGNATURE = "DtEhU3ljbEg8L38VWAfUAqOyKAM6-Xx-F4GawxaepmXFCgfTjDxw5djxLa8ISlSApmWQxfKTUJqPP3-Kg6NU1Q"


def printed(algorithm, key, header, payload, signature):
    """The printed example through the reader's own parts: each part strict base64url, the signature by the reader's
    own function of signature; False where any is refused."""
    try:
        sso.part_of(header), sso.part_of(payload)
        return sso.signature_checked(algorithm, key, (header + "." + payload).encode("ascii"), sso.part_of(signature))
    except sso.Refused:
        return False


def test_rfc_7515_a2_and_a3_verify_as_printed_and_one_byte_changed_in_each_part_fails():
    from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
    _kid, rs, rsa_key = sso.key_of({"kty": "RSA", "kid": "a2", "n": A2_N, "e": "AQAB"})
    _kid, es, ec_key = sso.key_of({"kty": "EC", "kid": "a3", "crv": "P-256", "x": A3_X, "y": A3_Y})
    assert (rs, es) == ("RS256", "ES256") and rsa_key.key_size == 2048
    examples = ((rs, rsa_key, A2_HEADER, A2_SIGNATURE), (es, ec_key, A3_HEADER, A3_SIGNATURE))
    for algorithm, key, header, signature in examples:
        assert printed(algorithm, key, header, RFC_PAYLOAD, signature), algorithm
        parts = [header, RFC_PAYLOAD, signature]
        for n in range(3):
            for at in (1, len(parts[n]) // 2):
                changed = list(parts)
                one = changed[n]
                changed[n] = one[:at] + ("A" if one[at] != "A" else "B") + one[at + 1:]
                assert not printed(algorithm, key, *changed), (algorithm, n, at)
        assert not printed("ES256" if algorithm == "RS256" else "RS256", key, header, RFC_PAYLOAD, signature)
    raw = sso.part_of(A3_SIGNATURE)
    signing = (A3_HEADER + "." + RFC_PAYLOAD).encode("ascii")
    der = encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big"))
    for wrong in (raw[:63], raw + b"\x00", b"\x00" + raw, der):   # 63 or 65 bytes, and the DER form: refused
        assert not sso.signature_checked("ES256", ec_key, signing, wrong), len(wrong)
    assert sso.signature_checked("ES256", ec_key, signing, raw)


def kept(*pairs):
    """The keys as the road keeps them, made from (private key, kid)."""
    return sso.keys_of({"keys": [stand.jwk_of(private, kid) for private, kid in pairs]})


@pytest.fixture(scope="module")
def keys():
    r, e = stand.rsa_key(), stand.ec_key()
    return {"rsa": r, "ec": e, "kept": kept((r, "r1"), (e, "e1"))}


def token(private, kid="r1", alg=None, **claims):
    alg = alg or ("ES256" if kid.startswith("e") else "RS256")
    made = stand.claims_of(ISSUER, NONCE, NOW)
    made.update(claims)
    return stand.signed(private, {"alg": alg, "kid": kid}, {k: v for k, v in made.items() if v is not None})


def read(text, held):
    return sso.verified(text, held, ISSUER, stand.CLIENT, store.digest_of(NONCE), NOW)


def refused(kind, text, held):
    with pytest.raises(sso.Refused) as got:
        read(text, held)
    assert got.value.kind == kind, (got.value.kind, kind)


def test_rs256_and_es256_tokens_signed_by_the_library_verify_and_one_byte_changed_in_each_part_does_not(keys):
    for private, kid in ((keys["rsa"], "r1"), (keys["ec"], "e1")):
        good = token(private, kid)
        assert read(good, keys["kept"])["sub"] == stand.SUB
        parts = good.split(".")
        for n in range(3):
            for at in (0, len(parts[n]) // 2, len(parts[n]) - 2):
                changed = list(parts)
                one = changed[n]
                changed[n] = one[:at] + ("A" if one[at] != "A" else "B") + one[at + 1:]
                with pytest.raises(sso.Refused):
                    read(".".join(changed), keys["kept"])


def test_an_algorithm_off_the_console_s_list_is_refused_before_any_key_is_looked_at(keys, monkeypatch):
    class Untouched(dict):
        def get(self, *args):
            raise AssertionError("a key looked at")

        def __getitem__(self, key):
            raise AssertionError("a key looked at")

    for alg in ("none", "HS256", "HS384", "RS512", "PS256", "ES384", "EdDSA", "rs256", None, 7):
        header = {"alg": alg, "kid": "r1"} if alg is not None else {"kid": "r1"}
        bare = stand.text_b64(header) + "." + stand.text_b64(stand.claims_of(ISSUER, NONCE, NOW)) + ".c2ln"
        refused("algorithm", bare, Untouched())
        refused("algorithm", stand.signed(keys["rsa"], header, stand.claims_of(ISSUER, NONCE, NOW)), Untouched())
    monkeypatch.setattr(sso, "signature_checked", lambda *a: pytest.fail("a key used"))
    refused("algorithm", token(keys["rsa"], "r1", alg="ES256"), keys["kept"])   # ES256 over an RSA key: not used
    refused("algorithm", token(keys["ec"], "e1", alg="RS256"), keys["kept"])


def test_a_header_naming_crit_jku_x5u_or_jwk_is_refused_before_any_key(keys):
    for name, value in (("crit", ["exp"]), ("jku", "https://elsewhere.example/keys"),
                        ("x5u", "https://elsewhere.example/cert"), ("jwk", stand.jwk_of(keys["rsa"], "r1"))):
        refused("header", stand.signed(keys["rsa"], {"alg": "RS256", "kid": "r1", name: value},
                                       stand.claims_of(ISSUER, NONCE, NOW)), {})


def test_the_form_is_three_parts_of_strict_base64url_and_json_objects_with_no_key_twice(keys):
    good = token(keys["rsa"])
    head, body, sig = good.split(".")
    twice = stand.b64(b'{"alg":"RS256","kid":"r1","kid":"r1"}')
    for wrong in ("", "a.b", good + ".x", "..", head + ".." + sig, head + "=." + body + "." + sig,
                  head + "." + body + "." + sig + "=", head.replace("-", "+") + "x." + body + "." + sig,
                  "x" * (sso.TOKEN_MOST + 1), "\u00e9" + good, stand.b64(b"[1]") + "." + body + "." + sig,
                  stand.b64(b"not json") + "." + body + "." + sig, twice + "." + body + "." + sig):
        with pytest.raises(sso.Refused) as got:
            read(wrong, keys["kept"])
        assert got.value.kind == "form", wrong[:40]
    claims = '{"iss":"%s","iss":"%s"}' % (ISSUER, ISSUER)
    refused("form", stand.signed(keys["rsa"], None, None, raw_header=head, raw_claims=stand.b64(claims.encode())),
            keys["kept"])
    nan = stand.b64(b'{"exp":NaN}')
    refused("form", stand.signed(keys["rsa"], None, None, raw_header=head, raw_claims=nan), keys["kept"])
    # a last character whose unused bits are not nought: not the one form
    last = sig[-1]
    other = {"A": "B", "Q": "R", "g": "h", "w": "x"}.get(last)
    if other is not None:
        refused("form", head + "." + body + "." + sig[:-1] + other, keys["kept"])


def test_a_key_id_is_required_and_one_not_kept_is_said_as_such(keys):
    refused("key id", stand.signed(keys["rsa"], {"alg": "RS256"}, stand.claims_of(ISSUER, NONCE, NOW)),
            keys["kept"])
    refused("key id", stand.signed(keys["rsa"], {"alg": "RS256", "kid": ""}, stand.claims_of(ISSUER, NONCE, NOW)),
            keys["kept"])
    with pytest.raises(sso.UnknownKey):
        read(token(keys["rsa"], "r-other"), keys["kept"])
    refused("signature", token(stand.rsa_key(), "r1"), keys["kept"])   # another key under a kept key's id


def test_each_claim_wrong_by_one_is_refused_and_at_the_edge_of_its_skew_taken(keys):
    r = keys["rsa"]
    held = keys["kept"]
    refused("issuer", token(r, iss=ISSUER + "/"), held)
    refused("issuer", token(r, iss=None), held)
    refused("audience", token(r, aud="another-client"), held)
    refused("audience", token(r, aud=[]), held)
    refused("audience", token(r, aud=[stand.CLIENT, 7]), held)
    refused("party", token(r, aud=[stand.CLIENT, "another"]), held)                  # more than one: azp required
    refused("party", token(r, aud=[stand.CLIENT, "another"], azp="another"), held)
    refused("party", token(r, azp="another"), held)
    assert read(token(r, aud=[stand.CLIENT, "another"], azp=stand.CLIENT), held)
    assert read(token(r, exp=NOW - sso.SKEW + 1), held)                               # exp: 60 seconds of skew
    refused("expired", token(r, exp=NOW - sso.SKEW), held)
    refused("expired", token(r, exp=None), held)
    refused("expired", token(r, exp="soon"), held)
    refused("expired", token(r, exp=True), held)
    assert read(token(r, nbf=NOW + sso.SKEW), held)                                   # nbf: 60 seconds ahead taken
    refused("not yet", token(r, nbf=NOW + sso.SKEW + 1), held)
    assert read(token(r, iat=NOW + sso.SKEW), held)                                   # iat: 60 seconds ahead
    refused("issued", token(r, iat=NOW + sso.SKEW + 1), held)
    assert read(token(r, iat=NOW - sso.IAT_BEHIND), held)                             # and ten minutes behind
    refused("issued", token(r, iat=NOW - sso.IAT_BEHIND - 1), held)
    refused("issued", token(r, iat=None), held)
    refused("nonce", token(r, nonce=NONCE + "x"), held)
    refused("nonce", token(r, nonce=None), held)
    refused("subject", token(r, sub=None), held)
    refused("subject", token(r, sub=""), held)
    refused("subject", token(r, sub="s" * (sso.SUB_MOST + 1)), held)
    assert read(token(r, sub="s" * sso.SUB_MOST), held)
    refused("auth time", token(r, auth_time="yesterday"), held)


def test_the_console_s_list_gives_each_key_its_one_algorithm_and_takes_only_keys_it_can_judge(keys):
    r, e = keys["rsa"], keys["ec"]
    assert set(kept((r, "a"), (e, "b"))) == {"a", "b"}
    for jwk in (stand.jwk_of(r, "x", use="enc"), stand.jwk_of(r, "x", alg="RS512"), stand.jwk_of(e, "x", alg="RS256"),
                stand.jwk_of(r, "x", d="private-part"), stand.jwk_of(stand.ec_key(sso_curve()), "x"),
                stand.jwk_of(stand.rsa_key(1024), "x"), {"kty": "oct", "kid": "x", "k": "c2VjcmV0"},
                {"kty": "RSA", "kid": "x", "n": "AQAB", "e": "AQAB"}, dict(stand.jwk_of(e, "x"), x="AAAA"),
                dict(stand.jwk_of(e, "x"), y=stand.jwk_of(e, "x")["x"]), stand.jwk_of(r, ""), "not a key"):
        assert sso.key_of(jwk) is None, json.dumps(jwk)[:60] if isinstance(jwk, dict) else jwk
    assert sso.keys_of({"keys": "none"}) == {} and sso.keys_of([]) == {}
    many = {"keys": [stand.jwk_of(e, "k%d" % n) for n in range(sso.KEYS_MOST + 5)]}
    assert len(sso.keys_of(many)) == sso.KEYS_MOST


def sso_curve():
    from cryptography.hazmat.primitives.asymmetric import ec
    return ec.SECP384R1()


def test_the_reader_holds_no_cryptography_of_its_own_and_never_reads_a_key_from_a_header():
    import inspect
    text = inspect.getsource(sso)
    for never in ("pow(", "CERT_NONE", "check_hostname", "_create_unverified_context", "verify_mode", "hmac.new"):
        assert never not in text, never
    assert "header.get(\"jwk\")" not in text and "header[\"jwk\"]" not in text
