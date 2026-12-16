from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:
    from mcp.server.fastmcp import FastMCP  # type: ignore[no-redef]

from app.agent import retain_verdict, triage_alert
from app.routes.api import get_soc_brief, state

mcp = FastMCP(
    "HindSOC",
    instructions=(
        "Enterprise SOC phishing triage server backed by Hindsight persistent memory. "
        "Use triage_email, submit_verdict, recall_memory, reflect_memory, and soc_brief."
    ),
)


@mcp.tool()
def triage_email(alert_id: str, use_memory: bool = True) -> dict[str, Any]:
    """Run forensics, Hindsight memory recall, and poisoning-guarded triage on an alert."""
    alert = state.get_alert(alert_id)
    res = triage_alert(
        alert=alert,
        memory_store=state.memory_store,
        use_memory=use_memory,
        use_llm=True,
    )
    if use_memory:
        alert.triaged_verdict = res.verdict
        alert.auto_closed = res.auto_close
    return res.model_dump()


@mcp.tool()
def submit_verdict(
    alert_id: str,
    verdict: str,
    reason: str,
    analyst: str = "Band AI Analyst",
) -> dict[str, Any]:
    """Submit an explicit analyst verdict (SAFE | SUSPICIOUS | MALICIOUS) and retain it in memory."""
    normalized = verdict.strip().upper()
    if normalized not in ("SAFE", "SUSPICIOUS", "MALICIOUS"):
        raise ValueError(f"Invalid verdict {verdict!r}; must be SAFE, SUSPICIOUS, or MALICIOUS.")
    alert = state.get_alert(alert_id)
    alert.analyst_verdict = normalized  # type: ignore[assignment]
    alert.analyst_reason = reason
    alert.analyst_name = analyst
    alert.triaged_verdict = normalized  # type: ignore[assignment]
    state.save_alerts()
    created = retain_verdict(
        alert=alert,
        verdict=normalized,  # type: ignore[arg-type]
        reason=reason,
        analyst=analyst,
        memory_store=state.memory_store,
    )
    return {
        "status": "retained",
        "alert_id": alert.id,
        "verdict": normalized,
        "memories_created": [m.model_dump() for m in created],
    }


@mcp.tool()
def recall_memory(query: str, bank: str = "all", k: int = 6) -> list[dict[str, Any]]:
    """Recall relevant SOC memories (verdicts, campaigns, users, org-context) for a query."""
    records = state.memory_store.recall(bank=bank, query=query, k=k)
    return [r.model_dump() for r in records]


@mcp.tool()
def reflect_memory(query: str, bank: str = "all") -> dict[str, str]:
    """Synthesize organizational SOC insights across retained Hindsight memories."""
    reflection = state.memory_store.reflect(bank=bank, query=query)
    return {"query": query, "bank": bank, "reflection": reflection}


@mcp.tool()
def soc_brief() -> dict[str, Any]:
    """Generate an executive Markdown SOC brief combining 21-day metrics and memory reflection."""
    return get_soc_brief().model_dump()


if __name__ == "__main__":
    mcp.run(transport="stdio")
