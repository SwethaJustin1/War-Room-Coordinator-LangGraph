"""
War Room Coordinator — LangGraph port.

Same architecture as the original ADK/TypeScript version:
  - Three specialist nodes (network, database, app) run in PARALLEL
    (LangGraph fans them out from START and fans them back in at
    the commander node automatically, based on the edges below).
  - One commander node runs SEQUENTIALLY after all three specialists
    have reported, and synthesizes a single SEV rating + root cause
    + next action.

Reference (original ADK/TypeScript version):
https://github.com/SwethaJustin1/War-Room-Coordinator
"""

import os
from typing import TypedDict

from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, START, END

from tools.get_system_status import get_system_status

# Swap the model via env var, e.g.:
#   MODEL="google_genai:gemini-3.6-flash"
#   MODEL="anthropic:claude-sonnet-4-6"
#   MODEL="openai:gpt-4.1-mini"
MODEL = os.environ.get("MODEL", "google_genai:gemini-3.6-flash")


class IncidentState(TypedDict):
    incident_id: str
    network_report: str
    database_report: str
    app_report: str
    final_summary: str


def _llm():
    return init_chat_model(MODEL, temperature=0)


def network_specialist(state: IncidentState) -> dict:
    raw = get_system_status("network")
    prompt = (
        "You are the network specialist for an incident-response team. "
        "Summarize the following raw network status data for incident "
        f"'{state['incident_id']}' in 2-3 sentences, focused on whether "
        f"the network is healthy, degraded, or down:\n\n{raw}"
    )
    report = _llm().invoke(prompt).content
    return {"network_report": report}


def database_specialist(state: IncidentState) -> dict:
    raw = get_system_status("database")
    prompt = (
        "You are the database specialist for an incident-response team. "
        "Summarize the following raw database status data for incident "
        f"'{state['incident_id']}' in 2-3 sentences, focused on whether "
        f"the database is healthy, degraded, or down:\n\n{raw}"
    )
    report = _llm().invoke(prompt).content
    return {"database_report": report}


def app_specialist(state: IncidentState) -> dict:
    raw = get_system_status("app")
    prompt = (
        "You are the app-tier specialist for an incident-response team. "
        "Summarize the following raw app status data for incident "
        f"'{state['incident_id']}' in 2-3 sentences, focused on whether "
        f"the app tier is healthy, degraded, or down:\n\n{raw}"
    )
    report = _llm().invoke(prompt).content
    return {"app_report": report}


def incident_commander(state: IncidentState) -> dict:
    prompt = (
        "You are the incident commander. Three specialists have reported "
        "on their domains for the same incident. Synthesize their "
        "findings into ONE unified update with this exact structure:\n"
        "SEV rating (SEV1-SEV4) + one-line summary\n"
        "Root cause: ...\n"
        "- Network: ...\n"
        "- Database: ...\n"
        "- App: ...\n"
        "Next action: ...\n\n"
        f"Network specialist report:\n{state['network_report']}\n\n"
        f"Database specialist report:\n{state['database_report']}\n\n"
        f"App specialist report:\n{state['app_report']}"
    )
    summary = _llm().invoke(prompt).content
    return {"final_summary": summary}


def build_graph():
    graph = StateGraph(IncidentState)

    graph.add_node("network_specialist", network_specialist)
    graph.add_node("database_specialist", database_specialist)
    graph.add_node("app_specialist", app_specialist)
    graph.add_node("incident_commander", incident_commander)

    # Fan-out: all three specialists start together, right after START.
    graph.add_edge(START, "network_specialist")
    graph.add_edge(START, "database_specialist")
    graph.add_edge(START, "app_specialist")

    # Fan-in: commander only runs once all three have completed.
    graph.add_edge("network_specialist", "incident_commander")
    graph.add_edge("database_specialist", "incident_commander")
    graph.add_edge("app_specialist", "incident_commander")

    graph.add_edge("incident_commander", END)

    return graph.compile()


rootAgent = build_graph()


if __name__ == "__main__":
    result = rootAgent.invoke({"incident_id": "checkout-service"})
    print("Network specialist:\n", result["network_report"], "\n")
    print("Database specialist:\n", result["database_report"], "\n")
    print("App specialist:\n", result["app_report"], "\n")
    print("Incident commander:\n", result["final_summary"])
