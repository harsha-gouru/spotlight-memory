# spotlight-memory

`spotlight-memory` is a hybrid local memory system for AI agents.

The core idea is simple:

- keep durable memory in a store we control
- enrich retrieval with macOS-native metadata that already exists locally
- use Spotlight signals as ranking features, not as the only source of truth

This project exists because the reverse-engineering work around Spotlight and `mediaanalysisd` showed that macOS already exposes useful local context:

- download provenance via `kMDItemWhereFroms`
- GPS metadata for media
- screenshot geometry and screenshot detection
- use counts and recency
- text embeddings on some local files
- aesthetic scores and scene IDs on some images

What we do **not** assume:

- that private metadata is stable forever
- that every file has embeddings
- that image embeddings are broadly available on every machine

## Design

This repo treats memory as a hybrid system:

1. `SQLite memory store`
   Durable notes, events, summaries, tags, relationships, and our own embeddings.

2. `Spotlight enrichment layer`
   Fast local metadata lookup and search over files the user already has.

3. `Hybrid ranker`
   Combines semantic similarity, recency, usage count, provenance, location, and project proximity.

## Repo Layout

- `docs/architecture.md`
  System design and why the hybrid approach is the right tradeoff.
- `docs/data-sources.md`
  What we can safely use from Spotlight and what is unstable.
- `docs/retrieval-strategy.md`
  Ranking strategy and retrieval flow.
- `docs/use-cases.md`
  Concrete ways agents can use hybrid memory and Spotlight signals.
- `docs/openclaw-integration.md`
  Example sidecar pattern for plugging `spotlight-memory` into an agent runtime via markdown export. OpenClaw is the runtime used as the worked example; the same pattern applies to any agent that can load external markdown context (Cursor, Claude Code via memory files, Continue, etc.).
- `src/spotlight_memory/`
  Minimal Python scaffold for the local prototype.

## Why This Matters

Most agent-memory systems only look at app-owned notes, vector DBs, or markdown stores.

That misses a lot of useful machine context:

- what files were used recently
- what screenshots were captured
- where a file came from
- where a photo was taken
- which local files already have semantic metadata

This repo aims to make those signals usable without depending on them as the single memory backend.

## Initial Verified Inputs

These were already verified locally before this repo was created:

- `kMDItemWhereFroms` works and is queryable through Spotlight
- GPS photo metadata works and is queryable through Spotlight
- screenshot metadata and `kMDItemUseCount` work
- text embeddings exist on some files through `_kMDItemPrimaryTextEmbedding`
- `mediaanalysisd` is a real subsystem worth treating as background enrichment infrastructure

The strongest caution:

- broad image-embedding availability did **not** hold cleanly in the latest local verification pass, so image embeddings are currently an optional enrichment path, not a foundation assumption

## Quick Start

```bash
PYTHONPATH=src python3 -m spotlight_memory init-db
PYTHONPATH=src python3 -m spotlight_memory add-memory \
  --title "Reverse engineered Spotlight text embeddings" \
  --content "Verified _kMDItemPrimaryTextEmbedding on local text files; image embeddings still uncertain."
PYTHONPATH=src python3 -m spotlight_memory enrich-file --path "~/Obsidian/MyVault/Notes/example.md"
PYTHONPATH=src python3 -m spotlight_memory ingest-obsidian \
  --vault-path "~/Obsidian/MyVault" \
  --include-substring "/Notes/" \
  --limit 10
PYTHONPATH=src python3 -m spotlight_memory embed-memories
PYTHONPATH=src python3 -m spotlight_memory query-memories \
  --query "spotlight embeddings mediaanalysisd" \
  --limit 5
PYTHONPATH=src python3 -m spotlight_memory export-openclaw \
  --query "spotlight embeddings mediaanalysisd" \
  --output-path exports/openclaw/spotlight-memory.md
PYTHONPATH=src python3 -m spotlight_memory show-memory --memory-id 2
```

## Current Commands

- `init-db`
- `add-memory`
- `list-memories`
- `show-memory`
- `enrich-file`
- `ingest-obsidian`
- `embed-memories`
- `query-memories`
- `export-openclaw`
- `rank-demo`

## Current Caveat

When Spotlight metadata access is denied by the execution environment, ingestion still succeeds and stores the durable note plus stable local features such as relative path, folder, and word count. The Spotlight enrichment fields are best-effort and currently degrade to a stored `spotlight_error` feature instead of failing the import.

## Current Embeddings

The repo now ships a dependency-free local embedding baseline:

- provider: `hashed_v1`
- dimensions: `256`
- storage: SQLite `memory_embeddings` table

This is a controlled local vector layer, not a substitute for a stronger semantic model. It is mainly there so retrieval is not limited to raw token overlap and so the system has a clean embedding interface we control.

## Sidecar Export (worked example: OpenClaw)

The intended near-term integration pattern is file-based, so it works with any agent runtime that can load external markdown context. We use OpenClaw as the worked example below; the same approach works for Cursor, Claude Code (via memory files), Continue, or anything else that indexes a directory.

- the agent runtime keeps its native memory model
- `spotlight-memory` exports a Markdown context pack
- the agent runtime indexes that file through whatever "extra paths" config it has

Example (OpenClaw config shown; for other runtimes substitute the equivalent option):

```bash
PYTHONPATH=src python3 -m spotlight_memory export-openclaw \
  --query "what was I working on in spotlight?" \
  --output-path ~/spotlight-memory/exports/agent/spotlight-memory.md
```

```json5
// OpenClaw config — replace with your runtime's equivalent
{
  agents: {
    defaults: {
      memorySearch: {
        extraPaths: [
          "~/spotlight-memory/exports/agent"
        ]
      }
    }
  }
}
```

For Claude Code, you would write the export into your project's `CLAUDE.md` or a referenced memory file. For Cursor, into `.cursorrules`. The Markdown the exporter produces is plain — no runtime-specific syntax.

## Next Build Steps

1. replace or augment `hashed_v1` with a stronger embedding provider
2. ingest project journals and session logs beyond a single folder
3. merge Spotlight enrichment more deeply into ranking
4. add memory graph edges for projects, people, files, and locations
