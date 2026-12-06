from multi_inbox_mcp.models import Message


def make(**fields) -> Message:
  return Message(account="gmail-1", id="1", sender="a@example.com", **fields)


def test_decodes_html_entities():
  assert make(snippet="We&#39;ll help &amp; more").snippet == "We'll help & more"


def test_strips_invisible_preview_padding():
  padded = "Plus 9 more homes͏‌ ͏‌ ͏‌"
  assert make(snippet=padded).snippet == "Plus 9 more homes"


def test_collapses_line_breaks_in_subject():
  assert make(subject="Multi-factor authentication\r\n enabled").subject == (
    "Multi-factor authentication enabled"
  )


def test_parses_iso_date_string():
  assert make(date="2026-12-05T10:00:00Z").date.year == 2026
