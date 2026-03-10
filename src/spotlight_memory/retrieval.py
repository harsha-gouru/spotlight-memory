from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .db import feature_map_for_memory, get_embedding
from .embeddings import DEFAULT_DIMS, DEFAULT_PROVIDER, cosine_similarity, deserialize_vector, embed_text
from .ranking import CandidateScore, final_score, path_proximity


TOKEN_RE = re.compile(r"[a-zA-Z0-9_]+")


@dataclass
class RetrievalResult:
    memory_id: int
    title: str
    source_path: str | None
    score: float
    snippet: str
    breakdown: dict[str, float]
    features: dict[str, str]


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def _bounded(value: float, scale: float) -> float:
    if value <= 0:
        return 0.0
    return min(value / scale, 1.0)


def semantic_overlap_score(query: str, title: str, content: str) -> float:
    query_tokens = tokenize(query)
    if not query_tokens:
        return 0.0

    title_tokens = tokenize(title)
    content_tokens = tokenize(content)
    title_hits = sum(title_tokens.count(token) for token in query_tokens)
    content_hits = sum(content_tokens.count(token) for token in query_tokens)

    raw = 2.0 * title_hits + content_hits
    return _bounded(raw, max(2.0, float(len(query_tokens) * 3)))


def embedding_similarity(query: str, memory_id: int, db_path) -> float:
    row = get_embedding(memory_id, DEFAULT_PROVIDER, db_path=db_path)
    if row is None:
        return 0.0
    memory_vector = deserialize_vector(str(row["vector_json"]))
    query_vector = embed_text(title=query, content=query, dims=DEFAULT_DIMS)
    similarity = cosine_similarity(query_vector, memory_vector)
    return max(similarity, 0.0)


def recency_from_rank(rank_index: int) -> float:
    return 1.0 / (1.0 + math.log2(rank_index + 2))


def metadata_bonus(query: str, features: dict[str, str]) -> float:
    query_tokens = tokenize(query)
    if not query_tokens:
        return 0.0
    rel_path = features.get("rel_path", "").lower()
    folder = features.get("folder", "").lower()
    hits = sum(1 for token in query_tokens if token in rel_path or token in folder)
    return _bounded(float(hits), 2.0)


def build_snippet(query: str, content: str, width: int = 180) -> str:
    normalized = content.replace("\n", " ").strip()
    if not normalized:
        return ""
    query_tokens = tokenize(query)
    if not query_tokens:
        return normalized[:width]
    lower = normalized.lower()
    positions = [lower.find(token) for token in query_tokens if lower.find(token) != -1]
    if not positions:
        return normalized[:width]
    start = max(min(positions) - width // 4, 0)
    end = min(start + width, len(normalized))
    snippet = normalized[start:end]
    if start > 0:
        snippet = "..." + snippet
    if end < len(normalized):
        snippet += "..."
    return snippet


def query_memories(
    query: str,
    rows: list,
    db_path,
    current_project: str | None = None,
    limit: int = 10,
) -> list[RetrievalResult]:
    scored: list[RetrievalResult] = []
    for rank_index, row in enumerate(rows):
        features = feature_map_for_memory(int(row["id"]), db_path=db_path)
        lexical = semantic_overlap_score(query, str(row["title"]), str(row["content"]))
        vector = embedding_similarity(query, int(row["id"]), db_path=db_path)
        score = CandidateScore(
            semantic_similarity=(0.6 * lexical) + (0.4 * vector),
            recency_score=recency_from_rank(rank_index),
            use_count_score=0.0,
            project_proximity=path_proximity(row["source_path"], current_project),
            provenance_or_location_match=0.0,
            metadata_bonus=metadata_bonus(query, features),
        )
        has_explicit_match = lexical > 0 or vector > 0 or score.metadata_bonus > 0
        if not has_explicit_match:
            continue
        total = final_score(score)
        if total <= 0:
            continue
        scored.append(
            RetrievalResult(
                memory_id=int(row["id"]),
                title=str(row["title"]),
                source_path=row["source_path"],
                score=total,
                snippet=build_snippet(query, str(row["content"])),
                breakdown={
                    "lexical_similarity": lexical,
                    "embedding_similarity": vector,
                    "semantic_similarity": score.semantic_similarity,
                    "recency_score": score.recency_score,
                    "project_proximity": score.project_proximity,
                    "metadata_bonus": score.metadata_bonus,
                },
                features=features,
            )
        )

    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:limit]
