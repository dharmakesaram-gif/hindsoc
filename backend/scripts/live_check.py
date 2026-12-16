from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(ROOT_DIR / ".env")
load_dotenv(BACKEND_DIR / ".env")


def main() -> int:
    hindsight_key = os.getenv("HINDSIGHT_API_KEY", "").strip()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()

    if not hindsight_key or not groq_key:
        print("SKIPPED: no keys")
        return 0

    from app.agent import triage_alert
    from app.config import settings
    from app.memory.hindsight_store import HindsightStore
    from app.models import EmailAlert

    bank_id = f"hindsoc-live-check-{uuid.uuid4().hex[:6]}"
    store = HindsightStore(
        base_url=settings.hindsight_base_url,
        api_key=hindsight_key,
        bank_id=bank_id,
    )
    all_ok = True

    # 1. Retain
    try:
        rec = store.retain(
            bank="verdicts",
            text=(
                "Analyst Priya marked email from billing@tallybilling.in "
                "(domain tallybilling.in, SPF=PASS, DKIM=FAIL, ASN=AS13335 Cloudflare Inc) "
                "as SAFE: legacy billing relay."
            ),
            metadata={
                "type": "verdict",
                "verdict": "SAFE",
                "sender_domain": "tallybilling.in",
                "sender_asn": "AS13335 Cloudflare Inc",
                "spf": "PASS",
                "dkim": "FAIL",
                "source": "analyst_verdict",
            },
        )
        print(f"PASS retain: id={rec.id}")
    except Exception as exc:
        print(f"FAIL retain: {exc}")
        all_ok = False

    # 2. Recall
    try:
        recalled = store.recall(
            bank="all",
            query="billing@tallybilling.in AS13335 Cloudflare Inc DKIM FAIL",
            k=5,
        )
        if recalled:
            print(f"PASS recall: count={len(recalled)} top_meta={recalled[0].metadata}")
        else:
            print("FAIL recall: returned 0 memories")
            all_ok = False
    except Exception as exc:
        print(f"FAIL recall: {exc}")
        all_ok = False

    # 3. Reflect
    try:
        refl = store.reflect(bank="all", query="Which billing vendor has DKIM FAIL?")
        if refl and "No reflection" not in refl:
            print(f"PASS reflect: {refl[:120]}...")
        else:
            print(f"FAIL reflect: {refl}")
            all_ok = False
    except Exception as exc:
        print(f"FAIL reflect: {exc}")
        all_ok = False

    # 4. Groq LLM call via triage_alert
    try:
        sample = EmailAlert(
            id="LIVE-CHECK-001",
            day=1,
            timestamp="2026-12-15T10:00:00Z",
            sender_name="TallyPrime Cloud Billing",
            sender_email="billing@tallybilling.in",
            sender_domain="tallybilling.in",
            recipient_name="Ravi Kumar",
            recipient_email="ravi.kumar@northwindfinserv.in",
            recipient_dept="Finance",
            subject="Tax Invoice #INV-9910 - Monthly Renewal",
            body="Please find attached your monthly invoice.",
            urls=["https://tallybilling.in/invoices/view"],
            attachments=["Invoice.pdf"],
            spf="PASS",
            dkim="FAIL",
            dmarc="NONE",
            domain_age_days=1420,
            sender_asn="AS13335 Cloudflare Inc",
            ground_truth="SAFE",
            ground_truth_reason="Live check sample",
        )
        res = triage_alert(sample, memory_store=store, use_memory=True, use_llm=True)
        if res.llm_mode == "groq":
            print(f"PASS groq: verdict={res.verdict} auto_close={res.auto_close}")
        else:
            print(f"FAIL groq: fell back to {res.llm_mode}")
            all_ok = False
    except Exception as exc:
        print(f"FAIL groq: {exc}")
        all_ok = False
    finally:
        store.reset("all")

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
