from __future__ import annotations

from urllib.parse import urlparse
from app.data.generator import ORG_CONTEXT_MEMORIES
from app.forensics import analyze_email
from app.llm import call_groq_triage, deterministic_triage
from app.memory.base import MemoryStore
from app.models import EmailAlert, MemoryRecord, TriageResult, VerdictType


def build_recall_query(alert: EmailAlert) -> str:
    """Construct a rich multi-entity query for Hindsight recall."""
    url_hosts = " ".join(
        filter(None, ((urlparse(u).hostname or "") for u in alert.urls))
    )
    return (
        f"sender {alert.sender_email} domain {alert.sender_domain} "
        f"asn {alert.sender_asn} recipient {alert.recipient_name} {alert.recipient_email} "
        f"dept {alert.recipient_dept} subject {alert.subject} urls {url_hosts}"
    )


def seed_org_context(memory_store: MemoryStore) -> list[MemoryRecord]:
    """Seed organizational context and baseline user risk profiles into memory."""
    retained: list[MemoryRecord] = []
    for bank, text, meta in ORG_CONTEXT_MEMORIES:
        retained.append(memory_store.retain(bank=bank, text=text, metadata=meta))
    return retained


def triage_alert(
    alert: EmailAlert,
    memory_store: MemoryStore,
    use_memory: bool = True,
    use_llm: bool = True,
) -> TriageResult:
    """Run forensics + Hindsight recall + LLM/deterministic reasoning on an email alert."""
    forensics = analyze_email(alert)
    memories_used: list[MemoryRecord] = []

    if use_memory:
        query = build_recall_query(alert)
        memories_used = memory_store.recall(bank="all", query=query, k=6)

    if use_llm:
        decision, llm_mode = call_groq_triage(
            alert=alert,
            forensics=forensics,
            memories_used=memories_used,
            use_memory=use_memory,
        )
    else:
        decision = deterministic_triage(
            alert=alert,
            forensics=forensics,
            memories_used=memories_used,
            use_memory=use_memory,
        )
        llm_mode = "fallback"

    return TriageResult(
        alert_id=alert.id,
        use_memory=use_memory,
        verdict=decision["verdict"],
        confidence=decision["confidence"],
        reasoning=decision["reasoning"],
        cited_memory_ids=decision["cited_memory_ids"],
        campaign_link=decision.get("campaign_link"),
        recommended_action=decision["recommended_action"],
        auto_close=bool(decision.get("auto_close", False)),
        memories_used=memories_used,
        forensics=forensics,
        llm_mode=llm_mode,
        memory_mode=getattr(memory_store, "mode_name", "local"),
    )


def _infer_campaign_id(alert: EmailAlert) -> str:
    if alert.campaign_id:
        return alert.campaign_id
    blob = f"{alert.subject} {alert.body} {alert.sender_domain}".lower()
    if "gst" in blob:
        return "CAMP-GST-NOTICE"
    if "payroll" in blob or "salary" in blob:
        return "CAMP-PAYROLL-NOV"
    if "rtgs" in blob or "wire" in blob or "vikram" in blob:
        return "CAMP-CEO-BEC"
    if "m365" in blob or "microsoft" in blob or "sso" in blob:
        return "CAMP-M365-HARVEST"
    return f"CAMP-{alert.sender_domain.upper()}"


def retain_verdict(
    alert: EmailAlert,
    verdict: VerdictType,
    reason: str,
    analyst: str,
    memory_store: MemoryStore,
) -> list[MemoryRecord]:
    """Persist analyst feedback into Hindsight memory banks (verdicts, campaigns, users)."""
    created: list[MemoryRecord] = []
    date_str = alert.timestamp[:10]
    verdict_text = (
        f"Analyst {analyst} marked email from {alert.sender_email} (domain {alert.sender_domain}, "
        f"SPF={alert.spf}, DKIM={alert.dkim}, ASN={alert.sender_asn}) as {verdict} on {date_str}: {reason}"
    )
    created.append(
        memory_store.retain(
            bank="verdicts",
            text=verdict_text,
            metadata={
                "type": "verdict",
                "verdict": verdict,
                "sender_domain": alert.sender_domain,
                "sender_email": alert.sender_email,
                "analyst": analyst,
                "day": str(alert.day),
                "dedup_key": f"verdict:{alert.sender_domain}:{verdict}",
            },
        )
    )

    if verdict == "MALICIOUS":
        camp_id = _infer_campaign_id(alert)
        camp_text = (
            f"Confirmed MALICIOUS campaign {camp_id} observed on {date_str}: "
            f"sender {alert.sender_email} (domain {alert.sender_domain}, ASN {alert.sender_asn}), "
            f"targeting {alert.recipient_dept} ({alert.recipient_name}), "
            f"subject '{alert.subject}', URLs={alert.urls}. Reason: {reason}"
        )
        created.append(
            memory_store.retain(
                bank="campaigns",
                text=camp_text,
                metadata={
                    "type": "campaign",
                    "campaign_id": camp_id,
                    "verdict": "MALICIOUS",
                    "sender_domain": alert.sender_domain,
                    "sender_asn": alert.sender_asn,
                    "dept": alert.recipient_dept,
                    "dedup_key": f"camp:{camp_id}:{alert.sender_domain}",
                },
            )
        )
        user_text = (
            f"{alert.recipient_name} ({alert.recipient_email}, {alert.recipient_dept}) "
            f"was targeted by {camp_id} ({alert.sender_domain}) on {date_str}."
        )
        created.append(
            memory_store.retain(
                bank="users",
                text=user_text,
                metadata={
                    "type": "user_risk",
                    "user": alert.recipient_email,
                    "campaign_id": camp_id,
                    "dedup_key": f"user_target:{alert.recipient_email}:{camp_id}",
                },
            )
        )

    return created
