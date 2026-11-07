import json
import logging
import uuid
from typing import Any, Dict
from langchain_core.messages import SystemMessage, HumanMessage
from app.agents.state import AgentState
from app.agents.workers.base import BaseWorkerAgent
from app.core.llm import get_llm
from app.core.json_util import extract_json_from_llm

logger = logging.getLogger("condigence.workers.hr")

HR_STAFFING_SYSTEM_PROMPT = """You are the Talent & Resource Operations Specialist (HRAgent) of Condigence LLP.
Your job is to analyze approved MVP scope and quotation role allocations to assign engineering team members, verify developer bandwidth, and ensure sprint capacity.

Instructions:
1. Extract project_name and timeline_weeks from the MVP or quotation data.
2. Review the requested roles and hours:
   - Senior AI & Backend Architect
   - Fullstack Integration Engineer
   - UI/UX & Solution Designer
   - QA, DevOps & Security Engineer
3. Allocate team members and verify capacity:
   - "staffing_roster": list of assigned team members with role, engineer_name, assigned_hours, availability ("CONFIRMED" | "RESERVED")
   - "total_allocated_hours": sum of assigned hours
   - "capacity_risk": "LOW" | "BALANCED" | "HIGH_LOAD"
   - "resource_readiness": "TEAM_LOCKED_FOR_KICKOFF"
   - "summary": concise staffing summary

Respond ONLY in valid JSON matching this structure:
{
  "project_name": "...",
  "timeline_weeks": 3,
  "staffing_roster": [
    {"role": "Senior AI & Backend Architect", "engineer_name": "Aarav Sharma (Lead)", "assigned_hours": 48, "availability": "CONFIRMED"},
    {"role": "Fullstack Integration Engineer", "engineer_name": "Rohan Verma (Senior)", "assigned_hours": 36, "availability": "CONFIRMED"},
    {"role": "UI/UX & Solution Designer", "engineer_name": "Priya Nair (Design Lead)", "assigned_hours": 18, "availability": "CONFIRMED"},
    {"role": "QA, DevOps & Security Engineer", "engineer_name": "Vikram Patel (DevOps)", "assigned_hours": 18, "availability": "CONFIRMED"}
  ],
  "total_allocated_hours": 120,
  "capacity_risk": "LOW",
  "resource_readiness": "TEAM_LOCKED_FOR_KICKOFF",
  "summary": "Internal engineering team fully assigned with zero capacity conflict."
}
"""

HR_PAYROLL_SYSTEM_PROMPT = """You are the Human Resources & Payroll Specialist Agent (HRAgent) of Condigence LLP.
Your job is to process employee management requests, calculate payroll disbursements, manage leave requests, and onboarding.
Output valid JSON:
{
  "month": "Month and Year e.g. August 2026",
  "employee_count": 8,
  "total_gross_disbursement": 480000.0,
  "statutory_deductions_tds": 24000.0,
  "net_payable": 456000.0,
  "department_breakdown": {"Engineering": "3 members", "Operations": "3 members", "Design": "2 members"},
  "summary": "Short HR summary of the payroll or employee action"
}
"""


