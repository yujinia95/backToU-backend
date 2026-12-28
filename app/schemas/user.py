from typing import Annotated

# BaseModel validates input data using the field types and rules we define.
from pydantic import AfterValidator, BaseModel, EmailStr, Field, field_validator

from app.core.constants import (
    EMAIL_MAX_LENGTH,
    NAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
)


# An email the user typed, in lowercase, so "Lee@x.com" and "lee@x.com" are
# the same account. Used by both signup and login.
NormalizedEmail = Annotated[
    EmailStr,
    Field(max_length=EMAIL_MAX_LENGTH),
    AfterValidator(str.lower),
]


class UserCreate(BaseModel):
    email: NormalizedEmail
    first_name: str = Field(
        min_length=NAME_MIN_LENGTH,
        max_length=NAME_MAX_LENGTH,
    )
    last_name: str = Field(
        min_length=NAME_MIN_LENGTH,
        max_length=NAME_MAX_LENGTH,
    )
    password: str = Field(
        min_length=PASSWORD_MIN_LENGTH,
        max_length=PASSWORD_MAX_LENGTH,
    )

    # Remove surrounding whitespace before validating name lengths.
    @field_validator("first_name", "last_name", mode="before")
    def strip_name_whitespace(value):
        if isinstance(value, str):
            return value.strip()
        return value


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    first_name: str
    last_name: str
