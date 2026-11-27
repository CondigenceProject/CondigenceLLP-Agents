# AGENT.md — Condigence Autonomous Agent Fleet Guide

This document defines every autonomous agent in the Condigence LLP Operations System, their execution contracts, deterministic guardrails, `SupervisorEvaluator` validation rules, and `policy.yaml` graded autonomy governance.

---

## 1. Execution Model (`AgentState` & `orchestrator.py`)

All agents share a typed `AgentState` (`app/agents/state.py`) orchestrated via a compiled LangGraph `StateGraph` (`app/agents/supervisor/orchestrator.py`):

1. **`AI_CEO`** analyzes the directive or inbound inquiry (`app/agents/ceo/agent.py`), extracts entities, and sets `identified_agents`.
2. Worker nodes execute sequentially in deterministic dependency order:
   `AI_CEO` -> `CommsAgent` -> `FinanceAgent` -> `ComplianceAgent` -> `HRAgent` -> `AnalyticsAgent` -> `ProjectAgent` -> `END`
3. **Quality Gate (`ORC-02`):** `CommsAgent`, `FinanceAgent`, and `ComplianceAgent` run through `_execute_validated()`, which invokes `SupervisorEvaluator.validate_step()` (`app/agents/supervisor/evaluator.py`). If validation fails, the worker automatically retries once before proceeding.
4. Every agent inherits from `BaseWorkerAgent` (`app/agents/workers/base.py`) and logs structured actions directly to MongoDB `audit_logs` via `self.log_action(...)`.

---

## 2. Active Agent Fleet Specifications (7 Operational Agents)

### 2.1 `AI_CEO` — Strategic Orchestrator
- **Module:** `app/agents/ceo/agent.py`
- **Role:** Parses directives, detects client leads vs internal operations (payroll, MCA compliance, Notion sync), and selects the optimal worker pipeline.
- **Guardrail:** Any client inquiry (`raw requirement`, `mvp`, `quotation`, `bot`, `app`, `build`, `scope`) forces the complete 6-worker project pipeline ending with `ProjectAgent`.
- **Autonomy:** Can also act as L2 Approver when an Admin clicks **Delegate to AI CEO** (`app/core/policy.py`).

### 2.2 `CommsAgent` — Product Scoping & Client Communications
- **Module:** `app/agents/workers/comms_agent.py`
- **Action Logged:** `FORMULATE_MVP_PROPOSAL`, `DRAFT_CLIENT_EMAIL`
- **Outputs (`artifacts`):** `mvp_proposal` (P0 feature modules, effort days, timeline weeks, contact email), `comms_draft` (`recipient`, `subject`, `body`).
- **Evaluator Rule:** Draft email body must exist and be at least 10 characters long.

### 2.3 `FinanceAgent` — Commercial Pricing & 18% GST Engine
- **Module:** `app/agents/workers/finance_agent.py`
- **Action Logged:** `GENERATE_MARKET_QUOTATION`, `CREATE_INVOICE_DRAFT`
- **Deterministic Rules:**
  - Computes itemized engineering effort + 10% contingency buffer + cloud allowance.
  - Strictly enforces **18% GST** and standard **40% Kickoff / 40% Beta Demo / 20% Production Sign-off** milestone billing.
- **Outputs (`artifacts`):** `quotation` (`line_items`, `subtotal`, `gst_amount`, `grand_total`, `currency`), `invoice_draft`.
- **Evaluator Rule:** `grand_total` / `total_amount` must be strictly `> 0`.

### 2.4 `ComplianceAgent` — Legal SOW & MCA Statutory Calendar
- **Module:** `app/agents/workers/compliance_agent.py`
- **Action Logged:** `GENERATE_PROJECT_SOW`, `CHECK_STATUTORY_COMPLIANCE`
- **Deterministic Rules:**
  - Enforces Indian Law governance (`Laws of India`), 3-year mutual NDA, DPDP Act 2023 compliance, 30-day warranty, and explicit IP assignment upon settlement.
  - Enforces exact MCA LLP calendar dates (no hallucinated dates): **Form 11** (May 30), **Form 8** (Oct 30), **DIR-3 KYC** (Sept 30), **ITR** (Oct 31) with INR 100/day penalty math.
- **Outputs (`artifacts`):** `project_sow`, `compliance_filing`.
- **Evaluator Rule:** `project_sow` must contain a valid `ip_assignment` clause.

