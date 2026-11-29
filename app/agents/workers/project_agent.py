import json
import logging
from typing import Any, Dict, List
from langchain_core.messages import SystemMessage, HumanMessage
from app.agents.state import AgentState
from app.agents.workers.base import BaseWorkerAgent
from app.core.llm import get_llm
from app.core.json_util import extract_json_from_llm
from app.services.snapshot_service import fetch_public_directory_sample, is_data_collection_goal

logger = logging.getLogger("condigence.workers.project")

PROJECT_SYSTEM_PROMPT = """You are the Hero Project & Solution Architect Agent (ProjectAgent) of Condigence LLP.
When a prospective client submits a requirement via Email, WhatsApp, or Google Form, YOUR job is to build an extraordinary, client-ready **Interactive MVP Solution Blueprint** that proves Condigence deeply understands their business and has already architected their product.

Generate a comprehensive, specific JSON tailored strictly to the client's exact domain and directive:
{
  "platform": "Notion & GitHub",
  "project_name": "Clear, compelling product name",
  "executive_vision": "2-3 sentence executive summary showing deep domain understanding and business ROI for the client.",
  "total_sprint_weeks": 4,
  "user_journeys": [
    {
      "scenario": "Primary End-User Flow (e.g. Automated Order Tracking)",
      "trigger": "What starts the flow",
      "steps": ["Step 1...", "Step 2...", "Step 3..."],
      "outcome": "Measurable business result"
    },
    {
      "scenario": "Secondary Automation Flow (e.g. Smart Exception / Escalation)",
      "trigger": "What starts the flow",
      "steps": ["Step 1...", "Step 2..."],
      "outcome": "Measurable business result"
    },
    {
      "scenario": "Admin / Owner Visibility Flow",
      "trigger": "Owner opens Operations Dashboard",
      "steps": ["Step 1...", "Step 2..."],
      "outcome": "Real-time control & analytics"
    }
  ],
  "system_architecture": {
    "frontend": "Client-facing UI / Channel (e.g. Meta WhatsApp + React Web Portal)",
    "backend": "API & Orchestration (e.g. FastAPI + LangGraph Multi-Agent Engine)",
    "database": "Data & Caching (e.g. MongoDB Atlas + Redis)",
    "ai_engine": "LLM & Intelligence Layer (e.g. Gemini Flash / Groq Llama 3.3 + Guardrails)",
    "external_apis": ["List 2-3 specific APIs for this project"],
    "security_layer": "AES-256 encryption, JWT RBAC, EVT-03 prompt sanitization, DPDP Act 2023 compliance"
  },
  "interactive_prototype_flow": [
    {
      "screen_or_state": "Step 1: Client Entry / Interaction",
      "user_action": "Exact message or button click from user",
      "system_response": "Exact live response or UI card the prototype displays"
    },
    {
      "screen_or_state": "Step 2: Core AI Processing & Live Lookup",
      "user_action": "Follow-up query or verification",
      "system_response": "Structured action card / status update"
    },
    {
      "screen_or_state": "Step 3: Human Handoff / Confirmation",
      "user_action": "Approval or escalation trigger",
      "system_response": "Instant alert to team & confirmation receipt"
    }
  ],
  "p0_vs_p1_scope": {
    "p0_mvp_features": [
      "Core Phase 1 MVP Feature 1 (Included in Sprint)",
      "Core Phase 1 MVP Feature 2 (Included in Sprint)",
      "Core Phase 1 MVP Feature 3 (Included in Sprint)",
      "Core Phase 1 MVP Feature 4 (Included in Sprint)"
    ],
    "p1_future_roadmap": [
      "Phase 2 Enhancement 1 (Post-MVP Scaling)",
      "Phase 2 Enhancement 2 (Advanced Multi-channel / Analytics)"
    ]
  },
  "milestones": [
    {
      "milestone": "Milestone 1: Architecture, Sandbox & Data Setup",
      "duration_days": 5,
      "deliverables": ["Cloud repo & Atlas DB setup", "Core API webhook authentication", "Working data flow prototype"],
      "acceptance_criteria": "Successful end-to-end healthcheck and staging webhook verification.",
      "payment_percentage": "40%"
    },
    {
      "milestone": "Milestone 2: Core AI Engine & Interactive Beta",
      "duration_days": 10,
      "deliverables": ["All P0 features operational", "Interactive UI / Bot beta link", "Admin reporting dashboard"],
      "acceptance_criteria": "Client tests all 3 User Journeys live in staging environment.",
      "payment_percentage": "40%"
    },
    {
      "milestone": "Milestone 3: Security Audit, UAT & Production Go-Live",
      "duration_days": 5,
      "deliverables": ["Load & security verification", "Team handover training", "Live production deployment"],
      "acceptance_criteria": "Zero critical defects, 100% test suite pass, signed UAT sign-off.",
      "payment_percentage": "20%"
    }
  ],
  "wbs_tasks": [
    {"task": "System Architecture & MongoDB Schema Setup", "role": "AI Architect", "status": "READY"},
    {"task": "Core Backend Endpoints & AI Integration", "role": "Fullstack Engineer", "status": "BACKLOG"},
    {"task": "Interactive Client UI / Dashboard Views", "role": "UI/UX Designer", "status": "BACKLOG"},
    {"task": "Cloud Containerization, SSL & Monitoring", "role": "DevOps Engineer", "status": "BACKLOG"}
  ],
  "risk_matrix": [
    {"risk": "Third-party API rate limits or downtime", "mitigation": "Redis queue buffering & exponential backoff retry"},
    {"risk": "Data privacy & PII exposure", "mitigation": "Strict DPDP Act 2023 compliance, encrypted tokens & role isolation"},
    {"risk": "Scope creep during sprint execution", "mitigation": "Locked P0 vs P1 feature boundary with milestone sign-off"}
  ],
  "tasks_on_track": 12,
  "tasks_at_risk": 0,
  "client_cta": "Does this MVP Blueprint & Interactive Flow match your product vision? Click 'Agree to Build' or reply with any tweaks to kick off Milestone 1 this week.",
  "domain_report": {
    "status": "OPERATIONAL",
    "done": ["Formulated 3 end-to-end User Journeys", "Designed System Architecture & Interactive Prototype Flow", "Separated P0 MVP from P1 Roadmap & built 3-Milestone Sprint Plan"],
    "yet_to_be_done": ["Client 'Agree to Build' sign-off", "Initialize Sprint 1 Notion & GitHub workspace", "Assign Sprint 1 engineering standup"]
  }
}
"""


