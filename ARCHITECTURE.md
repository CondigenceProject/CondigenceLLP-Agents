# ARCHITECTURE.md — Technical Architecture & Visual Diagrams

This document provides the complete technical architecture, state transitions, MongoDB Atlas schema, and waterfall execution topology for the **Condigence AI Operations System**.

---

## 1. End-to-End Execution Waterfall Diagram

Every client requirement flows through an 8-stage deterministic waterfall designed so that pricing, legal clauses, staffing, and delivery plans remain mathematically consistent:

```mermaid
flowchart TD
    W1["Stage 1: Multi-Channel Capture\nGoogle Forms | Gmail | WhatsApp | Dashboard"]
    W2["Stage 2: Inbound Security & Identity\nEVT-03 Injection Guard + 1h Dedup + Atlas User Lookup"]
    W3["Stage 3: Strategic Orchestration\nAI_CEO Decomposes Goal & Routes Worker Chain"]
    W4["Stage 4: Scope & Communication\nCommsAgent Builds P0 Modules & Client Email Draft"]
    W5["Stage 5: Commercial & Legal Computation\nFinanceAgent (18% GST) -> ComplianceAgent (SOW & IP)"]
    W6["Stage 6: Staffing, Margin & Hero Blueprint\nHRAgent -> AnalyticsAgent (>=55%) -> ProjectAgent (User Journeys & WBS)"]
    W7["Stage 7: Graded Autonomy Governance\nAtlas Approval Ticket -> Owner Approve OR Admin Delegate to AI CEO (L2)"]
    W8["Stage 8: Client Delivery\nReportLab Branded Proposal PDF + Live Gmail Dispatch"]

    W1 --> W2 --> W3 --> W4 --> W5 --> W6 --> W7 --> W8
```

---

## 2. Approval Ticket & Autonomy State Machine (`stateDiagram-v2`)

```mermaid
stateDiagram-v2
    [*] --> PROCESSING: Inquiry Received (Webhook / Scheduler / UI)
    PROCESSING --> VALIDATING: Worker Executes
    VALIDATING --> PROCESSING: ORC-02 Evaluator Fails (Retry 1x)
    VALIDATING --> PENDING: Package Complete & Persisted in Atlas

    state PENDING {
        [*] --> AwaitingReview
        AwaitingReview --> L2Check: Admin Clicks Delegate to AI CEO
        L2Check --> AutoApproved: Policy Pass (Margin >= 50% & SOW Valid)
        L2Check --> EscalatedToOwner: Policy Reject (L3 / Low Margin -> 403)
    }

    PENDING --> APPROVED: Owner Clicks Approve OR L2 AutoApproved
    PENDING --> MODIFIED: Owner Edits Payload & Saves
    PENDING --> REJECTED: Owner Clicks Reject

    APPROVED --> DELIVERED: Proposal Email Sent & PDF Ready
    MODIFIED --> DELIVERED: Updated Package Released
    REJECTED --> [*]
    DELIVERED --> [*]
```

---

## 3. MongoDB Atlas Data Model (`erDiagram`)

All critical operational state persists in MongoDB Atlas (`condigence_ops`) so container restarts on Render cause zero data loss:

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : "authenticates"
    ORGANIZATIONS ||--o{ USERS : "contains"
    USERS ||--o{ INTAKES : "submits"
    INTAKES ||--o| TASKS : "triggers"
    TASKS ||--o{ APPROVALS : "stages"
    TASKS ||--o{ AUDIT_LOGS : "records"

    USERS {
        string _id PK
        string email
        string password_hash
        string role
        string status
        int token_version
    }
    SESSIONS {
        string _id PK
        string user_id FK
        string refresh_token_hash
        datetime expires_at
        datetime revoked_at
    }
    INTAKES {
        string _id PK
        string source
        string email
        string company
        string requirement
        string task_id FK
        datetime created_at
    }
    TASKS {
        string _id PK
        string goal
        string status
        json artifacts
        json steps
        datetime created_at
    }
    APPROVALS {
        string _id PK
        string task_id FK
        string approval_type
        string status
        json payload
        string resolved_by
        datetime created_at
    }
    AUDIT_LOGS {
        string _id PK
        string actor_id
        string actor_type
        string action
        string status
        json details
        datetime timestamp
    }
    INTEGRATIONS_TOKENS {
        string _id PK
        string token_json
        datetime updated_at
    }
```

---

## 4. Implementation & Maturity Waterfall (Phase Progression)

```mermaid
flowchart LR
    P0["Phase 0: Security & Persistence\n95% Complete\n(Bcrypt 12, 24h JWT, Atlas Approvals/Tasks/Tokens)"]
    P1["Phase 1: Autonomy & Triggers\n80% Complete\n(Google Forms, 24/7 Gmail Poller, WA Webhook, policy.yaml L2, ORC-02)"]
    P2["Phase 2: Operations & Hero Delivery\n65% Complete\n(Hero ProjectAgent, Proposal PDF Export, Domain Reports, PineCone RAG Pending)"]
    P3["Phase 3: Full 12-Agent Fleet\n30% Complete\n(7 Core Active; Sales, Marketing, Support, Legal, EngOps Scheduled)"]
    P4["Phase 4: Multi-Tenant SaaS\n25% Complete\n(Customer IDOR Portal Live; Billing & Self-Serve Onboarding Pending)"]

    P0 --> P1 --> P2 --> P3 --> P4
```

---

## 5. Resilience, Security & 24/7 Operations Layer

1. **LLM Resilient Failover (`app/core/llm.py`):**
   - Configured with `max_retries=0` and `timeout=15.0` so rate-limit (`429`) responses do not stall multi-agent loops, failing over immediately to secondary providers or deterministic fallbacks.
2. **Ephemeral Cloud Token Survival (`app/integrations/google/google_client.py`):**
   - Google OAuth tokens are mirrored to `db.integrations_tokens` in MongoDB Atlas and automatically restored on server startup or scheduler heartbeat, surviving Render container redeploys.
   - Client secrets can also be supplied directly via the `GOOGLE_CREDENTIALS_JSON` environment variable.
3. **24/7 Background Scheduler (`app/services/scheduler_service.py`):**
   - Managed inside FastAPI's `lifespan` context; polls unread Gmail inquiries every 120 seconds, runs inbound sanitization (`EVT-03`), dispatches the 7-agent pipeline, and marks emails read to prevent duplicate runs.
4. **Branded PDF Generation (`app/services/pdf_service.py`):**
   - Compiles complete client-ready PDF documents in memory (`io.BytesIO`) without relying on disk temp files or external binaries.
