# multi-inbox-mcp

[![CI](https://github.com/kevbot00/multi-inbox-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/kevbot00/multi-inbox-mcp/actions/workflows/ci.yml)

An MCP server that lets Claude search, read and send email across several inboxes from different providers, all from one chat. I built it to use two Gmail accounts and a Zoho account side by side, since Claude's built-in Gmail connector only holds one Google account at a time.

## Tools

| Tool | What it does |
| --- | --- |
| `list_accounts` | Lists the configured inboxes |
| `search` | Searches one inbox. Gmail accounts accept Gmail search syntax (`from:`, `is:unread`, `newer_than:2d`) |
| `search_all` | Searches every inbox at once and returns one list, newest first |
| `get_message` | Fetches one message with its full body |
| `send_email` | Sends from a chosen inbox, but only after a draft has been shown and confirmed |

## How it works

```mermaid
flowchart TD
  C[Claude] -->|MCP| T[MCP tools]
  T --> P[EmailProvider interface]
  P --> G[GmailProvider<br/>Gmail API + OAuth]
  P --> I[ImapProvider<br/>IMAP/SMTP + app password]
  G --> G1[Gmail account 1]
  G --> G2[Gmail account 2]
  I --> Z[Zoho]
```

Each provider implements the same three methods (`search`, `get_message`, `send`) and returns the same `Message` model, so the tools never need to know which provider sits behind an account. Adding Outlook or iCloud means writing one new class.

## Supported providers

- **Gmail**, through the Gmail API with OAuth (`gmail.readonly` and `gmail.send` scopes only)
- **Any IMAP/SMTP mailbox**, tested with Zoho. iCloud, Yahoo and Fastmail should work with an app password.

## Quick start

Requirements: Python 3.13 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/kevbot00/multi-inbox-mcp.git
cd multi-inbox-mcp
uv sync
```

**Gmail.** Create a Google Cloud project, enable the Gmail API, set up the OAuth consent screen with your addresses as test users, and create a *Desktop app* OAuth client. Save its JSON as `client_secret.json` in the project root, then sign in once per account:

```bash
uv run scripts/gmail_auth.py gmail-1 you@gmail.com
uv run scripts/gmail_auth.py gmail-2 other@gmail.com
```

**IMAP (Zoho).** Turn on IMAP in your mail settings, create an app-specific password, and add it to `.env`:

```bash
ZOHO_USER=you@yourdomain.com
ZOHO_APP_PASSWORD=your-app-password
```

Accounts are defined in `src/multi_inbox_mcp/config.py`. Try it:

```bash
uv run fastmcp call src/multi_inbox_mcp/server.py search_all
uv run fastmcp dev inspector src/multi_inbox_mcp/server.py
```

### Use it in Claude Desktop

Add this to `claude_desktop_config.json` and restart Claude Desktop:

```json
{
  "mcpServers": {
    "multi-inbox": {
      "command": "uv",
      "args": ["--directory", "/path/to/multi-inbox-mcp", "run", "python", "-m", "multi_inbox_mcp.server"]
    }
  }
}
```

## Design decisions

- **Adapter pattern.** One `EmailProvider` base class, one subclass per protocol. The MCP layer depends only on the interface, which also makes it easy to test with a fake provider.
- **OAuth for Gmail, app passwords for IMAP.** Each uses what its provider recommends. Neither stores a real login password.
- **Sending needs confirmation.** `send_email` returns a "not sent" result unless `confirm=true`, and its description tells Claude to show the draft first. The safety check lives in code, not only in the prompt.
- **One broken inbox doesn't break search.** `search_all` collects per-account errors and still returns results from the others.
- **Clean text for the model.** A Pydantic validator decodes HTML entities and strips the invisible preview padding marketing emails use, so Claude doesn't spend tokens on it.
- **Lazy account loading.** Accounts load on first use, so tests and CI import the server without any secrets.

## Testing

```bash
uv run pytest
```

Unit tests mock the Gmail API, IMAP and SMTP, so no real inbox is touched. CI runs ruff, mypy and pytest on every push and fails below 80% coverage (currently around 98%).

## Roadmap

- [ ] Encrypted token storage
- [ ] Remote HTTP transport with OAuth, deployed for use from Claude on the web and mobile
- [ ] Outlook via Microsoft Graph
- [ ] Translate common Gmail search syntax (like `is:unread`) for IMAP accounts
- [ ] Search inboxes in parallel
- [ ] Attachments

## License

MIT
