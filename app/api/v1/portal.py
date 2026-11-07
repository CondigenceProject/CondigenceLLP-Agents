import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr

from app.models.user import UserPublic
from app.models.intake import (
    IntakeCreateRequest,
    IntakePublic,
    IntakeStatus
)
from app.core.security import require_customer, get_current_user
from app.core.db import db_manager
from app.core.audit import audit_service

router = APIRouter(prefix="/portal", tags=["Customer Portal"])


class CustomerProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None


@router.get("/intakes", response_model=List[IntakePublic])
async def list_customer_intakes(current_user: Dict[str, Any] = Depends(require_customer)):
    """
    Lists all project intake requests belonging to the authenticated customer or their organization.
    Filtered strictly by token org_id or user_id.
    """
    db = db_manager.get_database()
    if db is None:
        return []

    # Filter by org_id or customer_id
    query: Dict[str, Any] = {"$or": [
        {"customer_id": current_user["id"]}
    ]}
    if current_user.get("org_id"):
        query["$or"].append({"org_id": current_user["org_id"]})

    cursor = db.intakes.find(query).sort("created_at", -1)
    results = []
    async for doc in cursor:
        results.append(IntakePublic(
            id=str(doc["_id"]),
            customer_id=doc.get("customer_id"),
            org_id=doc.get("org_id"),
            name=doc["name"],
            email=doc["email"],
            company=doc.get("company", ""),
            requirement=doc["requirement"],
            timeline_weeks=doc.get("timeline_weeks", 3),
            status=doc.get("status", IntakeStatus.PENDING_REVIEW),
            task_id=doc.get("task_id"),
            created_at=doc["created_at"],
            updated_at=doc.get("updated_at", doc["created_at"])
        ))
    return results


@router.get("/intakes/{intake_id}", response_model=IntakePublic)
async def get_customer_intake(intake_id: str, current_user: Dict[str, Any] = Depends(require_customer)):
    """
    Retrieves a single intake request.
    Strict IDOR protection: Returns 404 Not Found if the intake does not belong
    to the calling customer (never leaks existence of another customer's data).
    """
    db = db_manager.get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database service offline.")

    doc = await db.intakes.find_one({"_id": intake_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Intake request not found.")

    # Authorization Check
    is_owner = (doc.get("customer_id") == current_user["id"])
    same_org = (current_user.get("org_id") and doc.get("org_id") == current_user["org_id"])

    if not (is_owner or same_org):
        # Always return 404 rather than 403 to prevent ID enumeration
        raise HTTPException(status_code=404, detail="Intake request not found.")

    return IntakePublic(
        id=str(doc["_id"]),
        customer_id=doc.get("customer_id"),
        org_id=doc.get("org_id"),
        name=doc["name"],
        email=doc["email"],
        company=doc.get("company", ""),
        requirement=doc["requirement"],
        timeline_weeks=doc.get("timeline_weeks", 3),
        status=doc.get("status", IntakeStatus.PENDING_REVIEW),
        task_id=doc.get("task_id"),
        created_at=doc["created_at"],
        updated_at=doc.get("updated_at", doc["created_at"])
    )


@router.post("/intakes", response_model=IntakePublic, status_code=status.HTTP_201_CREATED)
async def submit_customer_intake(
    req: IntakeCreateRequest,
    current_user: Dict[str, Any] = Depends(require_customer)
):
    """
    Submits a project requirement from the verified customer portal.
    Name, verified email, and company are automatically prefilled from the authenticated customer account.
    The customer cannot override their email address per request.
    """
    db = db_manager.get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database service offline.")

    intake_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    # Fetch organization name if available
    company_name = "Independent Client"
    if current_user.get("org_id"):
        org = await db.organizations.find_one({"_id": current_user["org_id"]})
        if org:
            company_name = org.get("name", company_name)

    intake_doc = {
        "_id": intake_id,
        "customer_id": current_user["id"],
        "org_id": current_user.get("org_id"),
        "name": current_user.get("full_name", "Valued Client"),
        "email": current_user["email"],
        "company": company_name,
        "requirement": req.requirement.strip(),
        "timeline_weeks": req.timeline_weeks or 3,
        "budget_indicative": req.budget_indicative,
        "notes": req.notes,
        "status": IntakeStatus.PENDING_REVIEW.value,
        "admin_notes": None,
        "is_unverified_sender": False,
        "task_id": None,
        "created_at": now,
        "updated_at": now
    }
    await db.intakes.insert_one(intake_doc)

    await audit_service.record_event(
        actor=current_user["email"],
        actor_type="CUSTOMER",
        action="SUBMIT_INTAKE",
        details={"intake_id": intake_id, "company": company_name},
        status="SUCCESS"
    )

    return IntakePublic(
        id=intake_id,
        customer_id=current_user["id"],
        org_id=current_user.get("org_id"),
        name=intake_doc["name"],
        email=intake_doc["email"],
        company=company_name,
        requirement=intake_doc["requirement"],
        timeline_weeks=intake_doc["timeline_weeks"],
        status=IntakeStatus.PENDING_REVIEW,
        task_id=None,
        created_at=now,
        updated_at=now
    )


@router.get("/proposals")
async def list_customer_proposals(current_user: Dict[str, Any] = Depends(require_customer)):
    """
    Returns only released and approved proposals belonging to this customer/org.
    Redacts all internal company data: margins, internal wage costs, staffing rates, and approval tickets.
    """
    db = db_manager.get_database()
    if db is None:
        return []

    # Find intakes belonging to customer that have an associated project task
    intakes = await db.intakes.find({
        "customer_id": current_user["id"],
        "status": {"$in": [IntakeStatus.APPROVED.value, IntakeStatus.CONVERTED_TO_PROJECT.value]}
    }).to_list(length=100)

    # In a full flow, proposals are linked via intake task_id or released proposals collection
    # Here we return customer-safe proposal artifacts
    proposals = []
    for it in intakes:
        if it.get("task_id"):
            proposals.append({
                "intake_id": it["_id"],
                "project_name": f"{it.get('company', 'Client')} Project Scope",
                "status": "APPROVED",
                "timeline_weeks": it.get("timeline_weeks", 3),
                "date_released": it.get("updated_at")
            })
    return proposals


@router.get("/profile", response_model=UserPublic)
async def get_customer_profile(current_user: Dict[str, Any] = Depends(require_customer)):
    """
    Returns verified customer account profile.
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
        approval_limits=None
    )


@router.patch("/profile", response_model=UserPublic)
async def update_customer_profile(
    req: CustomerProfileUpdateRequest,
    current_user: Dict[str, Any] = Depends(require_customer)
):
    """
    Allows customers to update their name or phone number.
    Email and organization cannot be edited.
    """
    db = db_manager.get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database service offline.")

    update_fields: Dict[str, Any] = {}
    if req.full_name is not None:
        update_fields["full_name"] = req.full_name.strip()
    if req.phone is not None:
        update_fields["phone"] = req.phone.strip()

    if update_fields:
        await db.users.update_one(
            {"_id": current_user["id"]},
            {"$set": update_fields}
        )

    updated = await db.users.find_one({"_id": current_user["id"]})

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
        approval_limits=None
    )

