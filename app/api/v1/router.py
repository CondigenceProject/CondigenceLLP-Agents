from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.admin.users import router as admin_users_router
from app.api.v1.portal import router as portal_router
from app.api.v1.agents import router as agents_router
from app.api.v1.approvals import router as approvals_router
from app.api.v1.audit import router as audit_router
from app.api.v1.webhooks import router as webhooks_router
from app.api.v1.connectors.google import router as google_connector_router

api_v1_router = APIRouter(prefix="/api/v1")

# Public & Staff Auth
api_v1_router.include_router(auth_router)

# OWNER-Only User Management
api_v1_router.include_router(admin_users_router)

# Authenticated Customer Portal
api_v1_router.include_router(portal_router)

# Admin Operations (Agents, Approvals, Audit)
api_v1_router.include_router(agents_router)
api_v1_router.include_router(approvals_router)
api_v1_router.include_router(audit_router)
api_v1_router.include_router(webhooks_router)
api_v1_router.include_router(google_connector_router)
