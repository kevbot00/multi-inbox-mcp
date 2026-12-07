import os
from pathlib import Path

import pytest

from multi_inbox_mcp import config
from multi_inbox_mcp.providers.gmail import GmailProvider
from multi_inbox_mcp.providers.imap import ImapProvider


@pytest.fixture
def clean_env(monkeypatch, tmp_path):
  """No real .env, an empty tokens folder, and no account env vars from your machine."""
  for name in list(os.environ):
    if name.startswith(("GMAIL_", "ZOHO_")):
      monkeypatch.delenv(name)
  monkeypatch.setattr(config, "load_env", lambda: None)
  monkeypatch.setattr(config, "TOKENS", tmp_path / "tokens")
  monkeypatch.setattr(config.tempfile, "gettempdir", lambda: str(tmp_path))
  (tmp_path / "tokens").mkdir()
  return tmp_path


def test_gmail_accounts_come_from_token_files(clean_env):
  (clean_env / "tokens" / "token_personal.json").write_text("{}")
  (clean_env / "tokens" / "token_school.json").write_text("{}")

  accounts = config.load_accounts()

  assert list(accounts) == ["personal", "school"]
  assert all(isinstance(a, GmailProvider) for a in accounts.values())


def test_gmail_token_from_env_is_written_to_a_private_file(clean_env, monkeypatch):
  monkeypatch.setenv("GMAIL_TOKEN_1", '{"token": "abc"}')

  [account] = config.gmail_accounts()

  assert account.alias == "gmail-1"
  assert account.token_path.read_text() == '{"token": "abc"}'
  assert oct(account.token_path.stat().st_mode)[-3:] == "600"


def test_numbered_zoho_accounts_in_order(clean_env, monkeypatch):
  for n in ("2", "1", "10"):
    monkeypatch.setenv(f"ZOHO_USER_{n}", f"user{n}@example.com")
    monkeypatch.setenv(f"ZOHO_APP_PASSWORD_{n}", "pass")
  monkeypatch.setenv("ZOHO_ALIAS_2", "work")

  accounts = config.zoho_accounts()

  assert [a.alias for a in accounts] == ["zoho-1", "work", "zoho-10"]
  assert all(isinstance(a, ImapProvider) for a in accounts)
  assert accounts[0].imap_host == "imappro.zoho.com"


def test_zoho_host_can_be_overridden(clean_env, monkeypatch):
  monkeypatch.setenv("ZOHO_USER_1", "me@example.com")
  monkeypatch.setenv("ZOHO_APP_PASSWORD_1", "pass")
  monkeypatch.setenv("ZOHO_IMAP_HOST_1", "imap.zoho.eu")

  [account] = config.zoho_accounts()

  assert account.imap_host == "imap.zoho.eu"


def test_zoho_user_without_password_fails_clearly(clean_env, monkeypatch):
  monkeypatch.setenv("ZOHO_USER_1", "me@example.com")
  with pytest.raises(RuntimeError, match="ZOHO_APP_PASSWORD_1"):
    config.zoho_accounts()


def test_no_accounts_fails_clearly(clean_env):
  with pytest.raises(RuntimeError, match="No accounts found"):
    config.load_accounts()


def test_project_paths():
  assert config.TOKENS == config.PROJECT_ROOT / "tokens"
  assert isinstance(config.PROJECT_ROOT, Path)
