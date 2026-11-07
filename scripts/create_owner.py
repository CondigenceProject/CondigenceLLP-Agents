#!/usr/bin/env python3
"""
Condigence LLP - Owner Bootstrap Script
Initializes the primary system OWNER in MongoDB.
Refuses to overwrite an existing OWNER unless --force is provided.
"""
import sys
import os
import argparse
import asyncio
import getpass
import uuid
from datetime import datetime, timezone

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import settings
from app.core.db import db_manager
from app.core.security import get_password_hash
from app.core.password_policy import validate_password_policy


async def bootstrap_owner(email: str = None, password: str = None, force: bool = False):
    print("=" * 65)
    print(" Condigence LLP - System Owner Bootstrap")
    print("=" * 65)

    # 1. Connect to MongoDB
    await db_manager.connect()
    db = db_manager.get_database()
    if db is None:
        print("[ERROR] Could not establish connection to MongoDB.")
        sys.exit(1)

    # 2. Check if an OWNER already exists
    existing_owner = await db.users.find_one({"role": "OWNER"})
    if existing_owner and not force:
        print(f"[REJECTED] An OWNER already exists in database: {existing_owner.get('email')}")
        print("To overwrite or re-initialize, re-run with --force.")
        await db_manager.disconnect()
        sys.exit(1)

    # 3. Resolve Email
    target_email = email or os.getenv("OWNER_EMAIL") or settings.OWNER_EMAIL
    if not target_email:
        target_email = input("Enter Owner Email Address: ").strip()

    target_email = target_email.lower().strip()
    if not target_email or "@" not in target_email:
        print("[ERROR] Invalid email address format.")
        await db_manager.disconnect()
        sys.exit(1)

    # 4. Resolve Password
    target_password = password or os.getenv("OWNER_PASSWORD") or settings.OWNER_PASSWORD
    if not target_password:
        target_password = getpass.getpass("Enter Owner Password (min 12 chars): ")
        confirm_password = getpass.getpass("Confirm Owner Password: ")
        if target_password != confirm_password:
            print("[ERROR] Passwords do not match.")
            await db_manager.disconnect()
            sys.exit(1)

    # Validate password policy
    try:
        validate_password_policy(target_password, target_email)
    except Exception as e:
        print(f"[ERROR] Password policy validation failed: {e}")
        await db_manager.disconnect()
        sys.exit(1)

    # 5. Hash password with bcrypt cost >= 12
    password_hash = get_password_hash(target_password)
    domain = target_email.split("@")[1].lower()
    now = datetime.now(timezone.utc)

    owner_doc = {
        "_id": str(uuid.uuid4()),
        "email": target_email,
        "email_domain": domain,
        "password_hash": password_hash,
        "role": "OWNER",
        "status": "ACTIVE",
        "org_id": None,
        "full_name": "Condigence Owner",
        "phone": None,
        "failed_logins": 0,
        "locked_until": None,
        "created_at": now,
        "last_login_at": None,
        "verified_at": now,
        "created_by": "bootstrap_script",
        "token_version": 1,
        "approval_limits": {"unlimited": True}
    }

    if existing_owner and force:
        print(f"[INFO] Updating existing OWNER ({existing_owner.get('email')})...")
        await db.users.update_one(
            {"_id": existing_owner["_id"]},
            {
                "$set": {
                    "email": target_email,
                    "email_domain": domain,
                    "password_hash": password_hash,
                    "status": "ACTIVE",
                    "verified_at": now,
                    "token_version": existing_owner.get("token_version", 1) + 1
                }
            }
        )
    else:
        # Check if email is already used by another role
        user_by_email = await db.users.find_one({"email": target_email})
        if user_by_email:
            await db.users.update_one(
                {"email": target_email},
                {"$set": {"role": "OWNER", "status": "ACTIVE", "password_hash": password_hash}}
            )
        else:
            await db.users.insert_one(owner_doc)

    # Record immutable audit entry
    await db.audit_logs.insert_one({
        "_id": str(uuid.uuid4()),
        "timestamp": now.isoformat(),
        "actor": target_email,
        "actor_type": "HUMAN",
        "action": "BOOTSTRAP_OWNER",
        "details": {
            "email": target_email,
            "role": "OWNER",
            "forced": force
        },
        "status": "SUCCESS"
    })

    print(f"\n[SUCCESS] Owner account successfully initialized: {target_email} (ACTIVE)")
    print("=" * 65)

    await db_manager.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bootstrap Condigence System Owner")
    parser.add_argument("--email", help="Owner email address")
    parser.add_argument("--password", help="Owner password (min 12 chars)")
    parser.add_argument("--force", action="store_true", help="Force overwrite existing OWNER")
    args = parser.parse_args()

    asyncio.run(bootstrap_owner(email=args.email, password=args.password, force=args.force))
