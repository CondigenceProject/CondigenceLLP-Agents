import json
import logging
import uuid
from typing import Any, Dict
from langchain_core.messages import SystemMessage, HumanMessage
from app.agents.state import AgentState
from app.agents.workers.base import BaseWorkerAgent
from app.core.llm import get_llm
from app.core.json_util import extract_json_from_llm

logger = logging.getLogger("condigence.workers.compliance")

COMPLIANCE_SOW_SYSTEM_PROMPT = """You are the Senior Legal & Contracts Specialist (ComplianceAgent) of Condigence LLP.
Your job is to analyze client MVP scopes and commercial quotations to draft a legally binding Statement of Work (SOW), intellectual property (IP) terms, and compliance safeguards.

Instructions:
1. Extract client_name, project_name, and timeline_weeks from the MVP data or directive.
2. Formulate legal and contractual terms:
   - "sow_number": e.g. "SOW-2026-XXXX"
   - "client_name": client legal entity or contact
   - "project_name": project title
   - "governing_law": "Laws of India (New Delhi Jurisdiction)"
   - "ip_assignment": "All bespoke source code, UI designs, and deliverables created under this SOW shall be assigned exclusively to the Client upon 100% settlement of Milestone 3. Condigence LLP retains ownership of pre-existing core frameworks and libraries under a perpetual non-exclusive license."
   - "confidentiality": "Both parties agree to protect proprietary technical, commercial, and customer data under mutual strict non-disclosure for a period of 3 years."
   - "warranty_period_days": 30
   - "acceptance_criteria_days": 7
   - "domain_compliance": list of 2-4 applicable regulatory requirements (e.g. ["Meta WhatsApp Business Messaging Policy", "Digital Personal Data Protection (DPDP) Act 2023", "IT Act 2000 (Cybersecurity & Encryption)"])
   - "termination_terms": "Either party may terminate with 14 business days written notice. Client pays pro-rata for all completed milestones."

Respond ONLY in valid JSON matching this structure:
{
  "sow_number": "SOW-2026-ABCD",
  "client_name": "...",
  "project_name": "...",
  "governing_law": "Laws of India (New Delhi Jurisdiction)",
  "ip_assignment": "...",
  "confidentiality": "...",
  "warranty_period_days": 30,
  "acceptance_criteria_days": 7,
  "domain_compliance": ["..."],
  "termination_terms": "...",
  "status": "SOW_DRAFT_PENDING_APPROVAL"
}
"""

COMPLIANCE_STATUTORY_SYSTEM_PROMPT = """You are the Legal & Statutory Compliance Specialist Agent (ComplianceAgent) of Condigence LLP.
Your job is to evaluate MCA/ROC statutory deadlines, LLP Agreement terms, GST filings, and regulatory compliance.
Output valid JSON:
{
  "statutory_body": "MCA / ROC / GSTN / Income Tax",
  "entity": "Condigence LLP",
  "form": "e.g. Form 11, Form 8, DIR-3 KYC, GSTR-3B",
  "upcoming_deadline": "YYYY-MM-DD",
  "summary_findings": "Detailed assessment based on the user directive.",
  "status": "DOCUMENTS_PREPARED_FOR_SIGN_OFF"
}
"""


