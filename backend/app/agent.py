from __future__ import annotations

import re
from urllib.parse import urlparse

from app.data.generator import ORG_CONTEXT_MEMORIES
from app.forensics import analyze_email
from app.llm import call_groq_triage, deterministic_triage
from app.memory.base import MemoryStore
from app.memory.hindsight_store import format_hs_tags
from app.models import EmailAlert, MemoryImpact, MemoryRecord, TriageResult, VerdictType

HS_INJECTION_RE = re.compile(r"\[hs:[^\]]*\]", flags=re.IGNORECASE)


def _sanitize_for_memory(text: str) -> str:
    """Strip any embedded `[hs: ...]` tag blocks from untrusted text."""
    return HS_INJECTION_RE.sub("", text or "").strip()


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
        tagged = f"{text} {format_hs_tags(bank, meta)}" if "[hs:" not in text else text
        retained.append(memory_store.retain(bank=bank, text=tagged, metadata=meta))
    return retained


def triage_alert(
    alert: EmailAlert,
    memory_store: MemoryStore,
    use_memory: bool = True,
    use_llm: bool = True,
) -> TriageResult:
    """Run forensics + Hindsight recall + LLM/deterministic reasoning on an email alert.

    Note: Triage NEVER retains SAFE memories from email body content; SAFE memories
    may only be created via explicit analyst verdicts in `retain_verdict`.
    """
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

    impact_raw = decision.get("memory_impact") or {
        "baseline_score": forensics.baseline_score,
        "final_score": forensics.baseline_score,
        "contributions": [],
    }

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
        memory_conflict=bool(decision.get("memory_conflict", False)),
        conflict_reason=decision.get("conflict_reason"),
        memory_impact=MemoryImpact(**impact_raw),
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
    if "aws" in blob or "cloud" in blob or "delinquency" in blob:
        return "CAMP-CLOUD-BILLING"
    return f"CAMP-{alert.sender_domain.upper()}"


def retain_verdict(
    alert: EmailAlert,
    verdict: VerdictType,
    reason: str,
    analyst: str,
    memory_store: MemoryStore,
) -> list[MemoryRecord]:
    """Persist explicit analyst feedback into Hindsight memory banks (verdicts, campaigns, users)."""
    clean_analyst = (analyst or "").strip()
    if verdict == "SAFE" and not clean_analyst:
        raise ValueError("Explicit analyst identity is required to retain a SAFE memory.")

    clean_reason = _sanitize_for_memory(reason)
    clean_subject = _sanitize_for_memory(alert.subject)
    created: list[MemoryRecord] = []
    date_str = alert.timestamp[:10]

    verdict_meta = {
        "type": "verdict",
        "verdict": verdict,
        "sender_domain": alert.sender_domain,
        "sender_email": alert.sender_email,
        "sender_asn": alert.sender_asn,
        "spf": alert.spf,
        "dkim": alert.dkim,
        "dmarc": alert.dmarc,
        "source": "analyst_verdict",
        "analyst": clean_analyst or "SOC Analyst",
        "day": str(alert.day),
        "dedup_key": f"verdict:{alert.sender_domain}:{verdict}",
    }
    verdict_text = (
        f"Analyst {verdict_meta['analyst']} marked email from {alert.sender_email} "
        f"(domain {alert.sender_domain}, SPF={alert.spf}, DKIM={alert.dkim}, ASN={alert.sender_asn}) "
        f"as {verdict} on {date_str}: {clean_reason} "
        f"{format_hs_tags('verdicts', verdict_meta)}"
    )
    created.append(
        memory_store.retain(
            bank="verdicts",
            text=verdict_text,
            metadata=verdict_meta,
        )
    )

    if verdict == "MALICIOUS":
        camp_id = _infer_campaign_id(alert)
        camp_meta = {
            "type": "campaign",
            "campaign_id": camp_id,
            "verdict": "MALICIOUS",
            "sender_domain": alert.sender_domain,
            "sender_asn": alert.sender_asn,
            "spf": alert.spf,
            "dkim": alert.dkim,
            "dept": alert.recipient_dept,
            "day": str(alert.day),
            "source": "analyst_verdict",
            "dedup_key": f"camp:{camp_id}:{alert.sender_domain}",
        }
        camp_text = (
            f"Confirmed MALICIOUS campaign {camp_id} observed on {date_str}: "
            f"sender {alert.sender_email} (domain {alert.sender_domain}, ASN {alert.sender_asn}), "
            f"targeting {alert.recipient_dept} ({alert.recipient_name}), "
            f"subject '{clean_subject}', URLs={alert.urls}. Reason: {clean_reason} "
            f"{format_hs_tags('campaigns', camp_meta)}"
        )
        created.append(
            memory_store.retain(
                bank="campaigns",
                text=camp_text,
                metadata=camp_meta,
            )
        )
        user_meta = {
            "type": "user_risk",
            "user": alert.recipient_email,
            "campaign_id": camp_id,
            "dept": alert.recipient_dept,
            "day": str(alert.day),
            "source": "analyst_verdict",
            "dedup_key": f"user_target:{alert.recipient_email}:{camp_id}",
        }
        user_text = (
            f"{alert.recipient_name} ({alert.recipient_email}, {alert.recipient_dept}) "
            f"was targeted by {camp_id} ({alert.sender_domain}) on {date_str}. "
            f"{format_hs_tags('users', user_meta)}"
        )
        created.append(
            memory_store.retain(
                bank="users",
                text=user_text,
                metadata=user_meta,
            )
        )

    return created
