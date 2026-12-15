from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.agent import retain_verdict, seed_org_context, triage_alert
from app.data.generator import generate_dataset
from app.forensics import analyze_email, detect_lookalike
from app.main import app
from app.memory.local_store import LocalMemoryStore
from app.models import EmailAlert
from app.simulation import run_comparative_simulation


def test_forensics_lookalike_and_spf_dkim() -> None:
    target, dist = detect_lookalike("northwlnd-finserv.com")
    assert target == "northwindfinserv.in"
    assert dist is not None

    alert = EmailAlert(
        id="TEST-001",
        day=1,
        timestamp="2026-12-01T10:00:00Z",
        sender_name="GST Compliance",
        sender_email="notices@gst-portal-in.co",
        sender_domain="gst-portal-in.co",
        recipient_name="Ravi Kumar",
        recipient_email="ravi.kumar@northwindfinserv.in",
        recipient_dept="Finance",
        subject="FINAL NOTICE: GST Penalty ₹4,85,000 - Action Required Today",
        body="Click http://185.220.101.44/gst immediately",
        urls=["http://185.220.101.44/gst"],
        attachments=["GST_Notice.pdf.exe"],
        spf="FAIL",
        dkim="FAIL",
        dmarc="FAIL",
        domain_age_days=7,
        sender_asn="AS202422 Aeza International",
        ground_truth="MALICIOUS",
        ground_truth_reason="Test malicious GST lure",
        campaign_id="CAMP-GST-NOTICE",
    )
    findings = analyze_email(alert)
    assert findings.lookalike_target == "gst.gov.in"
    assert findings.spf_status == "FAIL"
    assert findings.dkim_status == "FAIL"
    assert findings.has_ip_url is True
    assert findings.is_newly_registered is True
    assert "GST_Notice.pdf.exe" in findings.risky_attachments
    assert findings.baseline_score >= 0.80


def test_local_memory_retain_recall_reflect() -> None:
    with tempfile.TemporaryDirectory() as td:
        store = LocalMemoryStore(Path(td) / "mem.json")
        store.retain(
            bank="verdicts",
            text="Analyst Priya marked billing@tallybilling.in as SAFE: DKIM fails due to legacy relay.",
            metadata={"type": "verdict", "verdict": "SAFE", "sender_domain": "tallybilling.in"},
        )
        store.retain(
            bank="campaigns",
            text="Confirmed MALICIOUS campaign CAMP-GST-NOTICE from gst-portal-in.co AS202422.",
            metadata={"type": "campaign", "campaign_id": "CAMP-GST-NOTICE", "sender_domain": "gst-portal-in.co"},
        )

        recalled = store.recall("all", "billing@tallybilling.in invoice DKIM FAIL", k=3)
        assert len(recalled) >= 1
        assert "tallybilling.in" in recalled[0].text

        reflection = store.reflect("all", "What do we know about tallybilling.in?")
        assert "tallybilling.in" in reflection


def test_agent_memory_off_vs_on_for_quirky_vendor() -> None:
    alerts = generate_dataset(days=3, seed=2026)
    tally_alert = next(a for a in alerts if a.sender_domain == "tallybilling.in")

    with tempfile.TemporaryDirectory() as td:
        store = LocalMemoryStore(Path(td) / "mem.json")
        seed_org_context(store)

        # Without memory -> flagged as SUSPICIOUS or MALICIOUS due to DKIM FAIL + urgency + invoice
        res_off = triage_alert(tally_alert, store, use_memory=False, use_llm=False)
        assert res_off.verdict in ("SUSPICIOUS", "MALICIOUS")
        assert res_off.auto_close is False
        assert res_off.memories_used == []

        # Retain analyst SAFE verdict
        retain_verdict(
            alert=tally_alert,
            verdict="SAFE",
            reason=tally_alert.ground_truth_reason,
            analyst="Priya Sharma",
            memory_store=store,
        )

        # With memory -> SAFE + auto_close=True + cites the verdict memory
        res_on = triage_alert(tally_alert, store, use_memory=True, use_llm=False)
        assert res_on.verdict == "SAFE"
        assert res_on.auto_close is True
        assert len(res_on.cited_memory_ids) >= 1


def test_simulation_learning_curve_improves_sharply() -> None:
    alerts = generate_dataset(days=21, seed=2026)
    summary = run_comparative_simulation(alerts, days=21)
    assert summary.days == 21
    # Day 21 ON FP rate must be >= 30 percentage points lower than OFF
    assert summary.day21_fp_rate_off - summary.day21_fp_rate_on >= 30.0
    assert summary.day21_fp_rate_on < 20.0
    assert summary.avg_campaign_accuracy_on >= 80.0
    assert summary.total_hours_saved > 10.0
    assert summary.total_inr_saved > 5000.0


def test_api_smoke() -> None:
    client = TestClient(app)

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    h = r_health.json()
    assert h["status"] == "ok"
    assert h["memory_backend"] in ("local", "hindsight")
    assert h["alerts_loaded"] == 21 * 22

    r_alerts = client.get("/api/alerts?day=1")
    assert r_alerts.status_code == 200
    day1_alerts = r_alerts.json()
    assert len(day1_alerts) == 22

    first_id = day1_alerts[0]["id"]
    r_triage = client.post(f"/api/triage/{first_id}?use_memory=false")
    assert r_triage.status_code == 200
    assert r_triage.json()["alert_id"] == first_id

    r_verdict = client.post(
        f"/api/verdict/{first_id}",
        json={"verdict": "SAFE", "reason": "Verified test verdict", "analyst": "Priya"},
    )
    assert r_verdict.status_code == 200
    assert r_verdict.json()["status"] == "retained"

    r_metrics = client.get("/api/metrics")
    assert r_metrics.status_code == 200
    m = r_metrics.json()
    assert len(m["on_metrics"]) == 21
    assert len(m["off_metrics"]) == 21

    r_reflect = client.post(
        "/api/memory/reflect",
        json={"query": "Which vendors have DKIM failures?", "bank": "all"},
    )
    assert r_reflect.status_code == 200
    assert "reflection" in r_reflect.json()

    # Leave demo state clean after smoke test
    assert client.post("/api/memory/reset").status_code == 200
    assert client.post("/api/demo/seed?days_to_learn=0").status_code == 200