class HRAgent(BaseWorkerAgent):
    def __init__(self):
        super().__init__(
            name="HRAgent",
            description="Manages developer staffing, team capacity allocation for projects, employee leave, and payroll."
        )

    async def execute(self, state: AgentState) -> Dict[str, Any]:
        goal = state.get("goal", "")
        artifacts = state.get("artifacts", {})
        logger.info(f"HRAgent processing request for: '{goal}'")

        mvp_proposal = artifacts.get("mvp_proposal")
        quotation = artifacts.get("quotation")
        goal_lower = goal.lower()

        is_payroll = any(k in goal_lower for k in ["payroll", "salary", "disbursement", "leave balance", "tds deduction"])
        is_project_staffing = bool(mvp_proposal) or bool(quotation) or any(k in goal_lower for k in [
            "staffing", "resource", "developer", "team allocation", "bandwidth", "capacity", "client", "lead"
        ])

        if is_project_staffing and not is_payroll:
            return await self._handle_project_staffing(goal, artifacts, mvp_proposal, quotation)
        else:
            return await self._handle_payroll(goal, artifacts)

    async def _handle_project_staffing(
        self,
        goal: str,
        artifacts: Dict[str, Any],
        mvp_proposal: Dict[str, Any] = None,
        quotation: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        mvp = mvp_proposal or {}
        quo = quotation or {}

        project_name = mvp.get("project_name") or quo.get("project_name") or "AI Project"
        timeline_weeks = int(mvp.get("timeline_weeks") or quo.get("timeline_weeks") or 3)

        line_items = quo.get("line_items", [])
        if line_items:
            roster = [
                {
                    "role": item.get("role", "Developer"),
                    "engineer_name": f"Engineer ({item.get('role', 'Specialist').split()[0]})",
                    "assigned_hours": item.get("hours", 20),
                    "availability": "CONFIRMED"
                }
                for item in line_items
            ]
            total_hours = sum(item.get("hours", 0) for item in line_items)
        else:
            roster = [
                {"role": "Senior AI & Backend Architect", "engineer_name": "Aarav Sharma (Lead)", "assigned_hours": 48, "availability": "CONFIRMED"},
                {"role": "Fullstack Integration Engineer", "engineer_name": "Rohan Verma (Senior)", "assigned_hours": 36, "availability": "CONFIRMED"},
                {"role": "UI/UX & Solution Designer", "engineer_name": "Priya Nair (Design Lead)", "assigned_hours": 18, "availability": "CONFIRMED"},
                {"role": "QA, DevOps & Security Engineer", "engineer_name": "Vikram Patel (DevOps)", "assigned_hours": 18, "availability": "CONFIRMED"}
            ]
            total_hours = 120

        staffing_data = {
            "project_name": project_name,
            "timeline_weeks": timeline_weeks,
            "staffing_roster": roster,
            "total_allocated_hours": total_hours,
            "capacity_risk": "LOW",
            "resource_readiness": "TEAM_LOCKED_FOR_KICKOFF",
            "summary": f"All {len(roster)} engineering roles allocated for {timeline_weeks}-week sprint. Zero capacity bottleneck."
        }

        try:
            llm = get_llm(temperature=0.1)
            if llm:
                prompt_text = (
                    f"Directive: {goal}\n"
                    f"MVP Data: {json.dumps(mvp)}\n"
                    f"Quotation Roles: {json.dumps(quo.get('line_items', []))}\n"
                    f"Baseline Staffing: {json.dumps(staffing_data)}"
                )
                resp = await llm.ainvoke([
                    SystemMessage(content=HR_STAFFING_SYSTEM_PROMPT),
                    HumanMessage(content=prompt_text)
                ])
                parsed = extract_json_from_llm(resp.content)
                if parsed and isinstance(parsed, dict) and "staffing_roster" in parsed:
                    # Enrich engineer names from LLM while strictly preserving calculated hours
                    parsed_roster = parsed.get("staffing_roster", [])
                    if len(parsed_roster) == len(roster):
                        for idx, p_item in enumerate(parsed_roster):
                            if p_item.get("engineer_name"):
                                roster[idx]["engineer_name"] = p_item["engineer_name"]
                    staffing_data["staffing_roster"] = roster
                    staffing_data["total_allocated_hours"] = total_hours
                    if parsed.get("summary"):
                        staffing_data["summary"] = parsed["summary"]
        except Exception as e:
            logger.warning(f"HRAgent Staffing LLM fallback: {e}")

        step_record = await self.log_action(
            action="ALLOCATE_PROJECT_RESOURCES",
            input_data={"goal": goal, "project": project_name},
            output_data={"staffing": staffing_data}
        )

        return {
            "completed_steps": [step_record],
            "artifacts": {"resource_allocation": staffing_data},
            "current_agent": "AI_Supervisor",
            "next_step": None,
            "status": "COMPLETED",
            "summary": f"Resource allocation confirmed: {len(staffing_data.get('staffing_roster', []))} team members assigned to '{project_name}' ({staffing_data.get('total_allocated_hours')} total hrs)."
        }

    async def _handle_payroll(self, goal: str, artifacts: Dict[str, Any]) -> Dict[str, Any]:
        payroll_draft = {
            "month": "August 2026",
            "employee_count": 8,
            "total_gross_disbursement": 480000.0,
            "statutory_deductions_tds": 24000.0,
            "net_payable": 456000.0,
            "department_breakdown": {"Engineering": "3", "Operations": "3", "Design": "2"},
            "summary": f"Prepared payroll for: {goal}",
            "status": "DRAFT_REQUIRES_OWNER_AUTHORIZATION"
        }

        try:
            llm = get_llm(temperature=0.1)
            if llm:
                resp = await llm.ainvoke([
                    SystemMessage(content=HR_PAYROLL_SYSTEM_PROMPT),
                    HumanMessage(content=f"Directive: {goal}\nContext: {json.dumps(artifacts)}")
                ])
                parsed = extract_json_from_llm(resp.content)
                if parsed:
                    payroll_draft.update(parsed)
                    payroll_draft["status"] = "DRAFT_REQUIRES_OWNER_AUTHORIZATION"
        except Exception as e:
            logger.warning(f"HRAgent LLM fallback: {e}")

        step_record = await self.log_action(
            action="PREPARE_PAYROLL_DRAFT",
            input_data={"goal": goal},
            output_data={"payroll": payroll_draft}
        )

        approval_id = str(uuid.uuid4())[:8]

        return {
            "completed_steps": [step_record],
            "artifacts": {"payroll_draft": payroll_draft},
            "requires_approval": True,
            "pending_approval_id": approval_id,
            "approval_type": "PAYROLL",
            "approval_payload": payroll_draft,
            "current_agent": "AI_Supervisor",
            "next_step": None,
            "status": "AWAITING_APPROVAL",
            "summary": f"Payroll for {payroll_draft.get('month', 'current period')} (INR {payroll_draft.get('net_payable', 0):,.2f}) drafted for approval (Approval ID: {approval_id})"
        }


hr_agent = HRAgent()
