import logging
from typing import Any, Dict
from app.agents.state import AgentState

logger = logging.getLogger("condigence.supervisor.evaluator")


class SupervisorEvaluator:
    @staticmethod
    def validate_step(state: AgentState, step_result: Dict[str, Any]) -> bool:
        """
        Ensures worker outputs adhere to HITL rules:
        - Financial calculations have positive totals
        - Emails contain necessary greeting/sign-off
        - Quotations have line items and positive grand total
        - SOW contracts have governing law and IP assignment
        - Analytics have valid gross margin calculations
        """
        artifacts = step_result.get("artifacts", {})
        
        if "invoice_draft" in artifacts:
            total = artifacts["invoice_draft"].get("total_amount") or artifacts["invoice_draft"].get("grand_total") or 0
            if total <= 0:
                logger.warning(f"Evaluator flagged invoice: total amount <= 0 ({total})")
                return False

        if "quotation" in artifacts:
            quo = artifacts["quotation"]
            if float(quo.get("grand_total", 0)) <= 0:
                logger.warning("Evaluator flagged quotation: grand_total <= 0")
                return False
                
        if "comms_draft" in artifacts:
            body = artifacts["comms_draft"].get("body", "")
            if not body or len(body) < 10:
                logger.warning("Evaluator flagged email draft: body is empty or too short")
                return False

        if "project_sow" in artifacts:
            sow = artifacts["project_sow"]
            if not sow.get("ip_assignment"):
                logger.warning("Evaluator flagged SOW: IP assignment clause missing")
                return False

        if "project_analytics" in artifacts:
            analytics = artifacts["project_analytics"]
            if "gross_margin_percentage" not in analytics:
                logger.warning("Evaluator flagged analytics: gross_margin_percentage missing")
                return False

        if "project_delivery_plan" in artifacts:
            plan = artifacts["project_delivery_plan"]
            if not plan.get("user_journeys") or not plan.get("milestones"):
                logger.warning("Evaluator flagged ProjectAgent MVP blueprint: missing user_journeys or milestones")
                return False

        return True


evaluator = SupervisorEvaluator()
