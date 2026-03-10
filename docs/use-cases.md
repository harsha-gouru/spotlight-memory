# Use Cases

## 1. Recent Work Memory

Question:

- what was I working on this week?

Signals:

- `kMDItemContentModificationDate`
- `kMDItemLastUsedDate`
- `kMDItemUseCount`
- project path overlap
- stored summaries in SQLite

Why this matters:

- an agent can load the right project context before answering

## 2. Provenance Memory

Question:

- where did this file come from?
- what site did I get this from?

Signals:

- `kMDItemWhereFroms`
- quarantine xattrs
- our own memory rows referencing the same file

Why this matters:

- useful for debugging, security, and tracing external artifacts

## 3. Location-Aware Memory

Question:

- which memories relate to this trip, location, or photo set?

Signals:

- `kMDItemLatitude`
- `kMDItemLongitude`
- acquisition metadata
- linked notes and entities

Why this matters:

- lets agents connect media, events, and notes without manual tagging

## 4. Screenshot Memory

Question:

- what UI was I looking at when I worked on this feature?

Signals:

- `kMDItemIsScreenCapture`
- `kMDItemScreenCaptureType`
- `kMDItemScreenCaptureGlobalRect`
- recency
- nearby project files

Why this matters:

- screenshots often capture transient context that never made it into notes

## 5. Text-Semantic Retrieval

Question:

- find files similar to this note or log

Signals:

- our own embeddings
- `_kMDItemPrimaryTextEmbedding` when available
- path and project proximity

Why this matters:

- this is the strongest current semantic path verified on the machine

## 6. Agent Prefetch

Question:

- what context should the agent load before it replies?

Signals:

- recent memories from SQLite
- recent files from Spotlight
- provenance and screenshot boosts
- current project proximity

Why this matters:

- makes agents feel like they know the machine, not just the prompt

## 7. Obsidian-As-Backbone Memory

Question:

- what do my existing project notes already say about this topic?

Signals:

- ingested note content from the vault
- stored relative path and folder
- Spotlight enrichment when available
- our own embeddings later

Why this matters:

- gives the system a durable, user-owned memory backbone before any fancy private metadata shows up
