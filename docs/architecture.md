# Architecture

## Goal

Build an agent-memory system that uses the operating system as a source of retrieval signals without giving up control over the memory substrate.

The system should answer questions like:

- what have I been working on lately?
- which files are relevant to this topic?
- where did this file come from?
- which memories relate to this place or project?
- what context should an agent load before responding?

## Core Principle

Do not replace durable memory with Spotlight.

Use Spotlight as a high-value enrichment layer over a memory store we control.

## Why Hybrid Wins

### Durable memory store

We own:

- notes
- summaries
- conversation memories
- extracted entities
- graph links
- our own embeddings
- replayable ingestion history

That gives us stability and portability.

### Spotlight enrichment

macOS already knows things we would not want to recompute from scratch:

- file recency
- use count
- screenshot flags
- download provenance
- media acquisition metadata
- some semantic metadata such as text embeddings, aesthetic scores, and scene IDs

That gives us context and speed.

## System Components

### 1. Memory store

SQLite tables:

- `memories`
- `memory_sources`
- `memory_features`
- `retrieval_runs`

The store is durable and application-controlled.

### 2. Spotlight adapter

Shells out to:

- `mdfind`
- `mdls`
- `xattr`

This adapter only enriches candidates. It does not become the single source of truth.

### 3. Ranker

The ranker combines:

- semantic score
- recency score
- use-count score
- provenance match
- location match
- project-path proximity
- content-type prior

### 4. Ingestion layer

Starts from sources we control:

- Obsidian notes
- project READMEs
- logs
- session summaries
- curated memory entries

Then optionally attaches Spotlight features for files that exist on disk.

## Retrieval Flow

```mermaid
flowchart TD
    A[User query] --> B[Query parser]
    B --> C[Retrieve durable memory candidates]
    B --> D[Retrieve file candidates via Spotlight]
    C --> E[Attach stored features]
    D --> F[Attach Spotlight features]
    E --> G[Hybrid ranker]
    F --> G
    G --> H[Top ranked context pack]
    H --> I[Agent answer or next tool call]
```

## Verified Inputs We Can Trust More

- `kMDItemWhereFroms`
- `kMDItemLatitude`
- `kMDItemLongitude`
- `kMDItemIsScreenCapture`
- `kMDItemScreenCaptureType`
- `kMDItemScreenCaptureGlobalRect`
- `kMDItemUseCount`
- `kMDItemEmbeddingVersion`
- `_kMDItemPrimaryTextEmbedding`

## Inputs We Should Treat As Opportunistic

- `_kMDItemPhotoEmbedding`
- `kMDItemAestheticScore`
- `kMDItemPhotosSceneClassificationTypedIdentifiers`
- other private `_kMDItem*` fields

These may still be very useful, but the current machine-level verification says we should not architect the system around guaranteed availability.

