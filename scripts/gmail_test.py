import sys

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

alias = sys.argv[1]
path = f"tokens/token_{alias}.json"
creds = Credentials.from_authorized_user_file(path)
if creds.valid:
  creds.refresh(Request())
  with open(path, "w") as f:
    f.write(creds.to_json())

gmail = build("gmail", "v1", credentials=creds)
result = gmail.users().messages().list(userId="me", maxResults=5).execute()

for m in result.get("messages", []):
  msg = (
    gmail.users()
    .messages()
    .get(userId="me", id=m["id"], format="metadata", metadataHeaders=["From", "Subject", "Date"])
    .execute()
  )
  headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
  print(headers.get("Date"), "|", headers.get("From"), "|", headers.get("Subject"))
