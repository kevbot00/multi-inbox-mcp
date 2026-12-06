import smtplib
from email.message import EmailMessage

from imap_tools import AND, MailBox

from multi_inbox_mcp.models import Message, SendResult
from multi_inbox_mcp.providers.base import EmailProvider


class ImapProvider(EmailProvider):
  """Reads mail over IMAP and sends over SMTP (Zoho, iCloud, Yahoo...)."""

  def __init__(
    self,
    alias: str,
    user: str,
    password: str,
    imap_host: str,
    smtp_host: str,
    smtp_port: int = 465,
  ) -> None:
    super().__init__(alias)
    self.user = user
    self.password = password
    self.imap_host = imap_host
    self.smtp_host = smtp_host
    self.smtp_port = smtp_port

  def _mailbox(self) -> MailBox:
    return MailBox(self.imap_host).login(self.user, self.password)

  def _to_message(self, msg, include_body: bool) -> Message:
    text = msg.text or ""
    return Message(
      account=self.alias,
      id=msg.uid,
      sender=msg.from_,
      to=list(msg.to),
      subject=" ".join(msg.subject.split()),
      date=msg.date,
      snippet=text[:200].strip(),
      body=(text or msg.html) if include_body else None,
    )

  def search(self, query: str, limit: int = 10) -> list[Message]:
    criteria = AND(text=query) if query else AND(all=True)
    with self._mailbox() as mailbox:
      return [
        self._to_message(msg, include_body=False)
        for msg in mailbox.fetch(criteria, limit=limit, reverse=True, mark_seen=False)
      ]

  def get_message(self, message_id: str) -> Message:
    with self._mailbox() as mailbox:
      for msg in mailbox.fetch(AND(uid=message_id), mark_seen=False):
        return self._to_message(msg, include_body=True)
    raise ValueError(f"No message {message_id} in {self.alias}")

  def send(self, to: str, subject: str, body: str) -> SendResult:
    email = EmailMessage()
    email["From"] = self.user
    email["To"] = to
    email["Subject"] = subject
    email.set_content(body)

    with smtplib.SMTP_SSL(self.smtp_host, self.smtp_port) as smtp:
      smtp.login(self.user, self.password)
      smtp.send_message(email)

    return SendResult(account=self.alias, status="sent")
