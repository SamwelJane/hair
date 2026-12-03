import uuid
from argparse import Namespace
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.core import security
from app.core.security import create_access_token, decode_access_token
from app.models.enums import UserRole
from app.scripts import recover_admin_mfa
from app.services import privacy_requests


@pytest.mark.parametrize(
    ("contact", "expected"),
    [
        (" Person@Example.com ", ("email", "person@example.com")),
        ("+254 700 123 456", ("phone", "254700123456")),
        ("not a contact", None),
    ],
)
def test_external_erasure_contact_normalization(contact: str, expected: tuple[str, str] | None) -> None:
    assert privacy_requests.normalize_contact(contact) == expected


def test_external_erasure_contact_matching_is_channel_specific() -> None:
    shipment = SimpleNamespace(customer_email="Person@Example.com", customer_phone="+254 700 123 456")

    assert privacy_requests._contact_matches(shipment, "email", "person@example.com")
    assert privacy_requests._contact_matches(shipment, "phone", "254700123456")
    assert not privacy_requests._contact_matches(shipment, "phone", "700123456")


def test_external_erasure_code_digest_is_keyed_and_challenge_scoped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(privacy_requests, "get_settings", lambda: SimpleNamespace(jwt_secret="unit-test-secret"))
    first_id = uuid.uuid4()
    second_id = uuid.uuid4()

    digest = privacy_requests._code_digest(first_id, "12345678")

    assert digest != "12345678"
    assert digest == privacy_requests._code_digest(first_id, "12345678")
    assert digest != privacy_requests._code_digest(second_id, "12345678")


def test_access_token_contains_session_version(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        security,
        "settings",
        SimpleNamespace(jwt_secret="unit-test-secret-that-is-at-least-thirty-two-bytes", jwt_access_ttl_minutes=15),
    )
    user_id = uuid.uuid4()

    assert decode_access_token(create_access_token(user_id, session_version=9)) == (user_id, 9)


@pytest.mark.asyncio
async def test_break_glass_reset_runs_when_email_is_not_configured(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = SimpleNamespace(
        id=uuid.uuid4(),
        email="admin@example.com",
        role=UserRole.ADMIN,
        is_active=True,
        mfa_enabled=True,
        mfa_secret_encrypted="encrypted-secret",
    )

    class FakeSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def scalar(self, _query):
            return target

        async def commit(self):
            return None

    reset = AsyncMock()
    send_email = AsyncMock()
    monkeypatch.setattr(recover_admin_mfa, "async_session_factory", lambda: FakeSession())
    monkeypatch.setattr(recover_admin_mfa.mfa_service, "reset_enrollment", reset)
    monkeypatch.setattr(recover_admin_mfa, "get_settings", lambda: SimpleNamespace(resend_api_key=None))
    monkeypatch.setattr(recover_admin_mfa, "send_email", send_email)
    args = Namespace(
        confirm=True,
        ticket="INC-123",
        operator="operator-1",
        approved_by="approver-2",
        user_id=str(target.id),
    )

    await recover_admin_mfa._recover(args)

    reset.assert_awaited_once()
    send_email.assert_not_awaited()
    assert "send the account owner a security notice" in capsys.readouterr().out.casefold()