### 2.5 `HRAgent` — Engineering Staffing & Talent Roster
- **Module:** `app/agents/workers/hr_agent.py`
- **Action Logged:** `ALLOCATE_PROJECT_RESOURCES`, `CALCULATE_PAYROLL`
- **Deterministic Rules:** Maps required effort to real role hourly rates (AI Architect, Fullstack Engineer, UI/UX Designer, DevOps Engineer) and calculates direct wage costs without invention.
- **Outputs (`artifacts`):** `resource_allocation` (`staffing_roster`, `total_wage_cost`).

### 2.6 `AnalyticsAgent` — Profitability & Unit Economics
- **Module:** `app/agents/workers/analytics_agent.py`
- **Action Logged:** `EVALUATE_PROJECT_MARGINS`
- **Deterministic Rules:** Computes Gross Profit Margin `((Revenue - Direct Wages) / Revenue) * 100`, validating commercial viability (`>= 55%` target margin).
- **Outputs (`artifacts`):** `project_analytics` (`gross_margin_percentage`, `breakeven_milestone`).
- **Evaluator Rule:** `gross_margin_percentage` must be present.

### 2.7 `ProjectAgent` (Hero Agent) — Client MVP Solution Architect
- **Module:** `app/agents/workers/project_agent.py`
- **Action Logged:** `ARCHITECT_MVP_BLUEPRINT`
- **Role:** Client-facing Product Manager & Chief Solutions Architect. Transforms raw client requirements and upstream scope/pricing into an interactive solution package that closes deals.
- **Outputs (`artifacts`):** `project_delivery_plan` & `project_status`:
  - `executive_vision`
  - `user_journeys` (3 domain-specific step-by-step client & admin flows)
  - `system_architecture` (`frontend`, `backend`, `database`, `ai_engine`, `external_apis`, `security_layer`)
  - `interactive_prototype_flow`
  - `p0_vs_p1_scope` (strict separation of MVP vs Phase 2 roadmap)
  - `milestones` (3 sprint milestones with acceptance criteria)
  - `wbs_tasks` (role-mapped engineering backlog)
  - `risk_matrix` & `client_cta` (*"Agree to Build"*)

---

## 3. Domain Reports & 24/7 Watchdog

Every active agent participates in `GET /api/v1/agents/domain-reports`, surfacing:
- **Metrics:** Real-time counts queried from MongoDB Atlas (`intakes`, `approvals`, `audit_logs`).
- **What's Done:** Verified deliverables completed in this domain.
- **What's Yet To Be Done:** Pending reviews, statutory dates, open sprint deliverables.

The 24/7 Watchdog (`app/services/scheduler_service.py`) monitors heartbeats and polls connected Gmail inboxes every 120 seconds, exposing live status at `GET /api/v1/agents/alerts`.

---

## 4. Graded Autonomy Matrix (`config/policy.yaml`)

| Level | Mode | Trigger / Authority | Example Actions |
|---|---|---|---|
| **L0** | Autonomous Execution | System automatic | Prompt sanitization, strategic routing, margin evaluation, PDF build |
| **L1** | Auto + Notify | System automatic + Watchdog | Inbound intake logging, domain reports, Gmail inbox polling |
| **L2** | Delegated AI CEO | Admin clicks `Delegate to AI CEO` | Project packages where `margin >= 50%` and SOW IP clause verified |
| **L3** | Strict Owner Gate | Founder (`OWNER`) click required | `PAYROLL`, `COMPLIANCE_FILING`, or packages failing L2 safety checks |

---

## 5. Planned Expansion Agents (Gap 8 Roadmap)

To cover 100% of company operations (12-agent target), future agents inherit `BaseWorkerAgent` in `app/agents/workers/` and register into `orchestrator.py`:
1. **`SalesAgent` (`AGT-SAL`):** Lead qualification & Zoho CRM deal stage sync.
2. **`MarketingAgent` (`AGT-MKT`):** LinkedIn/blog campaign drafting & SEO analytics.
3. **`SupportAgent` (`AGT-SUP`):** Live WhatsApp/email Tier-1 product support via Pinecone RAG.
4. **`LegalAgent` (`AGT-LEG`):** Standalone MSAs and vendor contract redlining.
5. **`EngineeringOpsAgent` (`AGT-ENG`):** Production uptime, error triage, and SLA reporting.
