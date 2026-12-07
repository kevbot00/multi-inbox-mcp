import base64
import json
from unittest.mock import MagicMock, patch

import pytest

from multi_inbox_mcp.providers.gmail import GmailProvider


def b64(text: str) -> str:
  return base64.urlsafe_b64encode(text.encode()).decode()


METADATA = {
  "id": "abc",
  "internalDate": "1765000000000",
  "snippet": "Hello there",
  "payload": {
    "headers": [
      {"name": "From", "value": "Job Alerts <alerts@example.com>"},
      {"name": "To", "value": "me@gmail.com, other@gmail.com"},
      {"name": "Subject", "value": "New role"},
    ]
  },
}

FULL = {
  **METADATA,
  "payload": {
    **METADATA["payload"],
    "mimeType": "multipart/alternative",
    "parts": [
      {"mimeType": "text/html", "body": {"data": b64("<b>html</b>")}},
      {"mimeType": "text/plain", "body": {"data": b64("plain body")}},
    ],
  },
}


@pytest.fixture
def gmail_api():
  """Patch Google's credentials and client so no real API calls happen."""
  creds = MagicMock(valid=True)
  service = MagicMock()
  messages = service.users.return_value.messages.return_value
  with (
    patch("multi_inbox_mcp.providers.gmail.Credentials") as credentials,
    patch("multi_inbox_mcp.providers.gmail.build", return_value=service),
  ):
    credentials.from_authorized_user_file.return_value = creds
    yield messages, creds


def test_search_maps_metadata_to_messages(gmail_api):
  messages, _ = gmail_api
  messages.list.return_value.execute.return_value = {"messages": [{"id": "abc"}]}
  messages.get.return_value.execute.return_value = METADATA

  [msg] = GmailProvider("gmail-1", "token.json").search("is:unread", limit=1)

  assert msg.account == "gmail-1"
  assert msg.sender == "Job Alerts <alerts@example.com>"
  assert msg.to == ["me@gmail.com", "other@gmail.com"]
  assert msg.body is None
  messages.list.assert_called_once_with(userId="me", q="is:unread", maxResults=1)


def test_search_with_no_results(gmail_api):
  messages, _ = gmail_api
  messages.list.return_value.execute.return_value = {}
  assert GmailProvider("gmail-1", "token.json").search("nothing") == []


def test_get_message_finds_plain_text_part(gmail_api):
  messages, _ = gmail_api
  messages.get.return_value.execute.return_value = FULL
  assert GmailProvider("gmail-1", "token.json").get_message("abc").body == "plain body"


def test_send_encodes_message(gmail_api):
  messages, _ = gmail_api
  messages.send.return_value.execute.return_value = {"id": "sent-1"}

  result = GmailProvider("gmail-1", "token.json").send("a@b.com", "Hi", "Body")

  assert result.id == "sent-1"
  raw = messages.send.call_args.kwargs["body"]["raw"]
  decoded = base64.urlsafe_b64decode(raw).decode()
  assert "To: a@b.com" in decoded and "Subject: Hi" in decoded


def test_expired_token_is_refreshed_and_saved(gmail_api, tmp_path):
  messages, creds = gmail_api
  creds.valid = False
  creds.to_json.return_value = json.dumps({"token": "new"})
  messages.list.return_value.execute.return_value = {}
  token = tmp_path / "token.json"

  GmailProvider("gmail-1", str(token)).search("")

  creds.refresh.assert_called_once()
  assert json.loads(token.read_text()) == {"token": "new"}


def test_get_message_falls_back_to_html(gmail_api):
  messages, _ = gmail_api
  html_only = {
    **METADATA,
    "payload": {
      **METADATA["payload"],
      "mimeType": "text/html",
      "body": {"data": b64("<p>Thanks for applying</p><style>p{}</style>")},
    },
  }
  messages.get.return_value.execute.return_value = html_only
  assert GmailProvider("gmail-1", "token.json").get_message("abc").body == "Thanks for applying"
