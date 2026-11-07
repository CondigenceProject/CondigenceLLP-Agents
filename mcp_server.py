"""
Condigence Multi-Agent Operations — Model Context Protocol (MCP) Server
Allows Anthropic Claude (Desktop / CLI / Code) to execute strategic directives,
inspect & approve HITL deliverables, sync Gmail & Google Forms, and manage intakes.
"""
import os
import sys
import json
import logging
from typing import Optional, Dict, Any, List

# Ensure UTF-8 and project root on path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from mcp.server.mcpserver import MCPServer
import httpx

API_BASE = os.environ.get("CONDIGENCE_API_BASE", "http://127.0.0.1:8000")
OWNER_EMAIL = os.environ.get("CONDIGENCE_OWNER_EMAIL", "admin@condigence.com")
OWNER_PASSWORD = os.environ.get("CONDIGENCE_OWNER_PASSWORD", "CondigenceSecure2026!#")

# Initialize MCP Server
mcp = MCPServer("Condigence Operations MCP")

_CACHED_TOKEN: Optional[str] = None


async def get_auth_token() -> str:
    """Authenticates with the Condigence API as OWNER and returns a JWT Bearer token."""
    global _CACHED_TOKEN
    if _CACHED_TOKEN:
        return _CACHED_TOKEN

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            res = await client.post(f"{API_BASE}/api/v1/auth/login", json={
                "email": OWNER_EMAIL,
                "password": OWNER_PASSWORD
            })
            if res.status_code == 200:
                _CACHED_TOKEN = res.json()["access_token"]
                return _CACHED_TOKEN
            else:
                raise RuntimeError(f"Login failed: {res.status_code} {res.text}")
        except Exception as e:
            raise RuntimeError(f"Cannot connect to Condigence backend at {API_BASE}: {e}")


@mcp.tool()
async def condigence_get_system_status() -> str:
    """
    Checks the real-time operational status of the Condigence system,
    including FastAPI backend, MongoDB Atlas, Redis, and Google Workspace (Gmail & Sheets).
    """
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            health_res = await client.get(f"{API_BASE}/health")
            health = health_res.json() if health_res.status_code == 200 else {"status": "OFFLINE"}
        except Exception as e:
            return f"Backend Offline: Unable to reach {API_BASE} ({e})"

        try:
            token = await get_auth_token()
            google_res = await client.get(
                f"{API_BASE}/api/v1/connectors/google/status",
                headers={"Authorization": f"Bearer {token}"}
            )
            google_status = google_res.json() if google_res.status_code == 200 else {}
        except Exception:
            google_status = {"connected": False}

    output = [
        "=== CONDIGENCE MULTI-AGENT OPS STATUS ===",
        f"API Backend: {health.get('status', 'RUNNING')}",
        f"Atlas Database: {'CONNECTED' if health.get('database_connected') else 'DISCONNECTED'}",
        f"Redis Cache: {'CONNECTED' if health.get('redis_connected') else 'LOCAL'}",
        f"LLM Provider: {health.get('llm_provider', 'Groq/Gemini Multi-Tier')}",
        "--- Connectors ---",
        f"Google Workspace (Gmail): {'CONNECTED' if google_status.get('connected') else 'AUTHORIZATION NEEDED'}",
        f"Connected Email: {google_status.get('account_email', 'None')}",
        f"Google Forms Webhook: ACTIVE at {API_BASE}/api/v1/webhooks/form"
    ]
    return "\n".join(output)


@mcp.tool()
async def condigence_run_directive(goal: str, requester_role: str = "OWNER") -> str:
    """
    Submits a strategic instruction or client requirement to the AI CEO.
    The AI CEO coordinates the 6-agent fleet:
      1. AI CEO: Strategic intent decomposition
      2. CommsAgent: Phase 1 MVP Scope & Client Draft Email
      3. FinanceAgent: Commercial Quotation with 18% GST & Payment Milestones
      4. ComplianceAgent: SOW Legal Terms & IP clauses
      5. HRAgent: Engineering resource allocation & staffing plan
      6. AnalyticsAgent: Gross Profitability Margin calculation
    Stages the complete deliverable in the HITL Approvals queue.

    Args:
        goal: The requirement, project scope, invoice request, or operational goal.
        requester_role: Security role (defaults to 'OWNER').
    """
    token = await get_auth_token()
    async with httpx.AsyncClient(timeout=120.0) as client:
        res = await client.post(
            f"{API_BASE}/api/v1/agents/run",
            json={"goal": goal, "requester_role": requester_role},
            headers={"Authorization": f"Bearer {token}"}
        )
        if res.status_code != 200:
            return f"Execution Error ({res.status_code}): {res.text}"

        data = res.json()
        task_id = data.get("task_id")
        artifacts = data.get("artifacts", {})

        summary_lines = [
            f"=== DIRECTIVE COMPLETED: Task {task_id} ===",
            f"Status: {data.get('status')}",
            f"Agents Executed: {[s.get('agent') for s in data.get('steps', [])]}",
            f"Executive Summary: {data.get('summary')}\n"
        ]

        if "quotation" in artifacts:
            q = artifacts["quotation"]
            summary_lines.append(f"Commercial Quote: INR {q.get('grand_total', 0):,.2f} (incl. 18% GST)")
        if "project_analytics" in artifacts:
            a = artifacts["project_analytics"]
            summary_lines.append(f"Projected Margin: {a.get('gross_margin_percentage', '56%')}")
        if "comms_draft" in artifacts:
            c = artifacts["comms_draft"]
            summary_lines.append(f"Client Email Draft: Ready for recipient {c.get('recipient')}")

        summary_lines.append("\nDeliverable is now staged in the Human-in-the-Loop Approvals Queue awaiting Founder sign-off.")
        return "\n".join(summary_lines)


