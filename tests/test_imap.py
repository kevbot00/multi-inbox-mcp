from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from multi_inbox_mcp.providers.imap import ImapProvider


def fake_msg(uid: str, text: str = "Hello from Zoho", html: str = "") -> SimpleNamespace:
  return SimpleNamespace(
    uid=uid,
    from_="noreply@zohoaccounts.com",
    to=("me@example.com",),
    subject="New email address\r\n added",
    date=datetime(2026, 12, 4, tzinfo=UTC),
    text=text,
    html=html,
  )


@pytest.fixture
def provider() -> ImapProvider:
  return ImapProvider("zoho", "me@zoho.com", "app-pass", "imap.test", "smtp.test")


@pytest.fixture
def mailbox():
  """Patch MailBox so `with MailBox(...).login(...) as mb` yields a mock."""
  box = MagicMock()
  with patch("multi_inbox_mcp.providers.imap.MailBox") as cls:
    cls.return_value.login.return_value.__enter__.return_value = box
    yield box


def test_search_maps_messages(provider, mailbox):
  mailbox.fetch.return_value = [fake_msg("31")]

  [msg] = provider.search("", limit=5)

  assert msg.id == "31"
  assert msg.subject == "New email address added"
  assert msg.snippet == "Hello from Zoho"
  assert msg.body is None
  assert mailbox.fetch.call_args.kwargs["mark_seen"] is False


def test_get_message_includes_body(provider, mailbox):
  mailbox.fetch.return_value = [fake_msg("31", text="", html="<p>only html</p>")]
  assert provider.get_message("31").body == "<p>only html</p>"


def test_get_message_missing_raises(provider, mailbox):
  mailbox.fetch.return_value = []
  with pytest.raises(ValueError, match="No message 99"):
    provider.get_message("99")


def test_send_logs_in_and_sends(provider):
  with patch("multi_inbox_mcp.providers.imap.smtplib.SMTP_SSL") as smtp_cls:
    smtp = smtp_cls.return_value.__enter__.return_value
    result = provider.send("a@b.com", "Hi", "Body")

  smtp_cls.assert_called_once_with("smtp.test", 465)
  smtp.login.assert_called_once_with("me@zoho.com", "app-pass")
  sent = smtp.send_message.call_args.args[0]
  assert sent["To"] == "a@b.com" and sent["Subject"] == "Hi"
  assert result.status == "sent"
