from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from hindsight_client import Hindsight

from app.config import settings
from app.models import MemoryRecord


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
                    "high-risk employees, and corporate wire-approval policies."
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
        str_meta["soc_bank"] = bank
        now_iso = datetime.now(timezone.utc).isoformat()
        self.client.retain(
            bank_id=self.bank_id,
            content=f"[{bank.upper()}] {text}",
            timestamp=now_iso,
            context=f"soc_category={bank}",
            metadata=str_meta,
            tags=[bank],
        )
        return MemoryRecord(
            id=f"hs-{uuid.uuid4().hex[:10]}",
            bank=bank,
            text=text,
            score=1.0,
            metadata=str_meta,
            created_at=now_iso,
            memory_type=str_meta.get("type", "experience"),
        )

    def _to_record(self, item: Any, fallback_bank: str = "all") -> MemoryRecord:
        meta = dict(getattr(item, "metadata", None) or {})
        tags = list(getattr(item, "tags", None) or [])
        bank = str(meta.get("soc_bank") or (tags[0] if tags else fallback_bank))
        scores_obj = getattr(item, "scores", None)
        score = 0.85
        if isinstance(scores_obj, dict) and scores_obj:
            try:
                score = float(max(scores_obj.values()))
            except Exception:
                score = 0.85
        elif isinstance(scores_obj, (int, float)):
            score = float(scores_obj)

        text = str(getattr(item, "text", ""))
        created = str(
            getattr(item, "occurred_start", None)
            or getattr(item, "mentioned_at", None)
            or ""
        )
        return MemoryRecord(
            id=str(getattr(item, "id", f"hs-{uuid.uuid4().hex[:8]}")),
            bank=bank,
            text=text,
            score=round(min(1.0, max(0.0, score)), 3),
            metadata=meta,
            created_at=created,
            memory_type=str(getattr(item, "type", "experience") or "experience"),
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
        )
        items = list(getattr(resp, "items", []) or [])
        return [self._to_record(item, fallback_bank=bank) for item in items[:limit]]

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
