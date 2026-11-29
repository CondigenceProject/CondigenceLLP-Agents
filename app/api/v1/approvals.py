import logging
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response, HTMLResponse
from app.models.approval import ApprovalTicket, ApprovalActionRequest, ApprovalStatus, ApprovalType
from app.core.security import require_admin_or_owner
from app.core.audit import audit_service
from app.integrations.communication.gmail_client import gmail_client
from app.integrations.communication.whatsapp_client import whatsapp_client
from app.agents.workers.finance_agent import finance_agent
from app.services.pdf_service import generate_proposal_pdf
from app.services.export_service import export_ticket_file, generate_interactive_prototype_html
from app.services.snapshot_service import fetch_url_screenshot_bytes
from app.core.policy import policy_engine
from app.core.db import db_manager

logger = logging.getLogger("condigence.api.approvals")

router = APIRouter(prefix="/approvals", tags=["Human-in-the-Loop Approvals"])

# In-memory store for pending approvals
_APPROVAL_TICKETS: Dict[str, ApprovalTicket] = {}


def register_approval_ticket(ticket: ApprovalTicket):
    _APPROVAL_TICKETS[ticket.id] = ticket
    try:
        import asyncio
        db = db_manager.get_database()
        if db is not None:
            doc = ticket.model_dump()
            doc["_id"] = ticket.id
            try:
                loop = asyncio.get_running_loop()

                async def _persist():
                    try:
                        await db.approvals.replace_one({"_id": ticket.id}, doc, upsert=True)
                    except Exception as inner_e:
                        logger.warning(f"MongoDB background approval persist failed for {ticket.id}: {inner_e}")

                loop.create_task(_persist())
            except RuntimeError:
                pass
    except Exception as e:
        logger.warning(f"Failed to async persist approval ticket {ticket.id} to MongoDB: {e}")


@router.get("", response_model=List[ApprovalTicket])
async def list_approvals(
    status_filter: Optional[ApprovalStatus] = None,
    current_user: dict = Depends(require_admin_or_owner)
):
    db = db_manager.get_database()
    if db is not None:
        try:
            query = {}
            if status_filter:
                query["status"] = status_filter.value if hasattr(status_filter, "value") else str(status_filter)
            cursor = db.approvals.find(query).sort("created_at", -1)
            docs = await cursor.to_list(100)
            if docs:
                db_tickets = []
                for d in docs:
                    d.pop("_id", None)
                    t = ApprovalTicket(**d)
                    _APPROVAL_TICKETS[t.id] = t
                    db_tickets.append(t)
                return db_tickets
        except Exception as e:
            logger.warning(f"Error fetching approvals from MongoDB: {e}")

    tickets = list(_APPROVAL_TICKETS.values())
    if status_filter:
        tickets = [t for t in tickets if t.status == status_filter]
    return sorted(tickets, key=lambda x: x.created_at, reverse=True)


@router.get("/{ticket_id}", response_model=ApprovalTicket)
async def get_approval(
    ticket_id: str,
    current_user: dict = Depends(require_admin_or_owner)
):
    if ticket_id in _APPROVAL_TICKETS:
        return _APPROVAL_TICKETS[ticket_id]

    db = db_manager.get_database()
    if db is not None:
        doc = await db.approvals.find_one({"_id": ticket_id})
        if doc:
            doc.pop("_id", None)
            ticket = ApprovalTicket(**doc)
            _APPROVAL_TICKETS[ticket.id] = ticket
            return ticket

    raise HTTPException(status_code=404, detail="Approval ticket not found")


async def _resolve_ticket_or_404(ticket_id: str) -> ApprovalTicket:
    ticket = _APPROVAL_TICKETS.get(ticket_id)
    if not ticket:
        db = db_manager.get_database()
        if db is not None:
            doc = await db.approvals.find_one({"_id": ticket_id})
            if doc:
                doc.pop("_id", None)
                ticket = ApprovalTicket(**doc)
                _APPROVAL_TICKETS[ticket.id] = ticket
    if not ticket:
        raise HTTPException(status_code=404, detail="Approval ticket not found")
    return ticket


@router.get("/snapshot-url")
async def snapshot_public_url(
    url: str = Query(..., description="Public URL to capture via external HTTP screenshot API"),
    current_user: dict = Depends(require_admin_or_owner),
):
    """
    Captures a visual PNG snapshot of a public webpage via lightweight HTTP API (0 MB Chromium RAM).
    """
    img_bytes = await fetch_url_screenshot_bytes(url)
    if not img_bytes:
        raise HTTPException(status_code=502, detail="Could not capture screenshot from external URL.")
    return Response(
        content=img_bytes,
        media_type="image/png",
        headers={"Content-Disposition": 'inline; filename="web_snapshot.png"'},
    )


