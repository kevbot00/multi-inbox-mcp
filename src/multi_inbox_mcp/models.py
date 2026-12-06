import html
import re
from datetime import datetime

from pydantic import BaseModel, field_validator

INVISIBLE = re.compile(r"[\u034f\u00ad\u200b-\u200f\u2060\ufeff]")


class Message(BaseModel):
  """One email, in the same shape no matter which provider it came from."""

  account: str
  id: str
  sender: str
  to: list[str] = []
  subject: str = ""
  date: datetime | None = None
  snippet: str = ""
  body: str | None = None

  @field_validator("subject", "snippet")
  @classmethod
  def clean_text(cls, value: str) -> str:
    value = INVISIBLE.sub("", html.unescape(value))
    return " ".join(value.split())


class SendResult(BaseModel):
  account: str
  id: str | None = None
  status: str


class SearchAllResult(BaseModel):
  messages: list[Message]
  errors: dict[str, str] = {}
