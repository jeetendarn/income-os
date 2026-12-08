import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings

bearer = HTTPBearer(auto_error=False)


def get_current_user_id(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> str:
    """Verify a Supabase JWT (HS256) and return the user's UUID (the `sub` claim)."""
    err = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing credentials")
    if creds is None or not settings.jwt_secret:
        raise err
    try:
        payload = jwt.decode(
            creds.credentials,
            settings.jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
    except jwt.PyJWTError:
        raise err
    sub = payload.get("sub")
    if not sub:
        raise err
    return sub
