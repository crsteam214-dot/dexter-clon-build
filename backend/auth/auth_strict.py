#!/usr/bin/env python3
"""STRICT_AUTH — verificacion JWT Clerk (RS256) para el clon Dexter.

Solo stdlib. Sin dependencias, sin red, sin secretos: la unica clave que se
usa es la PUBLICA observada en `jwks-observado.json` (el valor de la clave
nunca se imprime; solo se lee del archivo).

Semantica
---------
- v89 (G-23, decision de javier 2026-12-07): estricto POR DEFECTO. Sin
  `DEXTER_CLON_DEV=1` en el entorno, este modulo SE activa: el clon
  exige JWT como el real. Con `DEXTER_CLON_DEV=1`, modo desarrollo v2
  (sin verificacion JWT). `STRICT_AUTH=1` fuerza estricto aunque DEV=1.
- En modo estricto, cada request a uno de los 158 endpoints de
  `401-observados.json` (los 159 del sondeo menos B91 SSE, que ya gestiona
  `server.py` con 401 y cuerpo vacio) exige un Bearer JWT Clerk valido:
  sin token, con token malformado, con firma invalida, expirado o con
  `iss` distinto, el clon responde **401 con el cuerpo EXACTO observado
  en el sondeo** para ese endpoint (ver `401-observados.json`).
  Con token valido, la request sigue su curso normal (validacion, handler).
- Los endpoints que NO estan en la tabla (los 27 con 200
  `{"ok":false,"error":"Not authenticated"}`, B01 `/v1/me`, B89/B77/B244
  publicos, etc.) NO cambian: su comportamiento observado ya esta en
  `server.py` y STRICT_AUTH no los toca.

Verificacion JWT (Clerk)
------------------------
- `alg` debe ser `RS256`; `kid` debe existir en el JWKS observado.
- Firma RSASSA-PKCS#1 v1.5 con SHA-256, verificada con aritmetica entera
  (`pow(sig, e, n)`); sin librerias externas.
- Claims: `exp` obligatorio y posterior a `ahora`; `nbf` (si existe) no
  posterior a `ahora` + 60 s de tolerancia; `iat` (si existe) no posterior
  a `ahora` + 60 s; `iss` debe ser exactamente el issuer de Clerk
  observado (`https://clerk.dexterai.org`, derivado del `frontendApi` de
  la clave publicable; se puede sobreescribir con `DEXTER_CLERK_ISSUER`).
- NO se verifica `aud` (los session tokens de Clerk no llevan `aud`
  estable) ni `sub`/`sid` (identidad: el clon no tiene usuarios Clerk).

Uso (ver `auth/INTEGRACION.md` para el enganche exacto en `server.py`):

    from auth.auth_strict import StrictAuth
    strict = StrictAuth.from_files()          # lee jwks + tabla 401
    if strict.enabled:                        # por defecto v89 (G-23)
        r = strict.check(eid, self.headers.get("Authorization"))
        if r is not None:
            status, body = r
            self._send_json(status, body)
            return
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Issuer de Clerk observado: host `frontendApi` de la clave publicable
# (clerk.dexterai.org), confirmado por GET /v1/environment 200.
# Ver dexter-forense/backend-hunt/clerk-supabase/clerk.md §2-§3.
ISSUER_DEFAULT = "https://clerk.dexterai.org"

# Tolerancia de reloj solo para nbf/iat (no para exp: un token expirado
# es expirado).
CLOCK_SKEW_SECONDS = 60

# Prefijo DigestInfo SHA-256 (PKCS#1 v1.5).
_SHA256_DIGESTINFO_PREFIX = bytes.fromhex(
    "3031300d060960864801650304020105000420")

ENV_STRICT = "STRICT_AUTH"
ENV_DEV = "DEXTER_CLON_DEV"
ENV_ISSUER = "DEXTER_CLERK_ISSUER"


def strict_enabled() -> bool:
    """True por defecto (v89, G-23); False solo con DEXTER_CLON_DEV=1
    sin STRICT_AUTH=1 explicito."""
    if os.environ.get(ENV_DEV) == "1" and os.environ.get(ENV_STRICT) != "1":
        return False
    return True


def issuer_esperado() -> str:
    return os.environ.get(ENV_ISSUER, ISSUER_DEFAULT)


def _b64url_dec(data: str) -> bytes:
    if not isinstance(data, str):
        raise ValueError("b64url no es str")
    data = data.strip()
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def _rsa_verificar_rs256(n: int, e: int, mensaje: bytes, firma: bytes) -> bool:
    """RSASSA-PKCS#1 v1.5 / SHA-256 con aritmetica entera (stdlib)."""
    k = (n.bit_length() + 7) // 8
    if len(firma) != k:
        return False
    m = pow(int.from_bytes(firma, "big"), e, n)
    em = m.to_bytes(k, "big")
    # EM = 0x00 || 0x01 || PS (0xFF...) || 0x00 || T, T = DigestInfo+hash.
    t = _SHA256_DIGESTINFO_PREFIX + hashlib.sha256(mensaje).digest()
    if len(em) < len(t) + 11:
        return False
    if em[0] != 0x00 or em[1] != 0x01:
        return False
    sep = em.find(b"\x00", 2)
    if sep < 10:  # PS debe tener >= 8 bytes 0xFF
        return False
    if any(b != 0xFF for b in em[2:sep]):
        return False
    return em[sep + 1:] == t


