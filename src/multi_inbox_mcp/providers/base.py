from abc import ABC, abstractmethod

from multi_inbox_mcp.models import Message, SendResult


class EmailProvider(ABC):
  """Every email provider must implement these methods."""

  def __init__(self, alias: str) -> None:
    self.alias = alias

  @abstractmethod
  def search(self, query: str, limit: int = 10) -> list[Message]:
    """Find messages matching a plain-text query."""

  @abstractmethod
  def get_message(self, message_id: str) -> Message:
    """Fetch one message with its full body."""

  @abstractmethod
  def send(self, to: str, subject: str, body: str) -> SendResult:
    """Send a plain-text email from this account."""
