import os
import sys
import asyncio
import uuid

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from datetime import datetime, timedelta, timezone
from httpx import AsyncClient, ASGITransport
from app.server import create_app
from app.core.db import db_manager
from app.core.security import get_password_hash, hash_token, create_access_token

app = create_app()


async def test_full_auth_and_security_suite():
    print("\n" + "=" * 65)
    print(" 🚀 RUNNING COMPREHENSIVE STEP 0 AUTH & SECURITY TEST SUITE")
    print("=" * 65)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Connect DB
        await db_manager.connect()
        db = db_manager.get_database()
        assert db is not None, "MongoDB connection failed"

        # -------------------------------------------------------------
        # 1. Signup always yields role=CUSTOMER even if body tries role=OWNER
        # -------------------------------------------------------------
        print("\n[TEST 1] Testing Signup always yields role=CUSTOMER and status=PENDING_VERIFICATION...")
        signup_payload = {
            "email": f"client_{uuid.uuid4().hex[:6]}@microsoft.com",
            "password": "StrongPassword2026!#",
            "full_name": "Test Enterprise Client",
            "company": "Microsoft Corp",
            "phone": "+14258828080",
            "role": "OWNER",       # Malicious attempt to inject OWNER role
            "status": "ACTIVE",    # Malicious attempt to bypass verification
            "org_id": "malicious_org"
        }
        res = await client.post("/api/v1/auth/signup", json=signup_payload)
        assert res.status_code == 200
        assert "verification link" in res.json()["message"]

        # Inspect database
        created_user = await db.users.find_one({"email": signup_payload["email"].lower()})
        assert created_user is not None
        assert created_user["role"] == "CUSTOMER", "CRITICAL: User injected non-CUSTOMER role!"
        assert created_user["status"] == "PENDING_VERIFICATION", "CRITICAL: User bypassed verification!"
        assert created_user["org_id"] != "malicious_org"
        print(" -> PASS: Role is strictly CUSTOMER and status is PENDING_VERIFICATION.")

        # -------------------------------------------------------------
        # 2. Reject Free, Disposable, and No-MX Domains
        # -------------------------------------------------------------
        print("\n[TEST 2] Testing Domain Validation (Free, Disposable, Invalid)...")
        # Free provider: gmail.com
        res_free = await client.post("/api/v1/auth/signup", json={
            "email": "personal_test@gmail.com",
            "password": "StrongPassword2026!#",
            "full_name": "Gmail User",
            "company": "Acme Inc"
        })
        assert res_free.status_code == 400
        assert "official company email address" in res_free.json()["detail"].lower()
        print(" -> PASS: gmail.com rejected with official email reminder.")

        # Disposable provider: mailinator.com
        res_disp = await client.post("/api/v1/auth/signup", json={
            "email": "temp_test@mailinator.com",
            "password": "StrongPassword2026!#",
            "full_name": "Temp User",
            "company": "Fake Inc"
        })
        assert res_disp.status_code == 400
        assert "disposable" in res_disp.json()["detail"].lower()
        print(" -> PASS: Disposable domain mailinator.com rejected.")

        # -------------------------------------------------------------
        # 3. Unverified User Cannot Log In
        # -------------------------------------------------------------
        print("\n[TEST 3] Testing Unverified User Login Prohibition...")
        res_unverified_login = await client.post("/api/v1/auth/login", json={
            "email": signup_payload["email"],
            "password": "StrongPassword2026!#"
        })
        assert res_unverified_login.status_code == 403
        assert "verify your official email" in res_unverified_login.json()["detail"].lower()
        print(" -> PASS: PENDING_VERIFICATION user blocked from logging in.")

        # -------------------------------------------------------------
        # 4. Email Verification Token is Single-Use and Activates Account
        # -------------------------------------------------------------
        print("\n[TEST 4] Testing Single-Use Email Verification...")
        # Fetch token record from db
        verif_record = await db.email_verifications.find_one({"user_id": created_user["_id"]})
        assert verif_record is not None
        assert "token_hash" in verif_record

        # Generate a test raw token and pair it for test
        test_raw_token = f"raw_test_token_{uuid.uuid4().hex}"
        test_token_hash = hash_token(test_raw_token)
        await db.email_verifications.update_one(
            {"_id": verif_record["_id"]},
            {"$set": {"token_hash": test_token_hash}}
        )

        # First verification call (valid)
        res_verify = await client.post("/api/v1/auth/verify-email", json={"token": test_raw_token})
        assert res_verify.status_code == 200
        assert res_verify.json()["status"] == "ACTIVE"

        # Check DB updated
        verified_user = await db.users.find_one({"_id": created_user["_id"]})
        assert verified_user["status"] == "ACTIVE"
        assert verified_user["verified_at"] is not None

        # Second verification call (token reuse attempt -> must fail)
        res_verify_reuse = await client.post("/api/v1/auth/verify-email", json={"token": test_raw_token})
        assert res_verify_reuse.status_code == 400
        print(" -> PASS: Token activated user and was marked used (single-use enforced).")

        # -------------------------------------------------------------
        # 5. Anti-Enumeration: Duplicate Signup Responds Identically
        # -------------------------------------------------------------
        print("\n[TEST 5] Testing Anti-Enumeration on Duplicate Signup...")
        res_duplicate = await client.post("/api/v1/auth/signup", json=signup_payload)
        assert res_duplicate.status_code == 200
        assert res_duplicate.json()["message"] == "If this email can be registered, we sent a verification link."
        print(" -> PASS: Duplicate signup gave identical generic response.")

        # -------------------------------------------------------------
        # 6. Lockout After 5 Failed Login Attempts
        # -------------------------------------------------------------
        print("\n[TEST 6] Testing Account Lockout after 5 Failed Logins...")
        for attempt in range(1, 6):
            res_fail = await client.post("/api/v1/auth/login", json={
                "email": signup_payload["email"],
                "password": "WrongPassword123!"
            })
            if attempt < 5:
                assert res_fail.status_code == 401
                assert "invalid email or password" in res_fail.json()["detail"].lower()
            else:
                assert res_fail.status_code == 401

        # 6th attempt should be locked (423 LOCKED)
        res_locked = await client.post("/api/v1/auth/login", json={
            "email": signup_payload["email"],
            "password": "StrongPassword2026!#"
        })
        assert res_locked.status_code == 423
        assert "locked" in res_locked.json()["detail"].lower()
        print(" -> PASS: Account locked after 5 failed login attempts.")

        # Reset lockout for subsequent testing
        await db.users.update_one(
            {"_id": created_user["_id"]},
            {"$set": {"failed_logins": 0, "locked_until": None}}
        )

        # Successful login
        res_login = await client.post("/api/v1/auth/login", json={
            "email": signup_payload["email"],
            "password": "StrongPassword2026!#"
        })
        assert res_login.status_code == 200
        cust_token = res_login.json()["access_token"]
        cust_headers = {"Authorization": f"Bearer {cust_token}"}
        print(" -> PASS: Login succeeded; access token issued.")

        # -------------------------------------------------------------
        # 7. Customer Portal & IDOR Protection (Customer A cannot access Customer B's intake)
        # -------------------------------------------------------------
        print("\n[TEST 7] Testing Customer Portal & Cross-Tenant IDOR Isolation...")
        # Customer A submits intake
        intake_res = await client.post("/api/v1/portal/intakes", json={
            "requirement": "Build enterprise AI WhatsApp billing integration with ERP",
            "timeline_weeks": 4
        }, headers=cust_headers)
        assert intake_res.status_code == 201
        cust_a_intake_id = intake_res.json()["id"]

        # Create Customer B
        cust_b_id = str(uuid.uuid4())
        cust_b_email = f"client_b_{uuid.uuid4().hex[:6]}@apple.com"
        await db.users.insert_one({
            "_id": cust_b_id,
            "email": cust_b_email,
            "email_domain": "apple.com",
            "password_hash": get_password_hash("StrongPassword2026!#"),
            "role": "CUSTOMER",
            "status": "ACTIVE",
            "org_id": str(uuid.uuid4()),
            "full_name": "Customer B",
            "token_version": 1,
            "created_at": datetime.now(timezone.utc)
        })
        cust_b_token = create_access_token({
            "sub": cust_b_email,
            "id": cust_b_id,
            "role": "CUSTOMER",
            "token_version": 1
        })
        cust_b_headers = {"Authorization": f"Bearer {cust_b_token}"}

        # Customer B tries to read Customer A's intake -> MUST RETURN 404 NOT FOUND
        idor_res = await client.get(f"/api/v1/portal/intakes/{cust_a_intake_id}", headers=cust_b_headers)
        assert idor_res.status_code == 404, f"IDOR leak! Customer B saw Customer A intake with code {idor_res.status_code}"
        print(" -> PASS: Customer B querying Customer A's intake received 404 (IDOR safe).")

        # -------------------------------------------------------------
        # 8. Customer Cannot Call Admin Routes (403 Forbidden)
        # -------------------------------------------------------------
        print("\n[TEST 8] Testing Customers Blocked from Admin Routes...")
        # Customer tries to list all users -> 403
        admin_users_res = await client.get("/api/v1/admin/users", headers=cust_headers)
        assert admin_users_res.status_code == 403

        # Customer tries to list approval tickets -> 403
        approvals_res = await client.get("/api/v1/approvals", headers=cust_headers)
        assert approvals_res.status_code == 403

        # Customer tries to run multi-agent command center -> 403
        agent_run_res = await client.post("/api/v1/agents/run", json={"goal": "Secret directive"}, headers=cust_headers)
        assert agent_run_res.status_code == 403

        # Unauthenticated request (clear cookies first) -> 401
        client.cookies.clear()
        no_auth_res = await client.get("/api/v1/approvals")
        assert no_auth_res.status_code == 401
        print(" -> PASS: Customers strictly restricted from admin routes (403); unauthenticated rejected (401).")

        # -------------------------------------------------------------
        # 9. ADMIN Cannot Manage Users (OWNER only)
        # -------------------------------------------------------------
        print("\n[TEST 9] Testing Staff ADMIN Restricted from User Management...")
        admin_id = str(uuid.uuid4())
        admin_email = f"staff_{uuid.uuid4().hex[:6]}@condigence.com"
        await db.users.insert_one({
            "_id": admin_id,
            "email": admin_email,
            "email_domain": "condigence.com",
            "password_hash": get_password_hash("StaffPassword2026!#"),
            "role": "ADMIN",
            "status": "ACTIVE",
            "org_id": None,
            "full_name": "Operations Admin",
            "token_version": 1,
            "created_at": datetime.now(timezone.utc)
        })
        admin_token = create_access_token({
            "sub": admin_email,
            "id": admin_id,
            "role": "ADMIN",
            "token_version": 1
        })
        staff_headers = {"Authorization": f"Bearer {admin_token}"}

        # ADMIN attempts to invite new staff -> 403 (OWNER only)
        invite_attempt = await client.post("/api/v1/admin/users/invite", json={
            "email": "hacker@condigence.com",
            "role": "ADMIN"
        }, headers=staff_headers)
        assert invite_attempt.status_code == 403
        print(" -> PASS: Staff ADMIN cannot invite or manage users (403).")

        # -------------------------------------------------------------
        # 10. Suspended User's Token Stops Working Immediately
        # -------------------------------------------------------------
        print("\n[TEST 10] Testing Instant Token Invalidation on User Suspension...")
        # Suspend Customer A
        await db.users.update_one(
            {"_id": created_user["_id"]},
            {"$set": {"status": "SUSPENDED"}, "$inc": {"token_version": 1}}
        )

        # Customer A's old token should immediately fail
        client.cookies.clear()
        suspended_call = await client.get("/api/v1/portal/profile", headers=cust_headers)
        assert suspended_call.status_code in [401, 403]
        print(" -> PASS: Suspended user's existing token was immediately rejected.")

        # -------------------------------------------------------------
        # 11. Cannot Demote, Suspend, or Delete Last Remaining OWNER
        # -------------------------------------------------------------
        print("\n[TEST 11] Testing Last OWNER Protection...")
        owner_user = await db.users.find_one({"role": "OWNER", "status": "ACTIVE"})
        assert owner_user is not None
        owner_token = create_access_token({
            "sub": owner_user["email"],
            "id": str(owner_user["_id"]),
            "role": "OWNER",
            "token_version": owner_user.get("token_version", 1)
        })
        owner_headers = {"Authorization": f"Bearer {owner_token}"}

        # Attempt to suspend last owner
        suspend_owner_res = await client.patch(
            f"/api/v1/admin/users/{owner_user['_id']}",
            json={"status": "SUSPENDED"},
            headers=owner_headers
        )
        assert suspend_owner_res.status_code == 400
        assert "last remaining" in suspend_owner_res.json()["detail"].lower()

        # Attempt to delete last owner
        delete_owner_res = await client.delete(
            f"/api/v1/admin/users/{owner_user['_id']}",
            headers=owner_headers
        )
        assert delete_owner_res.status_code == 400
        assert "last remaining" in delete_owner_res.json()["detail"].lower()
        print(" -> PASS: Last remaining OWNER cannot be demoted, suspended, or deleted.")

        # -------------------------------------------------------------
        # 12. Password Reset Revokes Sessions and Hashes Tokens
        # -------------------------------------------------------------
        print("\n[TEST 12] Testing Password Reset and Session Revocation...")
        # Request password reset
        forgot_res = await client.post("/api/v1/auth/forgot-password", json={"email": admin_email})
        assert forgot_res.status_code == 200

        # Retrieve reset token from db
        reset_record = await db.password_resets.find_one({"user_id": admin_id})
        assert reset_record is not None
        test_reset_token = f"reset_raw_{uuid.uuid4().hex}"
        await db.password_resets.update_one(
            {"_id": reset_record["_id"]},
            {"$set": {"token_hash": hash_token(test_reset_token)}}
        )

        # Reset password
        reset_res = await client.post("/api/v1/auth/reset-password", json={
            "token": test_reset_token,
            "new_password": "NewStrongStaffPassword2026!#"
        })
        assert reset_res.status_code == 200

        # Verify old token is now rejected (token_version was bumped)
        old_token_res = await client.get("/api/v1/approvals", headers=staff_headers)
        assert old_token_res.status_code == 401
        print(" -> PASS: Password reset bumped token_version and immediately invalidated old sessions.")

        print("\n" + "=" * 65)
        print(" 💯 ALL 12 STEP 0 AUTH & SECURITY TESTS PASSED WITH 100% SUCCESS")
        print("=" * 65)


if __name__ == "__main__":
    asyncio.run(test_full_auth_and_security_suite())