def cargar_jwks(path: str | Path = HERE / "jwks-observado.json") -> dict:
    """Devuelve {kid: (n, e)} desde un JWKS con claves RSA.

    Solo se extraen los enteros publicos; el valor de la clave nunca se
    imprime ni se registra.
    """
    with open(path, "r", encoding="utf-8") as f:
        jwks = json.load(f)
    claves = {}
    for k in jwks.get("keys", []):
        if k.get("kty") != "RSA" or k.get("use", "sig") != "sig":
            continue
        if k.get("alg", "RS256") != "RS256":
            continue
        kid = k.get("kid")
        if not kid:
            continue
        n = int.from_bytes(_b64url_dec(k["n"]), "big")
        e = int.from_bytes(_b64url_dec(k["e"]), "big")
        claves[kid] = (n, e)
    if not claves:
        raise ValueError(f"JWKS sin claves RSA RS256 utilizables: {path}")
    return claves


def cargar_tabla_401(path: str | Path = HERE / "401-observados.json") -> dict:
    """Devuelve {endpoint_id: cuerpo_401_dict} con los cuerpos observados."""
    with open(path, "r", encoding="utf-8") as f:
        datos = json.load(f)
    variantes = datos["variantes"]
    tabla = {}
    for eid, nombre in datos["endpoints"].items():
        tabla[eid] = dict(variantes[nombre])
    return tabla


def verificar_jwt(token: str, jwks: dict, issuer: str | None = None,
                  ahora: float | None = None) -> tuple[bool, dict | str]:
    """Verifica un JWT Clerk contra el JWKS observado.

    Devuelve (True, claims) si es valido, o (False, motivo) si no.
    Motivos: missing_token, malformed, bad_alg, unknown_kid,
    bad_signature, missing_exp, expired, not_yet_valid, bad_issuer.
    """
    if not token or not isinstance(token, str):
        return False, "missing_token"
    if issuer is None:
        issuer = issuer_esperado()
    if ahora is None:
        ahora = time.time()
    partes = token.split(".")
    if len(partes) != 3:
        return False, "malformed"
    try:
        cabecera = json.loads(_b64url_dec(partes[0]))
        claims = json.loads(_b64url_dec(partes[1]))
        firma = _b64url_dec(partes[2])
    except Exception:
        return False, "malformed"
    if not isinstance(cabecera, dict) or not isinstance(claims, dict):
        return False, "malformed"
    if cabecera.get("alg") != "RS256":
        return False, "bad_alg"
    kid = cabecera.get("kid")
    if not kid or kid not in jwks:
        return False, "unknown_kid"
    n, e = jwks[kid]
    firmado = f"{partes[0]}.{partes[1]}".encode("ascii")
    if not _rsa_verificar_rs256(n, e, firmado, firma):
        return False, "bad_signature"
    exp = claims.get("exp")
    if exp is None or not isinstance(exp, (int, float)):
        return False, "missing_exp"
    if exp <= ahora:
        return False, "expired"
    nbf = claims.get("nbf")
    if nbf is not None and isinstance(nbf, (int, float)) \
            and nbf > ahora + CLOCK_SKEW_SECONDS:
        return False, "not_yet_valid"
    iat = claims.get("iat")
    if iat is not None and isinstance(iat, (int, float)) \
            and iat > ahora + CLOCK_SKEW_SECONDS:
        return False, "not_yet_valid"
    if claims.get("iss") != issuer:
        return False, "bad_issuer"
    return True, claims


def extraer_bearer(authorization: str | None) -> str | None:
    """Extrae el token de `Authorization: Bearer <token>` (o None)."""
    if not authorization or not isinstance(authorization, str):
        return None
    esquema, _, resto = authorization.strip().partition(" ")
    if esquema.lower() != "bearer" or not resto.strip():
        return None
    return resto.strip()


class StrictAuth:
    """Puerta STRICT_AUTH: decide si una request exige 401 observado."""

    def __init__(self, jwks: dict, tabla_401: dict,
                 issuer: str | None = None, enabled: bool | None = None):
        self.jwks = jwks
        self.tabla_401 = tabla_401
        self.issuer = issuer if issuer is not None else issuer_esperado()
        self.enabled = strict_enabled() if enabled is None else enabled

    @classmethod
    def from_files(cls, jwks_path: str | Path = HERE / "jwks-observado.json",
                   tabla_path: str | Path = HERE / "401-observados.json",
                   issuer: str | None = None) -> "StrictAuth":
        return cls(cargar_jwks(jwks_path), cargar_tabla_401(tabla_path),
                   issuer=issuer)

    def check(self, endpoint_id: str, authorization: str | None,
              ahora: float | None = None) -> tuple[int, dict] | None:
        """None = dejar pasar; (401, cuerpo_observado) = rechazar.

        Solo actua en modo estricto (por defecto v89) y si el endpoint esta en la tabla 401.
        """
        if not self.enabled:
            return None
        cuerpo = self.tabla_401.get(endpoint_id)
        if cuerpo is None:
            return None
        token = extraer_bearer(authorization)
        valido, _ = verificar_jwt(token or "", self.jwks,
                                  issuer=self.issuer, ahora=ahora)
        if valido:
            return None
        return 401, dict(cuerpo)
