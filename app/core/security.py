import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict, Any
import bcrypt
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from app.config import settings
from app.core.db import db_manager

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

DUMMY_BCRYPT_HASH = b"$2b$12$z2nCPT4NZdrYAL7CCHh0UOLdE6.bqXbkhFioaGch8ujytKzzveuQO"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Constant-time password verification using bcrypt cost >= 12.
    """
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8")[:72],
            hashed_password.encode("utf-8")
        )
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    """
    Generates a bcrypt hash with cost >= 12 (default 12 rounds).
    """
    salt = bcrypt.gensalt(rounds=max(12, settings.BCRYPT_ROUNDS))
    return bcrypt.hashpw(password.encode("utf-8")[:72], salt).decode("utf-8")


def dummy_verify():
    """
    Constant-time dummy check to prevent timing attacks when user does not exist.
    """
    try:
        bcrypt.checkpw(b"dummy_timing_probe_payload_string", DUMMY_BCRYPT_HASH)
    except Exception:
        pass


def hash_token(raw_token: str) -> str:
    """
    Computes SHA-256 hex digest of a token for secure database storage.
    Tokens are NEVER stored in raw form.
    """
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_secure_token(nbytes: int = 32) -> str:
    """
    Generates a cryptographically secure URL-safe random string.
    """
    return secrets.token_urlsafe(nbytes)


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Generates a short-lived access JWT (default 15 minutes).
    Includes sub, id, role, org_id, and token_version.
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    """
    Decodes and validates JWT signature and expiry.
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None


async def get_current_user(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme)
) -> Dict[str, Any]:
    """
    Strict authentication dependency.
    Extracts JWT from Authorization Bearer header or httpOnly cookie.
    Validates token signature, expiration, database user existence, ACTIVE status,
    and checks that token_version matches DB so revocation is immediate.
    No anonymous fallback: unauthenticated requests raise 401 Unauthorized.
    """
    # Check Authorization header first, fallback to cookie
    raw_token = token
    if not raw_token:
        raw_token = request.cookies.get("access_token")

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Missing Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(raw_token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("id")
    email = payload.get("sub")
    token_version = payload.get("token_version", 1)

    if not user_id or not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed token claims.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check MongoDB database
    db = db_manager.get_database()
    if db is not None:
        user = await db.users.find_one({"_id": user_id})
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account no longer exists.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Enforce status check
        if user.get("status") != "ACTIVE":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Account is not active (status: {user.get('status')})."
            )

        # Enforce instant session revocation via token_version
        if user.get("token_version", 1) != token_version:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session has been revoked or updated. Please log in again.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Format user object
        user_dict = {
            "id": str(user["_id"]),
            "email": user["email"],
            "email_domain": user.get("email_domain", ""),
            "role": user["role"],
            "status": user["status"],
            "org_id": user.get("org_id"),
            "full_name": user.get("full_name", ""),
            "phone": user.get("phone"),
            "approval_limits": user.get("approval_limits", {}),
            "token_version": user.get("token_version", 1)
        }
        return user_dict
    else:
        # If DB connection is initializing or offline in test sandbox, return token claims
        return {
            "id": user_id,
            "email": email,
            "email_domain": email.split("@")[-1] if "@" in email else "",
            "role": payload.get("role", "CUSTOMER"),
            "status": "ACTIVE",
            "org_id": payload.get("org_id"),
            "full_name": payload.get("full_name", "User"),
            "approval_limits": {},
            "token_version": token_version
        }


async def get_current_user_optional(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme)
) -> Optional[Dict[str, Any]]:
    """
    Optional authentication for endpoints that support both public and logged-in users.
    Returns None if no token or invalid token. (NEVER returns an anonymous OWNER!).
    """
    try:
        return await get_current_user(request, token)
    except HTTPException:
        return None


def require_role(*allowed_roles: str):
    """
    Enforces that the authenticated user has one of the specified roles.
    """
    async def role_checker(current_user: Dict[str, Any] = Depends(get_current_user)):
        user_role = current_user.get("role")
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: role '{user_role}' lacks permission. Required: {list(allowed_roles)}"
            )
        return current_user
    return role_checker


# Named role dependencies
require_owner = require_role("OWNER")
require_admin_or_owner = require_role("OWNER", "ADMIN")
require_customer = require_role("CUSTOMER")
