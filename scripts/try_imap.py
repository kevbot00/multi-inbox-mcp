import os

from dotenv import load_dotenv

from multi_inbox_mcp.providers.imap import ImapProvider

load_dotenv()

zoho = ImapProvider(
  alias="zoho",
  user=os.environ["ZOHO_USER_1"],
  password=os.environ["ZOHO_APP_PASSWORD_1"],
  imap_host="imappro.zoho.com",
  smtp_host="smtppro.zoho.com",
)

for m in zoho.search("", limit=5):
  print(m.date, "|", m.sender, "|", m.subject)
