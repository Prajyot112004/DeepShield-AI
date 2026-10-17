import hashlib
from backend.services.hashing import sha256_bytes, verify_sha256


def test_sha256_bytes_stable():
    data = b"Hello DeepShield Forensic Engine"
    expected = hashlib.sha256(data).hexdigest()
    assert sha256_bytes(data) == expected


def test_sha256_one_byte_difference():
    data1 = b"image_data_stream_0"
    data2 = b"image_data_stream_1"
    h1 = sha256_bytes(data1)
    h2 = sha256_bytes(data2)
    assert h1 != h2
    assert not verify_sha256(data2, h1)


def test_verify_sha256_matching():
    data = b"sample_jpeg_binary_payload"
    digest = sha256_bytes(data)
    assert verify_sha256(data, digest)
    assert verify_sha256(data, digest.upper())  # case insensitive
