import pytest

from multi_inbox_mcp import server


def test_list_accounts(fake_accounts):
  assert server.list_accounts() == ["gmail-1", "zoho"]


def test_search_unknown_account_lists_valid_ones(fake_accounts):
  with pytest.raises(ValueError, match="gmail-1, zoho"):
    server.search("nope")


def test_search_all_sorts_newest_first(fake_accounts):
  result = server.search_all()
  assert [m.id for m in result.messages] == ["z1", "g1"]
  assert result.errors == {}


def test_search_all_keeps_going_when_one_account_fails(fake_accounts):
  fake_accounts["zoho"].fail = True
  result = server.search_all()
  assert [m.id for m in result.messages] == ["g1"]
  assert result.errors == {"zoho": "connection refused"}


def test_send_email_does_not_send_without_confirm(fake_accounts):
  result = server.send_email("zoho", "b@example.com", "Hi", "Body")
  assert result.status.startswith("not sent")
  assert fake_accounts["zoho"].sent == []


def test_send_email_sends_with_confirm(fake_accounts):
  result = server.send_email("zoho", "b@example.com", "Hi", "Body", confirm=True)
  assert result.status == "sent"
  assert fake_accounts["zoho"].sent == [("b@example.com", "Hi", "Body")]
