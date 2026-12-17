from __future__ import annotations

import json
import math
import re
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.models import MemoryRecord

_STOPWORDS = frozenset({
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
    "have", "has", "not", "but", "you", "your", "can", "all", "any", "our",
    "into", "will", "about", "been", "they", "their", "them", "she", "his",
    "her", "its", "who", "what", "when", "where", "which", "there", "here",
})

_TOKEN_RE = re.compile(r"[a-zA-Z0-9._@-]{2,}")


def _extract_terms(text: str) -> list[str]:
    unigrams = [
        tok for tok in _TOKEN_RE.findall(text.lower()) if tok not in _STOPWORDS
    ]
    bigrams = [f"{unigrams[i]} {unigrams[i + 1]}" for i in range(len(unigrams) - 1)]
    return unigrams + bigrams


def _tfidf_cosine_similarities(docs: list[str], query: str) -> list[float]:
    """Lightweight pure-Python unigram+bigram TF-IDF cosine similarity."""
    all_texts = docs + [query]
    tokenized = [_extract_terms(t) for t in all_texts]
    n_docs = len(all_texts)

    df: Counter[str] = Counter()
    for terms in tokenized:
        df.update(set(terms))

    idf = {term: math.log((n_docs + 1) / (freq + 1)) + 1.0 for term, freq in df.items()}

    def _vec(terms: list[str]) -> tuple[dict[str, float], float]:
        counts = Counter(terms)
        weights = {term: float(cnt) * idf[term] for term, cnt in counts.items() if term in idf}
        norm = math.sqrt(sum(v * v for v in weights.values()))
        return weights, norm

    q_weights, q_norm = _vec(tokenized[-1])
    if q_norm == 0.0:
        return [0.0] * len(docs)

    sims: list[float] = []
    for doc_terms in tokenized[:-1]:
        d_weights, d_norm = _vec(doc_terms)
        if d_norm == 0.0:
            sims.append(0.0)
            continue
        dot = sum(w * q_weights[t] for t, w in d_weights.items() if t in q_weights)
        sims.append(dot / (d_norm * q_norm))
    return sims


class LocalMemoryStore:
    """
    Persistent JSON-backed memory store with TF-IDF + keyword cosine retrieval.
    Used automatically when HINDSIGHT_API_KEY is not configured or MEMORY_BACKEND=local.
    """

    mode_name = "local"

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._records: list[MemoryRecord] = []
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                self._records = [MemoryRecord(**item) for item in raw]
            except Exception:
                self._records = []
        else:
            self._records = []

    def _save(self) -> None:
        payload = [r.model_dump() for r in self._records]
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def retain(
        self,
        bank: str,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryRecord:
        meta = dict(metadata or {})
        if (
            str(meta.get("source", "")).lower() == "email_body"
            and str(meta.get("verdict", "")).upper() == "SAFE"
        ):
            raise ValueError(
                "SAFE memories can only be created from explicit analyst verdicts, not email body content."
            )
        mem_type = str(meta.get("type", "experience"))
        # Deduplicate near-identical verdict/fact entries to keep memory crisp
        dedup_key = meta.get("dedup_key")
        if dedup_key:
            self._records = [
                r
                for r in self._records
                if not (r.bank == bank and r.metadata.get("dedup_key") == dedup_key)
            ]

        rec = MemoryRecord(
            id=f"mem-{uuid.uuid4().hex[:10]}",
            bank=bank,
            text=text,
            score=1.0,
            metadata=meta,
            created_at=datetime.now(timezone.utc).isoformat(),
            memory_type=mem_type,
        )
        self._records.append(rec)
        self._save()
        return rec

    def recall(
        self,
        bank: str,
        query: str,
        k: int = 6,
    ) -> list[MemoryRecord]:
        pool = (
            self._records
            if bank == "all"
            else [r for r in self._records if r.bank == bank]
        )
        if not pool or not query.strip():
            return []

        texts = [r.text for r in pool]
        sims = _tfidf_cosine_similarities(texts, query)

        query_tokens = set(query.lower().split())
        scored: list[tuple[float, MemoryRecord]] = []
        for idx, rec in enumerate(pool):
            tfidf_score = float(sims[idx])
            rec_text_lower = rec.text.lower()
            # Boost exact domain / email / campaign / user token matches
            exact_hits = sum(
                1 for tok in query_tokens if len(tok) > 3 and tok in rec_text_lower
            )
            meta_domain = str(rec.metadata.get("sender_domain", "")).lower()
            domain_boost = 0.25 if meta_domain and meta_domain in query.lower() else 0.0
            meta_campaign = str(rec.metadata.get("campaign_id", "")).lower()
            campaign_boost = (
                0.15 if meta_campaign and meta_campaign in query.lower() else 0.0
            )
            combined = tfidf_score + min(0.30, 0.06 * exact_hits) + domain_boost + campaign_boost
            if combined > 0.06:
                scored.append(
                    (
                        combined,
                        rec.model_copy(update={"score": round(min(1.0, combined), 3)}),
                    )
                )

        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [item[1] for item in scored[:k]]

    def reflect(self, bank: str, query: str) -> str:
        recalled = self.recall(bank=bank, query=query, k=8)
        if not recalled:
            return (
                "No relevant historical memories found yet for that query. "
                "Triage and submit analyst verdicts to build organizational memory."
            )
        bullets = "\n".join(
            f"- [{m.bank.upper()} | relevance={m.score:.2f}] {m.text}"
            for m in recalled
        )
        return (
            f"Memory Reflection ({len(recalled)} relevant SOC memories synthesized):\n"
            f"{bullets}\n\n"
            "Operational Takeaway: Use established vendor DKIM/SPF exceptions to auto-close "
            "known benign traffic, and escalate any sender infrastructure or lure matching "
            "prior confirmed phishing campaigns."
        )

    def list_memories(
        self, bank: str = "all", query: str = "", limit: int = 100
    ) -> list[MemoryRecord]:
        if query.strip():
            return self.recall(bank=bank, query=query, k=limit)
        pool = (
            self._records
            if bank == "all"
            else [r for r in self._records if r.bank == bank]
        )
        return list(reversed(pool))[:limit]

    def reset(self, bank: str = "all") -> None:
        if bank == "all":
            self._records = []
        else:
            self._records = [r for r in self._records if r.bank != bank]
        self._save()

    def delete(self, memory_id: str) -> bool:
        before = len(self._records)
        self._records = [r for r in self._records if r.id != memory_id]
        if len(self._records) < before:
            self._save()
            return True
        return False
