import pytest

from barber.infrastructure.security import ScryptHasher, SessionSigner
from barber.infrastructure.settings import Settings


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


def test_empty_env_values_mean_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BARBER_VK_GROUP_ID", "")
    monkeypatch.setenv("BARBER_TELEGRAM_BOT_TOKEN", "")
    settings = Settings()
    assert settings.vk_group_id is None
    assert settings.telegram_bot_token is None
