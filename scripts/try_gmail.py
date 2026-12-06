from multi_inbox_mcp.providers.gmail import GmailProvider

for alias in ["gmail-1", "gmail-2"]:
  gmail = GmailProvider(alias, f"tokens/token_{alias}.json")
  print(f"--- {alias}")
  for m in gmail.search("is:unread", limit=3):
    print(m.date, "|", m.sender, "|", m.subject)
