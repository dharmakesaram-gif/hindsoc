from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from app.agent import retain_verdict, seed_org_context, triage_alert
from app.config import settings
from app.data.generator import load_or_generate_dataset, save_dataset
from app.memory.hindsight_store import build_memory_store
from app.models import (
    EmailAlert,
    MemoryRecord,
    ReflectRequest,
    SimulateRequest,
    SimulationSummary,
    TriageResult,
    VerdictSubmission,
)
from app.simulation import load_cached_simulation, run_comparative_simulation

router = APIRouter(prefix="/api")

DATASET_PATH = settings.generated_dir / "alerts_21d.json"
SIM_CACHE_PATH = settings.generated_dir / "simulation_cache.json"


class AppState:
    def __init__(self) -> None:
        self.memory_store, self.memory_mode = build_memory_store()
        self.alerts: list[EmailAlert] = load_or_generate_dataset(DATASET_PATH, days=21)
        self.simulation_cache: SimulationSummary | None = load_cached_simulation(SIM_CACHE_PATH)
        self._ensure_seeded_if_local()

    def _ensure_seeded_if_local(self) -> None:
        if self.memory_mode == "local":
            existing = self.memory_store.list_memories(bank="all", limit=5)
            if not existing:
                seed_org_context(self.memory_store)

    def get_alert(self, alert_id: str) -> EmailAlert:
        for a in self.alerts:
            if a.id == alert_id:
                return a
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")

    def save_alerts(self) -> None:
        save_dataset(self.alerts, DATASET_PATH)


state = AppState()


@router.get("/health")
def health() -> dict[str, str | int]:
    return {
        "status": "ok",
        "memory_backend": state.memory_mode,
        "llm_backend": settings.active_llm_backend,
        "groq_model": settings.groq_model if settings.groq_api_key else "deterministic-fallback",
        "alerts_loaded": len(state.alerts),
        "memories_count": len(state.memory_store.list_memories(bank="all", limit=500)),
    }


@router.get("/alerts", response_model=list[EmailAlert])
def list_alerts(
    day: int | None = Query(default=None, ge=1, le=21),
    verdict: str | None = Query(default=None),
) -> list[EmailAlert]:
    items = state.alerts
    if day is not None:
        items = [a for a in items if a.day == day]
    if verdict:
        v = verdict.upper()
        items = [a for a in items if (a.analyst_verdict or a.triaged_verdict or a.ground_truth) == v]
    return items


@router.get("/alerts/{alert_id}", response_model=EmailAlert)
def get_alert(alert_id: str) -> EmailAlert:
    return state.get_alert(alert_id)


@router.post("/triage/{alert_id}", response_model=TriageResult)
def triage_single_alert(
    alert_id: str,
    use_memory: bool = Query(default=True),
) -> TriageResult:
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
        state.save_alerts()
    return res


@router.post("/verdict/{alert_id}")
def submit_verdict(alert_id: str, body: VerdictSubmission) -> dict[str, object]:
    alert = state.get_alert(alert_id)
    alert.analyst_verdict = body.verdict
    alert.analyst_reason = body.reason
    alert.analyst_name = body.analyst
    alert.triaged_verdict = body.verdict
    state.save_alerts()

    retained = retain_verdict(
        alert=alert,
        verdict=body.verdict,
        reason=body.reason,
        analyst=body.analyst,
        memory_store=state.memory_store,
    )
    return {
        "status": "retained",
        "alert_id": alert.id,
        "verdict": body.verdict,
        "memories_created": [m.model_dump() for m in retained],
    }


@router.get("/memory", response_model=list[MemoryRecord])
def get_memories(
    q: str = Query(default=""),
    bank: str = Query(default="all"),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[MemoryRecord]:
    return state.memory_store.list_memories(bank=bank, query=q, limit=limit)


@router.post("/memory/reflect")
def reflect_memories(req: ReflectRequest) -> dict[str, str]:
    answer = state.memory_store.reflect(bank=req.bank, query=req.query)
    return {"query": req.query, "bank": req.bank, "reflection": answer}


@router.post("/memory/reset")
def reset_memories() -> dict[str, str]:
    state.memory_store.reset("all")
    for a in state.alerts:
        a.analyst_verdict = None
        a.analyst_reason = None
        a.analyst_name = None
        a.triaged_verdict = None
        a.auto_closed = False
    state.save_alerts()
    return {"status": "reset"}


@router.post("/demo/seed")
def seed_demo_memory(
    days_to_learn: int = Query(default=5, ge=0, le=14),
) -> dict[str, object]:
    """Reset memory, seed org context, and optionally learn from first N days for instant demo readiness."""
    state.memory_store.reset("all")
    for a in state.alerts:
        a.analyst_verdict = None
        a.analyst_reason = None
        a.analyst_name = None
        a.triaged_verdict = None
        a.auto_closed = False

    seeded = seed_org_context(state.memory_store)
    learned_count = 0
    if days_to_learn > 0:
        for alert in state.alerts:
            if alert.day <= days_to_learn and (
                alert.scenario_tag.startswith("quirky_vendor") or alert.ground_truth == "MALICIOUS"
            ):
                retain_verdict(
                    alert=alert,
                    verdict=alert.ground_truth,
                    reason=alert.ground_truth_reason,
                    analyst="Priya Sharma (SOC Lead)",
                    memory_store=state.memory_store,
                )
                alert.analyst_verdict = alert.ground_truth
                alert.analyst_reason = alert.ground_truth_reason
                alert.analyst_name = "Priya Sharma (SOC Lead)"
                learned_count += 1
    state.save_alerts()
    return {
        "status": "seeded",
        "org_memories": len(seeded),
        "days_learned": days_to_learn,
        "verdicts_retained": learned_count,
        "total_memories": len(state.memory_store.list_memories(bank="all", limit=500)),
    }


@router.post("/simulate", response_model=SimulationSummary)
def run_simulation(req: SimulateRequest) -> SimulationSummary:
    if req.mode == "live" and state.memory_mode == "hindsight":
        live_days = min(req.days, 3)
        summary = run_comparative_simulation(
            alerts=state.alerts,
            days=live_days,
            memory_store=state.memory_store,
            use_llm=bool(settings.groq_api_key),
            cache_path=None,
        )
        return summary

    summary = run_comparative_simulation(
        alerts=state.alerts,
        days=req.days,
        memory_store=None,  # fast isolated LocalMemoryStore for 21-day simulation
        use_llm=False,
        cache_path=SIM_CACHE_PATH,
    )
    state.simulation_cache = summary
    return summary


@router.get("/metrics", response_model=SimulationSummary)
def get_metrics() -> SimulationSummary:
    if state.simulation_cache is not None:
        return state.simulation_cache
    summary = run_comparative_simulation(
        alerts=state.alerts,
        days=21,
        memory_store=None,
        use_llm=False,
        cache_path=SIM_CACHE_PATH,
    )
    state.simulation_cache = summary
    return summary
