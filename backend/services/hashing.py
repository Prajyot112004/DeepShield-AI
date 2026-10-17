import hashlib
import hmac


def sha256_bytes(data: bytes) -> str:
    """
    Computes SHA-256 hexadecimal digest of raw input bytes.
    Computed before decoding, rotation, cropping, or resizing.
    """
    return hashlib.sha256(data).hexdigest()


def verify_sha256(data: bytes, expected_hash: str) -> bool:
    """
    Constant-time comparison to prevent timing attacks.
    """
    computed = sha256_bytes(data)
    return hmac.compare_digest(computed.lower(), expected_hash.strip().lower())
