from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class CandidateScore:
    semantic_similarity: float = 0.0
    recency_score: float = 0.0
    use_count_score: float = 0.0
    project_proximity: float = 0.0
    provenance_or_location_match: float = 0.0
    metadata_bonus: float = 0.0


def path_proximity(candidate_path: str | None, current_project: str | None) -> float:
    if not candidate_path or not current_project:
        return 0.0
    try:
        candidate = Path(candidate_path).resolve()
        project = Path(current_project).resolve()
    except OSError:
        return 0.0
    return 1.0 if project in candidate.parents or candidate == project else 0.0


def final_score(score: CandidateScore) -> float:
    return (
        0.40 * score.semantic_similarity
        + 0.20 * score.recency_score
        + 0.15 * score.use_count_score
        + 0.10 * score.project_proximity
        + 0.10 * score.provenance_or_location_match
        + 0.05 * score.metadata_bonus
    )
