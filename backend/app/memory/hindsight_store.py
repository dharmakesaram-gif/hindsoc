from __future__ import annotations

import re
import shlex
import uuid
from datetime import datetime, timezone
from typing import Any

from hindsight_client import Hindsight
from hindsight_client_api.models.update_memory_request import UpdateMemoryRequest

from app.config import settings
from app.models import MemoryRecord

BANK_PREFIX_RE = re.compile(
    r"^(?:\[(?:VERDICTS|CAMPAIGNS|USERS|ORG-CONTEXT)\]\s*)+",
    flags=re.IGNORECASE,
)
LEADING_BANK_RE = re.compile(
    r"^\[(VERDICTS|CAMPAIGNS|USERS|ORG-CONTEXT)\]\s*",
    flags=re.IGNORECASE,
)
HS_TAG_BLOCK_RE = re.compile(r"\[hs:\s*([^\]]+)\]", flags=re.IGNORECASE)
KV_FALLBACK_RE = re.compile(r'([A-Za-z0-9_-]+)=("([^"]*)"|([^\s\]]+))')

_TAG_TO_META_KEY = {
    "kind": "type",
    "type": "type",
    "verdict": "verdict",
    "domain": "sender_domain",
    "sender_domain": "sender_domain",
    "asn": "sender_asn",
    "sender_asn": "sender_asn",
    "campaign": "campaign_id",
    "campaign_id": "campaign_id",
    "spf": "spf",
    "dkim": "dkim",
    "dmarc": "dmarc",
    "user": "user",
    "dept": "dept",
    "bank": "soc_bank",
    "source": "source",
}


def strip_bank_prefix(text: str) -> str:
    """Remove leading [VERDICTS] / [CAMPAIGNS] / [USERS] / [ORG-CONTEXT] prefixes."""
    return BANK_PREFIX_RE.sub("", text).strip()


def _quote_tag_val(val: str) -> str:
    cleaned = str(val).replace('"', "'").replace("]", ")").strip()
    if not cleaned:
        return "-"
    if any(ch.isspace() for ch in cleaned):
        return f'"{cleaned}"'
    return cleaned


def format_hs_tags(bank: str, metadata: dict[str, Any] | None = None) -> str:
    """Build a compact, quote-safe `[hs: ...]` tag line to survive Hindsight fact rewriting."""
    meta = metadata or {}
    pairs: list[tuple[str, str]] = [
        ("kind", str(meta.get("type") or "experience")),
        ("bank", bank),
    ]
    if meta.get("verdict"):
        pairs.append(("verdict", str(meta["verdict"])))
    if meta.get("sender_domain"):
        pairs.append(("domain", str(meta["sender_domain"])))
    if meta.get("sender_asn"):
        pairs.append(("asn", str(meta["sender_asn"])))
    pairs.append(("campaign", str(meta.get("campaign_id") or "-")))
    if meta.get("spf"):
        pairs.append(("spf", str(meta["spf"])))
    if meta.get("dkim"):
        pairs.append(("dkim", str(meta["dkim"])))
    if meta.get("user"):
        pairs.append(("user", str(meta["user"])))
    if meta.get("dept"):
        pairs.append(("dept", str(meta["dept"])))
    if meta.get("source"):
        pairs.append(("source", str(meta["source"])))

    rendered = " ".join(f"{k}={_quote_tag_val(v)}" for k, v in pairs)
    return f"[hs: {rendered}]"


def parse_tags(text: str) -> dict[str, str]:
    """
    Parse `[hs: key=value ...]` structured tag line(s) from Hindsight text so
    metadata can be rebuilt if Hindsight Cloud rewrites facts or drops metadata.
    """
    parsed: dict[str, str] = {}
    for match in HS_TAG_BLOCK_RE.finditer(text or ""):
        body = match.group(1).strip()
        tokens: list[str] = []
        try:
            tokens = shlex.split(body)
        except ValueError:
            tokens = [m.group(0) for m in KV_FALLBACK_RE.finditer(body)]

        for tok in tokens:
            if "=" not in tok:
                continue
            raw_k, raw_v = tok.split("=", 1)
            key = _TAG_TO_META_KEY.get(raw_k.strip().lower(), raw_k.strip().lower())
            val = raw_v.strip().strip('"')
            if not val or val == "-":
                continue
            parsed[key] = val
    return parsed


