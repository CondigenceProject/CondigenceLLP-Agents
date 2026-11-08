"""
External Inbound Webhooks: Google Forms, Gmail Pub/Sub, WhatsApp, and n8n triggers.
"""
import logging
from typing import Any, Dict, Optional
from fastapi import APIRouter, Request, BackgroundTasks, HTTPException
from pydantic import BaseModel, EmailStr

from app.services.inbound_service import inbound_service
from app.integrations.google.google_client import google_client

logger = logging.getLogger("condigence.api.webhooks")

router = APIRouter(prefix="/webhooks", tags=["External Webhooks"])


class GoogleFormPayload(BaseModel):
    name: Optional[str] = "Valued Client"
    email: Optional[str] = "client@condigence.com"
    company: Optional[str] = "Client Organization"
    requirement: Optional[str] = "Inbound client inquiry"
    timeline_weeks: Optional[int] = 3
    budget_indicative: Optional[float] = None
    phone: Optional[str] = None


@router.post("/form")
@router.post("/google-form")
async def handle_google_form_submission(request: Request, background_tasks: BackgroundTasks):
    """
    Direct real-time webhook for Google Forms and Google Sheets.
    Triggers automatically whenever an enterprise lead or client fills out the intake form.
    Immediately dispatches all 6 AI agents in background to formulate the Phase 1 proposal, quote, SOW, and staffing.
    """
    try:
        raw_data = await request.json()
    except Exception:
        raw_data = {}

    name = str(raw_data.get("name") or "Valued Client").strip()
    email = str(raw_data.get("email") or raw_data.get("contact_email") or "client@condigence.com").strip()
    company = str(raw_data.get("company") or "Client Organization").strip()
    requirement = str(
        raw_data.get("requirement")
        or raw_data.get("project_description")
        or raw_data.get("message")
        or "Inbound client inquiry"
    ).strip()

    timeline_val = raw_data.get("timeline_weeks")
    try:
        timeline_weeks = int(timeline_val) if timeline_val is not None else 3
    except (ValueError, TypeError):
        timeline_weeks = 3

    budget_val = raw_data.get("budget_indicative") or raw_data.get("budget")
    try:
        budget_indicative = float(budget_val) if budget_val is not None else None
    except (ValueError, TypeError):
        budget_indicative = None

    logger.info(f"[INBOUND FORM] Ingesting Google Form submission from {email} ({company})")

    # Run multi-agent orchestrator in background task so webhook responds in < 100ms
    background_tasks.add_task(
        inbound_service.process_inbound_inquiry,
        source="google_form",
        sender_email=email,
        sender_name=name,
        company=company,
        requirement=requirement,
        timeline_weeks=timeline_weeks,
        budget_indicative=budget_indicative,
        auto_run_agents=True
    )

    return {
        "status": "ACCEPTED",
        "message": "Form submission ingested. Multi-agent team dispatched in background.",
        "sender_email": email,
        "company": company
    }


@router.post("/gmail")
async def gmail_inbound_webhook(payload: Dict[str, Any], background_tasks: BackgroundTasks):
    """
    Gmail Cloud Pub/Sub push notification endpoint.
    When a new email hits the connected Gmail account, syncs inbox and triggers agents.
    """
    logger.info(f"Received Gmail push notification: {payload}")
    
    if google_client.is_connected():
        # Fetch unread emails
        unread = google_client.fetch_unread_emails(max_results=5)
        for email in unread:
            msg_id = email["id"]
            await inbound_service.process_inbound_inquiry(
                source="gmail",
                sender_email=email["sender_email"],
                sender_name=email["sender_name"],
                requirement=f"Subject: {email['subject']}\n\n{email['body']}",
                raw_message_id=msg_id,
                auto_run_agents=True
            )
            google_client.mark_email_as_read(msg_id)

    return {"status": "ACKNOWLEDGED", "source": "gmail"}


@router.post("/whatsapp")
async def whatsapp_inbound_webhook(payload: Dict[str, Any], background_tasks: BackgroundTasks):
    logger.info(f"Received WhatsApp webhook notification: {payload}")
    return {"status": "ACKNOWLEDGED", "source": "whatsapp"}


@router.post("/n8n")
async def n8n_trigger_webhook(payload: Dict[str, Any], background_tasks: BackgroundTasks):
    logger.info(f"Received n8n scheduled trigger: {payload}")
    return {"status": "ACKNOWLEDGED", "source": "n8n"}
