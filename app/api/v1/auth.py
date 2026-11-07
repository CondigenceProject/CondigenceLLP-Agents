import uuid
import logging
from datetime import datetime, timedelta, timezone

logger = logging.getLogger("condigence.auth")
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Request, Response, BackgroundTasks, status
from fastapi.security import OAuth2PasswordRequestForm

from app.config import settings
from app.models.user import (
    UserRole,
    UserStatus,
    UserPublic,
    UserSignupRequest,
    UserLoginRequest,
    TokenResponse,
    RefreshTokenRequest,
    VerifyEmailRequest,
    ResendVerificationRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    AcceptInviteRequest,
)
from app.core.security import (
    verify_password,
    get_password_hash,
    hash_token,
    generate_secure_token,
    create_access_token,
    get_current_user,
    dummy_verify
)
from app.core.email_validation import validate_official_email
from app.core.password_policy import validate_password_policy
from app.core.rate_limit import check_rate_limit, get_client_ip
from app.core.email_sender import (
    send_verification_email,
    send_already_registered_email,
    send_password_reset_email
)
from app.core.db import db_manager
from app.core.audit import audit_service

router = APIRouter(prefix="/auth", tags=["Authentication"])

GENERIC_SIGNUP_MSG = "If this email can be registered, we sent a verification link."
GENERIC_LOGIN_ERROR = "Invalid email or password."
GENERIC_FORGOT_MSG = "If that email is registered, we have sent password reset instructions."


@router.post("/signup", status_code=status.HTTP_200_OK)
async def customer_signup(
    req: UserSignupRequest,
    request: Request,
    background_tasks: BackgroundTasks
):
    """
    Public customer signup for official business emails.
    Always assigns role=CUSTOMER and status=PENDING_VERIFICATION.
    Any user-supplied role, status, or org_id is strictly ignored.
    """
    # 1. Anti-abuse Honeypot Check
    if req.honeypot and req.honeypot.strip():
        # Bot detected: return generic success silently
        return {"message": GENERIC_SIGNUP_MSG}

    client_ip = get_client_ip(request)

    # 2. Rate Limiting (5 requests per hour per IP & per email)
    check_rate_limit("signup_ip", client_ip, max_requests=5, window_seconds=3600)
    check_rate_limit("signup_email", req.email, max_requests=5, window_seconds=3600)

    # 3. Official Email Validation & Normalization
    normalized_email, email_domain = validate_official_email(req.email)

    # 4. Password Policy Validation
    validate_password_policy(req.password, normalized_email)

    db = db_manager.get_database()
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service currently unavailable. Please try again shortly."
        )

    # 5. Anti-enumeration Account Check
    existing_user = await db.users.find_one({"email": normalized_email})
    if existing_user:
        # User already exists: send notification email instead of creating duplicate
        background_tasks.add_task(send_already_registered_email, normalized_email)
        return {"message": GENERIC_SIGNUP_MSG}

    # 6. Organization Association (Group customers by official domain)
    org = await db.organizations.find_one({"domain": email_domain})
    if not org:
        org_id = str(uuid.uuid4())
        org_doc = {
            "_id": org_id,
            "name": req.company.strip() or email_domain.split(".")[0].capitalize(),
            "domain": email_domain,
            "status": "ACTIVE",
            "created_at": datetime.now(timezone.utc)
        }
        await db.organizations.insert_one(org_doc)
    else:
        org_id = org["_id"]

    # 7. Create User Record (Server-side Role = CUSTOMER, Status = PENDING_VERIFICATION)
    user_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    password_hash = get_password_hash(req.password)

    user_doc = {
        "_id": user_id,
        "email": normalized_email,
        "email_domain": email_domain,
        "password_hash": password_hash,
        "role": UserRole.CUSTOMER.value,
        "status": UserStatus.PENDING_VERIFICATION.value,
        "org_id": org_id,
        "full_name": req.full_name.strip(),
        "phone": req.phone.strip() if req.phone else None,
        "failed_logins": 0,
        "locked_until": None,
        "created_at": now,
        "last_login_at": None,
        "verified_at": None,
        "created_by": "self_signup",
        "token_version": 1,
        "approval_limits": {}
    }
    await db.users.insert_one(user_doc)

    # 8. Generate Secure Single-Use Verification Token (32 bytes)
    raw_token = generate_secure_token(32)
    token_hash = hash_token(raw_token)
    expires_at = now + timedelta(hours=24)

    verification_doc = {
        "_id": str(uuid.uuid4()),
        "user_id": user_id,
        "token_hash": token_hash,
        "expires_at": expires_at,
        "used_at": None
    }
    await db.email_verifications.insert_one(verification_doc)

    # 9. Send Verification Email (Fixed Template, No AI)
    background_tasks.add_task(send_verification_email, normalized_email, raw_token, req.full_name)

    # Record Audit Event
    await audit_service.record_event(
        actor=normalized_email,
        actor_type="USER",
        action="CUSTOMER_SIGNUP",
        details={"user_id": user_id, "email": normalized_email, "domain": email_domain, "org_id": org_id},
        status="SUCCESS"
    )

    res_payload = {"message": GENERIC_SIGNUP_MSG}
    if settings.DEBUG:
        res_payload["dev_verify_token"] = raw_token
        res_payload["dev_verify_url"] = f"{settings.APP_BASE_URL}/verify-email?token={raw_token}"
        logger.info(f"[DEV AUTO-VERIFY] Token generated for {normalized_email}: {raw_token}")

    return res_payload


