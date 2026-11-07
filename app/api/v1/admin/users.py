import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status

from app.config import settings
from app.models.user import (
    UserRole,
    UserStatus,
    UserPublic,
    InviteRequest,
    UpdateUserAdminRequest
)
from app.core.security import (
    require_owner,
    require_admin_or_owner,
    generate_secure_token,
    hash_token
)
from app.core.email_validation import validate_official_email
from app.core.email_sender import send_invite_email
from app.core.db import db_manager
from app.core.audit import audit_service

router = APIRouter(prefix="/admin/users", tags=["Admin User Management"])


@router.post("/invite", status_code=status.HTTP_201_CREATED)
async def invite_staff_user(
    req: InviteRequest,
    background_tasks: BackgroundTasks,
    current_user: Dict[str, Any] = Depends(require_owner)
):
    """
    Invites a staff member (ADMIN) via single-use email link.
    Only OWNER role can invite staff members.
    Enforces ADMIN_ALLOWED_DOMAINS restriction.
    """
    db = db_manager.get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database service offline.")

    target_email = req.email.strip().lower()
    domain = target_email.split("@")[-1]

    # Validate against allowed staff domains if configured
    if settings.ADMIN_ALLOWED_DOMAINS:
        allowed_domains = [d.strip().lower() for d in settings.ADMIN_ALLOWED_DOMAINS.split(",") if d.strip()]
        if domain not in allowed_domains:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Staff invitations are restricted to authorized domains: {allowed_domains}"
            )

    # Generate single-use invitation token (32 bytes urlsafe)
    raw_token = generate_secure_token(32)
    token_hash = hash_token(raw_token)
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=72)

    invite_doc = {
        "_id": str(uuid.uuid4()),
        "email": target_email,
        "role": req.role.value if hasattr(req.role, "value") else str(req.role),
        "approval_limits": req.approval_limits or {},
        "invited_by": current_user["email"],
        "token_hash": token_hash,
        "expires_at": expires_at,
        "created_at": now,
        "used_at": None
    }
    await db.invites.insert_one(invite_doc)

    # Send invitation email via background task
    background_tasks.add_task(send_invite_email, target_email, raw_token, invite_doc["role"])

    await audit_service.record_event(
        actor=current_user["email"],
        actor_type="OWNER",
        action="INVITE_STAFF",
        details={"invited_email": target_email, "role": invite_doc["role"]},
        status="SUCCESS"
    )

    return {
        "message": f"Invitation dispatched to {target_email} with role {invite_doc['role']}.",
        "expires_in_hours": 72
    }


@router.get("", response_model=List[UserPublic])
async def list_all_users(
    role: Optional[UserRole] = None,
    status_filter: Optional[UserStatus] = None,
    current_user: Dict[str, Any] = Depends(require_owner)
):
    """
    Lists all users across the system (OWNER only).
    """
    db = db_manager.get_database()
    if db is None:
        return []

    query: Dict[str, Any] = {}
    if role:
        query["role"] = role.value if hasattr(role, "value") else str(role)
    if status_filter:
        query["status"] = status_filter.value if hasattr(status_filter, "value") else str(status_filter)

    cursor = db.users.find(query).sort("created_at", -1)
    users = []
    async for u in cursor:
        users.append(UserPublic(
            id=str(u["_id"]),
            email=u["email"],
            email_domain=u.get("email_domain", ""),
            role=u["role"],
            status=u["status"],
            org_id=u.get("org_id"),
            full_name=u.get("full_name", ""),
            phone=u.get("phone"),
            created_at=u["created_at"],
            last_login_at=u.get("last_login_at"),
            verified_at=u.get("verified_at"),
            approval_limits=u.get("approval_limits")
        ))
    return users


