from barber.infrastructure.security import ScryptHasher, SessionSigner


def test_password_hash_roundtrip() -> None:
    hasher = ScryptHasher()
    hashed = hasher.hash("secret")
    assert hashed.startswith("scrypt$")
    assert hasher.verify("secret", hashed)
    assert not hasher.verify("Secret", hashed)
    assert not hasher.verify("secret", "garbage")


def test_session_signer() -> None:
    signer = SessionSigner("key", "client", 60)
    token = signer.sign(42)
    assert signer.read(token) == 42
    assert signer.read(None) is None
    assert signer.read(token + "x") is None
    assert SessionSigner("other", "client", 60).read(token) is None
    assert SessionSigner("key", "staff", 60).read(token) is None
