"""
Google Workspace Connector Endpoints
Manages OAuth2 authorization, connection status, manual/scheduled Gmail syncing,
and Google Sheets ingestion.
"""
import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from pydantic import BaseModel

from app.integrations.google.google_client import google_client
from app.services.inbound_service import inbound_service
from app.core.security import require_admin_or_owner
from app.config import settings

logger = logging.getLogger("condigence.api.connectors.google")

router = APIRouter(prefix="/connectors/google", tags=["Google Workspace Connector"])


class SheetSyncRequest(BaseModel):
    spreadsheet_id: Optional[str] = None
    range_name: Optional[str] = "Form Responses 1!A2:Z"


@router.get("/status")
async def get_google_status(current_user: dict = Depends(require_admin_or_owner)):
    """
    Returns the live status of the Google Workspace (Gmail + Sheets) connector.
    """
    return google_client.get_status()


@router.get("/auth-url")
async def get_google_auth_url(
    redirect_uri: Optional[str] = None,
    current_user: dict = Depends(require_admin_or_owner)
):
    """
    Generates a Google OAuth 2.0 authorization URL for connecting Gmail and Google Sheets.
    """
    try:
        data = google_client.get_auth_url(redirect_uri=redirect_uri)
        return data
    except Exception as e:
        logger.error(f"Error generating Google Auth URL: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/callback")
async def google_oauth_callback(
    code: str = Query(..., description="Authorization code from Google OAuth"),
    state: Optional[str] = Query(None),
    redirect_uri: Optional[str] = None
):
    """
    OAuth2 callback endpoint. Receives code from Google, exchanges for tokens,
    and saves to config/google_token.json.
    """
    try:
        result = google_client.exchange_code(code=code, redirect_uri=redirect_uri)
        return {
            "status": "SUCCESS",
            "message": "Google Workspace connected successfully!",
            "account_email": result.get("email"),
            "next_steps": "You can now sync unread emails or submit Google Forms to trigger the AI agents."
        }
    except Exception as e:
        logger.error(f"Failed to complete Google OAuth exchange: {e}")
        raise HTTPException(status_code=400, detail=f"Failed to authenticate Google credentials: {str(e)}")


@router.post("/sync-gmail")
async def sync_gmail_inbox(
    background_tasks: BackgroundTasks,
    max_emails: int = 5,
    current_user: dict = Depends(require_admin_or_owner)
):
    """
    Checks the connected Gmail inbox for unread inquiry emails, parses requirements,
    creates intakes, dispatches the multi-agent pipeline, and marks processed emails as read.
    """
    if not google_client.is_connected():
        raise HTTPException(
            status_code=400,
            detail="Google account not connected. Please authorize via /api/v1/connectors/google/auth-url first."
        )

    unread_emails = google_client.fetch_unread_emails(max_results=max_emails)
    if not unread_emails:
        return {"status": "OK", "message": "No unread emails found in Gmail inbox.", "processed": 0}

    processed_items = []
    for email in unread_emails:
        msg_id = email["id"]
        sender_email = email["sender_email"]
        sender_name = email["sender_name"]
        subject = email["subject"]
        body = email["body"] or email["snippet"]

        # Run inbound pipeline
        intake_res = await inbound_service.process_inbound_inquiry(
            source="gmail",
            sender_email=sender_email,
            sender_name=sender_name,
            requirement=f"Subject: {subject}\n\n{body}",
            raw_message_id=msg_id,
            auto_run_agents=True
        )

        # Mark as read in Gmail to prevent duplicate triggers
        google_client.mark_email_as_read(msg_id)

        processed_items.append({
            "email_id": msg_id,
            "sender": sender_email,
            "subject": subject,
            "intake_id": intake_res.get("intake_id"),
            "task_id": intake_res.get("task_id")
        })

    return {
        "status": "SUCCESS",
        "processed_count": len(processed_items),
        "items": processed_items
    }


@router.post("/sync-sheets")
async def sync_google_sheets(
    req: SheetSyncRequest,
    current_user: dict = Depends(require_admin_or_owner)
):
    """
    Reads form responses from a Google Sheet (linked to a Google Form),
    ingests each submission as an Intake, and launches the multi-agent pipeline.
    """
    sheet_id = req.spreadsheet_id or settings.GOOGLE_SHEET_ID
    if not sheet_id:
        raise HTTPException(
            status_code=400,
            detail="Spreadsheet ID required. Provide spreadsheet_id in body or set GOOGLE_SHEET_ID in .env."
        )

    if not google_client.is_connected():
        raise HTTPException(
            status_code=400,
            detail="Google account not connected. Please authorize via /api/v1/connectors/google/auth-url first."
        )

    range_name = req.range_name or "A2:Z"
    rows = google_client.fetch_sheet_rows(spreadsheet_id=sheet_id, range_name=range_name)
    if not rows:
        return {"status": "OK", "message": "No rows found in sheet.", "processed": 0}

    processed = []
    for idx, row in enumerate(rows):
        # Expected Google Form standard columns:
        # [0]: Timestamp, [1]: Full Name, [2]: Email, [3]: Company, [4]: Requirement, [5]: Timeline Weeks, [6]: Budget
        if len(row) < 3:
            continue

        timestamp = row[0] if len(row) > 0 else ""
        name = row[1] if len(row) > 1 else ""
        email = row[2] if len(row) > 2 else ""
        company = row[3] if len(row) > 3 else ""
        requirement = row[4] if len(row) > 4 else ""
        timeline = 3
        if len(row) > 5 and str(row[5]).isdigit():
            timeline = int(row[5])
        budget = None
        if len(row) > 6:
            try:
                budget = float(re.sub(r"[^\d.]", "", str(row[6])))
            except Exception:
                pass

        if not email or "@" not in email:
            continue

        res = await inbound_service.process_inbound_inquiry(
            source="google_sheet",
            sender_email=email,
            sender_name=name,
            company=company,
            requirement=requirement or f"Form submission on {timestamp}",
            timeline_weeks=timeline,
            budget_indicative=budget,
            raw_message_id=f"sheet_{sheet_id}_row_{idx}",
            auto_run_agents=True
        )
        processed.append(res)

    return {
        "status": "SUCCESS",
        "processed_count": len(processed),
        "details": processed
    }


@router.post("/disconnect")
async def disconnect_google(current_user: dict = Depends(require_admin_or_owner)):
    """
    Disconnects the Google Workspace integration by deleting local OAuth tokens.
    """
    google_client.disconnect()
    return {"status": "SUCCESS", "message": "Google account disconnected."}

