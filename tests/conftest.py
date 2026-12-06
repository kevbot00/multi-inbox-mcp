import pytest

from multi_inbox_mcp import server
from multi_inbox_mcp.models import Message, SendResult
from multi_inbox_mcp.providers.base import EmailProvider


class FakeProvider(EmailProvider):
  """A provider that returns canned data instead of talking to a real inbox."""

  def __init__(self, alias: str, messages: list[Message] | None = None, fail: bool = False):
    super().__init__(alias)
    self.messages = messages or []
    self.fail = fail
    self.sent: list[tuple[str, str, str]] = []

  def search(self, query: str, limit: int = 10) -> list[Message]:
    if self.fail:
      raise RuntimeError("connection refused")
    return self.messages[:limit]

  def get_message(self, message_id: str) -> Message:
    return next(m for m in self.messages if m.id == message_id)

  def send(self, to: str, subject: str, body: str) -> SendResult:
    self.sent.append((to, subject, body))
    return SendResult(account=self.alias, id="sent-1", status="sent")


def make_message(account: str, id: str, date: str | None) -> Message:
  return Message(account=account, id=id, sender="a@example.com", subject=f"msg {id}", date=date)


@pytest.fixture
def fake_accounts(monkeypatch):
  """Swap the real accounts for fakes. Returns them so tests can inspect them."""
  fakes = {
    "gmail-1": FakeProvider("gmail-1", [make_message("gmail-1", "g1", "2026-12-05T10:00:00Z")]),
    "zoho": FakeProvider("zoho", [make_message("zoho", "z1", "2026-12-06T09:00:00Z")]),
  }
  monkeypatch.setattr(server, "_accounts", fakes)
  return fakes
