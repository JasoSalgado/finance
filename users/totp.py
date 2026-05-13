# users/totp.py
"""
Implementación de TOTP (Time-based One-Time Password) — RFC 6238.
Compatible con Google Authenticator, Authy, Microsoft Authenticator, Bitwarden.

Sin dependencias externas — usa solo hmac y hashlib de la stdlib.
"""
import base64
import hashlib
import hmac
import struct
import time
import urllib.parse


def _hotp(secret_b32: str, counter: int) -> int:
    """HMAC-based OTP (RFC 4226)."""
    key = base64.b32decode(secret_b32.upper().replace(" ", ""), casefold=True)
    msg = struct.pack(">Q", counter)
    h   = hmac.new(key, msg, hashlib.sha1).digest()
    offset = h[-1] & 0x0F
    code   = struct.unpack(">I", h[offset:offset + 4])[0] & 0x7FFFFFFF
    return code % 10 ** 6


def generate_totp(secret_b32: str, timestamp: float = None, step: int = 30) -> str:
    """Genera el código TOTP actual (6 dígitos)."""
    t = int((timestamp or time.time()) / step)
    return str(_hotp(secret_b32, t)).zfill(6)


def verify_totp(secret_b32: str, code: str, window: int = 1) -> bool:
    """
    Verifica un código TOTP.
    `window=1` acepta ±1 intervalo de 30s para tolerar desincronización de reloj.
    """
    if not secret_b32 or not code:
        return False
    code = code.replace(" ", "").strip()
    if len(code) != 6 or not code.isdigit():
        return False

    t_now = int(time.time() / 30)
    for delta in range(-window, window + 1):
        if _hotp(secret_b32, t_now + delta) == int(code):
            return True
    return False


def get_totp_uri(secret_b32: str, username: str, issuer: str = "Finance App") -> str:
    """
    Genera el URI `otpauth://` para codificar en QR.
    Compatible con cualquier app autenticadora estándar.
    """
    params = urllib.parse.urlencode({
        "secret": secret_b32,
        "issuer": issuer,
        "algorithm": "SHA1",
        "digits": 6,
        "period": 30,
    })
    account = urllib.parse.quote(f"{issuer}:{username}")
    return f"otpauth://totp/{account}?{params}"


def get_qr_data_url(totp_uri: str) -> str:
    """
    Genera un data URL con el QR como imagen SVG usando qrcode si está instalado,
    o retorna el URI para que el template lo muestre con una librería JS.
    """
    try:
        import qrcode
        import qrcode.image.svg
        import io

        img = qrcode.make(totp_uri, image_factory=qrcode.image.svg.SvgImage)
        buf = io.BytesIO()
        img.save(buf)
        svg = buf.getvalue().decode("utf-8")
        import base64
        b64 = base64.b64encode(svg.encode()).decode()
        return f"data:image/svg+xml;base64,{b64}"
    except ImportError:
        # Sin qrcode instalado — el template usará una librería JS
        return ""
