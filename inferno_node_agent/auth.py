from fastapi import HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from inferno_node_agent.config import TOKEN_PATH

_bearer = HTTPBearer(auto_error=False)

_token: str | None = None


def load_token() -> None:
    """Read bearer token from disk. Called once at startup."""
    global _token
    try:
        with open(TOKEN_PATH) as f:
            _token = f.read().strip()
    except OSError as e:
        raise RuntimeError(f"Cannot read agent token from {TOKEN_PATH}: {e}") from e


def require_auth(
    creds: HTTPAuthorizationCredentials | None = Security(_bearer),
) -> None:
    if _token is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Token not loaded")
    if creds is None or creds.credentials != _token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing bearer token")