@router.get("/verify-email", status_code=status.HTTP_200_OK)
@router.post("/verify-email", status_code=status.HTTP_200_OK)
async def verify_email(
    token: Optional[str] = None,
    body: Optional[VerifyEmailRequest] = None
):
    """
    Verifies customer email via token link or POST body.
    Activates the user account upon successful verification.
    """
    raw_token = (token or (body.token if body else "")).strip()
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing verification token."
        )

    db = db_manager.get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database service offline.")

    hashed = hash_token(raw_token)
    now = datetime.now(timezone.utc)

    # Find unused and non-expired token
    record = await db.email_verifications.find_one({
        "token_hash": hashed,
        "used_at": None,
        "expires_at": {"$gt": now}
    })

    if not record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token."
        )

    # Mark token as used
    await db.email_verifications.update_one(
        {"_id": record["_id"]},
        {"$set": {"used_at": now}}
    )

    # Activate user
    await db.users.update_one(
        {"_id": record["user_id"]},
        {"$set": {"status": UserStatus.ACTIVE.value, "verified_at": now}}
    )

    await audit_service.record_event(
        actor=record["user_id"],
        actor_type="USER",
        action="VERIFY_EMAIL",
        details={"user_id": record["user_id"]},
        status="SUCCESS"
    )

    return {"message": "Email verified successfully. You may now log in.", "status": "ACTIVE"}


@router.post("/resend-verification", status_code=status.HTTP_200_OK)
async def resend_verification(
    req: ResendVerificationRequest,
    request: Request,
    background_tasks: BackgroundTasks
):
    """
    Resends verification email for pending accounts with rate limiting.
    """
    client_ip = get_client_ip(request)
    check_rate_limit("resend_ip", client_ip, max_requests=5, window_seconds=3600)
    check_rate_limit("resend_email", req.email, max_requests=3, window_seconds=3600)

    db = db_manager.get_database()
    if db is not None:
        user = await db.users.find_one({"email": req.email, "status": UserStatus.PENDING_VERIFICATION.value})
        if user:
            now = datetime.now(timezone.utc)
            raw_token = generate_secure_token(32)
            token_hash = hash_token(raw_token)
            await db.email_verifications.insert_one({
                "_id": str(uuid.uuid4()),
                "user_id": user["_id"],
                "token_hash": token_hash,
                "expires_at": now + timedelta(hours=24),
                "used_at": None
            })
            background_tasks.add_task(send_verification_email, user["email"], raw_token, user.get("full_name", ""))

    return {"message": "If an unverified account exists for this email, a verification link has been sent."}


