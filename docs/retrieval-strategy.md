# Retrieval Strategy

## Query Types

### 1. Semantic memory lookup

Example:

- "what did I learn about Spotlight embeddings?"

Primary signals:

- our own embedding similarity
- `_kMDItemPrimaryTextEmbedding` when available
- recency
- project path overlap

### 2. Provenance lookup

Example:

- "where did this file come from?"

Primary signals:

- `kMDItemWhereFroms`
- quarantine xattrs
- file path

### 3. Location-aware lookup

Example:

- "show memories related to Boulder photos"

Primary signals:

- `kMDItemLatitude`
- `kMDItemLongitude`
- named location
- related note or project entities

### 4. Recent work lookup

Example:

- "what was I working on this week?"

Primary signals:

- modification date
- last used date
- use count
- current project path

## Ranking Formula

Start simple:

```text
score =
  0.40 * semantic_similarity +
  0.20 * recency_score +
  0.15 * use_count_score +
  0.10 * project_proximity +
  0.10 * provenance_or_location_match +
  0.05 * metadata_bonus
```

`metadata_bonus` can include:

- screenshot match
- same acquisition device
- same download source
- same content type

## Retrieval Rule

Never let a private Spotlight field be required for a hit.

A file or memory should still rank if:

- our own embedding exists
- the textual content matches
- recency and usage signals are strong

## MVP

1. store durable memory rows in SQLite
2. optionally attach Spotlight metadata for source files
3. rank with recency, use count, provenance, and location
4. add our own embedding provider later

## Current Retrieval Command

The current prototype command is:

```bash
PYTHONPATH=src python3 -m spotlight_memory query-memories \
  --query "spotlight embeddings mediaanalysisd" \
  --limit 5
```

Current behavior:

- token overlap in title/body is combined with a local stored embedding score
- recency gives a small boost
- project-path proximity can be injected with `--current-project`
- path and folder matches add a small metadata bonus
- weak recency-only matches are filtered out

Current embedding layer:

- provider: `hashed_v1`
- dimensions: `256`
- generated locally and stored in SQLite

This is deliberately simple. It is a first retrieval layer over ingested notes, not the final hybrid ranker.

## OpenClaw Export Path

The current sidecar integration point for OpenClaw is:

```bash
PYTHONPATH=src python3 -m spotlight_memory export-openclaw \
  --query "spotlight embeddings mediaanalysisd" \
  --output-path exports/openclaw/spotlight-memory.md
```

This writes a Markdown context pack that:

- keeps the top ranked memories together
- preserves source paths and score hints
- gives OpenClaw something indexable through `memorySearch.extraPaths`

This is the preferred short-term bridge because OpenClaw's memory source of truth stays in Markdown while `spotlight-memory` stays free to evolve its own ranking logic.
