import os

from fastmcp.exceptions import AuthorizationError
from fastmcp.server.auth import AuthProvider
from fastmcp.server.auth.providers.github import GitHubProvider
from fastmcp.server.dependencies import get_access_token
from fastmcp.server.middleware import Middleware, MiddlewareContext

from multi_inbox_mcp.config import load_env


class AllowedUsersMiddleware(Middleware):
  """Signing in with GitHub proves who you are. This decides who gets in."""

  def __init__(self, logins: list[str]) -> None:
    self.logins = {login.strip().lower() for login in logins if login.strip()}

  async def on_request(self, context: MiddlewareContext, call_next):
    token = get_access_token()
    login = str(token.claims.get("login", "")).lower() if token else ""
    if login not in self.logins:
      raise AuthorizationError("This GitHub account is not allowed to use this server.")
    return await call_next(context)


def build_auth() -> tuple[AuthProvider | None, list[Middleware]]:
  """GitHub OAuth when GITHUB_CLIENT_ID is set (remote mode), nothing for local stdio."""
  load_env()
  client_id = os.environ.get("GITHUB_CLIENT_ID")
  if not client_id:
    return None, []

  allowed = os.environ.get("ALLOWED_GITHUB_USERS", "").split(",")
  if not any(a.strip() for a in allowed):
    raise RuntimeError("Set ALLOWED_GITHUB_USERS, or anyone with a GitHub account could sign in.")

  auth = GitHubProvider(
    client_id=client_id,
    client_secret=os.environ["GITHUB_CLIENT_SECRET"],
    base_url=os.environ.get("BASE_URL", "http://localhost:8000"),
  )
  return auth, [AllowedUsersMiddleware(allowed)]