@router.get("/{ticket_id}/pdf")
async def download_proposal_pdf(
    ticket_id: str,
    current_user: dict = Depends(require_admin_or_owner)
):
    """
    Generates and streams an official branded Client Proposal & MVP Solution Blueprint PDF.
    """
    ticket = await _resolve_ticket_or_404(ticket_id)
    pdf_bytes = generate_proposal_pdf(ticket.id, ticket.payload or {})
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="Condigence_Proposal_{ticket_id}.pdf"'
        }
    )


@router.get("/{ticket_id}/export")
async def export_ticket_document(
    ticket_id: str,
    fmt: str = Query("pdf", description="Export format: pdf | docx | xlsx | csv | ods | odt | png"),
    current_user: dict = Depends(require_admin_or_owner),
):
    """
    Universal Multi-Format Exporter (PDF, Word DOCX, Excel XLSX, CSV, ODF ODS/ODT, Visual PNG Snapshot).
    """
    ticket = await _resolve_ticket_or_404(ticket_id)
    try:
        file_bytes, mime_type, filename = export_ticket_file(ticket.id, ticket.payload or {}, fmt=fmt)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return Response(
        content=file_bytes,
        media_type=mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{ticket_id}/prototype", response_class=HTMLResponse)
async def view_interactive_prototype(
    ticket_id: str,
    current_user: dict = Depends(require_admin_or_owner),
):
    """
    Serves a standalone, interactive HTML5 MVP Prototype page for live client demos.
    """
    ticket = await _resolve_ticket_or_404(ticket_id)
    html_content = generate_interactive_prototype_html(ticket.id, ticket.payload or {})
    return HTMLResponse(content=html_content)


@router.post("/{ticket_id}/action", response_model=ApprovalTicket)
async def handle_approval_action(
    ticket_id: str,
    action_req: ApprovalActionRequest,
    current_user: dict = Depends(require_admin_or_owner)
):
    ticket = _APPROVAL_TICKETS.get(ticket_id)
    if not ticket:
        db = db_manager.get_database()
        if db is not None:
            doc = await db.approvals.find_one({"_id": ticket_id})
            if doc:
                doc.pop("_id", None)
                ticket = ApprovalTicket(**doc)
                _APPROVAL_TICKETS[ticket.id] = ticket

    if not ticket:
        raise HTTPException(status_code=404, detail="Approval ticket not found")
    action = action_req.action.upper()
    user_id = current_user.get("username", "admin")

    if action in ["APPROVE", "DELEGATE_CEO", "REQUEST_CEO_APPROVAL"]:
        if action_req.modified_payload:
            ticket.payload = action_req.modified_payload

        if action in ["DELEGATE_CEO", "REQUEST_CEO_APPROVAL"]:
            allowed, policy_reason = policy_engine.evaluate_l2_delegation(ticket.approval_type, ticket.payload or {})
            if not allowed:
                ticket.reviewer_notes = policy_reason
                db = db_manager.get_database()
                if db is not None:
                    doc = ticket.model_dump()
                    doc["_id"] = ticket.id
                    await db.approvals.replace_one({"_id": ticket.id}, doc, upsert=True)
                raise HTTPException(status_code=403, detail=policy_reason)
            ticket.resolved_by = f"AI_CEO (Authorized for {user_id})"
            ticket.reviewer_notes = policy_reason
        else:
            ticket.resolved_by = user_id
            ticket.reviewer_notes = action_req.notes

        ticket.status = ApprovalStatus.APPROVED
        ticket.resolved_at = datetime.now(timezone.utc)

        payload = ticket.payload

        # 0. Handling Comprehensive Project Package Approval
        if ticket.approval_type == ApprovalType.PROJECT_PACKAGE or ticket.approval_type == "PROJECT_PACKAGE":
            mvp = payload.get("mvp_proposal", {})
            plan = payload.get("project_delivery_plan", {})
            quo = payload.get("quotation", {})
            sow = payload.get("project_sow", {})
            email_info = mvp.get("draft_email", {})

            recipient = email_info.get("recipient") or payload.get("contact_email") or mvp.get("contact_email") or "client@example.com"
            project_name = payload.get("project_name", "AI System Project")
            grand_total = quo.get("grand_total", 0)

            vision_text = plan.get("executive_vision") or mvp.get("summary", "")
            comprehensive_body = (
                f"Dear {payload.get('client_name', 'Client')},\n\n"
                f"Thank you for connecting with Condigence LLP. We are pleased to deliver the complete Interactive MVP Solution Blueprint, "
                f"System Architecture, and Commercial Package for '{project_name}'.\n\n"
                f"1. EXECUTIVE VISION & MVP SUMMARY ({plan.get('total_sprint_weeks', mvp.get('timeline_weeks', 3))} Weeks Delivery):\n"
                f"{vision_text}\n\n"
            )

            journeys = plan.get("user_journeys", [])
            if journeys:
                comprehensive_body += "2. KEY USER JOURNEYS DESIGNED FOR YOUR PRODUCT:\n"
                for idx, j in enumerate(journeys, 1):
                    comprehensive_body += f"- Flow {idx} ({j.get('scenario')}): {j.get('outcome')}\n"
                comprehensive_body += "\n"

            arch = plan.get("system_architecture", {})
            if arch:
                comprehensive_body += (
                    f"3. SYSTEM ARCHITECTURE STACK:\n"
                    f"- Frontend / Channel: {arch.get('frontend', 'React / Cloud Channel')}\n"
                    f"- Backend & AI Engine: {arch.get('backend', 'FastAPI')} + {arch.get('ai_engine', 'LLM Router')}\n"
                    f"- Database & Security: {arch.get('database', 'MongoDB Atlas')} | {arch.get('security_layer', 'DPDP Act Compliant')}\n\n"
                )

            comprehensive_body += "4. PHASE 1 MVP CORE MODULES (P0):\n"
            for f in mvp.get("p0_features", []):
                comprehensive_body += f"- {f.get('feature')}: {f.get('description')} ({f.get('effort_days')} days)\n"

            comprehensive_body += (
                f"\n5. COMMERCIAL QUOTATION & PAYMENT MILESTONES:\n"
                f"- Total Project Value: INR {grand_total:,.2f} (incl. 18% GST)\n"
                f"- Milestone 1 (40%): Cloud Architecture, Sandbox & Setup\n"
                f"- Milestone 2 (40%): Core AI Engine & Interactive Beta Demo\n"
                f"- Milestone 3 (20%): Security Audit, UAT & Production Go-Live\n\n"
                f"6. CONTRACT TERMS & IP OWNERSHIP ({sow.get('sow_number', 'SOW-2026')}):\n"
                f"- Governing Law: {sow.get('governing_law', 'Laws of India')}\n"
                f"- IP Assignment: {sow.get('ip_assignment', 'Exclusive client assignment upon settlement.')}\n"
                f"- Warranty: {sow.get('warranty_period_days', 30)} days comprehensive bug-fix guarantee\n\n"
                f"NEXT STEP: {plan.get('client_cta', 'Reply Agree to Build or let us know your availability for a kickoff call this week.')}\n\n"
                f"Warm regards,\nCondigence LLP Operations & Architecture Team"
            )

            # Build PDF + Visual Snapshot (+ Excel if collected data exists) to attach automatically in Gmail
            attachments = []
            try:
                attachments.append(export_ticket_file(ticket.id, payload, "pdf"))
                attachments.append(export_ticket_file(ticket.id, payload, "png"))
                if plan.get("live_data_sample", {}).get("sample_records"):
                    attachments.append(export_ticket_file(ticket.id, payload, "xlsx"))
            except Exception as att_e:
                logger.warning(f"Optional export attachment error for {ticket.id}: {att_e}")

            await gmail_client.send_draft_email(
                to_email=recipient,
                subject=f"Official Project Proposal, Scope & Quotation: {project_name} – Condigence LLP",
                body=comprehensive_body,
                attachments=attachments,
            )

            # Sync matching intake in MongoDB Atlas so Client Portal shows released proposal immediately
            db_sync = db_manager.get_database()
            if db_sync is not None and ticket.task_id:
                try:
                    await db_sync.intakes.update_many(
                        {"task_id": ticket.task_id},
                        {"$set": {"status": "APPROVED", "updated_at": datetime.now(timezone.utc)}}
                    )
                except Exception as sync_e:
                    logger.warning(f"Intake sync error on approval {ticket.id}: {sync_e}")

        # 1. Handling MVP Proposal Approval (Gate 1 -> Gate 2 Transition)
        elif ticket.approval_type == ApprovalType.MVP_PROPOSAL or ticket.approval_type == "MVP_PROPOSAL":
            email_info = payload.get("draft_email", {})
            recipient = email_info.get("recipient") or payload.get("contact_email") or "client@example.com"
            subject = email_info.get("subject", f"MVP Proposal: {payload.get('project_name', 'Client Project')}")
            body = email_info.get("body", "")

            await gmail_client.send_draft_email(
                to_email=recipient,
                subject=subject,
                body=body
            )

            # Option A Handoff: Trigger FinanceAgent to prepare market-standard quotation based on approved MVP
            finance_state = {
                "goal": f"Prepare market-standard quotation for approved MVP: {payload.get('project_name', 'Client Project')}",
                "task_id": ticket.task_id,
                "requester_role": "OWNER",
                "completed_steps": [],
                "artifacts": {"mvp_proposal": payload},
                "requires_approval": True,
                "messages": []
            }

            try:
                finance_res = await finance_agent.execute(finance_state)
                quote_artifact = finance_res.get("artifacts", {}).get("quotation")
                if quote_artifact:
                    quote_ticket_id = finance_res.get("pending_approval_id") or str(uuid.uuid4())[:8]
                    quote_ticket = ApprovalTicket(
                        id=quote_ticket_id,
                        task_id=ticket.task_id,
                        agent_name="FinanceAgent",
                        approval_type=ApprovalType.QUOTATION,
                        title=f"Authorize Quotation: {quote_artifact.get('project_name', 'Client Quotation')}",
                        description=f"Market-standard commercial quotation of INR {quote_artifact.get('grand_total', 0):,.2f} (incl. 18% GST).",
                        payload=quote_artifact,
                        status=ApprovalStatus.PENDING,
                        required_role="OWNER"
                    )
                    register_approval_ticket(quote_ticket)
                    logger.info(f"Generated Gate 2 Quotation Ticket {quote_ticket_id} for task {ticket.task_id}")
            except Exception as e:
                logger.error(f"Error executing FinanceAgent after MVP approval: {e}")

        # 2. Handling Commercial Quotation Approval
        elif ticket.approval_type == ApprovalType.QUOTATION or ticket.approval_type == "QUOTATION":
            recipient = payload.get("contact_email") or "client@example.com"
            project_name = payload.get("project_name", "AI System MVP")
            grand_total = payload.get("grand_total", 0)
            currency = payload.get("currency", "INR")
            
            quote_email_body = (
                f"Dear {payload.get('client_name', 'Client')},\n\n"
                f"We are pleased to provide the official commercial quotation for {project_name}.\n\n"
                f"Quotation Summary:\n"
                f"- Project: {project_name}\n"
                f"- Total Cost: {currency} {grand_total:,.2f} (incl. 18% GST)\n"
                f"- Payment Milestones: {payload.get('payment_terms', '40% Kickoff, 40% Beta Demo, 20% Final Sign-off')}\n"
                f"- Quotation Validity: {payload.get('validity_days', 30)} days\n\n"
                f"Please find the itemized rate card and milestone schedule attached.\n\n"
                f"Best regards,\nCondigence LLP Commercial & Finance Operations"
            )

            await gmail_client.send_draft_email(
                to_email=recipient,
                subject=f"Commercial Quotation & Milestone Schedule: {project_name}",
                body=quote_email_body
            )

        # 3. Standard Email Approval
        elif ticket.approval_type == ApprovalType.CLIENT_EMAIL or ticket.approval_type == "CLIENT_EMAIL":
            await gmail_client.send_draft_email(
                to_email=payload.get("recipient", "client@example.com"),
                subject=payload.get("subject", "Update from Condigence LLP"),
                body=payload.get("body", "")
            )

        # 4. Standard WhatsApp Approval
        elif ticket.approval_type == ApprovalType.WHATSAPP_MESSAGE or ticket.approval_type == "WHATSAPP_MESSAGE":
            await whatsapp_client.send_message(
                phone_number=payload.get("phone", "+910000000000"),
                message=payload.get("message", "")
            )

        await audit_service.log_event(
            actor_id=user_id,
            actor_type="HUMAN",
            action="APPROVE_TICKET",
            details={"ticket_id": ticket_id, "type": str(ticket.approval_type), "payload": ticket.payload}
        )

    elif action == "REJECT":
        ticket.status = ApprovalStatus.REJECTED
        ticket.resolved_at = datetime.now(timezone.utc)
        ticket.resolved_by = user_id
        ticket.reviewer_notes = action_req.notes

        await audit_service.log_event(
            actor_id=user_id,
            actor_type="HUMAN",
            action="REJECT_TICKET",
            details={"ticket_id": ticket_id, "notes": action_req.notes}
        )

    elif action == "MODIFY":
        ticket.status = ApprovalStatus.MODIFIED
        if action_req.modified_payload:
            ticket.payload = action_req.modified_payload
        ticket.resolved_at = datetime.now(timezone.utc)
        ticket.resolved_by = user_id
        ticket.reviewer_notes = action_req.notes

        await audit_service.log_event(
            actor_id=user_id,
            actor_type="HUMAN",
            action="MODIFY_TICKET",
            details={"ticket_id": ticket_id, "modified_payload": action_req.modified_payload}
        )

    else:
        raise HTTPException(status_code=400, detail="Invalid action. Use APPROVE, REJECT, MODIFY, or DELEGATE_CEO.")

    db = db_manager.get_database()
    if db is not None:
        try:
            doc = ticket.model_dump()
            doc["_id"] = ticket.id
            await db.approvals.replace_one({"_id": ticket.id}, doc, upsert=True)
        except Exception as e:
            logger.warning(f"Error persisting updated approval ticket {ticket_id} to MongoDB: {e}")

    return ticket
