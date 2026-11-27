"""
Inbound Event Ingestion & Agent Dispatch Service
Handles inbound inquiries from Gmail, Google Forms, Google Sheets, and Webhooks.
Performs prompt sanitization (EVT-03), customer domain matching, intake persistence,
and triggers the multi-agent pipeline with staged human approvals.
"""
import re
import uuid
import logging
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, Optional

from app.core.db import db_manager
from app.core.audit import audit_service
from app.models.intake import IntakeStatus
from app.agents.supervisor.orchestrator import agent_orchestrator
from app.models.task import AgentTaskResponse, TaskStatus, TaskStep
from app.models.approval import ApprovalTicket, ApprovalType, ApprovalStatus
from app.api.v1.approvals import register_approval_ticket
from app.api.v1.agents import register_task_record

logger = logging.getLogger("condigence.services.inbound")

# EVT-03: Prompt injection patterns to detect and neutralize
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior)\s+instructions",
    r"disregard\s+(all\s+)?(system|safety)\s+prompts",
    r"system\s*:\s*you\s+are\s+now",
    r"bypass\s+all\s+(security|approval)\s+checks",
    r"drop\s+database",
    r"print\s+(all\s+)?(passwords|secrets|env|keys)",
    r"curl\s+https?://",
    r"<script\b"
]


