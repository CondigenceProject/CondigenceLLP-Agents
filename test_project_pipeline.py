import asyncio
import sys
import httpx
from app.server import app
from app.core.db import db_manager

# Force utf-8 stdout encoding for Windows terminals
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

async def test_full_project_agent_pipeline():
    print("=== Testing Full Multi-Agent Project Execution Pipeline ===")
    
    await db_manager.connect()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        # 1. Healthcheck
        res = await client.get("/health")
        assert res.status_code == 200
        print("1. Healthcheck: OK")
        
        # Authenticate as OWNER
        login_res = await client.post("/api/v1/auth/login", json={
            "email": "admin@condigence.com",
            "password": "CondigenceSecure2026!#"
        })
        assert login_res.status_code == 200, f"Login failed: {login_res.text}"
        auth_data = login_res.json()
        token = auth_data["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print(f"Authenticated as {auth_data['user']['email']} ({auth_data['user']['role']})")

        # 2. Trigger Full Project Scoping Task (Inbound Client Inquiry)
        client_goal = {
            "goal": "Client: Nexus Retail (contact: rishav.condigence@gmail.com). Raw requirement: Build an AI WhatsApp Customer Support bot with Notion inventory sync and human escalation.",
            "requester_role": "OWNER",
            "context": {}
        }
        print(f"\n2. Triggering Multi-Agent Pipeline for: '{client_goal['goal'][:65]}...'")
        res = await client.post("/api/v1/agents/run", json=client_goal, headers=headers)
        print(f"Agent Task Run status: {res.status_code}")
        assert res.status_code == 200
        task_data = res.json()
        
        print(f"Task ID: {task_data['task_id']}")
        print(f"Overall Task Status: {task_data['status']}")
        print(f"Artifacts Created: {list(task_data['artifacts'].keys())}")
        print(f"Completed Steps count: {len(task_data['steps'])}")
        
        for step in task_data['steps']:
            print(f"   -> [{step['agent']}] Action: {step['action']}")
            
        artifacts = task_data["artifacts"]
        assert "mvp_proposal" in artifacts, "MVP Proposal missing from CommsAgent"
        assert "quotation" in artifacts, "Quotation missing from FinanceAgent"
        assert "project_sow" in artifacts, "SOW missing from ComplianceAgent"
        assert "resource_allocation" in artifacts, "Staffing missing from HRAgent"
        assert "project_analytics" in artifacts, "Analytics missing from AnalyticsAgent"
        
        print("\n--- Verified Artifact Highlights ---")
        mvp = artifacts["mvp_proposal"]
        print(f"MVP Project: {mvp.get('project_name')} (Timeline: {mvp.get('timeline_weeks')} weeks)")
        feature_names = [f.get('feature', '') for f in mvp.get('p0_features', [])]
        print(f"P0 Features: {feature_names}")
        
        quo = artifacts["quotation"]
        print(f"Quotation: {quo.get('quotation_number')} -> Total: INR {quo.get('grand_total', 0):,.2f}")
        
        sow = artifacts["project_sow"]
        print(f"SOW Contract: {sow.get('sow_number')} -> Governing Law: {sow.get('governing_law')}")
        print(f"IP Clause: {sow.get('ip_assignment', '')[:80]}...")
        
        staffing = artifacts["resource_allocation"]
        print(f"Staffing: {staffing.get('total_allocated_hours')} total hours across {len(staffing.get('staffing_roster', []))} roles. Readiness: {staffing.get('resource_readiness')}")
        
        analytics = artifacts["project_analytics"]
        print(f"Analytics Margin: {analytics.get('gross_margin_percentage')} | Commercial Health: {analytics.get('commercial_health')}")
        
        # 3. Check Pending Approvals Queue
        res = await client.get("/api/v1/approvals", headers=headers)
        approvals = res.json()
        print(f"\n3. Approvals Queue Count: {len(approvals)}")
        assert len(approvals) > 0
        
        pkg_ticket = next((t for t in approvals if t["approval_type"] == "PROJECT_PACKAGE"), approvals[0])
        print(f"Selected Ticket: {pkg_ticket['id']} (Type: {pkg_ticket['approval_type']})")
        print(f"Title: {pkg_ticket['title']}")
        print(f"Description: {pkg_ticket['description']}")
        
        # 4. Human Approval Action
        action_payload = {
            "action": "APPROVE",
            "notes": "Project package approved by Owner Admin. Dispatch official proposal to client."
        }
        res = await client.post(f"/api/v1/approvals/{pkg_ticket['id']}/action", json=action_payload, headers=headers)
        print(f"\n4. Human-in-the-Loop Approval Response: {res.status_code} -> Status: {res.json()['status']}")
        assert res.status_code == 200
        assert res.json()["status"] == "APPROVED"
        
        # 5. Check Immutable Audit Log
        res = await client.get("/api/v1/audit/logs", headers=headers)
        logs = res.json()
        print(f"\n5. Audit Trail Logs: {len(logs)} entries recorded")
        for log in logs[:7]:
            print(f"   -> [{log['actor_type']}:{log.get('agent_name') or log['actor_id']}] {log['action']} ({log['status']})")
            
        print("\n[SUCCESS] The Full Multi-Agent Project Execution Pipeline is 100% Operational!")

if __name__ == "__main__":
    asyncio.run(test_full_project_agent_pipeline())
