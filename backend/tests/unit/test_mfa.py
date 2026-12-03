import pytest
from pydantic import ValidationError

from app.schemas.admin_users import ResetMfaRequest
from app.services.mfa import (
    _decrypt_secret,
    _encrypt_secret,
    generate_totp_secret,
    recovery_code_hash,
    totp_code,
    verified_totp_counter,
)


def test_generated_totp_secret_verifies_only_within_the_clock_window() -> None:
    secret = generate_totp_secret()
    now = 1_700_000_005
    code = totp_code(secret, timestamp=now)

    assert verified_totp_counter(secret, code, now=now) == now // 30
    wrong_code = f"{(int(code) + 1) % 1_000_000:06d}"
    assert verified_totp_counter(secret, wrong_code, now=now) is None


def test_recovery_code_hash_normalizes_case_and_separators() -> None:
    assert recovery_code_hash("aabbccdd-eeff0011") == recovery_code_hash("AABBCCDD EEFF0011")


def test_encrypted_totp_secret_can_be_decrypted() -> None:
    secret = generate_totp_secret()

    assert _decrypt_secret(_encrypt_secret(secret)) == secret


def test_mfa_reset_reason_is_trimmed_and_must_contain_real_text() -> None:
    assert ResetMfaRequest(reason="  User lost the device.  ").reason == "User lost the device."
    with pytest.raises(ValidationError):
        ResetMfaRequest(reason="          ")
