from __future__ import annotations

import json
import tempfile
from pathlib import Path
from app.agent import retain_verdict, seed_org_context, triage_alert
from app.memory.base import MemoryStore
from app.memory.local_store import LocalMemoryStore
from app.models import DailyMetric, EmailAlert, SimulationSummary

MINUTES_PER_TOUCH = 6.0
INR_PER_HOUR = 900.0  # ₹900/hr Tier-2 SOC analyst cost


def _run_single_pass(
    alerts: list[EmailAlert],
    days: int,
    use_memory: bool,
    memory_store: MemoryStore,
    use_llm: bool = False,
) -> list[DailyMetric]:
    if use_memory:
        memory_store.reset("all")
        seed_org_context(memory_store)

    daily_metrics: list[DailyMetric] = []
    for day in range(1, days + 1):
        day_alerts = [a for a in alerts if a.day == day]
        benign_count = 0
        malicious_count = 0
        false_positives = 0
        false_negatives = 0
        auto_closed_count = 0
        auto_close_correct = 0
        analyst_touches = 0
        campaign_alerts = 0
        campaigns_linked = 0

        for alert in day_alerts:
            res = triage_alert(
                alert=alert,
                memory_store=memory_store,
                use_memory=use_memory,
                use_llm=use_llm,
            )

            is_benign = alert.ground_truth == "SAFE"
            if is_benign:
                benign_count += 1
                if res.verdict in ("SUSPICIOUS", "MALICIOUS"):
                    false_positives += 1
            else:
                malicious_count += 1
                if res.verdict == "SAFE":
                    false_negatives += 1

            if alert.campaign_id:
                campaign_alerts += 1
                if res.campaign_link == alert.campaign_id:
                    campaigns_linked += 1

            if res.auto_close:
                auto_closed_count += 1
                if is_benign:
                    auto_close_correct += 1
                else:
                    # Analyst catches missed auto-close in audit
                    analyst_touches += 1
                    if use_memory:
                        retain_verdict(
                            alert=alert,
                            verdict=alert.ground_truth,
                            reason=alert.ground_truth_reason,
                            analyst="Priya Sharma (SOC Lead)",
                            memory_store=memory_store,
                        )
            else:
                # Items not auto-closed go to analyst if flagged or suspicious/malicious
                needs_review = res.verdict in ("SUSPICIOUS", "MALICIOUS") or (not is_benign)
                if needs_review:
                    analyst_touches += 1
                    if use_memory:
                        retain_verdict(
                            alert=alert,
                            verdict=alert.ground_truth,
                            reason=alert.ground_truth_reason,
                            analyst="Priya Sharma (SOC Lead)",
                            memory_store=memory_store,
                        )

        fp_rate = round((false_positives / benign_count) * 100.0, 1) if benign_count else 0.0
        ac_prec = (
            round((auto_close_correct / auto_closed_count) * 100.0, 1)
            if auto_closed_count
            else 100.0
        )
        camp_acc = (
            round((campaigns_linked / campaign_alerts) * 100.0, 1)
            if campaign_alerts
            else 0.0
        )
        minutes = round(analyst_touches * MINUTES_PER_TOUCH, 1)
        inr_cost = round((minutes / 60.0) * INR_PER_HOUR, 0)

        daily_metrics.append(
            DailyMetric(
                day=day,
                total_alerts=len(day_alerts),
                benign_count=benign_count,
                malicious_count=malicious_count,
                false_positives=false_positives,
                false_positive_rate=fp_rate,
                false_negatives=false_negatives,
                auto_closed_count=auto_closed_count,
                auto_close_precision=ac_prec,
                analyst_touches=analyst_touches,
                analyst_minutes=minutes,
                campaign_alerts=campaign_alerts,
                campaigns_linked=campaigns_linked,
                campaign_link_accuracy=camp_acc,
                inr_cost=inr_cost,
            )
        )

    return daily_metrics


def run_comparative_simulation(
    alerts: list[EmailAlert],
    days: int = 21,
    memory_store: MemoryStore | None = None,
    use_llm: bool = False,
    cache_path: Path | None = None,
) -> SimulationSummary:
    """
    Replay `days` days of SOC alerts with Memory OFF vs Memory ON,
    computing false-positive drop, campaign link accuracy, and ₹ cost saved.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        scratch_store = memory_store or LocalMemoryStore(Path(tmpdir) / "sim_mem.json")
        off_metrics = _run_single_pass(
            alerts=alerts,
            days=days,
            use_memory=False,
            memory_store=scratch_store,
            use_llm=use_llm,
        )
        on_metrics = _run_single_pass(
            alerts=alerts,
            days=days,
            use_memory=True,
            memory_store=scratch_store,
            use_llm=use_llm,
        )

    off_minutes = sum(m.analyst_minutes for m in off_metrics)
    on_minutes = sum(m.analyst_minutes for m in on_metrics)
    hours_saved = round(max(0.0, (off_minutes - on_minutes) / 60.0), 1)
    inr_saved = round(hours_saved * INR_PER_HOUR, 0)

    avg_camp_on = round(
        sum(m.campaign_link_accuracy for m in on_metrics) / len(on_metrics), 1
    )
    avg_camp_off = round(
        sum(m.campaign_link_accuracy for m in off_metrics) / len(off_metrics), 1
    )

    summary = SimulationSummary(
        days=days,
        on_metrics=on_metrics,
        off_metrics=off_metrics,
        total_hours_saved=hours_saved,
        total_inr_saved=inr_saved,
        day1_fp_rate_on=on_metrics[0].false_positive_rate,
        day21_fp_rate_on=on_metrics[-1].false_positive_rate,
        day1_fp_rate_off=off_metrics[0].false_positive_rate,
        day21_fp_rate_off=off_metrics[-1].false_positive_rate,
        avg_campaign_accuracy_on=avg_camp_on,
        avg_campaign_accuracy_off=avg_camp_off,
    )

    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(summary.model_dump_json(indent=2), encoding="utf-8")

    return summary


def load_cached_simulation(cache_path: Path) -> SimulationSummary | None:
    if cache_path.exists():
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
            return SimulationSummary(**raw)
        except Exception:
            return None
    return None