class ProjectAgent(BaseWorkerAgent):
    def __init__(self):
        super().__init__(
            name="ProjectAgent",
            description="Client-facing Product & Solutions Architect that creates interactive MVP blueprints, user journeys, architecture, and sprint roadmaps."
        )

    async def execute(self, state: AgentState) -> Dict[str, Any]:
        import re
        goal = state.get("goal", "")
        artifacts = state.get("artifacts", {})
        mvp = artifacts.get("mvp_proposal", {})
        quo = artifacts.get("quotation", {})
        strategic = artifacts.get("strategic_plan", {})
        entities = strategic.get("extracted_entities", {})

        # Extract timeline if ProjectAgent runs first right after AI_CEO
        week_match = re.search(r"(\d+)\s*week", goal, re.IGNORECASE)
        inferred_weeks = int(week_match.group(1)) if week_match else 3
        timeline_weeks = int(mvp.get("timeline_weeks") or inferred_weeks)

        project_name = (
            mvp.get("project_name")
            or quo.get("project_name")
            or entities.get("project_name")
            or ("Automated Data Collection & Directory MVP" if is_data_collection_goal(goal) else "Enterprise AI Solution MVP")
        )
        p0_list = [f.get("feature", "") for f in mvp.get("p0_features", []) if f.get("feature")]

        logger.info(f"Hero ProjectAgent crafting client-ready MVP Solution Blueprint for: '{project_name}' ({timeline_weeks} weeks)")

        # Fetch real public sample dataset if directory/lead collection directive
        live_sample = {}
        if is_data_collection_goal(goal):
            live_sample = await fetch_public_directory_sample(goal, limit=15)
            if live_sample and live_sample.get("query") and project_name == "Automated Data Collection & Directory MVP":
                project_name = f"Verified Directory & Pipeline: {live_sample['query']}"

        m2_days = max(5, (timeline_weeks * 5) - 10)
        is_data_domain = is_data_collection_goal(goal) or bool(live_sample)
        project_blueprint: Dict[str, Any] = {
            "platform": "Notion & GitHub",
            "project_name": project_name,
            "executive_vision": (
                f"Deliver a production-ready {project_name} within {timeline_weeks} weeks — querying sanctioned public registries & APIs, "
                f"deduplicating records in MongoDB Atlas, and exporting clean Excel/CSV/ODS & visual snapshots on demand."
                if is_data_domain else
                f"Deliver a production-ready, resilient {project_name} within {timeline_weeks} weeks, "
                f"automating core workflows while maintaining enterprise security and zero manual bottlenecks."
            ),
            "total_sprint_weeks": timeline_weeks,
            "user_journeys": [
                {
                    "scenario": "Targeted Geo & Category Extraction" if is_data_domain else "Primary Automated Client Experience",
                    "trigger": "Operator enters target entity & city (e.g. Washington DC, USA)" if is_data_domain else "Client submits inquiry or interacts with live portal/channel",
                    "steps": [
                        "Sanctioned registry/API query executes with rate-limit safe batching" if is_data_domain else "Input sanitized and contextualized via AI orchestration layer",
                        "Records deduplicated by license ID, address & phone in MongoDB Atlas" if is_data_domain else "Real-time database/API lookup executes core business logic",
                        "Instant preview table, PNG visual snapshot & Excel/CSV export generated" if is_data_domain else "Instant personalized output delivered back to the user"
                    ],
                    "outcome": "Verified directory list compiled in seconds with zero manual copy-paste" if is_data_domain else "Response time reduced from hours to < 5 seconds"
                },
                {
                    "scenario": "Smart Escalation & Edge-Case Handling",
                    "trigger": "High-priority query, anomaly, or complex approval threshold hit",
                    "steps": [
                        "System detects policy boundary or low-confidence score",
                        "Context-rich alert routed automatically to Admin/Owner dashboard"
                    ],
                    "outcome": "Zero dropped requests and 100% accuracy on critical decisions"
                },
                {
                    "scenario": "Executive Operations & Telemetry View",
                    "trigger": "Operations manager reviews system health & ROI",
                    "steps": [
                        "Live metrics fetched from MongoDB Atlas and Audit logs",
                        "One-click export of status reports and client deliverables"
                    ],
                    "outcome": "Complete real-time business visibility"
                }
            ],
            "system_architecture": {
                "frontend": "React + Vite Responsive Dashboard / Channel Interface",
                "backend": "Python FastAPI + LangGraph Autonomous Orchestrator",
                "database": "MongoDB Atlas (Persistent Storage) + Redis Cache",
                "ai_engine": "Multi-Provider LLM Router (Gemini / Groq) with JSON Schema Enforcement",
                "external_apis": ["REST Webhooks", "Google Workspace API", "Payment / Notification Gateways"],
                "security_layer": "JWT RBAC, Bcrypt-12, EVT-03 Prompt Sanitization, DPDP Act 2023 Compliance"
            },
            "interactive_prototype_flow": [
                {
                    "screen_or_state": "1. Entry Point (Client Channel)",
                    "user_action": "Client submits project requirements or customer query",
                    "system_response": "Instant acknowledgment + automatic intake ticket created"
                },
                {
                    "screen_or_state": "2. Intelligent Processing Mesh",
                    "user_action": "AI agents analyze requirements & fetch live catalog/rates",
                    "system_response": "Generates structured scope, pricing, and architecture blueprint"
                },
                {
                    "screen_or_state": "3. Client Preview & Sign-Off",
                    "user_action": "Client clicks 'Agree to Build' on interactive blueprint",
                    "system_response": "Triggers Milestone 1 sprint kickoff & Notion board setup"
                }
            ],
            "p0_vs_p1_scope": {
                "p0_mvp_features": p0_list if p0_list else [
                    "Core End-to-End Automated Pipeline & API Endpoints",
                    "Persistent Cloud Database Schema & Multi-Role Auth",
                    "Real-Time Client / Admin Operations Dashboard",
                    "Automated Error Handling & Audit Trail Logging"
                ],
                "p1_future_roadmap": [
                    "Multi-language regional voice & chat expansion",
                    "Deep predictive analytics & automated CRM broadcast campaigns"
                ]
            },
            "milestones": [
                {
                    "milestone": "Milestone 1: Cloud Architecture & Sandbox Setup",
                    "duration_days": 5,
                    "deliverables": ["GitHub repo & Atlas DB setup", "Core API webhook authentication", "Initial working flow demo"],
                    "acceptance_criteria": "Successful staging healthcheck and authenticated end-to-end API ping.",
                    "payment_percentage": "40%"
                },
                {
                    "milestone": "Milestone 2: Core AI Engine & Interactive Beta Demo",
                    "duration_days": m2_days,
                    "deliverables": ["All P0 MVP features live in staging", "Interactive UI / Bot workflow demo", "Admin operations view"],
                    "acceptance_criteria": "Client verifies all 3 User Journeys live in staging environment.",
                    "payment_percentage": "40%"
                },
                {
                    "milestone": "Milestone 3: Security Audit, UAT & Production Go-Live",
                    "duration_days": 5,
                    "deliverables": ["Load & security audit", "Staff onboarding & docs", "Live production launch"],
                    "acceptance_criteria": "Zero critical defects, 100% test suite pass, signed UAT approval.",
                    "payment_percentage": "20%"
                }
            ],
            "wbs_tasks": [
                {"task": "Architecture design, API contracts & Atlas schema", "role": "AI Architect", "status": "READY"},
                {"task": "Core backend endpoints, agent flows & integrations", "role": "Fullstack Engineer", "status": "BACKLOG"},
                {"task": "Interactive dashboard UI & client views", "role": "UI/UX Designer", "status": "BACKLOG"},
                {"task": "CI/CD pipeline, SSL deployment & 24/7 monitoring", "role": "DevOps Engineer", "status": "BACKLOG"}
            ],
            "risk_matrix": [
                {"risk": "External API rate limits or intermittent timeouts", "mitigation": "Non-blocking background queues & automatic retries"},
                {"risk": "Customer PII & data privacy compliance", "mitigation": "DPDP Act 2023 adherence, encrypted tokens & RBAC isolation"},
                {"risk": "Mid-sprint feature creep delaying MVP launch", "mitigation": "Strict P0 vs P1 separation with milestone sign-offs"}
            ],
            "tasks_on_track": 12,
            "tasks_at_risk": 0,
            "client_cta": "Does this MVP Blueprint & Interactive Flow match your product vision? Click 'Agree to Build' or reply with any tweaks to kick off Milestone 1 this week.",
            "domain_report": {
                "status": "OPERATIONAL",
                "done": [
                    f"Synthesized full MVP Architecture & 3 User Journeys for {project_name}",
                    f"Separated P0 MVP features vs P1 roadmap across {timeline_weeks} weeks",
                    "Created 3-Milestone delivery plan with acceptance criteria & WBS roster"
                ],
                "yet_to_be_done": [
                    "Client 'Agree to Build' confirmation for Milestone 1 kickoff",
                    "Initialize Sprint 1 Notion board & GitHub worktree",
                    "Conduct Sprint 1 developer kickoff standup"
                ]
            }
        }

        try:
            llm = get_llm(temperature=0.2)
            if llm:
                prompt_context = {
                    "directive": goal,
                    "project_name": project_name,
                    "timeline_weeks": timeline_weeks,
                    "mvp_summary": mvp.get("summary", ""),
                    "p0_features": p0_list
                }
                resp = await llm.ainvoke([
                    SystemMessage(content=PROJECT_SYSTEM_PROMPT),
                    HumanMessage(content=f"Formulate a client-winning MVP Solution Blueprint for:\n{json.dumps(prompt_context, indent=2)}")
                ])
                parsed = extract_json_from_llm(resp.content)
                if parsed and isinstance(parsed, dict):
                    # Preserve critical nested keys if LLM omits any
                    for k, v in parsed.items():
                        if v is not None:
                            project_blueprint[k] = v
        except Exception as e:
            logger.warning(f"ProjectAgent LLM fallback (using deterministic blueprint): {e}")

        if live_sample:
            project_blueprint["live_data_sample"] = live_sample

        step_record = await self.log_action(
            action="ARCHITECT_MVP_BLUEPRINT",
            input_data={"project_name": project_name, "timeline_weeks": timeline_weeks},
            output_data={"project_delivery_plan": project_blueprint}
        )

        return {
            "completed_steps": [step_record],
            "artifacts": {
                "project_delivery_plan": project_blueprint,
                "project_status": project_blueprint
            },
            "current_agent": "AI_Supervisor",
            "next_step": None,
            "status": "COMPLETED",
            "summary": f"Client-ready MVP Solution Blueprint & 3-Milestone Delivery Plan for '{project_name}' created by ProjectAgent."
        }


project_agent = ProjectAgent()
