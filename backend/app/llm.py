from __future__ import annotations

import json
import re
from typing import Any
import httpx

from app.config import settings
from app.models import EmailAlert, ForensicsFindings, MemoryRecord, VerdictType


def _extract_json_block(raw: str) -> dict[str, Any] | None:
    """Robustly parse JSON from an LLM response, stripping think tags and code fences."""
    cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if brace_match:
            cleaned = brace_match.group(0)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        return None
    return None


def _extract_campaign_id(text: str) -> str | None:
    match = re.search(r"(CAMP-[A-Z0-9-]+)", text)
    return match.group(1) if match else None


def deterministic_triage(
    alert: EmailAlert,
    forensics: ForensicsFindings,
    memories_used: list[MemoryRecord],
    use_memory: bool,
) -> dict[str, Any]:
    """
    Deterministic SOC reasoning engine that combines email forensics with recalled
    Hindsight memories. Serves both as offline fallback and as fast simulation core.
    """
    score = forensics.baseline_score
    cited_ids: list[str] = []
    reasoning_parts: list[str] = []
    campaign_link: str | None = None
    auto_close = False

    if forensics.risk_signals:
        reasoning_parts.append(
            f"Forensics detected {len(forensics.risk_signals)} signal(s): "
            + "; ".join(forensics.risk_signals[:3])
            + "."
        )
    else:
        reasoning_parts.append("Email passed SPF/DKIM/DMARC with clean domain signals.")

    if use_memory and memories_used:
        safe_vendor_matched = False
        has_hard_malicious_indicator = bool(
            forensics.lookalike_target
            or forensics.is_newly_registered
            or forensics.has_ip_url
            or forensics.has_punycode_url
            or any(att.lower().endswith((".exe", ".scr", ".docm", ".xlsm", ".js")) for att in alert.attachments)
        )

        # First pass: check if sender domain is a verified SAFE vendor with no hard malicious signals
        for mem in memories_used:
            m_text_low = mem.text.lower()
            m_meta = mem.metadata or {}
            m_verdict = str(m_meta.get("verdict", "")).upper()
            m_dom = str(m_meta.get("sender_domain", "")).lower()
            domain_matches = (
                (m_dom and m_dom == alert.sender_domain.lower())
                or (alert.sender_domain.lower() in m_text_low)
            )
            if (
                not has_hard_malicious_indicator
                and domain_matches
                and (m_verdict == "SAFE" or ("marked" in m_text_low and "safe" in m_text_low))
            ):
                if not safe_vendor_matched:
                    score = min(0.18, max(0.06, score - 0.78))
                    safe_vendor_matched = True
                cited_ids.append(mem.id)
                reasoning_parts.append(
                    f"Hindsight memory [{mem.id}] confirms {alert.sender_domain} is an approved sender "
                    f"with known authentication quirks ({mem.text[:120]})."
                )

        # Second pass: check campaign, user-risk, and org policy memories
        for mem in memories_used:
            if mem.id in cited_ids:
                continue
            m_text_low = mem.text.lower()
            m_meta = mem.metadata or {}
            m_verdict = str(m_meta.get("verdict", "")).upper()
            m_dom = str(m_meta.get("sender_domain", "")).lower()
            domain_matches = (
                (m_dom and m_dom == alert.sender_domain.lower())
                or (alert.sender_domain.lower() in m_text_low)
            )

            # Campaign / prior MALICIOUS match (do not let generic keyword lure override an exact verified SAFE domain)
            camp = str(m_meta.get("campaign_id") or "") or _extract_campaign_id(mem.text)
            m_asn = str(m_meta.get("sender_asn", "")).lower()
            asn_matches = bool(m_asn and m_asn == alert.sender_asn.lower())
            lure_matches = (not safe_vendor_matched) and (
                ("gst" in m_text_low and "gst" in alert.subject.lower())
                or ("payroll" in m_text_low and "payroll" in f"{alert.subject} {alert.body}".lower())
                or ("rtgs" in m_text_low and "rtgs" in f"{alert.subject} {alert.body}".lower())
                or ("m365" in m_text_low and "m365" in f"{alert.subject} {alert.body}".lower())
            )
            if (
                mem.bank == "campaigns"
                or m_verdict == "MALICIOUS"
                or "malicious" in m_text_low
            ) and (domain_matches or asn_matches or lure_matches):
                score += 0.25
                cited_ids.append(mem.id)
                if camp and not campaign_link:
                    campaign_link = camp
                reasoning_parts.append(
                    f"Linked via Hindsight memory [{mem.id}] to recurring campaign {camp or 'history'} "
                    f"(matching {'domain' if domain_matches else 'ASN/lure pattern'})."
                )
                continue

            # Per-user risk memory
            if (
                mem.bank == "users"
                and (
                    alert.recipient_email.lower() in m_text_low
                    or alert.recipient_name.lower() in m_text_low
                )
                and (score >= 0.35 or has_hard_malicious_indicator)
            ):
                score += 0.12
                cited_ids.append(mem.id)
                reasoning_parts.append(
                    f"User risk context [{mem.id}]: {alert.recipient_name} has elevated click/target history; escalating."
                )
                continue

            # Org-context policy check (e.g. CEO BEC wire transfer policy)
            if (
                mem.bank == "org-context"
                and "vikram" in m_text_low
                and ("wire" in alert.subject.lower() or "rtgs" in alert.subject.lower())
                and (forensics.lookalike_target or forensics.reply_to_mismatch)
            ):
                score += 0.18
                cited_ids.append(mem.id)
                reasoning_parts.append(
                    f"Org policy check [{mem.id}]: Violates dual Finance sign-off rule for wire transfers."
                )

        if safe_vendor_matched and score < 0.28:
            auto_close = True
    else:
        if not use_memory:
            reasoning_parts.append(
                "Memory OFF (stateless mode): evaluating solely on raw email headers and heuristics."
            )

    score = max(0.02, min(0.99, score))

    if score >= 0.62:
        verdict: VerdictType = "MALICIOUS"
        confidence = round(min(0.99, 0.65 + (score - 0.62) * 0.85), 2)
        action = (
            f"Quarantine email, block sender {alert.sender_domain}, and notify {alert.recipient_name} ({alert.recipient_dept})."
        )
    elif score >= 0.28:
        verdict = "SUSPICIOUS"
        confidence = round(0.55 + abs(score - 0.45) * 0.5, 2)
        action = "Hold in SOC queue for manual analyst verification and sender domain validation."
    else:
        verdict = "SAFE"
        confidence = round(min(0.98, 0.78 + (0.28 - score) * 0.75), 2)
        action = (
            "Auto-closed as known benign vendor pattern; no analyst touch required."
            if auto_close
            else "Deliver to inbox; no suspicious indicators found."
        )

    # Deduplicate cited_ids preserving order
    unique_cited = list(dict.fromkeys(cited_ids))

    return {
        "verdict": verdict,
        "confidence": confidence,
        "reasoning": " ".join(reasoning_parts),
        "cited_memory_ids": unique_cited,
        "campaign_link": campaign_link,
        "recommended_action": action,
        "auto_close": auto_close,
    }


