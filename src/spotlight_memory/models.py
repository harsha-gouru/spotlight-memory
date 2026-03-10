from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class MemoryRecord:
    id: int
    title: str
    content: str
    source_path: str | None
    source_type: str
    created_at: str


@dataclass
class SpotlightFeatures:
    path: str
    raw: dict[str, Any]
    where_froms: list[str]
    use_count: int | None
    latitude: float | None
    longitude: float | None
    is_screencapture: bool | None
    text_embedding_version: int | None
