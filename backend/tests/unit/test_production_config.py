import pytest
from cryptography.fernet import Fernet

from app.core.config import Settings


def test_production_requires_live_mpesa_credentials_and_callback_authentication() -> None:
    settings = Settings(
        _env_file=None,
        app_env="production",
        jwt_secret="x" * 48,
        mfa_encryption_key=Fernet.generate_key().decode(),
        meta_whatsapp_verify_token="y" * 40,
    )

    with pytest.raises(RuntimeError, match="MPESA_ENV=production"):
        settings.validate_production_secrets()


def test_production_accepts_fully_configured_https_mpesa_callback() -> None:
    secret = "s" * 48
    settings = Settings(
        _env_file=None,
        app_env="production",
        jwt_secret="x" * 48,
        mfa_encryption_key=Fernet.generate_key().decode(),
        meta_whatsapp_verify_token="y" * 40,
        mpesa_env="production",
        mpesa_consumer_key="consumer-key",
        mpesa_consumer_secret="consumer-secret",
        mpesa_shortcode="123456",
        mpesa_passkey="passkey",
        mpesa_webhook_secret=secret,
        mpesa_callback_url=f"https://api.example.com/payments/mpesa/callback?token={secret}",
        frontend_url="https://shop.example.com",
        cors_origins=["https://shop.example.com"],
        cloudinary_cloud_name="cloud",
        cloudinary_api_key="key",
        cloudinary_api_secret="secret",
    )

    settings.validate_production_secrets()


def test_production_rejects_callback_url_without_matching_token() -> None:
    settings = Settings(
        _env_file=None,
        app_env="production",
        jwt_secret="x" * 48,
        mfa_encryption_key=Fernet.generate_key().decode(),
        meta_whatsapp_verify_token="y" * 40,
        mpesa_env="production",
        mpesa_consumer_key="consumer-key",
        mpesa_consumer_secret="consumer-secret",
        mpesa_shortcode="123456",
        mpesa_passkey="passkey",
        mpesa_webhook_secret="s" * 48,
        mpesa_callback_url="https://api.example.com/payments/mpesa/callback",
        frontend_url="https://shop.example.com",
        cors_origins=["https://shop.example.com"],
        cloudinary_cloud_name="cloud",
        cloudinary_api_key="key",
        cloudinary_api_secret="secret",
    )

    with pytest.raises(RuntimeError, match="MPESA_CALLBACK_URL"):
        settings.validate_production_secrets()


def test_production_rejects_public_sandbox_shortcode_and_passkey() -> None:
    secret = "s" * 48
    settings = Settings(
        _env_file=None,
        app_env="production",
        jwt_secret="x" * 48,
        mfa_encryption_key=Fernet.generate_key().decode(),
        meta_whatsapp_verify_token="y" * 40,
        mpesa_env="production",
        mpesa_consumer_key="consumer-key",
        mpesa_consumer_secret="consumer-secret",
        mpesa_shortcode="174379",
        mpesa_passkey="public-sandbox-passkey",
        mpesa_webhook_secret=secret,
        mpesa_callback_url=f"https://api.example.com/payments/mpesa/callback?token={secret}",
        frontend_url="https://shop.example.com",
        cors_origins=["https://shop.example.com"],
        cloudinary_cloud_name="cloud",
        cloudinary_api_key="key",
        cloudinary_api_secret="secret",
    )

    with pytest.raises(RuntimeError, match="MPESA_SHORTCODE"):
        settings.validate_production_secrets()


def test_production_requires_a_valid_mfa_encryption_key() -> None:
    settings = Settings(
        _env_file=None,
        app_env="production",
        jwt_secret="x" * 48,
        mfa_encryption_key="not-a-fernet-key",
    )

    with pytest.raises(RuntimeError, match="MFA_ENCRYPTION_KEY"):
        settings.validate_production_secrets()
