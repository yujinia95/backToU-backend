"""HTTP routes for user authentication."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from psycopg import Connection

from app.api.dependencies import check_rate_limit, get_client_ip
from app.core.database import get_db
from app.core.rate_limit import login_limiter, signup_limiter
from app.exceptions.user import EmailAlreadyExistsError, InvalidCredentialsError
from app.schemas.login import UserLogin, LoginResponse
from app.schemas.user import UserCreate, UserResponse
from app.services.user_service import UserService


router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
)
def signup(
    user: UserCreate,
    conn: Annotated[Connection, Depends(get_db)],
    client_ip: Annotated[str, Depends(get_client_ip)],
) -> UserResponse:
    """
    Handle a sign-up request using validated user data.

    Delegate account creation to UserService, translate a duplicate email
    into an HTTP 409 response, and return the created user's public data
    with an HTTP 201 response when the account is created successfully.
    Too many sign-ups from one IP address get an HTTP 429 response.
    """
    check_rate_limit(signup_limiter, client_ip)

    service = UserService(conn)

    try:
        return service.signup(user)
    except EmailAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
)
def login(
    credentials: UserLogin,
    conn: Annotated[Connection, Depends(get_db)],
    client_ip: Annotated[str, Depends(get_client_ip)],
) -> LoginResponse:
    """
    Handle a login request using validated credentials.

    Delegate credential verification and token creation to UserService, 
    translate invalid login details into an HTTP 401 response, 
    and return the user's public data with created token
    when the email and password are correct.
    Too many tries for one email from one IP address get an HTTP 429 response.
    """
    check_rate_limit(login_limiter, f"{client_ip} {credentials.email}")

    service = UserService(conn)

    try:
        return service.login(credentials)
    except InvalidCredentialsError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
        ) from error
