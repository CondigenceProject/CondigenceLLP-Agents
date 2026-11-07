# 🔐 Condigence LLP — Enterprise Multi-Role Authentication & Customer System (Step 0)

> **Document Version:** 1.0  
> **Target System:** Condigence Multi-Agent Operations System  
> **Status:** Production-Grade Security Layer

---

## 1. System Roles & Access Control

Condigence LLP enforces strict server-side role assignment and privilege separation across three primary roles:

| Role | Target Identity | Permissions & Scope |
|---|---|---|
| **`OWNER`** | System Founders & Managing Partners | **Full administrative control**: User management (invite, promote, demote, suspend), connector configuration, policy editor, approvals, global kill-switch, audit logs, and agent management. |
| **`ADMIN`** | Operations & Project Staff | **Operational control**: Review intakes, monitor agent executions, review pending deliverables, approve milestone tickets within assigned approval limits. *(Cannot invite or manage users).* |
| **`CUSTOMER`** | Enterprise Clients & Inbound Requesters | **Tenant-isolated portal**: View only their own intake requests, track project status timelines, view released proposals/quotes, communicate with the team, and update their profile. *(Cannot see internal margins, employee wages, staffing rosters, or audit logs).* |

> [!IMPORTANT]
> **Strict Server-Side Enforcement**: No request body field is ever permitted to define or alter a user's `role`, `status`, `org_id`, or `approval_limits`. Any client-submitted privilege escalation attempts are strictly ignored by Pydantic models.

---

## 2. MongoDB Data Model & Cryptographic Storage

All persistence is backed by MongoDB collections with automated indexing and TTL expiration:

### `users` Collection
Stores persistent identities. Passwords are never stored in plain text; they are hashed with **bcrypt (cost $\ge 12$)**.
```json
{
  "_id": "uuid-v4-string",
  "email": "contact@clientcompany.com",
  "email_domain": "clientcompany.com",
  "password_hash": "$2b$12$...",
  "role": "CUSTOMER",
  "status": "ACTIVE",
  "org_id": "org-uuid-v4",
  "full_name": "Jane Doe",
  "phone": "+919876543210",
  "failed_logins": 0,
  "locked_until": null,
  "created_at": "2026-11-05T12:00:00Z",
  "last_login_at": "2026-11-05T13:00:00Z",
  "verified_at": "2026-11-05T12:05:00Z",
  "created_by": "self_signup",
  "token_version": 1,
  "approval_limits": {}
}
```
* **Indexes**: `email` (Unique), `org_id`, `role`, `status`.

### `organizations` Collection
Groups users from the same official business domain:
```json
{
  "_id": "org-uuid-v4",
  "name": "Client Company Ltd",
  "domain": "clientcompany.com",
  "status": "ACTIVE",
  "created_at": "2026-11-05T12:00:00Z"
}
```
* **Index**: `domain` (Unique).

### Token Security Rule
> [!CAUTION]
> **Zero Raw Tokens in Storage**: The database **NEVER** stores raw verification, password-reset, invitation, or refresh tokens. Only cryptographically secure **SHA-256 hex digests** (`token_hash`) are persisted. If the database is compromised, tokens cannot be forged or replayed.

* **`email_verifications`**: `{_id, user_id, token_hash, expires_at (TTL 24h), used_at}`
* **`invites`**: `{_id, email, role, approval_limits, invited_by, token_hash, expires_at (TTL 72h), used_at}`
* **`password_resets`**: `{_id, user_id, token_hash, expires_at (TTL 1h), used_at}`
* **`sessions`**: `{_id, user_id, refresh_token_hash, user_agent, ip, expires_at (14d), revoked_at}`

---

## 3. Owner Bootstrap Procedure

Before launching production or customer signup, the initial `OWNER` account must be bootstrapped into the MongoDB cluster using the dedicated CLI tool:

```powershell
# Interactive bootstrap (prompts for email and secure password)
python scripts/create_owner.py

# Non-interactive bootstrap (CI/CD or automated setup)
python scripts/create_owner.py --email admin@condigence.com --password "YourSuperSecurePassword2026!#"
```

### Safety Guard
The script automatically queries the database:
- If an active `OWNER` already exists, it **refuses to run** and exits with code 1.
- To re-initialize an existing owner, the explicit `--force` flag must be passed.

---

## 4. Official Email Validation Pipeline

Condigence LLP requires verified business identities. Public customer registration strictly enforces a 6-stage validation pipeline:

