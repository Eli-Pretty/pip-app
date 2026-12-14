import base64
import hashlib
import hmac
import json
import time
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.auth import AuthError, TokenVerifier


def make_private_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


class FakeJwkClient:
    """Stands in for PyJWKClient so tests never touch the network."""

    def __init__(self, public_key):
        self.public_key = public_key

    def get_signing_key_from_jwt(self, token):
        return SimpleNamespace(key=self.public_key)


def sign(private_key, **overrides):
    claims = {"sub": "user_123", "exp": int(time.time()) + 300}
    claims.update(overrides)
    claims = {k: v for k, v in claims.items() if v is not None}
    return jwt.encode(claims, private_key, algorithm="RS256")


@pytest.fixture(scope="module")
def private_key():
    return make_private_key()


def verifier_for(private_key, **kwargs):
    return TokenVerifier(jwk_client=FakeJwkClient(private_key.public_key()), **kwargs)


def test_valid_token_returns_claims(private_key):
    claims = verifier_for(private_key).verify(sign(private_key))
    assert claims["sub"] == "user_123"


def test_expired_token_is_rejected(private_key):
    token = sign(private_key, exp=int(time.time()) - 3600)
    with pytest.raises(AuthError):
        verifier_for(private_key).verify(token)


def test_token_signed_with_another_key_is_rejected(private_key):
    forged = sign(make_private_key())
    with pytest.raises(AuthError):
        verifier_for(private_key).verify(forged)


def test_token_without_subject_is_rejected(private_key):
    with pytest.raises(AuthError):
        verifier_for(private_key).verify(sign(private_key, sub=None))


def test_garbage_is_rejected(private_key):
    with pytest.raises(AuthError):
        verifier_for(private_key).verify("not-a-jwt")


def test_wrong_issuer_is_rejected(private_key):
    token = sign(private_key, iss="https://evil.example")
    with pytest.raises(AuthError):
        verifier_for(private_key, issuer="https://clerk.example").verify(token)


def test_matching_issuer_is_accepted(private_key):
    token = sign(private_key, iss="https://clerk.example")
    verifier = verifier_for(private_key, issuer="https://clerk.example")
    assert verifier.verify(token)["sub"] == "user_123"


def test_unauthorized_party_is_rejected(private_key):
    token = sign(private_key, azp="https://evil.example")
    verifier = verifier_for(private_key, authorized_parties=("https://app.example",))
    with pytest.raises(AuthError):
        verifier.verify(token)


def test_authorized_party_is_accepted(private_key):
    token = sign(private_key, azp="https://app.example")
    verifier = verifier_for(private_key, authorized_parties=("https://app.example",))
    assert verifier.verify(token)["sub"] == "user_123"


def test_token_without_azp_is_accepted(private_key):
    verifier = verifier_for(private_key, authorized_parties=("https://app.example",))
    assert verifier.verify(sign(private_key))["sub"] == "user_123"


def test_algorithm_confusion_attack_is_rejected(private_key):
    """Classic attack: sign with HS256 using the PUBLIC key as the secret.

    If the server trusted the token's own "alg" header, it would verify this
    forgery. We pin RS256, so it must fail.
    """
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )

    def b64(data: bytes) -> bytes:
        return base64.urlsafe_b64encode(data).rstrip(b"=")

    header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = b64(
        json.dumps({"sub": "user_evil", "exp": int(time.time()) + 300}).encode()
    )
    signing_input = header + b"." + payload
    signature = b64(hmac.new(public_pem, signing_input, hashlib.sha256).digest())
    forged = (signing_input + b"." + signature).decode()

    with pytest.raises(AuthError):
        verifier_for(private_key).verify(forged)
