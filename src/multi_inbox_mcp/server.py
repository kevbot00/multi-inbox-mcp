import os
from datetime import UTC, datetime

from fastmcp import FastMCP

from multi_inbox_mcp.auth import build_auth
from multi_inbox_mcp.config import load_accounts
from multi_inbox_mcp.models import Message, SearchAllResult, SendResult
from multi_inbox_mcp.providers.base import EmailProvider

_auth, _middleware = build_auth()
mcp = FastMCP("multi-inbox", auth=_auth, middleware=_middleware)
_accounts: dict[str, EmailProvider] | None = None


def accounts() -> dict[str, EmailProvider]:
  """Load accounts on first use, so importing this module needs no secrets."""
  global _accounts
  if _accounts is None:
    _accounts = load_accounts()
  return _accounts


def _provider(account: str) -> EmailProvider:
  if account not in accounts():
    raise ValueError(f"Unknown account '{account}'. Use one of: {', '.join(accounts())}")
  return accounts()[account]


@mcp.tool
def list_accounts() -> list[str]:
  """List the email accounts this server can access."""
  return list(accounts())


@mcp.tool
def search(account: str, query: str = "", limit: int = 10) -> list[Message]:
  """Search one account. Empty query returns the newest messages.
  Gmail accounts accept Gmail search syntax (from:, is:unread, newer_than:2d)."""
  return _provider(account).search(query, limit)


@mcp.tool
def search_all(query: str = "", limit: int = 5) -> SearchAllResult:
  """Search every account at once, newest first. Accounts that fail are listed in errors."""
  messages: list[Message] = []
  errors: dict[str, str] = {}
  for alias, provider in accounts().items():
    try:
      messages.extend(provider.search(query, limit))
    except Exception as e:  # noqa: BLE001 - one failing inbox must not break the others
      errors[alias] = str(e)
  oldest = datetime.min.replace(tzinfo=UTC)
  messages.sort(key=lambda m: m.date or oldest, reverse=True)
  return SearchAllResult(messages=messages, errors=errors)


@mcp.tool
def get_message(account: str, message_id: str) -> Message:
  """Get one message with its full body."""
  return _provider(account).get_message(message_id)


@mcp.tool
def send_email(account: str, to: str, subject: str, body: str, confirm: bool = False) -> SendResult:
  """Send an email from an account. Always call first with confirm=false, show the
  user the draft, and only call again with confirm=true after they approve it."""
  if not confirm:
    return SendResult(
      account=account,
      status="not sent: show the draft to the user, then call again with confirm=true",
    )
  return _provider(account).send(to, subject, body)


def main() -> None:
  """Local: stdio for Claude Desktop. Remote: MCP_TRANSPORT=http."""
  if os.environ.get("MCP_TRANSPORT") == "http":
    mcp.run(transport="http", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
  else:
    mcp.run()


if __name__ == "__main__":
  main()