@router.patch("/{user_id}", response_model=UserPublic)
async def update_user(
    user_id: str,
    req: UpdateUserAdminRequest,
    current_user: Dict[str, Any] = Depends(require_owner)
):
    """
    Updates user role, status (ACTIVE/SUSPENDED), or approval limits.
    Prevents demoting or suspending the last remaining OWNER.
    Increments token_version so suspension or role change takes effect immediately.
    """
    db = db_manager.get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database service offline.")

    target_user = await db.users.find_one({"_id": user_id})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found.")

    # Guard: Cannot demote or suspend last remaining OWNER
    if target_user.get("role") == UserRole.OWNER.value:
        is_demoting = req.role and req.role != UserRole.OWNER
        is_suspending = req.status and req.status != UserStatus.ACTIVE

        if is_demoting or is_suspending:
            owner_count = await db.users.count_documents({"role": UserRole.OWNER.value, "status": UserStatus.ACTIVE.value})
            if owner_count <= 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Operation denied: Cannot demote or suspend the last remaining active OWNER."
                )

    update_fields: Dict[str, Any] = {}
    if req.role:
        update_fields["role"] = req.role.value if hasattr(req.role, "value") else str(req.role)
    if req.status:
        update_fields["status"] = req.status.value if hasattr(req.status, "value") else str(req.status)
    if req.approval_limits is not None:
        update_fields["approval_limits"] = req.approval_limits
    if req.full_name is not None:
        update_fields["full_name"] = req.full_name

    # Increment token_version to immediately revoke existing JWT sessions
    await db.users.update_one(
        {"_id": user_id},
        {
            "$set": update_fields,
            "$inc": {"token_version": 1}
        }
    )

    updated = await db.users.find_one({"_id": user_id})

    await audit_service.record_event(
        actor=current_user["email"],
        actor_type="OWNER",
        action="UPDATE_USER_PERMISSIONS",
        details={"target_user_id": user_id, "changes": update_fields},
        status="SUCCESS"
    )

    return UserPublic(
        id=str(updated["_id"]),
        email=updated["email"],
        email_domain=updated.get("email_domain", ""),
        role=updated["role"],
        status=updated["status"],
        org_id=updated.get("org_id"),
        full_name=updated.get("full_name", ""),
        phone=updated.get("phone"),
        created_at=updated["created_at"],
        last_login_at=updated.get("last_login_at"),
        verified_at=updated.get("verified_at"),
        approval_limits=updated.get("approval_limits")
    )


@router.post("/{user_id}/revoke-sessions", status_code=status.HTTP_200_OK)
async def revoke_user_sessions(
    user_id: str,
    current_user: Dict[str, Any] = Depends(require_owner)
):
    """
    Terminates all active sessions for a user by incrementing token_version
    and marking sessions revoked in database.
    """
    db = db_manager.get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database service offline.")

    user = await db.users.find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    now = datetime.now(timezone.utc)
    await db.users.update_one({"_id": user_id}, {"$inc": {"token_version": 1}})
    await db.sessions.update_many({"user_id": user_id, "revoked_at": None}, {"$set": {"revoked_at": now}})

    await audit_service.record_event(
        actor=current_user["email"],
        actor_type="OWNER",
        action="REVOKE_USER_SESSIONS",
        details={"target_user_id": user_id, "email": user["email"]},
        status="SUCCESS"
    )

    return {"message": f"All active sessions revoked for user {user['email']}."}


@router.delete("/{user_id}", status_code=status.HTTP_200_OK)
async def delete_user(
    user_id: str,
    current_user: Dict[str, Any] = Depends(require_owner)
):
    """
    Deletes a user account.
    Safety guard: Cannot delete the last remaining OWNER.
    """
    db = db_manager.get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database service offline.")

    user = await db.users.find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    if user.get("role") == UserRole.OWNER.value:
        owner_count = await db.users.count_documents({"role": UserRole.OWNER.value})
        if owner_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Operation denied: Cannot delete the last remaining OWNER."
            )

    now = datetime.now(timezone.utc)
    await db.sessions.update_many({"user_id": user_id}, {"$set": {"revoked_at": now}})
    await db.users.delete_one({"_id": user_id})

    await audit_service.record_event(
        actor=current_user["email"],
        actor_type="OWNER",
        action="DELETE_USER",
        details={"deleted_user_id": user_id, "email": user["email"], "role": user["role"]},
        status="SUCCESS"
    )

    return {"message": f"User {user['email']} was permanently deleted."}

