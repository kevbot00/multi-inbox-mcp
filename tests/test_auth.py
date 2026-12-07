import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastmcp.exceptions import AuthorizationError

from multi_inbox_mcp.auth import AllowedUsersMiddleware, build_auth


def run(middleware, token):
  call_next = AsyncMock(return_value="ok")
  with patch("multi_inbox_mcp.auth.get_access_token", return_value=token):
    return asyncio.run(middleware.on_request(SimpleNamespace(), call_next))


def github_token(login: str):
  return SimpleNamespace(claims={"login": login})


def test_allowed_user_gets_through():
  assert run(AllowedUsersMiddleware(["kevbot00"]), github_token("KevBot00")) == "ok"


def test_other_github_user_is_blocked():
  with pytest.raises(AuthorizationError):
    run(AllowedUsersMiddleware(["kevbot00"]), github_token("someone-else"))


def test_missing_token_is_blocked():
  with pytest.raises(AuthorizationError):
    run(AllowedUsersMiddleware(["kevbot00"]), None)


def test_no_auth_in_local_mode(monkeypatch):
  monkeypatch.delenv("GITHUB_CLIENT_ID", raising=False)
  with patch("multi_inbox_mcp.auth.load_env"):
    assert build_auth() == (None, [])


def test_remote_mode_requires_an_allowlist(monkeypatch):
  monkeypatch.setenv("GITHUB_CLIENT_ID", "id")
  monkeypatch.setenv("GITHUB_CLIENT_SECRET", "secret")
  monkeypatch.delenv("ALLOWED_GITHUB_USERS", raising=False)
  with patch("multi_inbox_mcp.auth.load_env"), pytest.raises(RuntimeError):
    build_auth()


def test_remote_mode_builds_github_auth(monkeypatch):
  monkeypatch.setenv("GITHUB_CLIENT_ID", "id")
  monkeypatch.setenv("GITHUB_CLIENT_SECRET", "secret")
  monkeypatch.setenv("ALLOWED_GITHUB_USERS", "kevbot00")
  with patch("multi_inbox_mcp.auth.load_env"):
    auth, middleware = build_auth()
  assert auth is not None
  assert isinstance(middleware[0], AllowedUsersMiddleware)
