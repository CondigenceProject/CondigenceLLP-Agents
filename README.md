# Condigence LLP — AI Agentic Operations System

An autonomous, Human-In-The-Loop (HITL) multi-agent enterprise operations platform built for **Condigence LLP**. Incoming client requirements from **Google Forms, Gmail, Meta WhatsApp, or the Executive Dashboard** automatically orchestrate a 7-agent LangGraph fleet (`AI_CEO`, `CommsAgent`, `FinanceAgent`, `ComplianceAgent`, `HRAgent`, `AnalyticsAgent`, and `Hero ProjectAgent`) to produce complete **Interactive MVP Solution Blueprints, 18% GST Commercial Quotations, Indian Law SOWs, Team Staffing Rosters, Margin Analytics, and Branded Client Proposal PDFs** — staged behind graded autonomy (`L0`–`L3`) before external release.

---

## Key Capabilities

- **7-Agent Autonomous Fleet (LangGraph):** Orchestrated end-to-end delivery from requirement triage to sprint planning.
- **Hero `ProjectAgent` (Solutions Architect):** Generates 3 end-to-end User Journeys, System Architecture Blueprints, Interactive Prototype Flows, P0 vs P1 Scope boundaries, and 3-Milestone Agile Sprint Plans.
- **Multi-Channel Inbound Intake (`EVT-01` & `EVT-02`):**
  - Real-time Google Form Webhook (`POST /api/v1/webhooks/form`)
  - 24/7 Background Gmail Inbox Polling Scheduler (`app/services/scheduler_service.py`)
  - Meta WhatsApp Cloud API Webhook (`GET`/`POST /api/v1/webhooks/whatsapp`)
  - Prompt Injection Sanitizer (`EVT-03`) & 1-hour deduplication guard
- **Graded Autonomy & Delegated Governance (`policy.yaml`):**
  - **L0 / L1:** Internal planning, sanitization, domain reports, and intake ingestion run autonomously.
  - **L2 (`Delegate to AI CEO`):** Admins can delegate standard packages (`<= ₹2,00,000`, gross margin `>= 50%`, verified SOW) to the AI CEO for instant autonomous sign-off so operations never stall.
  - **L3:** High-value overrides, payroll, and statutory filings enforce strict Founder/Owner approval.
- **One-Click Branded Proposal PDFs:** Streams executive-ready multi-page proposals via `GET /api/v1/approvals/{ticket_id}/pdf` using ReportLab.
- **Persistent Cloud State (MongoDB Atlas):** Stores `users`, `sessions`, `intakes`, `tasks`, `approvals`, `audit_logs`, and `integrations_tokens` across server restarts.
- **Claude Desktop MCP Integration:** Exposes 7 live operational tools via `mcp_server.py`.

---

## Documentation Suite

| Document | Purpose |
|---|---|
| [`README.md`](./README.md) | Project overview, setup, API reference, Mermaid & Waterfall diagrams |
| [`AGENT.md`](./AGENT.md) | Full specification of all 7 active agents, evaluator retry gates, and L0–L3 policies |
| [`ARCHITECTURE.md`](./ARCHITECTURE.md) | Deep-dive Mermaid State, ER, and Execution Waterfall diagrams |

---

## System Architecture Diagram (Mermaid)

