from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from .db import upsert_embedding, upsert_feature, upsert_memory
from .embeddings import DEFAULT_DIMS, DEFAULT_PROVIDER, embed_text, serialize_vector
from .spotlight import encode_feature_map, extract_features


H1_PATTERN = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)


@dataclass
class IngestResult:
    imported: int = 0
    updated: int = 0
    errors: int = 0
    scanned: int = 0


def derive_title(path: Path, content: str) -> str:
    match = H1_PATTERN.search(content)
    if match:
        return match.group(1).strip()
    return path.stem


def content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def iter_markdown_files(vault_path: Path, include_substring: str | None = None) -> list[Path]:
    files = sorted(vault_path.rglob("*.md"))
    if include_substring:
        files = [path for path in files if include_substring in str(path)]
    return files


def ingest_obsidian(
    vault_path: Path,
    db_path: Path,
    limit: int | None = None,
    include_substring: str | None = None,
) -> IngestResult:
    result = IngestResult()
    files = iter_markdown_files(vault_path, include_substring=include_substring)
    if limit is not None:
        files = files[:limit]

    for path in files:
        result.scanned += 1
        try:
            content = path.read_text(encoding="utf-8")
            title = derive_title(path, content)
            digest = content_hash(content)
            memory_id, created = upsert_memory(
                title=title,
                content=content,
                source_path=str(path),
                source_type="obsidian_note",
                source_hash=digest,
                db_path=db_path,
            )

            vector = embed_text(title=title, content=content, dims=DEFAULT_DIMS)
            upsert_embedding(
                memory_id=memory_id,
                provider=DEFAULT_PROVIDER,
                dims=DEFAULT_DIMS,
                vector_json=serialize_vector(vector),
                db_path=db_path,
            )

            # Stable note-local features.
            upsert_feature(memory_id, "rel_path", str(path.relative_to(vault_path)), db_path=db_path)
            upsert_feature(memory_id, "folder", path.parent.name, db_path=db_path)
            upsert_feature(memory_id, "word_count", str(len(content.split())), db_path=db_path)

            # Spotlight enrichment is best effort.
            features = extract_features(str(path))
            encoded = encode_feature_map(features)
            for key, value in encoded.items():
                upsert_feature(memory_id, key, value, db_path=db_path)
            if "_error" in features.raw:
                upsert_feature(memory_id, "spotlight_error", str(features.raw["_error"]), db_path=db_path)

            if created:
                result.imported += 1
            else:
                result.updated += 1
        except Exception:
            result.errors += 1

    return result
