import base64
import re
from datetime import UTC, datetime
from email.message import EmailMessage
from html import unescape
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from multi_inbox_mcp.models import Message, SendResult
from multi_inbox_mcp.providers.base import EmailProvider


class GmailProvider(EmailProvider):
  """Reads and sends mail through the Gmail API using a saved OAuth token."""

  def __init__(self, alias: str, token_path: str) -> None:
    super().__init__(alias)
    self.token_path = Path(token_path)
    self._service = None

  def _gmail(self):
    creds = Credentials.from_authorized_user_file(str(self.token_path))
    if not creds.valid:
      creds.refresh(Request())
      self.token_path.write_text(creds.to_json())
    if self._service is None:
      self._service = build("gmail", "v1", credentials=creds)
    return self._service

  @staticmethod
  def _headers(payload: dict) -> dict[str, str]:
    return {h["name"]: h["value"] for h in payload.get("headers", [])}

  @staticmethod
  def _find_part(payload: dict, mime_type: str) -> str:
    """Find the first part of the given type and decode it."""
    if payload.get("mimeType") == mime_type and payload.get("body", {}).get("data"):
      return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", "replace")
    for part in payload.get("parts", []):
      text = GmailProvider._find_part(part, mime_type)
      if text:
        return text
    return ""

  @staticmethod
  def _body_text(payload: dict) -> str:
    """Prefer plain text; fall back to HTML with the tags stripped."""
    text = GmailProvider._find_part(payload, "text/plain")
    if text:
      return text
    html = GmailProvider._find_part(payload, "text/html")
    html = re.sub(r"(?is)<(script|style).*?</\1>", "", html)
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())

  def _to_message(self, raw: dict, include_body: bool) -> Message:
    headers = self._headers(raw["payload"])
    return Message(
      account=self.alias,
      id=raw["id"],
      sender=headers.get("From", ""),
      to=[a.strip() for a in headers.get("To", "").split(",") if a.strip()],
      subject=headers.get("Subject", ""),
      date=datetime.fromtimestamp(int(raw["internalDate"]) / 1000, tz=UTC),
      snippet=raw.get("snippet", ""),
      body=self._body_text(raw["payload"]) if include_body else None,
    )

  def search(self, query: str, limit: int = 10) -> list[Message]:
    gmail = self._gmail()
    result = gmail.users().messages().list(userId="me", q=query, maxResults=limit).execute()
    messages = []
    for item in result.get("messages", []):
      raw = (
        gmail.users()
        .messages()
        .get(
          userId="me",
          id=item["id"],
          format="metadata",
          metadataHeaders=["From", "To", "Subject"],
        )
        .execute()
      )
      messages.append(self._to_message(raw, include_body=False))
    return messages

  def get_message(self, message_id: str) -> Message:
    raw = self._gmail().users().messages().get(userId="me", id=message_id, format="full").execute()
    return self._to_message(raw, include_body=True)

  def send(self, to: str, subject: str, body: str) -> SendResult:
    email = EmailMessage()
    email["To"] = to
    email["Subject"] = subject
    email.set_content(body)
    raw = base64.urlsafe_b64encode(email.as_bytes()).decode()

    sent = self._gmail().users().messages().send(userId="me", body={"raw": raw}).execute()
    return SendResult(account=self.alias, id=sent["id"], status="sent")
