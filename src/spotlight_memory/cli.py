from __future__ import annotations

import argparse
import json
from pathlib import Path

from .db import (
    DEFAULT_DB_PATH,
    add_memory,
    fetch_all_memories,
    get_memory,
    init_db,
    list_features,
    list_memories,
    upsert_embedding,
    upsert_feature,
)
from .embeddings import DEFAULT_DIMS, DEFAULT_PROVIDER, embed_text, serialize_vector
from .exporters import DEFAULT_OPENCLAW_EXPORT_PATH, export_openclaw_markdown
from .ingest import ingest_obsidian
from .ranking import CandidateScore, final_score, path_proximity
from .retrieval import query_memories
from .spotlight import encode_feature_map, extract_features


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="spotlight-memory")
    sub = parser.add_subparsers(dest="command", required=True)

    init_cmd = sub.add_parser("init-db", help="Create the local SQLite memory database")
    init_cmd.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)

    add_cmd = sub.add_parser("add-memory", help="Insert a durable memory row")
    add_cmd.add_argument("--title", required=True)
    add_cmd.add_argument("--content", required=True)
    add_cmd.add_argument("--source-path")
    add_cmd.add_argument("--source-type", default="manual")
    add_cmd.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)

    list_cmd = sub.add_parser("list-memories", help="List recent memory rows")
    list_cmd.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    list_cmd.add_argument("--limit", type=int, default=20)

    show_cmd = sub.add_parser("show-memory", help="Show one memory row and its stored features")
    show_cmd.add_argument("--memory-id", type=int, required=True)
    show_cmd.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)

    enrich_cmd = sub.add_parser("enrich-file", help="Inspect Spotlight metadata for a file")
    enrich_cmd.add_argument("--path", required=True)
    enrich_cmd.add_argument("--memory-id", type=int)
    enrich_cmd.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)

    ingest_cmd = sub.add_parser("ingest-obsidian", help="Ingest markdown notes from an Obsidian vault")
    ingest_cmd.add_argument("--vault-path", type=Path, required=True)
    ingest_cmd.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    ingest_cmd.add_argument("--limit", type=int)
    ingest_cmd.add_argument("--include-substring")

    embed_cmd = sub.add_parser("embed-memories", help="Generate local embeddings for stored memories")
    embed_cmd.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    embed_cmd.add_argument("--limit", type=int)

    query_cmd = sub.add_parser("query-memories", help="Retrieve stored memories for a query")
    query_cmd.add_argument("--query", required=True)
    query_cmd.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    query_cmd.add_argument("--current-project")
    query_cmd.add_argument("--limit", type=int, default=5)

    export_cmd = sub.add_parser(
        "export-openclaw",
        help="Write a Markdown context pack that OpenClaw can index via memorySearch.extraPaths",
    )
    export_cmd.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    export_cmd.add_argument("--output-path", type=Path, default=DEFAULT_OPENCLAW_EXPORT_PATH)
    export_cmd.add_argument("--query")
    export_cmd.add_argument("--current-project")
    export_cmd.add_argument("--limit", type=int, default=8)
    export_cmd.add_argument("--excerpt-chars", type=int, default=900)

    rank_cmd = sub.add_parser("rank-demo", help="Run a demo score composition")
    rank_cmd.add_argument("--candidate-path")
    rank_cmd.add_argument("--current-project")
    rank_cmd.add_argument("--semantic", type=float, default=0.0)
    rank_cmd.add_argument("--recency", type=float, default=0.0)
    rank_cmd.add_argument("--use-count", type=float, default=0.0)
    rank_cmd.add_argument("--provloc", type=float, default=0.0)
    rank_cmd.add_argument("--bonus", type=float, default=0.0)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "init-db":
        init_db(args.db)
        print(f"initialized {args.db}")
        return 0

    if args.command == "add-memory":
        memory_id = add_memory(
            title=args.title,
            content=args.content,
            source_path=args.source_path,
            source_type=args.source_type,
            source_hash=None,
            db_path=args.db,
        )
        print(memory_id)
        return 0

    if args.command == "list-memories":
        rows = list_memories(args.db, limit=args.limit)
        print(json.dumps([dict(row) for row in rows], indent=2))
        return 0

    if args.command == "show-memory":
        row = get_memory(args.memory_id, db_path=args.db)
        features = list_features(args.memory_id, db_path=args.db)
        print(
            json.dumps(
                {
                    "memory": dict(row) if row else None,
                    "features": [dict(feature) for feature in features],
                },
                indent=2,
            )
        )
        return 0

    if args.command == "enrich-file":
        features = extract_features(args.path)
        encoded = encode_feature_map(features)
        if args.memory_id is not None:
            for key, value in encoded.items():
                upsert_feature(args.memory_id, key, value, db_path=args.db)
        print(json.dumps({"path": features.path, "features": encoded}, indent=2))
        return 0

    if args.command == "ingest-obsidian":
        result = ingest_obsidian(
            vault_path=args.vault_path,
            db_path=args.db,
            limit=args.limit,
            include_substring=args.include_substring,
        )
        print(
            json.dumps(
                {
                    "scanned": result.scanned,
                    "imported": result.imported,
                    "updated": result.updated,
                    "errors": result.errors,
                },
                indent=2,
            )
        )
        return 0

    if args.command == "embed-memories":
        rows = fetch_all_memories(db_path=args.db)
        if args.limit is not None:
            rows = rows[: args.limit]
        count = 0
        for row in rows:
            vector = embed_text(title=str(row["title"]), content=str(row["content"]), dims=DEFAULT_DIMS)
            upsert_embedding(
                memory_id=int(row["id"]),
                provider=DEFAULT_PROVIDER,
                dims=DEFAULT_DIMS,
                vector_json=serialize_vector(vector),
                db_path=args.db,
            )
            count += 1
        print(json.dumps({"embedded": count, "provider": DEFAULT_PROVIDER, "dims": DEFAULT_DIMS}, indent=2))
        return 0

    if args.command == "query-memories":
        rows = fetch_all_memories(db_path=args.db)
        results = query_memories(
            query=args.query,
            rows=rows,
            db_path=args.db,
            current_project=args.current_project,
            limit=args.limit,
        )
        print(
            json.dumps(
                [
                    {
                        "memory_id": result.memory_id,
                        "title": result.title,
                        "source_path": result.source_path,
                        "score": round(result.score, 4),
                        "snippet": result.snippet,
                        "breakdown": result.breakdown,
                    }
                    for result in results
                ],
                indent=2,
            )
        )
        return 0

    if args.command == "export-openclaw":
        result = export_openclaw_markdown(
            db_path=args.db,
            output_path=args.output_path,
            query=args.query,
            current_project=args.current_project,
            limit=args.limit,
            excerpt_chars=args.excerpt_chars,
        )
        print(
            json.dumps(
                {
                    "output_path": str(result.output_path),
                    "exported": result.exported_count,
                    "mode": result.mode,
                },
                indent=2,
            )
        )
        return 0

    if args.command == "rank-demo":
        score = CandidateScore(
            semantic_similarity=args.semantic,
            recency_score=args.recency,
            use_count_score=args.use_count,
            project_proximity=path_proximity(args.candidate_path, args.current_project),
            provenance_or_location_match=args.provloc,
            metadata_bonus=args.bonus,
        )
        print(json.dumps({"score": final_score(score)}, indent=2))
        return 0

    parser.error("unknown command")
    return 1
