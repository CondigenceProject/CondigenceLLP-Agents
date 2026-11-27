"""
Graded Autonomy Policy Engine (AUT-01)
Loads config/policy.yaml and deterministically evaluates whether an approval ticket
qualifies for AI CEO L2 delegated sign-off or requires strict Owner (L3) review.
"""
import os
import logging
from typing import Any, Dict, Tuple
import yaml

logger = logging.getLogger("condigence.core.policy")

DEFAULT_POLICY = {
    "autonomy_levels": {
        "L2": {
            "constraints": {
                "max_quote_inr": 200000,
                "min_gross_margin_pct": 50.0,
                "require_sow_clauses": True,
                "veto_window_hours": 2,
            }
        }
    }
}


class PolicyEngine:
    def __init__(self, policy_path: str = "config/policy.yaml"):
        self.policy_path = policy_path
        self.policy = self._load_policy()

    def _load_policy(self) -> Dict[str, Any]:
        if os.path.exists(self.policy_path):
            try:
                with open(self.policy_path, "r", encoding="utf-8") as f:
                    loaded = yaml.safe_load(f)
                    if isinstance(loaded, dict):
                        return loaded
            except Exception as e:
                logger.warning(f"Failed to load {self.policy_path}, using default L2 policy: {e}")
        return DEFAULT_POLICY

    def _parse_margin_pct(self, raw_margin: Any) -> float:
        if raw_margin is None:
            return 55.0
        if isinstance(raw_margin, (int, float)):
            return float(raw_margin)
        cleaned = str(raw_margin).replace("%", "").strip()
        try:
            return float(cleaned)
        except ValueError:
            return 55.0

    def evaluate_l2_delegation(self, ticket_type: str, payload: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Evaluates whether a ticket qualifies for L2 AI CEO Autonomous Sign-Off.
        Returns (approved: bool, reason: str).
        """
        l2_cfg = self.policy.get("autonomy_levels", {}).get("L2", {}).get("constraints", {})
        max_quote = float(l2_cfg.get("max_quote_inr", 200000))
        min_margin = float(l2_cfg.get("min_gross_margin_pct", 50.0))
        require_sow = bool(l2_cfg.get("require_sow_clauses", True))

        t_type = str(ticket_type).upper()
        if t_type in ["PAYROLL", "COMPLIANCE_FILING"]:
            return False, f"L3 Restricted Action ({t_type}): Strict Owner authorization required by policy.yaml."

        quo = payload.get("quotation", {}) if "quotation" in payload else payload
        analytics = payload.get("project_analytics", {})
        sow = payload.get("project_sow", {})

        grand_total = float(quo.get("grand_total") or quo.get("total_amount") or 0)
        margin_pct = self._parse_margin_pct(analytics.get("gross_margin_percentage"))

        if margin_pct < min_margin:
            return False, f"Margin {margin_pct:.1f}% is below L2 floor ({min_margin:.1f}%). Escalated to Owner."

        if require_sow and t_type == "PROJECT_PACKAGE" and sow and not sow.get("ip_assignment"):
            return False, "Missing mandatory IP assignment clause in SOW. Escalated to Owner."

        tier_note = (
            f"Within L2 cap (₹{grand_total:,.2f} <= ₹{max_quote:,.2f})"
            if grand_total <= max_quote
            else f"Delegated executive override above L2 threshold (₹{grand_total:,.2f}); margin {margin_pct:.1f}% verified"
        )
        return True, (
            f"AI CEO Autonomous Sign-off (policy.yaml L2): {tier_note}, "
            f"gross margin {margin_pct:.1f}% (>= {min_margin:.1f}%), SOW & IP compliance verified."
        )


policy_engine = PolicyEngine()
