import logging
import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from app.models.task import AgentTaskRequest, AgentTaskResponse, TaskStatus, TaskStep
from app.models.approval import ApprovalTicket, ApprovalType, ApprovalStatus
from app.agents.supervisor.orchestrator import agent_orchestrator
from app.api.v1.approvals import register_approval_ticket
from app.core.security import require_admin_or_owner

logger = logging.getLogger("condigence.api.agents")

router = APIRouter(prefix="/agents", tags=["Agent Execution"])

# In-memory tasks store
_TASKS_DB = {}


@router.post("/run", response_model=AgentTaskResponse)
async def run_agent_task(
    req: AgentTaskRequest,
    current_user: dict = Depends(require_admin_or_owner)
):
    task_id = str(uuid.uuid4())
    logger.info(f"Triggering multi-agent execution for task {task_id}: '{req.goal}'")

    initial_state = {
        "messages": [],
        "task_id": task_id,
        "goal": req.goal,
        "requester_role": req.requester_role,
        "next_step": None,
        "current_agent": "AI_CEO",
        "completed_steps": [],
        "artifacts": {},
        "requires_approval": False,
        "pending_approval_id": None,
        "approval_type": None,
        "approval_payload": None,
        "summary": None,
        "status": "PROCESSING"
    }

    try:
        final_state = await agent_orchestrator.ainvoke(initial_state)
    except Exception as e:
        logger.error(f"Execution error in LangGraph: {e}")
        raise HTTPException(status_code=500, detail=f"Agent execution error: {str(e)}")

    # Stage approvals for all generated sensitive artifacts
    artifacts = final_state.get("artifacts", {})

    # Check for unified Comprehensive Project Package (MVP + Quotation + SOW + Staffing + Analytics)
    if "mvp_proposal" in artifacts and "quotation" in artifacts:
        mvp = artifacts["mvp_proposal"]
        quo = artifacts["quotation"]
        sow = artifacts.get("project_sow", {})
        staffing = artifacts.get("resource_allocation", {})
        analytics = artifacts.get("project_analytics", {})
        comms = artifacts.get("comms_draft", {})

        pkg_id = str(uuid.uuid4())[:8]
        client_name = mvp.get("client_name") or quo.get("client_name") or "Valued Client"
        project_name = mvp.get("project_name") or quo.get("project_name") or "AI Solution"
        grand_total = quo.get("grand_total", 0)
        margin = analytics.get("gross_margin_percentage", "56%")

        pkg_payload = {
            "client_name": client_name,
            "project_name": project_name,
            "mvp_proposal": mvp,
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
            title=f"Authorize Project Package: {project_name} ({client_name})",
            description=f"Full proposal package: ₹{grand_total:,.2f} quote, {margin} margin, SOW terms, and staffing readiness.",
            payload=pkg_payload,
            status=ApprovalStatus.PENDING,
            required_role="OWNER"
        )
        register_approval_ticket(pkg_ticket)

    else:
        # Individual ticket fallbacks for single-agent tasks
        if "mvp_proposal" in artifacts:
            mvp = artifacts["mvp_proposal"]
            mvp_id = final_state.get("pending_approval_id") or str(uuid.uuid4())[:8]
            ticket = ApprovalTicket(
                id=mvp_id,
                task_id=task_id,
                agent_name="CommsAgent",
                approval_type=ApprovalType.MVP_PROPOSAL,
                title=f"Review MVP Proposal: {mvp.get('project_name', 'Client MVP')}",
                description=f"Phase 1 MVP Scope ({mvp.get('timeline_weeks', 3)} wks) formulated for {mvp.get('client_name', 'Client')}.",
                payload=mvp,
                status=ApprovalStatus.PENDING,
                required_role="OWNER"
            )
            register_approval_ticket(ticket)
        elif "comms_draft" in artifacts:
            comms = artifacts["comms_draft"]
            comms_id = final_state.get("pending_approval_id") or str(uuid.uuid4())[:8]
            ticket = ApprovalTicket(
                id=comms_id,
                task_id=task_id,
                agent_name="CommsAgent",
                approval_type=ApprovalType.CLIENT_EMAIL,
                title=f"Approve Email: {comms.get('subject', 'Client Communication')[:45]}",
                description=f"Email drafted to {comms.get('recipient', 'client@example.com')}.",
                payload=comms,
                status=ApprovalStatus.PENDING,
                required_role="OWNER"
            )
            register_approval_ticket(ticket)

        if "quotation" in artifacts:
            quo = artifacts["quotation"]
            quo_id = str(uuid.uuid4())[:8]
            ticket = ApprovalTicket(
                id=quo_id,
                task_id=task_id,
                agent_name="FinanceAgent",
                approval_type=ApprovalType.QUOTATION,
                title=f"Authorize Quotation: {quo.get('project_name', 'Client Quotation')}",
                description=f"Commercial quote of INR {quo.get('grand_total', 0):,.2f} (incl. 18% GST) prepared for {quo.get('client_name')}.",
                payload=quo,
                status=ApprovalStatus.PENDING,
                required_role="OWNER"
            )
            register_approval_ticket(ticket)
        elif "invoice_draft" in artifacts:
            inv = artifacts["invoice_draft"]
            inv_id = str(uuid.uuid4())[:8]
            ticket = ApprovalTicket(
                id=inv_id,
                task_id=task_id,
                agent_name="FinanceAgent",
                approval_type=ApprovalType.INVOICE,
                title=f"Authorize Invoice {inv.get('invoice_number')} for {inv.get('client_name', 'Client')}",
                description=f"Draft invoice of {inv.get('currency', 'INR')} {inv.get('total_amount', 0):,.2f} prepared for {inv.get('client_name')}.",
                payload=inv,
                status=ApprovalStatus.PENDING,
                required_role="OWNER"
            )
            register_approval_ticket(ticket)

    # Statutory compliance or standalone SOW
    if "project_sow" in artifacts and "mvp_proposal" not in artifacts:
        sow = artifacts["project_sow"]
        sow_id = str(uuid.uuid4())[:8]
        ticket = ApprovalTicket(
            id=sow_id,
            task_id=task_id,
            agent_name="ComplianceAgent",
            approval_type=ApprovalType.PROJECT_SOW,
            title=f"Sign-off Statement of Work: {sow.get('sow_number', 'SOW')}",
            description=f"SOW contract and IP clauses for {sow.get('client_name', 'Client')}.",
            payload=sow,
            status=ApprovalStatus.PENDING,
            required_role="OWNER"
        )
        register_approval_ticket(ticket)
    elif "compliance_filing" in artifacts and "project_sow" not in artifacts:
        comp = artifacts["compliance_filing"]
        comp_id = str(uuid.uuid4())[:8]
        ticket = ApprovalTicket(
            id=comp_id,
            task_id=task_id,
            agent_name="ComplianceAgent",
            approval_type=ApprovalType.COMPLIANCE_FILING,
            title=f"Sign-off on Statutory Filing: {comp.get('form', 'Compliance Form')}",
            description=f"Statutory filing for {comp.get('statutory_body', 'MCA/ROC')}.",
            payload=comp,
            status=ApprovalStatus.PENDING,
            required_role="OWNER"
        )
        register_approval_ticket(ticket)

    # Payroll
    if "payroll_draft" in artifacts:
        pay = artifacts["payroll_draft"]
        pay_id = str(uuid.uuid4())[:8]
        ticket = ApprovalTicket(
            id=pay_id,
            task_id=task_id,
            agent_name="HRAgent",
            approval_type=ApprovalType.PAYROLL,
            title=f"Disbursement Approval: Payroll {pay.get('month', '')}",
            description=f"Payroll disbursement of INR {pay.get('net_payable', 0):,.2f}.",
            payload=pay,
            status=ApprovalStatus.PENDING,
            required_role="OWNER"
        )
        register_approval_ticket(ticket)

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

    has_approvals = bool(
        "mvp_proposal" in artifacts or
        "quotation" in artifacts or
        "invoice_draft" in artifacts or
        "project_sow" in artifacts or
        "compliance_filing" in artifacts or
        "payroll_draft" in artifacts or
        "comms_draft" in artifacts or
        final_state.get("requires_approval")
    )

    task_status = TaskStatus.AWAITING_APPROVAL if has_approvals else TaskStatus.COMPLETED

    task_resp = AgentTaskResponse(
        task_id=task_id,
        goal=req.goal,
        status=task_status,
        current_agent=final_state.get("current_agent"),
        steps=steps,
        artifacts=final_state.get("artifacts", {}),
        summary=final_state.get("summary", "Task processed successfully.")
    )

    _TASKS_DB[task_id] = task_resp
    return task_resp


@router.get("/tasks", response_model=List[AgentTaskResponse])
async def list_tasks(current_user: dict = Depends(require_admin_or_owner)):
    return sorted(_TASKS_DB.values(), key=lambda x: x.created_at, reverse=True)


@router.get("/tasks/{task_id}", response_model=AgentTaskResponse)
async def get_task(
    task_id: str,
    current_user: dict = Depends(require_admin_or_owner)
):
    if task_id not in _TASKS_DB:
        raise HTTPException(status_code=404, detail="Task not found")
    return _TASKS_DB[task_id]
