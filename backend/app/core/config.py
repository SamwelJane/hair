from functools import lru_cache
from typing import Any
from urllib.parse import parse_qs, urlsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central app configuration, replacing the scattered process.env reads
    across the old src/lib/** modules with one typed source."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/hiar_business"
    redis_url: str = "redis://localhost:6379"

    jwt_secret: str = "change-me-in-env-this-default-is-not-secure-do-not-ship-it"
    jwt_access_ttl_minutes: int = 15
    jwt_refresh_ttl_days: int = 30
    mfa_encryption_key: str | None = None

    cloudinary_cloud_name: str | None = None
    cloudinary_api_key: str | None = None
    cloudinary_api_secret: str | None = None

    resend_api_key: str | None = None
    email_from: str = "orders@hiarbusiness.com"

    twilio_account_sid: str | None = None
    twilio_auth_token: str | None = None
    twilio_whatsapp_from: str = "whatsapp:+254712197226"

    mpesa_env: str = "sandbox"
    mpesa_consumer_key: str | None = None
    mpesa_consumer_secret: str | None = None
    mpesa_shortcode: str | None = None
    mpesa_passkey: str | None = None
    mpesa_callback_url: str | None = None

    bank_transfer_bank_name: str | None = None
    bank_transfer_account_name: str | None = None
    bank_transfer_account_number: str | None = None
    bank_transfer_swift_code: str | None = None

    admin_notification_email: str | None = None
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:5180",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5180",
    ]
    frontend_url: str = "http://localhost:5173"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                import json

                try:
                    parsed = json.loads(v)
                except (json.JSONDecodeError, TypeError):
                    return [i.strip() for i in v.split(",") if i.strip()]
                if isinstance(parsed, list):
                    return [str(i) for i in parsed]
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, (list, tuple)):
            return [str(i) for i in v]
        return ["http://localhost:5173", "http://localhost:5180"]

    # Contabo / PostgreSQL Connection Pool & WAN Keepalive settings
    db_pool_size: int = 20
    db_max_overflow: int = 10
    db_pool_recycle: int = 1800
    db_pool_timeout: int = 30
    exchange_rate_max_stale_hours: int = 24

    # Meta WhatsApp Business Cloud API
    meta_whatsapp_token: str | None = None
    meta_whatsapp_phone_number_id: str | None = None
    meta_whatsapp_verify_token: str = "hiar-meta-verify-token"
    meta_whatsapp_business_account_id: str | None = None
    meta_whatsapp_app_secret: str | None = None
    meta_whatsapp_privacy_otp_template: str | None = None

    # M-Pesa webhook protection & trusted proxy IPs
    mpesa_webhook_secret: str | None = None
    mpesa_allowed_ips: list[str] = []
    trusted_proxies: list[str] = ["127.0.0.1", "::1"]

    @field_validator("mpesa_allowed_ips", "trusted_proxies", mode="before")
    @classmethod
    def assemble_ip_list(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                import json

                try:
                    parsed = json.loads(v)
                except (json.JSONDecodeError, TypeError):
                    return [i.strip() for i in v.split(",") if i.strip()]
                if isinstance(parsed, list):
                    return [str(i) for i in parsed]
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, (list, tuple)):
            return [str(i) for i in v]
        return []

    def validate_production_secrets(self) -> None:
        if self.app_env not in {"development", "test", "production"}:
            raise RuntimeError("APP_ENV must be development, test, or production.")
        if self.exchange_rate_max_stale_hours < 1 or self.exchange_rate_max_stale_hours > 168:
            raise RuntimeError("EXCHANGE_RATE_MAX_STALE_HOURS must be between 1 and 168.")
        if self.app_env != "production":
            return
        insecure_jwt = {
            "change-me",
            "change-me-in-env-this-default-is-not-secure-do-not-ship-it",
        }
        if self.jwt_secret in insecure_jwt or len(self.jwt_secret) < 32 or self.jwt_secret.lower().startswith(("change-me", "placeholder", "your-")):
            raise RuntimeError("Refusing to start in production with weak or default JWT_SECRET.")
        if not self.mfa_encryption_key or len(self.mfa_encryption_key) != 44:
            raise RuntimeError("Refusing to start in production without a Fernet-compatible MFA_ENCRYPTION_KEY.")
        try:
            from cryptography.fernet import Fernet

            Fernet(self.mfa_encryption_key.encode())
        except (ValueError, TypeError) as exc:
            raise RuntimeError("MFA_ENCRYPTION_KEY must be a valid Fernet key.") from exc
        if self.meta_whatsapp_verify_token == "hiar-meta-verify-token" or len(self.meta_whatsapp_verify_token) < 32:
            raise RuntimeError("Refusing to start in production with weak or default META_WHATSAPP_VERIFY_TOKEN.")

        if self.mpesa_env != "production":
            raise RuntimeError("Refusing to start in production unless MPESA_ENV=production.")
        required_mpesa = {
            "MPESA_CONSUMER_KEY": self.mpesa_consumer_key,
            "MPESA_CONSUMER_SECRET": self.mpesa_consumer_secret,
            "MPESA_SHORTCODE": self.mpesa_shortcode,
            "MPESA_PASSKEY": self.mpesa_passkey,
        }
        placeholders = {
            "your-consumer-key",
            "your-consumer-secret",
            "your-passkey",
            "placeholder",
            "none",
            "174379",
        }
        missing_mpesa = [
            name
            for name, value in required_mpesa.items()
            if not value or not value.strip() or value.strip().lower() in placeholders
        ]
        if missing_mpesa:
            raise RuntimeError(f"Refusing to start in production without {', '.join(missing_mpesa)}.")
        if self.mpesa_passkey == "bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919":
            raise RuntimeError("Refusing to start in production with the public Daraja sandbox passkey.")
        required_media = {
            "CLOUDINARY_CLOUD_NAME": self.cloudinary_cloud_name,
            "CLOUDINARY_API_KEY": self.cloudinary_api_key,
            "CLOUDINARY_API_SECRET": self.cloudinary_api_secret,
        }
        missing_media = [name for name, value in required_media.items() if not value or not value.strip()]
        if missing_media:
            raise RuntimeError(f"Refusing to start in production without {', '.join(missing_media)}.")
        if not self.mpesa_webhook_secret or len(self.mpesa_webhook_secret) < 32:
            raise RuntimeError("Refusing to start in production without a strong MPESA_WEBHOOK_SECRET (32+ characters).")
        if not self.mpesa_callback_url:
            raise RuntimeError("Refusing to start in production without MPESA_CALLBACK_URL.")
        callback = urlsplit(self.mpesa_callback_url)
        if callback.scheme != "https" or parse_qs(callback.query).get("token") != [self.mpesa_webhook_secret]:
            raise RuntimeError("MPESA_CALLBACK_URL must be HTTPS and include the configured token query parameter.")
        if not self.frontend_url.startswith("https://"):
            raise RuntimeError("Refusing to start in production unless FRONTEND_URL uses HTTPS.")
        if not self.cors_origins or any(not origin.startswith("https://") for origin in self.cors_origins):
            raise RuntimeError("Refusing to start in production unless every CORS_ORIGINS entry uses HTTPS.")

    # Equity Bank Kenya payment configuration
    equity_paybill: str = "247247"
    equity_account_number: str = "0310173604563"
    equity_account_name: str = "Cherubim Express Ltd"

    # Exchange Rate API (optional key for premium provider)
    exchange_rate_api_key: str | None = None

    # Optional Gemini API key for real-time trilingual (EN/FR/VI) chat translation
    gemini_api_key: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