@router.post("/login", response_model=TokenResponse)
async def login(
    req: UserLoginRequest,
    request: Request,
    response: Response
):
    """
    Authenticates user and issues access token + rotating refresh token.
    Generic error for invalid email or password.
    Lockout: 5 failed attempts -> 15 min lock.
    """
    client_ip = get_client_ip(request)
    check_rate_limit("login_ip", client_ip, max_requests=30, window_seconds=900)

    db = db_manager.get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database service offline.")

    user = await db.users.find_one({"email": req.email})
    now = datetime.now(timezone.utc)

    # Constant-time comparison dummy if user does not exist
    if not user:
        dummy_verify()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=GENERIC_LOGIN_ERROR,
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if account is temporarily locked
    locked_until = user.get("locked_until")
    if locked_until:
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until > now:
            remaining_mins = max(1, int((locked_until - now).total_seconds() / 60))
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=f"Account temporarily locked due to repeated failed logins. Please try again in {remaining_mins} minutes."
            )

    # Verify password against hash
    is_valid = verify_password(req.password, user["password_hash"])
    if not is_valid:
        new_failed = user.get("failed_logins", 0) + 1
        update_fields: Dict[str, Any] = {"failed_logins": new_failed}
        if new_failed >= 5:
            update_fields["locked_until"] = now + timedelta(minutes=15)
            logger.warning(f"Account locked due to 5 failed logins: {user['email']}")

        await db.users.update_one({"_id": user["_id"]}, {"$set": update_fields})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=GENERIC_LOGIN_ERROR,
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Status check: Only ACTIVE users can log in
    if user["status"] == UserStatus.PENDING_VERIFICATION.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your official email address before logging in."
        )
    elif user["status"] == UserStatus.SUSPENDED.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been suspended. Please contact Condigence support."
        )

    # Reset failed logins upon success
    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"failed_logins": 0, "locked_until": None, "last_login_at": now}}
    )

    # Issue Short-lived Access Token (15 min)
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_MINUTES)
    token_claims = {
        "sub": user["email"],
        "id": str(user["_id"]),
        "role": user["role"],
        "org_id": user.get("org_id"),
        "full_name": user.get("full_name", ""),
        "token_version": user.get("token_version", 1)
    }
    access_jwt = create_access_token(data=token_claims, expires_delta=access_token_expires)

    # Issue Rotating Refresh Token (14 days)
    raw_refresh_token = generate_secure_token(48)
    refresh_hash = hash_token(raw_refresh_token)
    session_id = str(uuid.uuid4())
    session_expires = now + timedelta(days=settings.REFRESH_TOKEN_DAYS)

    session_doc = {
        "_id": session_id,
        "user_id": str(user["_id"]),
        "refresh_token_hash": refresh_hash,
        "user_agent": request.headers.get("User-Agent"),
        "ip": client_ip,
        "expires_at": session_expires,
        "created_at": now,
        "revoked_at": None
    }
    await db.sessions.insert_one(session_doc)

    # Set httpOnly cookies
    response.set_cookie(
        key="access_token",
        value=access_jwt,
        httponly=True,
        secure=(settings.ENVIRONMENT == "production"),
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_MINUTES * 60
    )
    response.set_cookie(
        key="refresh_token",
        value=raw_refresh_token,
        httponly=True,
        secure=(settings.ENVIRONMENT == "production"),
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_DAYS * 86400
    )

    user_public = UserPublic(
        id=str(user["_id"]),
        email=user["email"],
        email_domain=user.get("email_domain", ""),
        role=user["role"],
        status=user["status"],
        org_id=user.get("org_id"),
        full_name=user.get("full_name", ""),
        phone=user.get("phone"),
        created_at=user["created_at"],
        last_login_at=now,
        verified_at=user.get("verified_at"),
        approval_limits=user.get("approval_limits")
    )

    await audit_service.record_event(
        actor=user["email"],
        actor_type="USER",
        action="LOGIN_SUCCESS",
        details={"user_id": str(user["_id"]), "role": user["role"], "ip": client_ip},
        status="SUCCESS"
    )

    return TokenResponse(
        access_token=access_jwt,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_MINUTES * 60,
        refresh_token=raw_refresh_token,
        user=user_public
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_access_token(
    request: Request,
    response: Response,
    body: Optional[RefreshTokenRequest] = None
):
    """
    Rotates refresh token and issues a new access token.
    Detects reuse and revokes entire session family if compromised.
    """
    raw_refresh = body.refresh_token if (body and body.refresh_token) else request.cookies.get("refresh_token")
    if not raw_refresh:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    db = db_manager.get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database service offline.")

    token_hash = hash_token(raw_refresh)
    now = datetime.now(timezone.utc)

    session = await db.sessions.find_one({"refresh_token_hash": token_hash})
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh session.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = session["user_id"]

    # Session Reuse Detection: If already revoked, invalidate all sessions for user
    if session.get("revoked_at") is not None:
        logger.warning(f"Refresh token reuse detected for user {user_id}! Revoking all sessions.")
        await db.sessions.update_many(
            {"user_id": user_id, "revoked_at": None},
            {"$set": {"revoked_at": now}}
        )
        await db.users.update_one({"_id": user_id}, {"$inc": {"token_version": 1}})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Compromised session token detected. All sessions terminated.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check Expiration
    expires_at = session["expires_at"]
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await db.users.find_one({"_id": user_id})
    if not user or user.get("status") != UserStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or not found.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Revoke Old Session and Rotate Token
    await db.sessions.update_one({"_id": session["_id"]}, {"$set": {"revoked_at": now}})

    new_raw_refresh = generate_secure_token(48)
    new_refresh_hash = hash_token(new_raw_refresh)
    new_session_id = str(uuid.uuid4())
    new_session_expires = now + timedelta(days=settings.REFRESH_TOKEN_DAYS)

    new_session_doc = {
        "_id": new_session_id,
        "user_id": user_id,
        "refresh_token_hash": new_refresh_hash,
        "user_agent": request.headers.get("User-Agent"),
        "ip": get_client_ip(request),
        "expires_at": new_session_expires,
        "created_at": now,
        "revoked_at": None
    }
    await db.sessions.insert_one(new_session_doc)

    # Issue New Access Token
    token_claims = {
        "sub": user["email"],
        "id": str(user["_id"]),
        "role": user["role"],
        "org_id": user.get("org_id"),
        "full_name": user.get("full_name", ""),
        "token_version": user.get("token_version", 1)
    }
    new_access_jwt = create_access_token(
        data=token_claims,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_MINUTES)
    )

    # Update Cookies
    response.set_cookie(
        key="access_token",
        value=new_access_jwt,
        httponly=True,
        secure=(settings.ENVIRONMENT == "production"),
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_MINUTES * 60
    )
    response.set_cookie(
        key="refresh_token",
        value=new_raw_refresh,
        httponly=True,
        secure=(settings.ENVIRONMENT == "production"),
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_DAYS * 86400
    )

    user_public = UserPublic(
        id=str(user["_id"]),
        email=user["email"],
        email_domain=user.get("email_domain", ""),
        role=user["role"],
        status=user["status"],
        org_id=user.get("org_id"),
        full_name=user.get("full_name", ""),
        phone=user.get("phone"),
        created_at=user["created_at"],
        last_login_at=user.get("last_login_at"),
        verified_at=user.get("verified_at"),
        approval_limits=user.get("approval_limits")
    )

    return TokenResponse(
        access_token=new_access_jwt,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_MINUTES * 60,
        refresh_token=new_raw_refresh,
        user=user_public
    )


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(
    request: Request,
    response: Response,
    body: Optional[RefreshTokenRequest] = None
):
    """
    Revokes the current session and clears auth cookies.
    """
    raw_refresh = body.refresh_token if (body and body.refresh_token) else request.cookies.get("refresh_token")
    if raw_refresh:
        db = db_manager.get_database()
        if db is not None:
            token_hash = hash_token(raw_refresh)
            now = datetime.now(timezone.utc)
            await db.sessions.update_one(
                {"refresh_token_hash": token_hash},
                {"$set": {"revoked_at": now}}
            )

    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return {"message": "Logged out successfully"}