```mermaid
flowchart TD
    subgraph Inbound["1. Inbound Client Channels"]
        GF["Google Form (Apps Script Webhook)"]
        GM["Gmail Inbox (OAuth2 + 24/7 Poller)"]
        WA["Meta WhatsApp Cloud Webhook"]
        UI["Executive War Room UI / Claude MCP"]
    end

    subgraph Guard["2. Security & Ingestion Layer"]
        SEC["EVT-03 Prompt Injection Sanitizer"]
        DEDUP["1-Hour Deduplication & Atlas Correlation"]
    end

    subgraph Graph["3. LangGraph Orchestrator (with ORC-02 Retry Gate)"]
        CEO["AI_CEO: Strategic Router"]
        COMMS["CommsAgent: MVP Modules & Email Draft"]
        FIN["FinanceAgent: Rate Cards, 18% GST & Milestones"]
        COMP["ComplianceAgent: SOW, NDA & MCA Dates"]
        HR["HRAgent: Engineering Staffing Roster"]
        ANL["AnalyticsAgent: Unit Economics & 57%+ Margin"]
        PRJ["Hero ProjectAgent: User Journeys & Architecture"]
    end

    subgraph Governance["4. Governance & Persistence (MongoDB Atlas)"]
        TICKET["Stage PROJECT_PACKAGE in Atlas approvals"]
        POLICY{"policy.yaml Gate (L0-L3)"}
        OWNER["Owner Manual Approve"]
        L2["Admin -> Delegate to AI CEO (L2 Auto-Sign)"]
    end

    subgraph Delivery["5. Client Release & Tracking"]
        PDF["ReportLab Branded Proposal PDF"]
        MAIL["Gmail Live Proposal Dispatch"]
        REPORT["Agent Domain Reports (Done vs Pending)"]
    end

    GF --> SEC
    GM --> SEC
    WA --> SEC
    UI --> CEO
    SEC --> DEDUP --> CEO

    CEO --> COMMS --> FIN --> COMP --> HR --> ANL --> PRJ --> TICKET
    TICKET --> POLICY
    POLICY -->|"L3 / Manual"| OWNER
    POLICY -->|"L2 Qualified"| L2
    OWNER --> PDF
    OWNER --> MAIL
    L2 --> PDF
    L2 --> MAIL
    TICKET --> REPORT
```

---

## End-to-End Request Sequence (Mermaid)

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant Webhook as FastAPI Webhook / Scheduler
    participant Guard as InboundService (EVT-03)
    participant CEO as AI_CEO & LangGraph Fleet
    participant Eval as SupervisorEvaluator (ORC-02)
    participant Atlas as MongoDB Atlas
    participant Gate as HITL / policy.yaml (L2-L3)
    participant Out as Gmail + PDF Service

    Client->>Webhook: Submit Requirement (Form / Gmail / WhatsApp)
    Webhook-->>Client: 200 ACCEPTED (<100ms non-blocking ACK)
    Webhook->>Guard: Dispatch background inquiry processing
    Guard->>Guard: Sanitize injection patterns & check 1h duplicates
    Guard->>Atlas: Insert intake record (PENDING_REVIEW)
    Guard->>CEO: Launch 7-Agent StateGraph
    loop For Each Specialist Agent
        CEO->>Eval: Validate structured output (GST, SOW IP, margin)
        alt Validation Fails
            Eval-->>CEO: Retry worker once with feedback
        end
    end
    CEO->>Atlas: Persist task history & PROJECT_PACKAGE approval ticket
    Gate->>Atlas: Owner approves OR Admin delegates to AI CEO (L2 check)
    Gate->>Out: Generate Proposal PDF & send official email via Gmail
    Out-->>Client: Receives MVP Blueprint, Architecture, Quote & SOW
```

---

## Waterfall Execution & Delivery Flow

The system follows a strict sequential **Operational Waterfall** so downstream financial, legal, and staffing numbers depend deterministically on validated upstream scope — eliminating LLM hallucinations:

```mermaid
flowchart LR
    S1["Stage 1: Capture & Sanitize\n(Form / Gmail / WA -> EVT-03)"]
    S2["Stage 2: Strategic Triage\n(AI_CEO Entity & Route Plan)"]
    S3["Stage 3: MVP Scoping\n(CommsAgent P0 Features)"]
    S4["Stage 4: Commercial Math\n(FinanceAgent + 18% GST)"]
    S5["Stage 5: Legal Compliance\n(ComplianceAgent SOW & MCA)"]
    S6["Stage 6: Staffing & Margin\n(HRAgent + Analytics >=55%)"]
    S7["Stage 7: Hero Architecture\n(ProjectAgent Journeys & WBS)"]
    S8["Stage 8: Governance & Release\n(HITL / L2 CEO -> PDF + Gmail)"]

    S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7 --> S8
