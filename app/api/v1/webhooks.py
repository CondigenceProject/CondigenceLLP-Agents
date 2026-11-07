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
    email: EmailStr
    company: Optional[str] = "Client Organization"
    requirement: str
    timeline_weeks: Optional[int] = 3
    budget_indicative: Optional[float] = None
    phone: Optional[str] = None


@router.post("/form")
@router.post("/google-form")
async def handle_google_form_submission(payload: GoogleFormPayload, background_tasks: BackgroundTasks):
    """
    Direct real-time webhook for Google Forms and Google Sheets.
    Triggers automatically whenever an enterprise lead or client fills out the intake form.
    Immediately dispatches all 6 AI agents to formulate the Phase 1 proposal, quote, SOW, and staffing.
    """
    logger.info(f"[INBOUND FORM] Received Google Form submission from {payload.email} ({payload.company})")

    # Process in background task or synchronously
    result = await inbound_service.process_inbound_inquiry(
        source="google_form",
        sender_email=payload.email,
        sender_name=payload.name,
        company=payload.company,
        requirement=payload.requirement,
        timeline_weeks=payload.timeline_weeks or 3,
        budget_indicative=payload.budget_indicative,
        auto_run_agents=True
    )

    return {
        "status": "ACCEPTED",
        "message": "Form submission ingested. Multi-agent team has initiated proposal formulation.",
        "intake_id": result.get("intake_id"),
        "task_id": result.get("task_id")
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