@router.post("/forgot-password", status_code=status.HTTP_200_OK)
async def forgot_password(
    req: ForgotPasswordRequest,
    request: Request,
    background_tasks: BackgroundTasks
):
    """
    Sends single-use password reset link with 1-hour expiration.
    Anti-enumeration: responds with generic message regardless of email existence.
    """
    client_ip = get_client_ip(request)
    check_rate_limit("forgot_pwd_ip", client_ip, max_requests=5, window_seconds=3600)
    check_rate_limit("forgot_pwd_email", req.email, max_requests=3, window_seconds=3600)

    db = db_manager.get_database()
    if db is not None:
        user = await db.users.find_one({"email": req.email, "status": UserStatus.ACTIVE.value})
        if user:
            raw_token = generate_secure_token(32)
            token_hash = hash_token(raw_token)
            now = datetime.now(timezone.utc)
            reset_doc = {
                "_id": str(uuid.uuid4()),
                "user_id": str(user["_id"]),
                "token_hash": token_hash,
                "expires_at": now + timedelta(hours=1),
                "used_at": None
            }
            await db.password_resets.insert_one(reset_doc)
            background_tasks.add_task(send_password_reset_email, user["email"], raw_token)

    return {"message": GENERIC_FORGOT_MSG}


@router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(req: ResetPasswordRequest):
    """
    Resets user password with valid single-use token.
    Increments token_version to invalidate all existing sessions immediately.
    """
    db = db_manager.get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database service offline.")

    token_hash = hash_token(req.token)
    now = datetime.now(timezone.utc)

    reset_record = await db.password_resets.find_one({
        "token_hash": token_hash,
        "used_at": None,
        "expires_at": {"$gt": now}
    })

    if not reset_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token."
        )

    user = await db.users.find_one({"_id": reset_record["user_id"]})
    if not user:
        raise HTTPException(status_code=400, detail="User account not found.")

    # Validate new password policy
    validate_password_policy(req.new_password, user["email"])

    new_hash = get_password_hash(req.new_password)

    # Invalidate token
    await db.password_resets.update_one(
        {"_id": reset_record["_id"]},
        {"$set": {"used_at": now}}
    )

    # Update password and bump token_version
    await db.users.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "password_hash": new_hash,
                "failed_logins": 0,
                "locked_until": None
            },
            "$inc": {"token_version": 1}
        }
    )

    # Terminate all active refresh sessions
    await db.sessions.update_many(
        {"user_id": str(user["_id"]), "revoked_at": None},
        {"$set": {"revoked_at": now}}
    )

    await audit_service.record_event(
        actor=user["email"],
        actor_type="USER",
        action="PASSWORD_RESET",
        details={"user_id": str(user["_id"])},
        status="SUCCESS"
    )

    return {"message": "Password reset successfully. Please log in with your new password."}


