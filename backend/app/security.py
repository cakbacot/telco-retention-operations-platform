"""Keamanan dasar: hash password PBKDF2-HMAC-SHA256 dan token sesi bertanda tangan HMAC."""
import base64
import hashlib
import hmac
import json
import secrets
import time

PBKDF2_ITERATIONS = 200_000


def hash_password(password: str, salt: str | None = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_hex}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, iter_str, salt_hex, digest_hex = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iter_str),
        )
        return hmac.compare_digest(dk.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: int, username: str, role: str, secret_key: str, ttl_hours: int = 12) -> str:
    payload = {
        "sub": user_id,
        "usr": username,
        "role": role,
        "exp": int(time.time()) + int(ttl_hours * 3600),
    }
    body = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")).rstrip(b"=")
    sig = hmac.new(secret_key.encode("utf-8"), body, hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=")
    return f"{body.decode('ascii')}.{sig_b64.decode('ascii')}"


def decode_access_token(token: str, secret_key: str) -> dict | None:
    try:
        body_str, sig_str = token.split(".", 1)
        body_bytes = body_str.encode("ascii")
        expected_sig = hmac.new(secret_key.encode("utf-8"), body_bytes, hashlib.sha256).digest()
        expected_b64 = base64.urlsafe_b64encode(expected_sig).rstrip(b"=").decode("ascii")
        if not hmac.compare_digest(sig_str, expected_b64):
            return None
        padding = "=" * (-len(body_str) % 4)
        payload = json.loads(base64.urlsafe_b64decode(body_str + padding).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None