```

### Waterfall Stage Breakdown (Sequential Dependencies)

| Stage | Owner | Input Dependency | Deterministic Output Gate |
|---|---|---|---|
| **1. Intake** | `InboundService` | Raw Form / Email / WhatsApp text | Sanitized text, customer matched, saved to `db.intakes` |
| **2. Triage** | `AI_CEO` | Sanitized requirement | Extracted client/project entities + agent chain |
| **3. Scope** | `CommsAgent` | Strategic plan | Phase 1 MVP modules, effort days, draft email |
| **4. Pricing** | `FinanceAgent` | Effort days + scope | Rate cards, 10% buffer, 18% GST, 40/40/20 milestones |
| **5. Legal** | `ComplianceAgent` | Project scope + quote | SOW number, IP assignment, 3-yr NDA, DPDP Act 2023 |
| **6. Staffing & ROI** | `HRAgent` + `AnalyticsAgent` | Effort + revenue | Role roster + verified gross margin (`>= 55%`) |
| **7. MVP Blueprint** | `ProjectAgent` | Approved scope + quote + staffing | 3 User Journeys, Architecture, Prototype Flow, 3-Milestone WBS |
| **8. Release** | `HITL` / `PolicyEngine` | Complete `PROJECT_PACKAGE` | Signed `L2`/`L3` authorization, Gmail dispatch, PDF stream |

---

## Tech Stack

- **Backend:** Python 3.12, FastAPI, LangGraph, LangChain, Pydantic v2, ReportLab
- **LLMs:** Multi-tier resilient failover (`app/core/llm.py`) supporting Groq, Google Gemini, and OpenAI
- **Database & Persistence:** MongoDB Atlas (Motor async driver), Redis (optional cache), Kafka (optional event bus)
- **Frontend:** React 19, Vite, Lucide Icons (`frontend/`)
- **Integrations:** Google Workspace OAuth2 (Gmail API v1, Google Sheets API v4), Meta WhatsApp Cloud API, Claude Desktop MCP (`mcp_server.py`)
- **Cloud Hosting:** Render (`https://condigencellp-agents.onrender.com`)

---

## Quick Start (Local Development)

### 1. Backend Setup
```bash
# Activate virtual environment
.venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Configure .env (copy values and set MONGODB_URI, GROQ_API_KEY/GEMINI_API_KEY, etc.)
# Bootstrap owner user if fresh DB
python scripts/create_owner.py

# Run FastAPI backend
python main.py
```
Backend runs at `http://localhost:8000` (API Docs: `http://localhost:8000/docs`, Health: `http://localhost:8000/health`).

### 2. Frontend Dashboard Setup
```bash
cd frontend
npm install
npm run dev
```
Dashboard runs at `http://localhost:5173`. Default owner login is configured via `OWNER_EMAIL` / `OWNER_PASSWORD` in `.env`.

### 3. Claude Desktop MCP Server
Ensure `mcp_server.py` is registered in `claude_desktop_config.json` to invoke `condigence_run_directive`, `condigence_list_approvals`, `condigence_resolve_approval`, and `condigence_get_system_status` directly from Claude Desktop.

---

## Key API Endpoints

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/health` | Public | Live API, MongoDB Atlas, Redis & Kafka health status |
| `POST` | `/api/v1/auth/login` | Public | JWT (24h) + rotating 14-day refresh token login |
| `POST` | `/api/v1/webhooks/form` | Public | Non-blocking Google Form / Apps Script webhook |
| `GET`/`POST` | `/api/v1/webhooks/whatsapp` | Public | Meta WhatsApp Cloud API challenge & inbound message webhook |
| `POST` | `/api/v1/agents/run` | Admin/Owner | Execute the full 7-agent LangGraph pipeline |
| `GET` | `/api/v1/agents/tasks` | Admin/Owner | List persistent execution history from MongoDB Atlas |
| `GET` | `/api/v1/agents/domain-reports` | Admin/Owner | Live Done vs Pending operational report for every agent |
| `GET` | `/api/v1/agents/alerts` | Admin/Owner | 24/7 Watchdog status, Gmail poller heartbeat & pending alerts |
| `GET` | `/api/v1/approvals` | Admin/Owner | List staged HITL approval tickets |
| `POST` | `/api/v1/approvals/{id}/action` | Admin/Owner | `APPROVE`, `REJECT`, `MODIFY`, or `DELEGATE_CEO` (L2 Policy) |
| `GET` | `/api/v1/approvals/{id}/pdf` | Admin/Owner | Download branded Client Proposal & MVP Blueprint PDF |
| `GET` | `/api/v1/connectors/google/auth-url` | Admin/Owner | Start Google Workspace OAuth2 consent flow |