class HindsightStore:
    """
    Production memory adapter backed by Vectorize Hindsight Cloud / Server.
    Uses a single org bank with bank-category tags (verdicts, campaigns, users, org-context)
    so retain/recall/reflect leverage Hindsight's entity graph, temporal reasoning, and BM25+vector search.
    """

    mode_name = "hindsight"

    def __init__(self, base_url: str, api_key: str, bank_id: str) -> None:
        self.base_url = base_url
        self.api_key = api_key
        self.bank_id = bank_id
        self.client = Hindsight(base_url=base_url, api_key=api_key, timeout=30.0)
        self._bank_initialized = False

    def _ensure_bank(self) -> None:
        if self._bank_initialized:
            return
        try:
            self.client.create_bank(
                bank_id=self.bank_id,
                name="HindSOC Northwind Finserv Memory Bank",
                mission=(
                    "Remember SOC analyst verdicts, approved vendor authentication quirks "
                    "(DKIM/SPF exceptions), recurring phishing campaign infrastructure/ASNs, "
                    "high-risk employees, and corporate wire-approval policies. Preserve [hs: ...] tags verbatim."
                ),
                enable_text_search=True,
                enable_temporal_retrieval=True,
                enable_graph_retrieval=True,
                enable_reranking=True,
            )
        except Exception:
            # Bank may already exist or server may auto-create on retain
            pass
        self._bank_initialized = True

    def retain(
        self,
        bank: str,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryRecord:
        self._ensure_bank()
        str_meta = {str(k): str(v) for k, v in (metadata or {}).items() if v is not None}
        if (
            str_meta.get("source", "").lower() == "email_body"
            and str_meta.get("verdict", "").upper() == "SAFE"
        ):
            raise ValueError(
                "SAFE memories can only be created from explicit analyst verdicts, not email body content."
            )
        str_meta["soc_bank"] = bank
        tagged_text = text if "[hs:" in text else f"{text} {format_hs_tags(bank, str_meta)}"
        now_iso = datetime.now(timezone.utc).isoformat()
        self.client.retain(
            bank_id=self.bank_id,
            content=f"[{bank.upper()}] {tagged_text}",
            timestamp=now_iso,
            context=f"soc_category={bank}",
            metadata=str_meta,
            tags=[bank],
        )
        return MemoryRecord(
            id=f"hs-{uuid.uuid4().hex[:10]}",
            bank=bank,
            text=tagged_text,
            score=1.0,
            metadata=str_meta,
            created_at=now_iso,
            memory_type=str_meta.get("type", "experience"),
        )

    def _to_record(self, item: Any, fallback_bank: str = "all") -> MemoryRecord:
        raw_text = str(getattr(item, "text", ""))
        prefix_match = LEADING_BANK_RE.match(raw_text)
        prefix_bank = prefix_match.group(1).lower() if prefix_match else ""
        clean_text = strip_bank_prefix(raw_text)

        parsed_meta = parse_tags(raw_text)
        raw_meta = dict(getattr(item, "metadata", None) or {})
        meta = {**parsed_meta, **raw_meta}

        tags = list(getattr(item, "tags", None) or [])
        bank = str(
            meta.get("soc_bank")
            or (tags[0] if tags else "")
            or prefix_bank
            or fallback_bank
        )
        scores_obj = getattr(item, "scores", None)
        score = 0.85
        if isinstance(scores_obj, dict) and scores_obj:
            try:
                score = float(max(scores_obj.values()))
            except Exception:
                score = 0.85
        elif isinstance(scores_obj, (int, float)):
            score = float(scores_obj)

        created = str(
            getattr(item, "occurred_start", None)
            or getattr(item, "mentioned_at", None)
            or ""
        )
        mem_type = str(
            meta.get("type")
            or getattr(item, "type", None)
            or getattr(item, "fact_type", None)
            or "experience"
        )
        return MemoryRecord(
            id=str(getattr(item, "id", f"hs-{uuid.uuid4().hex[:8]}")),
            bank=bank,
            text=clean_text,
            score=round(min(1.0, max(0.0, score)), 3),
            metadata=meta,
            created_at=created,
            memory_type=mem_type,
        )

    def recall(
        self,
        bank: str,
        query: str,
        k: int = 6,
    ) -> list[MemoryRecord]:
        self._ensure_bank()
        tags = [bank] if bank != "all" else None
        resp = self.client.recall(
            bank_id=self.bank_id,
            query=query,
            tags=tags,
            tags_match="any",
            max_tokens=2048,
        )
        results = list(getattr(resp, "results", []) or [])
        return [self._to_record(item, fallback_bank=bank) for item in results[:k]]

    def reflect(self, bank: str, query: str) -> str:
        self._ensure_bank()
        tags = [bank] if bank != "all" else None
        resp = self.client.reflect(
            bank_id=self.bank_id,
            query=query,
            budget="low",
            tags=tags,
            tags_match="any",
        )
        return str(getattr(resp, "text", "") or "No reflection produced.")

    def list_memories(
        self, bank: str = "all", query: str = "", limit: int = 100
    ) -> list[MemoryRecord]:
        self._ensure_bank()
        if query.strip():
            return self.recall(bank=bank, query=query, k=limit)
        tags = [bank] if bank != "all" else None
        resp = self.client.list_memories(
            bank_id=self.bank_id,
            limit=limit,
            tags=tags,
            tags_match="any",
            state="valid",
        )
        items = list(getattr(resp, "items", []) or [])
        return [self._to_record(item, fallback_bank=bank) for item in items[:limit]]

    def delete(self, memory_id: str) -> bool:
        """
        Best-effort memory removal on Hindsight.
        `hindsight_client.Hindsight` does not expose `delete_memory`; if a future/mock
        client provides it we call it, otherwise we invalidate via `client.memory.update_memory`.
        """
        self._ensure_bank()
        try:
            delete_fn = getattr(self.client, "delete_memory", None)
            if callable(delete_fn):
                delete_fn(bank_id=self.bank_id, memory_id=memory_id)
                return True
            mem_api = getattr(self.client, "memory", None)
            update_fn = getattr(mem_api, "update_memory", None)
            if callable(update_fn):
                update_fn(
                    bank_id=self.bank_id,
                    memory_id=memory_id,
                    update_memory_request=UpdateMemoryRequest(
                        state="invalidated",
                        reason="Forgotten by SOC analyst via HindSOC",
                    ),
                )
                return True
        except Exception:
            return False
        return False

    def reset(self, bank: str = "all") -> None:
        try:
            self.client.delete_bank(bank_id=self.bank_id)
        except Exception:
            pass
        self._bank_initialized = False


def build_memory_store() -> tuple[Any, str]:
    """Create the active memory store based on configuration."""
    from app.memory.local_store import LocalMemoryStore

    local = LocalMemoryStore(settings.local_memory_path)
    if settings.active_memory_backend == "hindsight":
        return (
            HindsightStore(
                base_url=settings.hindsight_base_url,
                api_key=settings.hindsight_api_key,
                bank_id=settings.hindsight_bank_id,
            ),
            "hindsight",
        )
    return local, "local"
