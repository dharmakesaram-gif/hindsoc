from __future__ import annotations

from typing import Any, Protocol
from app.models import MemoryRecord


class MemoryStore(Protocol):
    """Protocol implemented by HindsightStore and LocalMemoryStore."""

    mode_name: str

    def retain(
        self,
        bank: str,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryRecord:
        ...

    def recall(
        self,
        bank: str,
        query: str,
        k: int = 6,
    ) -> list[MemoryRecord]:
        ...

    def reflect(self, bank: str, query: str) -> str:
        ...

    def list_memories(
        self, bank: str = "all", query: str = "", limit: int = 100
    ) -> list[MemoryRecord]:
        ...

    def reset(self, bank: str = "all") -> None:
        ...

    def delete(self, memory_id: str) -> bool:
        ...
