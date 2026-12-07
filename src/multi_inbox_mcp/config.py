import os
from pathlib import Path

from dotenv import load_dotenv

from multi_inbox_mcp.providers.base import EmailProvider
from multi_inbox_mcp.providers.gmail import GmailProvider
from multi_inbox_mcp.providers.imap import ImapProvider

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TOKENS = PROJECT_ROOT / "tokens"


def load_env() -> None:
  load_dotenv(PROJECT_ROOT / ".env")


def load_accounts() -> dict[str, EmailProvider]:
  load_env()
  providers: list[EmailProvider] = [
    GmailProvider("gmail-1", str(TOKENS / "token_gmail-1.json")),
    GmailProvider("gmail-2", str(TOKENS / "token_gmail-2.json")),
    ImapProvider(
      alias="zoho",
      user=os.environ["ZOHO_USER"],
      password=os.environ["ZOHO_APP_PASSWORD"],
      imap_host="imappro.zoho.com",
      smtp_host="smtppro.zoho.com",
    ),
  ]
  return {p.alias: p for p in providers}
