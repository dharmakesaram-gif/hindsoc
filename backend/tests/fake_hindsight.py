from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class FakeRecallResult:
    """Mimics hindsight_client_api.models.RecallResult with metadata dropped."""

    id: str
    text: str
    type: str = "experience"
    entities: list[Any] | None = None
    context: str | None = None
    occurred_start: str | None = None
    occurred_end: str | None = None
    mentioned_at: str | None = None
    document_id: str | None = None
    metadata: dict[str, str] | None = None
    chunk_id: str | None = None
    tags: list[str] | None = None
    source_fact_ids: list[str] | None = None
    proof_count: int | None = None
    scores: dict[str, float] | None = None
    attachments: list[Any] | None = None


@dataclass
class FakeRecallResponse:
    results: list[FakeRecallResult] = field(default_factory=list)
    trace: Any = None
    entities: Any = None
    chunks: Any = None
    source_facts: Any = None
    source_facts_truncated: bool = False


@dataclass
class FakeMemoryUnitItem:
    id: str
    text: str
    fact_type: str = "experience"
    metadata: dict[str, str] | None = None
    tags: list[str] | None = None
    occurred_start: str | None = None
    mentioned_at: str | None = None
    state: str = "valid"


@dataclass
class FakeListMemoriesResponse:
    items: list[FakeMemoryUnitItem] = field(default_factory=list)
    total: int = 0
    limit: int = 100
    offset: int = 0


@dataclass
class FakeReflectResponse:
    text: str
    based_on: Any = None
    structured_output: Any = None
    structured_output_error: Any = None
    usage: Any = None
    trace: Any = None


class _FakeMemoryApi:
    """Mimics `Hindsight.memory.update_memory` for invalidating forgotten memories."""

    def __init__(self, parent: FakeHindsight) -> None:
        self._parent = parent

    def update_memory(
        self,
        bank_id: str,
        memory_id: str,
        update_memory_request: Any,
        **kwargs: Any,
    ) -> dict[str, Any]:
        entries = self._parent._banks.get(bank_id, [])
        req_state = getattr(update_memory_request, "state", None)
        for entry in entries:
            if entry["id"] == memory_id and req_state == "invalidated":
                entry["state"] = "invalidated"
                return {"id": memory_id, "state": "invalidated"}
        return {"id": memory_id, "state": req_state or "valid"}


