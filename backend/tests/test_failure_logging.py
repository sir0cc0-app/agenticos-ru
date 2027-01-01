"""Failure events must omit request identifiers, recipients and provider text."""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.routes.v1.telegram_webhook import telegram_webhook
from app.services.email.providers.base import SendResult
from app.services.email.service import EmailService
from app.services.telephony import runtime

pytestmark = [pytest.mark.anyio, pytest.mark.security]


async def test_missing_secret_does_not_log_bot_id(caplog):
    bot_id = uuid4()
    module = "app.api.routes.v1.telegram_webhook"
    with (
        patch(f"{module}.prepare_adapter", new=AsyncMock()),
        patch(f"{module}.get_adapter"),
        patch(f"{module}.unseal_webhook_secret", return_value=None),
        pytest.raises(HTTPException) as exc,
    ):
        await telegram_webhook(
            bot_id,
            MagicMock(headers={}, json=AsyncMock(return_value={})),
            MagicMock(find_active=AsyncMock()),
        )
    assert exc.value.status_code == 403
    (record,) = (r for r in caplog.records if r.name == module)
    assert str(bot_id) not in repr(vars(record))
    assert record.getMessage() == "telegram_webhook_secret_missing"


async def test_rejected_email_omits_recipient_and_provider_error(caplog):
    result = SendResult(provider_message_id="", accepted=False, error="private-error\r\nforged")
    service = EmailService(MagicMock(send=AsyncMock(return_value=result)))
    sent = await service.send_welcome(
        to="private@example.org\r\nforged",
        name="Alice",
        login_url="https://example.org",
        app_name="Test",
    )
    assert sent is result
    (record,) = (r for r in caplog.records if r.getMessage() == "email_not_accepted")
    assert record.key == "welcome"
    assert "private@example.org" not in repr(vars(record))
    assert "private-error" not in repr(vars(record))
    assert "forged" not in repr(vars(record))


async def test_pending_cleanup_does_not_log_call_id(caplog, monkeypatch):
    call_id = uuid4()
    socket = MagicMock(headers={}, accept=AsyncMock(), close=AsyncMock())
    row = MagicMock(
        mode="conversation", status="active", stream_claimed_at=None, account_sid="acct"
    )
    monkeypatch.setattr(runtime.repo, "call", AsyncMock(return_value=row))
    policy = MagicMock(
        load_endpoint=AsyncMock(return_value=(None, None, MagicMock(account="acct")))
    )
    monkeypatch.setattr(runtime, "PhonePolicyService", MagicMock(return_value=policy))
    monkeypatch.setattr(runtime, "url", MagicMock(return_value="wss://example.org"))
    monkeypatch.setattr(runtime, "signature_ok", MagicMock(return_value=True))
    monkeypatch.setattr(runtime, "stream_nonce", MagicMock(return_value="nonce"))
    monkeypatch.setattr(
        runtime, "PhoneStream", MagicMock(return_value=MagicMock(start=AsyncMock()))
    )
    monkeypatch.setattr(runtime, "_claim_stream", AsyncMock())
    monkeypatch.setattr(
        runtime, "VoiceCallSession", MagicMock(return_value=MagicMock(run=AsyncMock()))
    )
    monkeypatch.setattr(
        runtime, "end_media", AsyncMock(side_effect=runtime.NotFoundError(message="gone"))
    )

    await runtime.media(socket, call_id, provider=MagicMock(), sessions=MagicMock())

    socket.close.assert_awaited_once_with()
    (record,) = (r for r in caplog.records if r.getMessage() == "phone_cleanup_pending")
    assert str(call_id) not in repr(vars(record))