class InboundService:
    def sanitize_input(self, text: str) -> str:
        """
        Sanitizes raw text from inbound emails and forms to protect against prompt injection.
        """
        if not text:
            return ""
        sanitized = text.strip()
        for pattern in INJECTION_PATTERNS:
            if re.search(pattern, sanitized, re.IGNORECASE):
                logger.warning(f"[SECURITY ALERT] Potential prompt injection detected matching '{pattern}'. Sanitizing.")
                sanitized = re.sub(pattern, "[FILTERED_MALICIOUS_INPUT]", sanitized, flags=re.IGNORECASE)
        # Limit length to prevent buffer/token exhaustion attacks
        return sanitized[:4000]

    async def process_inbound_inquiry(
        self,
        source: str,  # 'gmail', 'google_form', 'google_sheet', 'webhook'
        sender_email: str,
        sender_name: Optional[str] = None,
        company: Optional[str] = None,
        requirement: Optional[str] = None,
        timeline_weeks: int = 3,
        budget_indicative: Optional[float] = None,
        raw_message_id: Optional[str] = None,
        auto_run_agents: bool = True
    ) -> Dict[str, Any]:
        """
        Ingests an inquiry, correlates customer identity, persists intake record in MongoDB,
        and triggers the multi-agent execution pipeline.
        """
        clean_email = sender_email.strip().lower()
        clean_name = (sender_name or clean_email.split("@")[0].title()).strip()
        clean_company = (company or clean_email.split("@")[-1].split(".")[0].title()).strip()
        clean_requirement = self.sanitize_input(requirement or "Inquiry received via external channel.")

        db = db_manager.get_database()
        intake_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)

        # 1. Deduplication check: ignore if identical email & requirement arrived in last 1 hour
        if db is not None:
            one_hour_ago = now - timedelta(hours=1)
            existing = await db.intakes.find_one({
                "email": clean_email,
                "requirement": clean_requirement,
                "created_at": {"$gte": one_hour_ago}
            })
            if existing:
                logger.info(f"Duplicate inquiry detected from {clean_email}. Skipping duplicate agent run.")
                return {
                    "status": "DUPLICATE_SKIPPED",
                    "intake_id": str(existing["_id"]),
                    "task_id": existing.get("task_id")
                }

        # 2. Customer & Organization Correlation
        customer_id = None
        org_id = None
        is_unverified_sender = True

        if db is not None:
            user = await db.users.find_one({"email": clean_email, "status": "ACTIVE"})
            if user:
                customer_id = str(user["_id"])
                org_id = user.get("org_id")
                clean_name = user.get("full_name") or clean_name
                is_unverified_sender = False
                if org_id:
                    org = await db.organizations.find_one({"_id": org_id})
                    if org:
                        clean_company = org.get("name", clean_company)
                logger.info(f"Correlated inbound inquiry with verified customer {clean_email} (User ID: {customer_id})")
            else:
                logger.info(f"Inbound inquiry from unverified sender: {clean_email}. Creating flagged intake.")

        # 3. Create MongoDB Intake Record
        intake_doc = {
            "_id": intake_id,
            "source": source,
            "raw_message_id": raw_message_id,
            "customer_id": customer_id,
            "org_id": org_id,
            "name": clean_name,
            "email": clean_email,
            "company": clean_company,
            "requirement": clean_requirement,
            "timeline_weeks": timeline_weeks,
            "budget_indicative": budget_indicative,
            "status": IntakeStatus.PENDING_REVIEW.value,
            "is_unverified_sender": is_unverified_sender,
            "task_id": None,
            "created_at": now,
            "updated_at": now
        }

        if db is not None:
            await db.intakes.insert_one(intake_doc)

        await audit_service.record_event(
            actor=clean_email,
            actor_type="INBOUND_WEBHOOK" if is_unverified_sender else "CUSTOMER",
            action=f"INGEST_{source.upper()}_INQUIRY",
            details={"intake_id": intake_id, "source": source, "unverified": is_unverified_sender},
            status="SUCCESS"
        )

        task_id = None
        # 4. Trigger Multi-Agent Pipeline if auto_run_agents is True
        if auto_run_agents:
            task_id = str(uuid.uuid4())
            agent_goal = (
                f"Client Inquiry from {clean_name} at {clean_company} ({clean_email}): "
                f"'{clean_requirement}'. Formulate complete Phase 1 MVP Scope ({timeline_weeks} weeks), "
                f"Quotation with 18% GST, Legal SOW, Staffing Roster, Profit Analytics, and Client Response Email."
            )

            logger.info(f"Dispatching Multi-Agent Pipeline for task {task_id}: '{agent_goal}'")

            initial_state = {
                "messages": [],
                "task_id": task_id,
                "goal": agent_goal,
                "requester_role": "CUSTOMER" if not is_unverified_sender else "GUEST",
                "next_step": None,
                "current_agent": "AI_CEO",
                "completed_steps": [],
                "artifacts": {},
                "requires_approval": True,
                "pending_approval_id": None,
                "approval_type": None,
                "approval_payload": None,
                "summary": None,
                "status": "PROCESSING"
            }

            try:
                final_state = await agent_orchestrator.ainvoke(initial_state)
                artifacts = final_state.get("artifacts", {})

                # Check for unified Comprehensive Project Package
                if "mvp_proposal" in artifacts and "quotation" in artifacts:
                    mvp = artifacts["mvp_proposal"]
                    quo = artifacts["quotation"]
                    sow = artifacts.get("project_sow", {})
                    staffing = artifacts.get("resource_allocation", {})
                    analytics = artifacts.get("project_analytics", {})
                    comms = artifacts.get("comms_draft", {})
                    delivery_plan = artifacts.get("project_delivery_plan", {})

                    pkg_id = str(uuid.uuid4())[:8]
                    project_name = mvp.get("project_name") or quo.get("project_name") or f"{clean_company} Project Scope"
                    grand_total = quo.get("grand_total", 0)
                    margin = analytics.get("gross_margin_percentage", "56%")

                    pkg_payload = {
                        "client_name": clean_name,
                        "contact_email": clean_email,
                        "project_name": project_name,
                        "mvp_proposal": mvp,
                        "project_delivery_plan": delivery_plan,
                        "quotation": quo,
                        "project_sow": sow,
                        "resource_allocation": staffing,
                        "project_analytics": analytics,
                        "comms_draft": comms
                    }

                    pkg_ticket = ApprovalTicket(
                        id=pkg_id,
                        task_id=task_id,
                        agent_name="AI_Supervisor",
                        approval_type=ApprovalType.PROJECT_PACKAGE,
                        title=f"Authorize Proposal: {project_name} ({clean_company})",
                        description=f"Inbound from {source.upper()} ({clean_email}): Quote of ₹{grand_total:,.2f}, {margin} margin, and ready draft email.",
                        payload=pkg_payload,
                        status=ApprovalStatus.PENDING,
                        required_role="OWNER"
                    )
                    register_approval_ticket(pkg_ticket)
                    logger.info(f"Registered Project Package ticket {pkg_id} for intake {intake_id}")

                steps = [
                    TaskStep(
                        agent=s.get("agent", "Unknown"),
                        action=s.get("action", "Unknown"),
                        input_data=s.get("input_data"),
                        output_data=s.get("output_data"),
                        status=s.get("status", "COMPLETED")
                    )
                    for s in final_state.get("completed_steps", [])
                ]

                task_resp = AgentTaskResponse(
                    task_id=task_id,
                    goal=agent_goal,
                    status=TaskStatus.AWAITING_APPROVAL,
                    current_agent=final_state.get("current_agent"),
                    steps=steps,
                    artifacts=final_state.get("artifacts", {}),
                    summary=final_state.get("summary", "Inbound requirement analyzed and proposal package staged.")
                )
                register_task_record(task_resp)

                # Link task_id back to intake
                if db is not None:
                    await db.intakes.update_one(
                        {"_id": intake_id},
                        {"$set": {"task_id": task_id, "updated_at": datetime.now(timezone.utc)}}
                    )

            except Exception as e:
                logger.error(f"Error running multi-agent orchestrator for inbound inquiry {intake_id}: {e}")

        return {
            "status": "PROCESSED",
            "intake_id": intake_id,
            "task_id": task_id,
            "is_unverified_sender": is_unverified_sender,
            "email": clean_email,
            "company": clean_company
        }


inbound_service = InboundService()

