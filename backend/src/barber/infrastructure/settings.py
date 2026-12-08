from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="BARBER_", env_file=".env", env_ignore_empty=True, extra="ignore"
    )

    database_url: str = "postgresql+asyncpg://barber:barber@localhost:5432/barber"
    cors_origins: list[str] = ["http://localhost:5173"]
    secret_key: SecretStr = SecretStr("dev-only-secret-change-me")
    secure_cookies: bool = False
    demo_mode: bool = True

    timezone: str = "Europe/Moscow"
    shop_name: str = "БарберПлюс"
    shop_address: str = "Москва, ул. Покровка, 17"
    shop_metro: str = "Чистые пруды"
    shop_phone: str = "+7 495 123-45-67"
    opens_at: str = "10:00"
    closes_at: str = "22:00"

    telegram_bot_token: SecretStr | None = None
    vk_bot_token: SecretStr | None = None
    vk_group_id: int | None = None
    max_bot_token: SecretStr | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
