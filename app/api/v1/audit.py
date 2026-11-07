from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Query, Depends
from app.core.audit import audit_service
from app.models.audit_log import AuditLogEntry
from app.core.security import require_admin_or_owner

router = APIRouter(prefix="/audit", tags=["Audit Trail"])


@router.get("/logs", response_model=List[AuditLogEntry])
async def get_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    agent_name: Optional[str] = Query(default=None),
    current_user: Dict[str, Any] = Depends(require_admin_or_owner)
):
    """
    Retrieves immutable audit logs. Accessible to OWNER and ADMIN only.
    Customers are strictly prohibited from viewing system audit trails.
    """
    raw_logs = await audit_service.get_logs(limit=limit, agent_name=agent_name)
    return [
        AuditLogEntry(
            id=str(log.get("_id") or log.get("id") or ""),
            timestamp=log.get("timestamp"),
            actor_id=str(log.get("actor_id") or log.get("agent_name") or "SYSTEM"),
            actor_type=str(log.get("actor_type") or "SYSTEM"),
            agent_name=log.get("agent_name"),
            action=str(log.get("action") or "UNKNOWN"),
            status=str(log.get("status", "SUCCESS")),
            details=log.get("details", {})
        )
        for log in raw_logs
    ]