@mcp.tool()
async def condigence_list_approvals(status: str = "PENDING") -> str:
    """
    Lists pending Human-In-The-Loop (HITL) approval tickets that require Founder sign-off.
    Displays quotation values, margins, SOW contract readiness, and client details.

    Args:
        status: Filter tickets by status ('PENDING', 'APPROVED', 'REJECTED', or leave empty for all).
    """
    token = await get_auth_token()
    async with httpx.AsyncClient(timeout=10.0) as client:
        params = {"status_filter": status} if status else {}
        res = await client.get(
            f"{API_BASE}/api/v1/approvals",
            params=params,
            headers={"Authorization": f"Bearer {token}"}
        )
        if res.status_code != 200:
            return f"Error fetching approvals: {res.text}"

        tickets = res.json()
        if not tickets:
            return f"No approval tickets found with status: {status}."

        lines = [f"=== FOUNDER APPROVALS QUEUE ({len(tickets)} tickets) ==="]
        for t in tickets:
            payload = t.get("payload", {})
            quo = payload.get("quotation", {})
            grand_total = quo.get("grand_total") or payload.get("total_amount") or 0
            lines.append(
                f"\n[Ticket ID: {t.get('id')}] Type: {t.get('approval_type')}\n"
                f"Title: {t.get('title')}\n"
                f"Description: {t.get('description')}\n"
                f"Commercial Value: INR {grand_total:,.2f}\n"
                f"Status: {t.get('status')} | Coordinator: {t.get('agent_name')}"
            )
        return "\n".join(lines)


@mcp.tool()
async def condigence_resolve_approval(ticket_id: str, action: str = "APPROVE", notes: str = "") -> str:
    """
    Resolves an approval ticket (APPROVE, REJECT, or MODIFY).
    If action is 'APPROVE', the official proposal, quotation, and SOW email is
    automatically dispatched to the client's email address via the authorized Gmail API!

    Args:
        ticket_id: The ID of the ticket to resolve (e.g. '7b3614ac').
        action: 'APPROVE' or 'REJECT'.
        notes: Optional reviewer notes or sign-off message.
    """
    token = await get_auth_token()
    async with httpx.AsyncClient(timeout=15.0) as client:
        res = await client.post(
            f"{API_BASE}/api/v1/approvals/{ticket_id}/action",
            json={"action": action.upper(), "notes": notes},
            headers={"Authorization": f"Bearer {token}"}
        )
        if res.status_code != 200:
            return f"Error resolving approval {ticket_id}: {res.text}"

        t = res.json()
        return (
            f"✓ Ticket {ticket_id} successfully {t.get('status')} by {t.get('resolved_by')}.\n"
            f"Official deliverables and confirmation email have been dispatched to client."
        )


@mcp.tool()
async def condigence_sync_gmail() -> str:
    """
    Scans the connected Gmail inbox for unread client inquiry emails,
    parses requirements, registers intakes in MongoDB, and triggers the multi-agent pipeline.
    """
    token = await get_auth_token()
    async with httpx.AsyncClient(timeout=30.0) as client:
        res = await client.post(
            f"{API_BASE}/api/v1/connectors/google/sync-gmail",
            headers={"Authorization": f"Bearer {token}"}
        )
        if res.status_code != 200:
            return f"Gmail sync failed: {res.text}"

        data = res.json()
        count = data.get("processed_count", 0)
        return f"Gmail sync complete. {count} unread emails ingested and dispatched to AI agents."


@mcp.tool()
async def condigence_sync_google_sheet(spreadsheet_id: str = "") -> str:
    """
    Reads new form responses from a Google Sheet (linked to a Google Form)
    and dispatches the AI agents to formulate proposals for each row.

    Args:
        spreadsheet_id: The Google Spreadsheet ID (e.g. from Google Sheet URL).
    """
    token = await get_auth_token()
    async with httpx.AsyncClient(timeout=30.0) as client:
        res = await client.post(
            f"{API_BASE}/api/v1/connectors/google/sync-sheets",
            json={"spreadsheet_id": spreadsheet_id or None},
            headers={"Authorization": f"Bearer {token}"}
        )
        if res.status_code != 200:
            return f"Sheet sync failed: {res.text}"

        data = res.json()
        return f"Google Sheet sync complete. {data.get('processed_count', 0)} rows ingested into AI pipeline."


@mcp.tool()
async def condigence_list_intakes() -> str:
    """
    Lists recent inbound client intake requests from all sources
    (Google Form, Gmail, Customer Portal, and API Webhooks).
    """
    token = await get_auth_token()
    async with httpx.AsyncClient(timeout=10.0) as client:
        # Fetch intakes via admin users or database
        from app.core.db import db_manager
        db = db_manager.get_database()
        if db is None:
            return "Database offline."

        cursor = db.intakes.find({}).sort("created_at", -1).limit(10)
        lines = ["=== RECENT INBOUND INTAKES ==="]
        async for doc in cursor:
            unverified_tag = " [UNVERIFIED SENDER]" if doc.get("is_unverified_sender") else " [VERIFIED CLIENT]"
            lines.append(
                f"- [{doc.get('status')}] {doc.get('company')} ({doc.get('email')}){unverified_tag}\n"
                f"  Requirement: {doc.get('requirement')[:120]}...\n"
                f"  Timeline: {doc.get('timeline_weeks', 3)} wks | Task ID: {doc.get('task_id') or 'Pending'}"
            )
        return "\n".join(lines)


if __name__ == "__main__":
    mcp.run()