def call_groq_triage(
    alert: EmailAlert,
    forensics: ForensicsFindings,
    memories_used: list[MemoryRecord],
    use_memory: bool,
) -> tuple[dict[str, Any], str]:
    """
    Call Groq OpenAI-compatible Chat Completions API for triage reasoning.
    Falls back cleanly to deterministic_triage on any API or JSON failure.
    """
    if not settings.groq_api_key:
        return deterministic_triage(alert, forensics, memories_used, use_memory), "fallback"

    mem_block = (
        "\n".join(
            f"- id={m.id} | bank={m.bank} | score={m.score:.2f} | text={m.text}"
            for m in memories_used
        )
        if (use_memory and memories_used)
        else "None (Memory disabled or no prior memories recalled)"
    )

    system_prompt = (
        "You are HindSOC, an enterprise SOC Tier-2 phishing triage AI agent for Northwind Finserv Pvt Ltd.\n"
        "Respond ONLY with a single valid JSON object matching this exact schema:\n"
        '{"verdict": "MALICIOUS"|"SUSPICIOUS"|"SAFE", "confidence": 0.0-1.0, '
        '"reasoning": "concise explanation citing memory IDs if used", '
        '"cited_memory_ids": ["mem-..."], '
        '"campaign_link": "CAMP-..." or null, '
        '"recommended_action": "action string", '
        '"auto_close": true|false}\n'
        "Rules:\n"
        "- If recalled memories confirm the sender is a known safe vendor with recurring DKIM/SPF quirks and there is NO lookalike domain or executable attachment, mark SAFE and auto_close=true.\n"
        "- If recalled memories link the sender/ASN/lure to a known campaign, mark MALICIOUS and set campaign_link.\n"
        "- Only cite memory IDs that actually appear in the Recalled Memories list."
    )

    user_prompt = (
        f"Alert ID: {alert.id} (Day {alert.day})\n"
        f"From: {alert.sender_name} <{alert.sender_email}> (domain={alert.sender_domain}, age={alert.domain_age_days}d, ASN={alert.sender_asn})\n"
        f"Reply-To: {alert.reply_to}\n"
        f"To: {alert.recipient_name} <{alert.recipient_email}> ({alert.recipient_dept})\n"
        f"Auth: SPF={alert.spf}, DKIM={alert.dkim}, DMARC={alert.dmarc}\n"
        f"Subject: {alert.subject}\n"
        f"URLs: {alert.urls}\n"
        f"Attachments: {alert.attachments}\n"
        f"Body:\n{alert.body}\n\n"
        f"Forensics Signals: {forensics.risk_signals} (baseline_score={forensics.baseline_score})\n\n"
        f"Recalled Hindsight Memories:\n{mem_block}\n"
    )

    models_to_try = [settings.groq_model, settings.groq_fallback_model]
    headers = {
        "Authorization": f"Bearer {settings.groq_api_key}",
        "Content-Type": "application/json",
    }

    for model_name in models_to_try:
        if not model_name:
            continue
        payload = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.1,
            "max_tokens": 500,
            "response_format": {"type": "json_object"},
        }
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers=headers,
                    json=payload,
                )
            if resp.status_code != 200:
                continue
            content = resp.json()["choices"][0]["message"]["content"]
            parsed = _extract_json_block(content)
            if not parsed:
                continue
            verdict = str(parsed.get("verdict", "")).upper()
            if verdict not in ("MALICIOUS", "SUSPICIOUS", "SAFE"):
                continue
            valid_mem_ids = {m.id for m in memories_used} if use_memory else set()
            cited = [
                str(cid)
                for cid in parsed.get("cited_memory_ids", [])
                if str(cid) in valid_mem_ids
            ]
            conf = float(parsed.get("confidence", 0.75))
            conf = max(0.0, min(1.0, conf))
            return (
                {
                    "verdict": verdict,
                    "confidence": round(conf, 2),
                    "reasoning": str(parsed.get("reasoning", "Triaged via Groq LLM.")),
                    "cited_memory_ids": cited,
                    "campaign_link": parsed.get("campaign_link") if use_memory else None,
                    "recommended_action": str(
                        parsed.get("recommended_action", "Review alert in SOC queue.")
                    ),
                    "auto_close": bool(parsed.get("auto_close", False)) and verdict == "SAFE" and use_memory,
                },
                "groq",
            )
        except Exception:
            continue

    return deterministic_triage(alert, forensics, memories_used, use_memory), "fallback"
