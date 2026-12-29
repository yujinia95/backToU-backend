from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg import Connection

from app.core.database import get_db
from app.core.rate_limit import RateLimiter
from app.services.user_service import UserService
from app.exceptions.user import TokenUserNotFoundError, InvalidUserTokenError


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    conn: Annotated[Connection, Depends(get_db)],
) -> dict[str, Any]:
    """
    Return the user identified by the request's Bearer token.

    Read the token from the Authorization header and delegate verification and user lookup to UserService. 
    Translate a missing header, an invalid or expired token, and a deleted user into the same HTTP 401 response.
    Use this with Depends on routes that require a logged-in user.
    """
    
    if credentials is None:
        raise HTTPException(
            headers={"WWW-Authenticate": "Bearer"},
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    
    try:
        user_info = UserService(conn).get_user_from_token(credentials.credentials)
    except (TokenUserNotFoundError, InvalidUserTokenError) as error:
        raise HTTPException(
            headers={"WWW-Authenticate": "Bearer"},
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Not authenticated",
        ) from error
        
    return user_info


def get_client_ip(request: Request) -> str:
    """
    Return the visitor's IP address.

    On the server, requests come through CloudFront, which adds the visitor's address to the end of X-Forwarded-For.
    Anything before it was sent by the visitor and can be faked, so only the last address is used.
    Without that header, as in local development, use the address of the connection itself.
    """
    forwarded = ",".join(request.headers.getlist("x-forwarded-for"))
    visitor_ip = forwarded.split(",")[-1].strip()

    if visitor_ip:
        return visitor_ip

    return request.client.host if request.client else "unknown"


def check_rate_limit(limiter: RateLimiter, key: str) -> None:
    """Count this request, and answer with HTTP 429 when the key is over its limit."""
    wait_seconds = limiter.hit(key)

    if wait_seconds:
        raise HTTPException(
            headers={"Retry-After": str(wait_seconds)},
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many tries. Please try again later.",
        )