class FakeHindsight:
    """
    Fake `hindsight_client.Hindsight` client that matches production method signatures,
    paraphrases retained prose (like Hindsight Cloud fact extraction), drops `metadata`,
    and returns `RecallResult`-like objects.
    """

    def __init__(self, base_url: str = "", api_key: str = "", timeout: float = 30.0) -> None:
        self.base_url = base_url
        self.api_key = api_key
        self.timeout = timeout
        self._banks: dict[str, list[dict[str, Any]]] = {}
        self.memory = _FakeMemoryApi(self)

    def create_bank(
        self,
        bank_id: str,
        name: str | None = None,
        mission: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        self._banks.setdefault(bank_id, [])
        return {"bank_id": bank_id, "name": name}

    def delete_bank(self, bank_id: str) -> None:
        self._banks.pop(bank_id, None)

    @staticmethod
    def _paraphrase_fact(content: str) -> str:
        """
        Simulate Hindsight Cloud rewriting prose while preserving `[hs: ...]` structured
        tags and `[BANK]` prefix (so `parse_tags` and prefix stripping are genuinely exercised).
        """
        hs_match = re.search(r"(\[hs:[^\]]+\])", content, flags=re.IGNORECASE)
        hs_tag = hs_match.group(1) if hs_match else ""
        prefix_match = re.match(
            r"^(\[(?:VERDICTS|CAMPAIGNS|USERS|ORG-CONTEXT)\])\s*",
            content,
            flags=re.IGNORECASE,
        )
        prefix = f"{prefix_match.group(1)} " if prefix_match else ""

        body = re.sub(r"^\[(?:VERDICTS|CAMPAIGNS|USERS|ORG-CONTEXT)\]\s*", "", content, flags=re.I)
        body = re.sub(r"\[hs:[^\]]+\]", "", body, flags=re.I).strip()
        paraphrased = f"Consolidated SOC fact: {body[:95]}..." if len(body) > 95 else f"Consolidated SOC fact: {body}"
        return f"{prefix}{paraphrased} {hs_tag}".strip()

    def retain(
        self,
        bank_id: str,
        content: str | list[dict[str, Any]],
        timestamp: Any = None,
        context: str | None = None,
        document_id: str | None = None,
        metadata: dict[str, str] | None = None,
        entities: list[dict[str, str]] | None = None,
        resolve_entities: bool | None = None,
        tags: list[str] | None = None,
        update_mode: str | None = None,
        retain_async: bool = False,
        operation_id: str | None = None,
        observation_scopes: Any = None,
        strategy: str | None = None,
    ) -> dict[str, Any]:
        self._banks.setdefault(bank_id, [])
        items = content if isinstance(content, list) else [{"content": content}]
        now_iso = str(timestamp or datetime.now(timezone.utc).isoformat())
        for item in items:
            raw_text = str(item.get("content", item))
            rewritten = self._paraphrase_fact(raw_text)
            self._banks[bank_id].append(
                {
                    "id": f"hs-fake-{uuid.uuid4().hex[:8]}",
                    "text": rewritten,
                    "tags": list(tags or []),
                    "occurred_start": now_iso,
                    "state": "valid",
                    # Intentionally drop metadata to simulate Hindsight Cloud fact extraction!
                }
            )
        return {"status": "ok", "count": len(items)}

    def recall(
        self,
        bank_id: str,
        query: str,
        types: list[str] | None = None,
        max_tokens: int = 4096,
        budget: str = "mid",
        trace: bool = False,
        query_timestamp: str | None = None,
        include_entities: bool = False,
        max_entity_tokens: int = 500,
        include_chunks: bool = False,
        max_chunk_tokens: int = 8192,
        include_source_facts: bool = False,
        max_source_facts_tokens: int = 4096,
        tags: list[str] | None = None,
        tags_match: str = "any",
        **kwargs: Any,
    ) -> FakeRecallResponse:
        entries = [e for e in self._banks.get(bank_id, []) if e["state"] == "valid"]
        if tags:
            tag_set = set(tags)
            entries = [e for e in entries if tag_set.intersection(e.get("tags", []))]

        q_tokens = {tok for tok in re.split(r"[^a-z0-9._-]+", query.lower()) if len(tok) >= 3}
        scored: list[tuple[float, dict[str, Any]]] = []
        for entry in entries:
            low = entry["text"].lower()
            hits = sum(1 for tok in q_tokens if tok in low)
            if hits > 0:
                score = min(0.99, 0.45 + 0.08 * hits)
                scored.append((score, entry))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        results = [
            FakeRecallResult(
                id=e["id"],
                text=e["text"],
                type="experience",
                occurred_start=e["occurred_start"],
                metadata=None,  # Explicitly dropped!
                tags=[],  # Even tags dropped to prove prefix / [hs: ...] recovery works!
                scores={"combined": round(sc, 3)},
            )
            for sc, e in scored[:8]
        ]
        return FakeRecallResponse(results=results)

    def reflect(
        self,
        bank_id: str,
        query: str,
        budget: str = "low",
        tags: list[str] | None = None,
        tags_match: str = "any",
        **kwargs: Any,
    ) -> FakeReflectResponse:
        recalled = self.recall(bank_id=bank_id, query=query, tags=tags, tags_match=tags_match)
        if not recalled.results:
            return FakeReflectResponse(text="No relevant memories in Hindsight bank.")
        lines = [f"- {r.text}" for r in recalled.results[:5]]
        return FakeReflectResponse(
            text="Hindsight Cloud Reflection:\n" + "\n".join(lines)
        )

    def list_memories(
        self,
        bank_id: str,
        type: str | None = None,
        search_query: str | None = None,
        limit: int = 100,
        offset: int = 0,
        tags: list[str] | None = None,
        tags_match: str | None = None,
        state: str | None = None,
        **kwargs: Any,
    ) -> FakeListMemoriesResponse:
        target_state = state or "valid"
        if search_query:
            rec = self.recall(bank_id=bank_id, query=search_query, tags=tags)
            items = [
                FakeMemoryUnitItem(
                    id=r.id,
                    text=r.text,
                    occurred_start=r.occurred_start,
                    metadata=None,
                    tags=r.tags,
                )
                for r in rec.results[:limit]
            ]
            return FakeListMemoriesResponse(items=items, total=len(items), limit=limit, offset=offset)

        entries = [e for e in self._banks.get(bank_id, []) if e["state"] == target_state]
        if tags:
            tag_set = set(tags)
            entries = [e for e in entries if tag_set.intersection(e.get("tags", []))]
        items = [
            FakeMemoryUnitItem(
                id=e["id"],
                text=e["text"],
                occurred_start=e["occurred_start"],
                metadata=None,
                tags=e.get("tags", []),
            )
            for e in list(reversed(entries))[:limit]
        ]
        return FakeListMemoriesResponse(items=items, total=len(entries), limit=limit, offset=offset)
