import hmac

from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_current_user, get_users_repository
from app.core.config import get_settings
from app.core.exceptions import AuthenticationError
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories.users import UsersRepository
from app.schemas.auth import AuthToken, UserCreate, UserLogin, UserPublic

router = APIRouter(prefix="/auth", tags=["auth"])


def _token_response(user: dict) -> AuthToken:
    settings = get_settings()
    token, expires_in = create_access_token(
        settings=settings,
        user_id=str(user["id"]),
        email=user["email"],
    )
    return AuthToken(
        access_token=token,
        expires_in=expires_in,
        user=UserPublic(
            id=str(user["id"]),
            email=user["email"],
            full_name=user.get("full_name"),
            is_active=bool(user.get("is_active", True)),
        ),
    )


@router.post(
    "/register",
    response_model=AuthToken,
    status_code=status.HTTP_201_CREATED,
    summary="Create API user",
    description=(
        "Creates an application user in Supabase and returns a JWT access token. "
        "This endpoint is public, but registration requires the private "
        "AUTH_REGISTRATION_KEY value. Use this to create the first editor/admin "
        "account before calling protected workflow endpoints."
    ),
    response_description="JWT access token and public user profile.",
)
def register_user(payload: UserCreate) -> AuthToken:
    settings = get_settings()
    if not hmac.compare_digest(payload.registration_key, settings.auth_registration_key):
        raise AuthenticationError("Registration key is invalid.")

    user = get_users_repository().create(
        {
            "email": str(payload.email).lower(),
            "password_hash": hash_password(payload.password),
            "full_name": payload.full_name,
            "is_active": True,
        }
    )
    return _token_response(user)


@router.post(
    "/login",
    response_model=AuthToken,
    summary="Sign in API user",
    description=(
        "Verifies an existing user's email and password, records the login time, "
        "and returns a JWT access token. Send the token as "
        "`Authorization: Bearer <access_token>` for `/books` and `/workflow` APIs."
    ),
    response_description="JWT access token and public user profile.",
)
def login_user(
    payload: UserLogin,
    users: UsersRepository = Depends(get_users_repository),
) -> AuthToken:
    user = users.get_by_email(str(payload.email).lower())
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise AuthenticationError("Invalid email or password.")
    if not user.get("is_active", True):
        raise AuthenticationError("User is inactive.")

    users.mark_login(str(user["id"]))
    return _token_response(user)


@router.get(
    "/me",
    response_model=UserPublic,
    summary="Get current user",
    description=(
        "Returns the profile for the user identified by the bearer token. "
        "Use this endpoint to confirm that a token is valid before running workflow actions."
    ),
    response_description="Authenticated user's public profile.",
)
def read_current_user(current_user: dict = Depends(get_current_user)) -> UserPublic:
    return UserPublic(
        id=str(current_user["id"]),
        email=current_user["email"],
        full_name=current_user.get("full_name"),
        is_active=bool(current_user.get("is_active", True)),
    )
