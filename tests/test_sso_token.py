"""ADR-0022 decisions 9 and 10: the ID token's reader, alone - every refusal by a test, each claim at the edge of its
skew taken and one past it refused. RFC 7515's published RS256 and ES256 examples (its Appendix A.2 and A.3) are NOT
used here: they could not be reproduced byte for byte without the RFC's text at hand, and none is invented; the tokens
are signed by keys made at the tests' run (docs/review/2026-12-14-P9.1-questions.md, question 1)."""

import json

import pytest
import sso_stand as stand
from raqib2.server import sso, store

ISSUER = "https://sign-in.example/realm"
NOW = 1_800_000_000
NONCE = "a-made-up-nonce"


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
