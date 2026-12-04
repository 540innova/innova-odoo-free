# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
import hashlib
import json
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

TOKEN_PREFIX = "INNOVA-LIC-V1"


def _b64u_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64u_decode(data: str) -> bytes:
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + pad)


def compute_fingerprint(pub_pem: str) -> str:
    digest = hashlib.sha256((pub_pem or "").strip().encode("ascii")).hexdigest().upper()
    return ":".join(digest[i:i + 4] for i in range(0, 16, 4))


def generate_ed25519_keypair():
    """Generate a fresh Ed25519 key pair and return (private_pem_str, public_pem_str)."""
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key()
    priv_pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("ascii")
    pub_pem = pub.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    return priv_pem, pub_pem


def load_private_key(priv_pem: str) -> Ed25519PrivateKey:
    key = serialization.load_pem_private_key(priv_pem.strip().encode("ascii"), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("La clave privada proporcionada no es Ed25519.")
    return key


def load_public_key(pub_pem: str) -> Ed25519PublicKey:
    key = serialization.load_pem_public_key(pub_pem.strip().encode("ascii"))
    if not isinstance(key, Ed25519PublicKey):
        raise ValueError("La clave pública proporcionada no es Ed25519.")
    return key


def sign_license_payload(payload: dict, priv_pem: str) -> str:
    priv_key = load_private_key(priv_pem)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    signature = priv_key.sign(canonical)
    return f"{TOKEN_PREFIX}.{_b64u_encode(canonical)}.{_b64u_encode(signature)}"


def verify_license_token(token: str, pub_pem: str) -> dict:
    parts = (token or "").strip().split(".")
    if len(parts) != 3 or parts[0] != TOKEN_PREFIX:
        raise ValueError("Formato de token de licencia inválido.")
    canonical = _b64u_decode(parts[1])
    signature = _b64u_decode(parts[2])
    pub_key = load_public_key(pub_pem)
    try:
        pub_key.verify(signature, canonical)
    except InvalidSignature as exc:
        raise ValueError("Firma criptográfica Ed25519 inválida o licencia alterada.") from exc
    return json.loads(canonical.decode("utf-8"))
