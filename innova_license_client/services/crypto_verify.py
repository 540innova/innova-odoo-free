# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
import json
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

TOKEN_PREFIX = "INNOVA-LIC-V1"
DEFAULT_PUBLIC_KEY_PEM = ""


def _b64u_decode(data: str) -> bytes:
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + pad)


def verify_license_token(token: str, pub_pem: str) -> dict:
    parts = (token or "").strip().split(".")
    if len(parts) != 3 or parts[0] != TOKEN_PREFIX:
        raise ValueError("Formato de licencia inválido (se esperaba INNOVA-LIC-V1).")
    if not (pub_pem or "").strip():
        raise ValueError("No se ha configurado la Clave Pública Ed25519.")
    canonical = _b64u_decode(parts[1])
    signature = _b64u_decode(parts[2])
    pub_key = serialization.load_pem_public_key(pub_pem.strip().encode("ascii"))
    if not isinstance(pub_key, Ed25519PublicKey):
        raise ValueError("La clave pública configurada no es Ed25519.")
    try:
        pub_key.verify(signature, canonical)
    except InvalidSignature as exc:
        raise ValueError("Firma criptográfica Ed25519 inválida o licencia manipulada.") from exc
    return json.loads(canonical.decode("utf-8"))
