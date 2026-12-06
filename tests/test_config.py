from multi_inbox_mcp.config import load_accounts
from multi_inbox_mcp.providers.gmail import GmailProvider
from multi_inbox_mcp.providers.imap import ImapProvider


def test_load_accounts_builds_all_three(monkeypatch):
  monkeypatch.setenv("ZOHO_USER", "me@zoho.com")
  monkeypatch.setenv("ZOHO_APP_PASSWORD", "app-pass")

  accounts = load_accounts()

  assert list(accounts) == ["gmail-1", "gmail-2", "zoho"]
  assert isinstance(accounts["gmail-1"], GmailProvider)
  assert isinstance(accounts["zoho"], ImapProvider)