@router.post("/accept-invite", status_code=status.HTTP_200_OK)
async def accept_staff_invite(req: AcceptInviteRequest):
    """
    Accepts single-use staff invitation link and sets up account.
    """
    db = db_manager.get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database service offline.")

    token_hash = hash_token(req.token)
    now = datetime.now(timezone.utc)

    invite = await db.invites.find_one({
        "token_hash": token_hash,
        "used_at": None,
        "expires_at": {"$gt": now}
    })

    if not invite:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired invitation link."
        )

    email = invite["email"].lower().strip()
    validate_password_policy(req.password, email)

    password_hash = get_password_hash(req.password)
    user_id = str(uuid.uuid4())
    domain = email.split("@")[1].lower()

    # Create staff user with invited role, ACTIVE status, and verified email
    user_doc = {
        "_id": user_id,
        "email": email,
        "email_domain": domain,
        "password_hash": password_hash,
        "role": invite["role"],
        "status": UserStatus.ACTIVE.value,
        "org_id": None,
        "full_name": req.full_name.strip(),
        "phone": None,
        "failed_logins": 0,
        "locked_until": None,
        "created_at": now,
        "last_login_at": None,
        "verified_at": now,
        "created_by": invite.get("invited_by"),
        "token_version": 1,
        "approval_limits": invite.get("approval_limits", {})
    }

    # Upsert or insert user
    existing = await db.users.find_one({"email": email})
    if existing:
        await db.users.update_one(
            {"_id": existing["_id"]},
            {
                "$set": {
                    "role": invite["role"],
                    "status": UserStatus.ACTIVE.value,
                    "password_hash": password_hash,
                    "verified_at": now,
                    "full_name": req.full_name.strip(),
                    "approval_limits": invite.get("approval_limits", {})
                },
                "$inc": {"token_version": 1}
            }
        )
    else:
        await db.users.insert_one(user_doc)

    # Mark invite used
    await db.invites.update_one(
        {"_id": invite["_id"]},
        {"$set": {"used_at": now}}
    )

    await audit_service.record_event(
        actor=email,
        actor_type="USER",
        action="ACCEPT_INVITE",
        details={"email": email, "role": invite["role"], "invited_by": invite.get("invited_by")},
        status="SUCCESS"
    )

    return {"message": "Invitation accepted successfully. You may now log in."}


@router.get("/me", response_model=UserPublic)
async def read_current_user_profile(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Returns the authenticated user's profile.
    """
    return UserPublic(
        id=current_user["id"],
        email=current_user["email"],
        email_domain=current_user.get("email_domain", ""),
        role=current_user["role"],
        status=current_user["status"],
        org_id=current_user.get("org_id"),
        full_name=current_user.get("full_name", ""),
        phone=current_user.get("phone"),
        created_at=datetime.now(timezone.utc),
        last_login_at=None,
        verified_at=None,
        approval_limits=current_user.get("approval_limits")
    )
