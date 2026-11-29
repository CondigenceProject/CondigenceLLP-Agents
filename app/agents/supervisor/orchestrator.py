import logging
from typing import Any, Dict
from langgraph.graph import StateGraph, END
from app.agents.state import AgentState
from app.agents.ceo.agent import ai_ceo
from app.agents.workers.comms_agent import comms_agent
from app.agents.workers.finance_agent import finance_agent
from app.agents.workers.compliance_agent import compliance_agent
from app.agents.workers.project_agent import project_agent
from app.agents.workers.hr_agent import hr_agent
from app.agents.workers.analytics_agent import analytics_agent
from app.agents.supervisor.evaluator import evaluator

logger = logging.getLogger("condigence.supervisor.orchestrator")


async def _execute_validated(worker_agent, state: AgentState, max_retries: int = 1) -> Dict[str, Any]:
    """
    ORC-02: Enforces Evaluator quality gate by retrying failed worker outputs once
    before forwarding state downstream.
    """
    res = await worker_agent.execute(state)
    attempts = 0
    while not evaluator.validate_step(state, res) and attempts < max_retries:
        attempts += 1
        logger.warning(f"ORC-02 Evaluator rejected {worker_agent.name} output. Retrying (attempt {attempts})...")
        res = await worker_agent.execute(state)
    return res


# Node Callables
async def ceo_node(state: AgentState) -> Dict[str, Any]:
    logger.info("Executing StateGraph Node: CEO")
    return await ai_ceo.analyze_and_plan(state)


async def finance_node(state: AgentState) -> Dict[str, Any]:
    logger.info("Executing StateGraph Node: FinanceAgent")
    return await _execute_validated(finance_agent, state)


async def comms_node(state: AgentState) -> Dict[str, Any]:
    logger.info("Executing StateGraph Node: CommsAgent")
    return await _execute_validated(comms_agent, state)


async def compliance_node(state: AgentState) -> Dict[str, Any]:
    logger.info("Executing StateGraph Node: ComplianceAgent")
    return await _execute_validated(compliance_agent, state)


async def project_node(state: AgentState) -> Dict[str, Any]:
    logger.info("Executing StateGraph Node: ProjectAgent (#2 Core MVP Architect)")
    return await _execute_validated(project_agent, state)


async def hr_node(state: AgentState) -> Dict[str, Any]:
    logger.info("Executing StateGraph Node: HRAgent")
    return await hr_agent.execute(state)


async def analytics_node(state: AgentState) -> Dict[str, Any]:
    logger.info("Executing StateGraph Node: AnalyticsAgent")
    return await analytics_agent.execute(state)


# Supervisor Routing Logic
def route_from_ceo(state: AgentState) -> str:
    next_step = state.get("next_step")
    if next_step in ["FinanceAgent", "CommsAgent", "ComplianceAgent", "ProjectAgent", "HRAgent", "AnalyticsAgent"]:
        return next_step
    return END


def route_from_worker(state: AgentState) -> str:
    next_step = state.get("next_step")
    if next_step and next_step in ["CommsAgent", "FinanceAgent", "ComplianceAgent", "ProjectAgent", "HRAgent", "AnalyticsAgent"]:
        return next_step
    # Check if there are planned agents in strategic_plan not yet executed
    strategic_plan = state.get("artifacts", {}).get("strategic_plan", {})
    planned = strategic_plan.get("identified_agents", [])
    completed_agents = {s.get("agent") for s in state.get("completed_steps", [])}
    for agent_name in planned:
        if agent_name not in completed_agents and agent_name in ["CommsAgent", "FinanceAgent", "ComplianceAgent", "ProjectAgent", "HRAgent", "AnalyticsAgent"]:
            return agent_name
    return END


def build_orchestrator_graph():
    """
    Assembles the LangGraph StateGraph connecting CEO -> Supervisor -> Specialized Workers.
    """
    workflow = StateGraph(AgentState)

    # Register Nodes
    workflow.add_node("AI_CEO", ceo_node)
    workflow.add_node("FinanceAgent", finance_node)
    workflow.add_node("CommsAgent", comms_node)
    workflow.add_node("ComplianceAgent", compliance_node)
    workflow.add_node("ProjectAgent", project_node)
    workflow.add_node("HRAgent", hr_node)
    workflow.add_node("AnalyticsAgent", analytics_node)

    # Entrypoint
    workflow.set_entry_point("AI_CEO")

    # Conditional Routing from CEO
    workflow.add_conditional_edges(
        "AI_CEO",
        route_from_ceo,
        {
            "FinanceAgent": "FinanceAgent",
            "CommsAgent": "CommsAgent",
            "ComplianceAgent": "ComplianceAgent",
            "ProjectAgent": "ProjectAgent",
            "HRAgent": "HRAgent",
            "AnalyticsAgent": "AnalyticsAgent",
            END: END
        }
    )

    # Conditional Routing from Workers (Supervisor Handoff)
    for worker in ["FinanceAgent", "CommsAgent", "ComplianceAgent", "ProjectAgent", "HRAgent", "AnalyticsAgent"]:
        workflow.add_conditional_edges(
            worker,
            route_from_worker,
            {
                "CommsAgent": "CommsAgent",
                "FinanceAgent": "FinanceAgent",
                "ComplianceAgent": "ComplianceAgent",
                "ProjectAgent": "ProjectAgent",
                "HRAgent": "HRAgent",
                "AnalyticsAgent": "AnalyticsAgent",
                END: END
            }
        )

    return workflow.compile()


agent_orchestrator = build_orchestrator_graph()
