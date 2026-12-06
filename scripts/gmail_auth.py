import sys
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
  "https://www.googleapis.com/auth/gmail.readonly",
  "https://www.googleapis.com/auth/gmail.send",
]

alias, email = sys.argv[1], sys.argv[2]

flow = InstalledAppFlow.from_client_secrets_file(Path("client_secret.json"), SCOPES)
creds = flow.run_local_server(port=0, login_hint=email, prompt="consent")

Path("tokens").mkdir(exist_ok=True)
Path(f"tokens/token_{alias}.json").write_text(creds.to_json())
print(f"Token saved for {alias} ({email})")
