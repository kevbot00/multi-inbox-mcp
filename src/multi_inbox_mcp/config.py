import os
import re
import tempfile
from pathlib import Path

from dotenv import load_dotenv

from multi_inbox_mcp.providers.base import EmailProvider
from multi_inbox_mcp.providers.gmail import GmailProvider
from multi_inbox_mcp.providers.imap import ImapProvider

# src/multi_inbox_mcp/config.py -> project root is two folders up from src
PROJECT_ROOT = Path(__file__).resolve().parents[2]
TOKENS = PROJECT_ROOT / "tokens"

ZOHO_IMAP_HOST = "imappro.zoho.com"
ZOHO_SMTP_HOST = "smtppro.zoho.com"


def load_env() -> None:
  load_dotenv(PROJECT_ROOT / ".env")


def _numbered(prefix: str) -> list[str]:
  """Suffixes of env vars like ZOHO_USER_1, ZOHO_USER_2 -> ["1", "2"], in order."""
  pattern = re.compile(rf"^{prefix}_(\w+)$")
  found = [m.group(1) for name in os.environ if (m := pattern.match(name))]
  return sorted(found, key=lambda s: (not s.isdigit(), int(s) if s.isdigit() else 0, s))


def _token_file_from_env(alias: str, token_json: str) -> str:
  """The Google client wants a file, so env tokens go to a private temp file."""
  path = Path(tempfile.gettempdir()) / f"token_{alias}.json"
  path.write_text(token_json)
  path.chmod(0o600)
  return str(path)


def gmail_accounts() -> list[EmailProvider]:
  """One Gmail account per tokens/token_<alias>.json, plus any GMAIL_TOKEN_<n> env vars."""
  paths: dict[str, str] = {}
  if TOKENS.is_dir():
    for file in sorted(TOKENS.glob("token_*.json")):
      paths[file.stem.removeprefix("token_")] = str(file)
  for n in _numbered("GMAIL_TOKEN"):
    alias = os.environ.get(f"GMAIL_ALIAS_{n}") or f"gmail-{n.lower()}"
    paths[alias] = _token_file_from_env(alias, os.environ[f"GMAIL_TOKEN_{n}"])
  return [GmailProvider(alias, path) for alias, path in paths.items()]


def zoho_accounts() -> list[EmailProvider]:
  """One Zoho account per ZOHO_USER_<n> + ZOHO_APP_PASSWORD_<n> pair."""
  accounts: list[EmailProvider] = []
  for n in _numbered("ZOHO_USER"):
    password = os.environ.get(f"ZOHO_APP_PASSWORD_{n}")
    if not password:
      raise RuntimeError(f"ZOHO_USER_{n} is set but ZOHO_APP_PASSWORD_{n} is missing")
    accounts.append(
      ImapProvider(
        alias=os.environ.get(f"ZOHO_ALIAS_{n}") or f"zoho-{n.lower()}",
        user=os.environ[f"ZOHO_USER_{n}"],
        password=password,
        imap_host=os.environ.get(f"ZOHO_IMAP_HOST_{n}", ZOHO_IMAP_HOST),
        smtp_host=os.environ.get(f"ZOHO_SMTP_HOST_{n}", ZOHO_SMTP_HOST),
      )
    )
  return accounts


def load_accounts() -> dict[str, EmailProvider]:
  load_env()
  providers = gmail_accounts() + zoho_accounts()
  if not providers:
    raise RuntimeError("No accounts found. Add a Gmail token or ZOHO_USER_1 to .env")
  return {p.alias: p for p in providers}
