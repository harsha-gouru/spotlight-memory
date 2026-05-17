# OpenClaw Integration (worked example)

> **Note:** OpenClaw is one specific agent runtime used here as a worked example. The same sidecar pattern — export markdown context, point the agent at a directory — works with any runtime that supports loading external context (Cursor `.cursorrules`, Claude Code memory files, Continue context providers, etc.). Read this for the *pattern*; adapt to your runtime.

This document answers a specific question:

How should `spotlight-memory` fit into OpenClaw?

Short answer:

- do **not** replace OpenClaw's memory system
- do use `spotlight-memory` as a local retrieval and enrichment sidecar
- keep OpenClaw's memory source of truth in Markdown files inside its workspace

## What OpenClaw Already Does

OpenClaw already has a real memory stack:

- workspace memory files:
  - `MEMORY.md`
  - `memory/YYYY-MM-DD.md`
- semantic memory tools:
  - `memory_search`
  - `memory_get`
- memory plugin slot:
  - default: `memory-core`
  - optional: `memory-lancedb`
- search backends:
  - builtin SQLite-backed manager
  - optional `qmd` backend for local-first BM25 + vectors + reranking

That means OpenClaw does **not** need `spotlight-memory` to become a memory system from scratch. It already has one.

## Recommended Integration Model

Use a three-layer model:

1. `OpenClaw workspace memory`
   This remains the durable, agent-authored source of truth.

2. `spotlight-memory`
   This becomes the sidecar that:
   - ingests notes and local files we care about
   - enriches them with Spotlight metadata when available
   - computes our own fallback embeddings
   - ranks candidate context

3. `OpenClaw memory search`
   This consumes either:
   - exported Markdown summaries from `spotlight-memory`
   - extra project paths we choose to expose

This is the cleanest setup because it works with OpenClaw instead of against it.

## What Not To Do

Do not make private Apple metadata the only memory backend.

Reasons:

- OpenClaw expects Markdown memory files and tools around them
- private Spotlight fields are not stable enough to be the source of truth
- coverage is uneven across file types and machines
- some of our strongest signals are metadata enrichments, not standalone memories

## Setup Paths

### Path 1: Lowest friction

Use OpenClaw as-is, and let it index additional paths.

Good when:

- you want something working quickly
- you mostly want OpenClaw to search your project notes and generated summaries

Config shape:

```json5
{
  plugins: {
    slots: {
      memory: "memory-core",
    },
  },
  agents: {
    defaults: {
      workspace: "~/.openclaw/workspace",
      memorySearch: {
        enabled: true,
        provider: "local",
        extraPaths: [
          "~/Obsidian/MyVault/Notes",
          "~/spotlight-memory/docs"
        ],
      },
    },
  },
  memory: {
    backend: "builtin",
  },
}
```

What this gives you:

- OpenClaw keeps using its own memory files
- OpenClaw can also search related notes/docs outside the workspace
- no custom plugin work is required

Current limitation:

- OpenClaw will not read `spotlight-memory`'s SQLite database directly
- it will only see files you expose as paths

### Path 2: Better practical architecture

Export `spotlight-memory` retrieval results into Markdown files that OpenClaw can index.

Good when:

- you want OpenClaw to benefit from Spotlight-enriched ranking
- you still want OpenClaw's memory tools to stay simple and native

Recommended export target:

- `<openclaw-workspace>/memory/imported/spotlight-memory.md`
- or a directory like:
  - `~/spotlight-memory/exports/openclaw/`

Current command:

```bash
PYTHONPATH=src python3 -m spotlight_memory export-openclaw \
  --query "spotlight embeddings mediaanalysisd" \
  --output-path ~/spotlight-memory/exports/openclaw/spotlight-memory.md
```

Then point `memorySearch.extraPaths` at that directory.

This is the best near-term path because:

- `spotlight-memory` can stay experimental
- OpenClaw stays compatible with its own tooling
- exported summaries are inspectable and git-friendly

### Path 3: True plugin integration

Build a dedicated OpenClaw memory plugin or tool bridge.

Good when:

- we want OpenClaw to call `spotlight-memory` directly at runtime
- we want query-time retrieval from SQLite + Spotlight-enriched ranking

That would likely mean one of:

- a new OpenClaw plugin that exposes a tool like `spotlight_memory_search`
- a context engine that injects retrieved context before the model turn
- a deeper memory plugin replacement

This is the most powerful path, but not the first one I would ship.

## My Recommendation

Use this sequence:

1. keep OpenClaw memory on `memory-core`
2. enable `memorySearch`
3. add your note/project paths through `extraPaths`
4. export `spotlight-memory` summaries into Markdown
5. only later build a custom plugin bridge

That gives you fast progress without committing early to a fragile plugin contract.

## Choosing The Backend

### Builtin backend

Use this first.

```json5
{
  memory: {
    backend: "builtin",
  },
}
```

Why:

- simplest setup
- works with existing OpenClaw memory tools
- enough for initial experimentation

### QMD backend

Use this when you want stronger local recall and do not mind a heavier setup.

```json5
{
  memory: {
    backend: "qmd",
    qmd: {
      includeDefaultMemory: true,
      paths: [
        {
          name: "spotlight-memory",
          path: "~/spotlight-memory/docs",
          pattern: "**/*.md"
        }
      ]
    }
  }
}
```

Why:

- local-first retrieval
- BM25 + vector + rerank pipeline
- better fit if you want OpenClaw itself to do heavier search

Tradeoff:

- more dependencies
- more moving parts
- first run can be slower

## Where `spotlight-memory` Helps Most

OpenClaw is already good at:

- durable workspace memory
- agent-facing memory tools
- indexing Markdown memory files

`spotlight-memory` is useful where OpenClaw is intentionally generic:

- blending recency with semantic similarity
- ranking by provenance and local file context
- using Spotlight metadata like:
  - download origin
  - GPS/location
  - screenshot signals
  - use count
  - Apple-generated embeddings where verified
- combining app-owned memory with machine-native context

## Current Honest State

Today, the clean integration path is:

- OpenClaw indexes files
- `spotlight-memory` ranks and prepares better context
- exported Markdown acts as the shared interface

We do **not** yet have:

- a direct OpenClaw plugin for `spotlight-memory`
- a direct bridge from OpenClaw into the `spotlight-memory` SQLite store

Those are the next logical build steps.
