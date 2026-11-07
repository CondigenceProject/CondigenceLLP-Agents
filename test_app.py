import sys
sys.stdout.reconfigure(encoding="utf-8")
import asyncio
import httpx
from app.server import app
from app.core.db import db_manager

async def test_end_to_end_flow():
    print("=== Testing FastAPI App & LangGraph Multi-Agent System ===")
    
    await db_manager.connect()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        # 1. Healthcheck
        res = await client.get("/health")
        print(f"1. Healthcheck: {res.status_code} -> {res.json()}")
        assert res.status_code == 200
        
        # 2. Login as OWNER to get JWT token
        login_res = await client.post("/api/v1/auth/login", json={
            "email": "admin@condigence.com",
            "password": "CondigenceSecure2026!#"
        })
        assert login_res.status_code == 200, f"Login failed: {login_res.text}"
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("✓ Logged in as OWNER")

        # 3. Trigger Multi-Agent Task (Finance + Comms flow)
        goal_payload = {
            "goal": "Generate draft invoice for client Acme Global for ₹50,000 and prepare email draft",
            "requester_role": "OWNER",
            "context": {}
        }
        res = await client.post("/api/v1/agents/run", json=goal_payload, headers=headers)
        print(f"\n2. Agent Task Run: {res.status_code}")
        task_data = res.json()
        print(f"Task ID: {task_data['task_id']}")
        print(f"Status: {task_data['status']}")
        print(f"Artifacts: {list(task_data['artifacts'].keys())}")
        print(f"Completed Steps: {len(task_data['steps'])}")
        for step in task_data['steps']:
            print(f"   - [{step['agent']}] -> {step['action']}")
        assert res.status_code == 200
        assert "invoice_draft" in task_data["artifacts"]
        
        # 4. Check Pending Approvals
        res = await client.get("/api/v1/approvals", headers=headers)
        approvals = res.json()
        print(f"\n3. Pending Approvals count: {len(approvals)}")
        assert len(approvals) > 0
        target_approval = approvals[0]
        print(f"Approval ID: {target_approval['id']}")
        print(f"Type: {target_approval['approval_type']}")
        print(f"Title: {target_approval['title']}")
        print(f"Status: {target_approval['status']}")
        
        # 5. Human-In-The-Loop Action: Approve the email/invoice draft
        action_payload = {
            "action": "APPROVE",
            "notes": "Approved by automated testing suite."
        }
        res = await client.post(f"/api/v1/approvals/{target_approval['id']}/action", json=action_payload, headers=headers)
        print(f"\n4. Approvals Action result: {res.status_code}")
        assert res.status_code == 200
        resolved_ticket = res.json()
        print(f"Resolved Status: {resolved_ticket['status']}")
        print(f"Resolved By: {resolved_ticket.get('resolved_by')}")
        assert resolved_ticket["status"] == "APPROVED"
        
        print("\n=== All Tests Passed Successfully! ===")

if __name__ == "__main__":
    asyncio.run(test_end_to_end_flow())
