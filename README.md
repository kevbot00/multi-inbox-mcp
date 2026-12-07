# multi-inbox-mcp

[![CI](https://github.com/kevbot00/multi-inbox-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/kevbot00/multi-inbox-mcp/actions/workflows/ci.yml)

I have two Gmail accounts and a Zoho account, and I wanted Claude to check all of them at once. Claude's Gmail connector only connects one Google account, and having Claude click around Gmail in Chrome was slow. So I wrote my own MCP server. It runs on my Mac, and Claude Desktop talks to it directly.

<!-- ![Claude searching three inboxes at once](docs/demo.gif) -->

## What Claude can do with it

| Tool | What it does |
| --- | --- |
| `list_accounts` | Shows which inboxes are connected |
| `search` | Searches one inbox. Gmail accounts take normal Gmail search like `from:` or `newer_than:2d` |
| `search_all` | Searches every inbox and returns one list, newest first |
| `get_message` | Opens one email and returns the full text |
| `send_email` | Sends from any inbox, but only after the draft has been shown to you and confirmed |

Right now it supports Gmail (through the Gmail API) and Zoho (through IMAP and SMTP). Other IMAP providers like iCloud or Fastmail should work the same way as Zoho, but I haven't tested them.

## Setup

You'll need Python 3.13 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/kevbot00/multi-inbox-mcp.git
cd multi-inbox-mcp
uv sync
cp .env.example .env
```

### Gmail

This part takes about 10 minutes the first time. In Google Cloud, create a project, turn on the Gmail API, set up the OAuth consent screen, and add your Gmail addresses as test users. Then create an OAuth client of type "Desktop app", download its JSON, and save it in the project folder as `client_secret.json`.

After that, sign in once for each account. The first argument is whatever name you want Claude to use for it.

```bash
uv run scripts/gmail_auth.py personal you@gmail.com
uv run scripts/gmail_auth.py school you@school.edu
```

Each sign-in saves a token in `tokens/`, and every token in that folder shows up as an account.

While your Google app is in testing mode, Google expires these tokens after 7 days. When an account stops working, run `gmail_auth.py` for it again.

### Zoho

Turn on IMAP in Zoho Mail settings and make an app-specific password. Then add the account to `.env` with a number on the end, and use 2, 3 and so on for more accounts.

```bash
ZOHO_USER_1=you@yourdomain.com
ZOHO_APP_PASSWORD_1=your-app-password
ZOHO_ALIAS_1=work
```

The alias is optional. Without it the account is called `zoho-1`. `.env.example` has the rest of the options.

### Check that it works

```bash
uv run fastmcp call src/multi_inbox_mcp/server.py list_accounts
uv run fastmcp call src/multi_inbox_mcp/server.py search_all
```

## Connecting it to Claude Desktop

Open Claude Desktop, go to Settings, then Developer, then Edit Config, and add this. Put in the full path to `uv` (run `which uv` to get it), because Claude Desktop doesn't use your terminal's PATH.

```json
{
  "mcpServers": {
    "multi-inbox": {
      "command": "/opt/homebrew/bin/uv",
      "args": ["--directory", "/path/to/multi-inbox-mcp", "run", "python", "-m", "multi_inbox_mcp.server"]
    }
  }
}
```

Quit Claude Desktop completely and open it again.

### Or run it in Docker

If you'd rather keep it in a container, build the image and point Claude Desktop at it. You still need `uv` once to run `gmail_auth.py`. Your `.env` and `tokens/` get passed in when it starts, so they never end up inside the image.

```bash
docker build -t multi-inbox-mcp .
```

```json
{
  "mcpServers": {
    "multi-inbox": {
      "command": "docker",
      "args": [
        "run", "-i", "--rm",
        "--env-file", "/path/to/multi-inbox-mcp/.env",
        "-e", "MCP_TRANSPORT=stdio",
        "-v", "/path/to/multi-inbox-mcp/tokens:/app/tokens",
        "multi-inbox-mcp"
      ]
    }
  }
}
```

You have to rebuild the image whenever the code changes, so for my own use I stick with `uv`.

There's also an HTTP mode with GitHub sign-in (`MCP_TRANSPORT=http` plus the GitHub settings in `.env.example`). I built it to try remote access, but I only run this locally. It won't start if GitHub is set up without a list of allowed users, because otherwise anyone with a GitHub account could read your email.

## How it's put together

```mermaid
flowchart TD
  C[Claude Desktop] -->|MCP over stdio| T[MCP tools]
  T --> P[EmailProvider]
  P --> G[GmailProvider]
  P --> I[ImapProvider]
  G --> GA[one per token in tokens/]
  I --> ZA[one per ZOHO_USER_n in .env]
```

Every provider has the same three methods (`search`, `get_message`, `send`) and returns the same `Message` shape. The tools never care which provider is behind an account, so adding Outlook later would mean writing one new class and not touching the tools.

A few things I did on purpose:

- `send_email` won't send anything unless it's called with `confirm=true`. I didn't want an email going out just because the model misread something, so the check is in the code and not only in the instructions.
- If one inbox fails, `search_all` still returns the others and lists which one failed.
- Marketing emails stuff their previews with invisible padding characters and HTML codes like `&#39;`. I strip those out so Claude isn't reading junk.
- Accounts load the first time a tool is called. That way the tests and CI can import the server without any real credentials.

```
src/multi_inbox_mcp/
  server.py       the MCP tools
  config.py       finds accounts in tokens/ and .env
  models.py       the Message model and text cleanup
  auth.py         GitHub sign-in for HTTP mode
  providers/      base.py, gmail.py, imap.py
scripts/          gmail_auth.py and a few test scripts
tests/
```

## Tests

```bash
uv run pytest
```

The tests mock Gmail, IMAP and SMTP, so they never touch a real inbox. GitHub Actions runs ruff, mypy and pytest on every push, and the build fails if coverage drops under 80%. It's around 98% right now.

## Things I'd like to add

- Encrypt the tokens on disk
- Outlook support
- Make `is:unread` and other Gmail search terms work for Zoho too
- Search the inboxes in parallel instead of one after another
- Attachments

## License

MIT
