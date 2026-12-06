import os

from dotenv import load_dotenv
from imap_tools import AND, MailBox

load_dotenv()

with MailBox("imap.zoho.com").login(
  os.getenv("ZOHO_USER"), os.getenv("ZOHO_APP_PASSWORD")
) as mailbox:
  for msg in mailbox.fetch(AND(all=True)):
    print(msg.date, "|", msg.from_, "|", msg.subject)