```mermaid
flowchart TD
    A[Customer Email Input] --> B[1. Syntax & Lowercase Normalization]
    B --> C{2. In Admin Allowlist?}
    C -->|Yes| G[6. DNS MX Record Check]
    C -->|No| D{3. In Admin Blocklist?}
    D -->|Yes| E[Reject 400: Abusive Domain]
    D -->|No| F{4. Free / Personal Provider?}
    F -->|Yes: gmail/yahoo/etc.| H[Reject 400: Use Company Email]
    F -->|No| I{5. Disposable / Temp Domain?}
    I -->|Yes: mailinator/etc.| J[Reject 400: Temp Emails Banned]
    I -->|No| G
    G -->|Valid MX Server| K[Allow Registration]
    G -->|No MX Server| L[Reject 400: Invalid Mail Server]
    G -->|DNS Timeout| M[Error 503: Retry Later]
```

1. **Syntax Normalization**: Verified via `email-validator` and normalized to lowercase.
2. **Admin Allowlist**: Configured in `config/email_domain_allowlist.txt`. Allows legitimate small business partners that use custom domains.
3. **Admin Blocklist**: Configured in `config/email_domain_blocklist.txt`. Instantly drops known malicious domains.
4. **Free Email Provider Blocklist**: Configured in `config/free_email_domains.txt` (`gmail.com`, `yahoo.com`, `outlook.com`, `icloud.com`, etc.). Returns:  
   *"Please use your official company email address. Free email providers are not allowed for business accounts."*
5. **Disposable Domains**: Configured in `config/disposable_email_domains.txt` (`mailinator.com`, `guerrillamail.com`, etc.).
6. **DNS MX Verification**: Resolves live mail exchange records via `dnspython` with a 3.5s timeout. If DNS lookup times out, returns HTTP 503 rather than failing open.

---

## 5. Security & Anti-Abuse Controls

### Anti-Enumeration
When a user signs up with an email address that is already registered, the API **never** leaks that the account exists. It responds with the exact same generic message:  
`"If this email can be registered, we sent a verification link."`  
The backend sends an automated notification email to the existing user alerting them that a signup was attempted and providing a direct login/password-reset link.

### Account Lockout
- **Threshold**: 5 consecutive failed login attempts.
- **Action**: Account status is temporarily locked for 15 minutes (`locked_until`).
- **Timing Protection**: Constant-time dummy password hashing (`dummy_verify`) executes even if the email does not exist in the database, preventing timing analysis side-channel attacks.

### Token Revocation via `token_version`
Each user document contains an integer `token_version`.
- When an account is suspended, role changed, or password reset, `token_version` is incremented (`$inc: {token_version: 1}`).
- On **every incoming API request**, `get_current_user` compares the `token_version` in the JWT claims with the database document.
- If they do not match, the token is **immediately rejected with 401 Unauthorized**.

### Last Owner Invariant
The system protects against catastrophic lockout:
- An `OWNER` cannot demote, suspend, or delete the last remaining active `OWNER`.
- Requests attempting this return HTTP 400 Bad Request.

---

## 6. API Endpoints Reference

### Public Authentication (`/api/v1/auth`)
- `POST /api/v1/auth/signup`: Customer registration with official business email.
- `POST /api/v1/auth/verify-email`: Verifies account using single-use 24h token.
- `POST /api/v1/auth/resend-verification`: Resends verification link (rate limited).
- `POST /api/v1/auth/login`: Issues 15-minute access JWT + 14-day rotating refresh token.
- `POST /api/v1/auth/refresh`: Rotates refresh token (detects reuse & revokes compromised sessions).
- `POST /api/v1/auth/logout`: Revokes active refresh session and clears auth cookies.
- `POST /api/v1/auth/forgot-password`: Dispatches 1-hour password reset token.
- `POST /api/v1/auth/reset-password`: Sets new password and revokes all active sessions.
- `POST /api/v1/auth/accept-invite`: Accepts staff invitation link to activate `ADMIN` account.
- `GET /api/v1/auth/me`: Retrieves current authenticated user profile.

### Admin User Management (`/api/v1/admin/users`) — `OWNER` Only
- `POST /api/v1/admin/users/invite`: Invites new staff member as `ADMIN`.
- `GET /api/v1/admin/users`: Lists all users across the organization.
- `PATCH /api/v1/admin/users/{user_id}`: Updates role, status (ACTIVE/SUSPENDED), or limits.
- `POST /api/v1/admin/users/{user_id}/revoke-sessions`: Terminates all sessions for a user.
- `DELETE /api/v1/admin/users/{user_id}`: Deletes user account (guarded by last owner rule).

### Customer Portal (`/api/v1/portal`) — `CUSTOMER` Only
- `GET /api/v1/portal/intakes`: Lists requests belonging to caller's org/id.
- `GET /api/v1/portal/intakes/{id}`: Returns intake details (returns 404 for other customers' IDs).
- `POST /api/v1/portal/intakes`: Submits project request (name, email, company prefilled from token).
- `GET /api/v1/portal/proposals`: Views released proposals (internal margins & wages redacted).
- `GET /api/v1/portal/profile`: Returns verified account profile.
- `PATCH /api/v1/portal/profile`: Updates full name and phone number.

