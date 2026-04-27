from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """Request body for creating an API user."""

    email: EmailStr = Field(..., description="Email address used to sign in.")
    password: str = Field(
        ...,
        min_length=12,
        max_length=128,
        description="User password. It is stored only as a PBKDF2-SHA256 hash.",
        examples=["replace-with-a-long-password"],
    )
    full_name: str | None = Field(
        default=None,
        max_length=200,
        description="Optional display name for the API user.",
        examples=["Editor"],
    )
    registration_key: str = Field(
        ...,
        min_length=1,
        description="Private registration key from AUTH_REGISTRATION_KEY.",
    )


class UserLogin(BaseModel):
    """Request body for signing in an existing API user."""

    email: EmailStr = Field(..., description="Email address for the existing API user.")
    password: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Plain-text password to verify against the stored password hash.",
    )


class UserPublic(BaseModel):
    """Public user fields returned by authentication endpoints."""

    id: str = Field(..., description="Unique user ID from Supabase.")
    email: EmailStr = Field(..., description="User email address.")
    full_name: str | None = Field(default=None, description="Optional display name.")
    is_active: bool = Field(default=True, description="Whether this user can sign in.")


class AuthToken(BaseModel):
    """JWT access token response."""

    access_token: str = Field(..., description="JWT to send as a bearer token.")
    token_type: str = Field(default="bearer", description="Token type for Authorization header.")
    expires_in: int = Field(..., description="Token lifetime in seconds.")
    user: UserPublic = Field(..., description="Authenticated user profile.")