class ComplianceAgent(BaseWorkerAgent):
    def __init__(self):
        super().__init__(
            name="ComplianceAgent",
            description="Monitors statutory MCA/ROC filings and generates legal SOW contracts, IP clauses, and project compliance terms."
        )

    async def execute(self, state: AgentState) -> Dict[str, Any]:
        goal = state.get("goal", "")
        artifacts = state.get("artifacts", {})
        logger.info(f"ComplianceAgent evaluating task for: '{goal}'")

        mvp_proposal = artifacts.get("mvp_proposal")
        quotation = artifacts.get("quotation")
        goal_lower = goal.lower()

        # Check if this is a project-related contract/SOW task vs internal statutory ROC filing
        is_statutory = any(k in goal_lower for k in ["mca", "roc", "form 11", "form 8", "dir-3", "gstr-3b", "annual return", "solvency"])
        is_project = bool(mvp_proposal) or bool(quotation) or any(k in goal_lower for k in [
            "sow", "contract", "legal", "terms", "agreement", "nda", "proposal", "client", "lead", "raw requirement"
        ])

        if is_project and not is_statutory:
            return await self._handle_project_sow(goal, artifacts, mvp_proposal, quotation)
        else:
            return await self._handle_statutory_filing(goal, artifacts)

    async def _handle_project_sow(
        self,
        goal: str,
        artifacts: Dict[str, Any],
        mvp_proposal: Dict[str, Any] = None,
        quotation: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        mvp = mvp_proposal or {}
        quo = quotation or {}

        client_name = mvp.get("client_name") or quo.get("client_name") or "Valued Client"
        project_name = mvp.get("project_name") or quo.get("project_name") or "AI Solution Project"
        sow_number = f"SOW-2026-{str(uuid.uuid4())[:4].upper()}"

        sow_data = {
            "sow_number": sow_number,
            "client_name": client_name,
            "project_name": project_name,
            "governing_law": "Laws of India (New Delhi Jurisdiction)",
            "ip_assignment": (
                "All bespoke source code, database architectures, and customized deliverables "
                "shall be assigned exclusively to the Client upon 100% final settlement of all milestone fees. "
                "Condigence LLP retains non-exclusive rights to its pre-existing agent frameworks."
            ),
            "confidentiality": (
                "Both parties agree to hold all proprietary trade secrets, user data, and commercial "
                "terms in strict confidence under mutual non-disclosure for a minimum duration of 3 years."
            ),
            "warranty_period_days": 30,
            "acceptance_criteria_days": 7,
            "domain_compliance": [
                "Meta WhatsApp Business Messaging Policy & User Opt-in Guidelines",
                "Digital Personal Data Protection (DPDP) Act 2023 Compliance",
                "Information Technology Act 2000 (Data Encryption Standards)"
            ],
            "termination_terms": (
                "Either party may terminate this agreement upon 14 business days written notice. "
                "The Client shall compensate Condigence LLP pro-rata for all verified deliverables completed."
            ),
            "status": "SOW_DRAFT_PENDING_APPROVAL"
        }

        try:
            llm = get_llm(temperature=0.1)
            if llm:
                prompt_text = (
                    f"Directive: {goal}\n"
                    f"Approved MVP Specification: {json.dumps(mvp)}\n"
                    f"Approved Quotation: {json.dumps(quo)}\n"
                    f"Baseline SOW Structure: {json.dumps(sow_data)}"
                )
                resp = await llm.ainvoke([
                    SystemMessage(content=COMPLIANCE_SOW_SYSTEM_PROMPT),
                    HumanMessage(content=prompt_text)
                ])
                parsed = extract_json_from_llm(resp.content)
                if parsed and isinstance(parsed, dict) and "ip_assignment" in parsed:
                    q_sow = sow_data["sow_number"]
                    sow_data.update(parsed)
                    sow_data["sow_number"] = q_sow
        except Exception as e:
            logger.warning(f"ComplianceAgent SOW LLM fallback: {e}")

        step_record = await self.log_action(
            action="GENERATE_PROJECT_SOW",
            input_data={"goal": goal, "client": client_name},
            output_data={"sow": sow_data}
        )

        approval_id = str(uuid.uuid4())[:8]

        return {
            "completed_steps": [step_record],
            "artifacts": {
                "project_sow": sow_data,
                "compliance_filing": {
                    "form": f"Statement of Work ({sow_data.get('sow_number')})",
                    "statutory_body": "Legal & Client Contracts",
                    "status": "SOW_READY"
                }
            },
            "requires_approval": True,
            "pending_approval_id": approval_id,
            "approval_type": "PROJECT_SOW",
            "approval_payload": sow_data,
            "current_agent": "AI_Supervisor",
            "next_step": None,
            "status": "AWAITING_APPROVAL",
            "summary": f"Statement of Work {sow_data.get('sow_number')} with IP assignment and NDA terms formulated for {client_name}."
        }

    async def _handle_statutory_filing(self, goal: str, artifacts: Dict[str, Any]) -> Dict[str, Any]:
        filing_checklist = {
            "statutory_body": "Ministry of Corporate Affairs (MCA) / ROC",
            "entity": "Condigence LLP",
            "form": "Form 11 (Annual Return) & Form 8 (Statement of Account & Solvency)",
            "upcoming_deadline": "2026-09-30",
            "designated_partners_notified": ["Designated Partner 1", "Designated Partner 2"],
            "summary_findings": f"Reviewed compliance requirements for: {goal}",
            "status": "DOCUMENTS_PREPARED_FOR_SIGN_OFF"
        }

        try:
            llm = get_llm(temperature=0.1)
            if llm:
                resp = await llm.ainvoke([
                    SystemMessage(content=COMPLIANCE_STATUTORY_SYSTEM_PROMPT),
                    HumanMessage(content=f"Directive: {goal}\nContext: {json.dumps(artifacts)}")
                ])
                parsed = extract_json_from_llm(resp.content)
                if parsed:
                    filing_checklist.update(parsed)
        except Exception as e:
            logger.warning(f"ComplianceAgent LLM statutory fallback: {e}")

        step_record = await self.log_action(
            action="CHECK_COMPLIANCE_STATUS",
            input_data={"goal": goal},
            output_data={"filing_checklist": filing_checklist}
        )

        approval_id = str(uuid.uuid4())[:8]

        return {
            "completed_steps": [step_record],
            "artifacts": {"compliance_filing": filing_checklist},
            "requires_approval": True,
            "pending_approval_id": approval_id,
            "approval_type": "COMPLIANCE_FILING",
            "approval_payload": filing_checklist,
            "current_agent": "AI_Supervisor",
            "next_step": None,
            "status": "AWAITING_APPROVAL",
            "summary": f"Compliance dossier prepared for {filing_checklist.get('form', 'statutory filing')} (Approval ID: {approval_id})"
        }


compliance_agent = ComplianceAgent()
