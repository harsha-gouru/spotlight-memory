# DISCLAIMER

## Status

`spotlight-memory` is a **personal research / hobby project**, published as-is under the MIT license for educational reference. It is:

- **Not production-grade software.** It has not been audited, hardened, or stability-tested across macOS versions.
- **Not officially distributed.** No PyPI package, no notarized binary. You install from source.
- **Not affiliated with Apple Inc., the macOS Spotlight team, `mediaanalysisd`, or any first-party Apple product.** Uses publicly documented `mdfind`/`mdls` APIs to read Spotlight metadata attributes.
- **Not affiliated with OpenClaw or any specific AI agent runtime.** The OpenClaw sidecar export is one example integration; the export format (Markdown) is generic.

## What it does (and what private metadata it reads)

`spotlight-memory` reads Spotlight metadata attributes from local files on your Mac to enrich a SQLite-backed agent memory store. Depending on which enrichment paths you enable, it may read:

- **`kMDItemWhereFroms`** — where a file was downloaded from (origin URL)
- **GPS metadata** on photos/videos (`kMDItemLatitude`, `kMDItemLongitude`)
- **Screenshot metadata** (`kMDItemIsScreenCapture`, `kMDItemScreenCaptureType`)
- **Use counts and recency** (`kMDItemUseCount`, `kMDItemLastUsedDate`)
- **Filesystem features** (path, folder, word count, MIME type)

Some attributes (e.g. `_kMDItemPrimaryTextEmbedding`, image embeddings, aesthetic scores, scene IDs) are populated by Apple's local `mediaanalysisd` service. **These are private APIs and not stable across macOS versions.** Treat them as best-effort signals, not foundations. The README and `docs/` explicitly note this and the code degrades gracefully if access is denied.

## Privacy

`spotlight-memory` runs **entirely on your Mac**. No telemetry, no analytics, no remote servers. Specifically:

- Memory store: local SQLite at the path you point it at (default `data/memory.db`)
- All reads use `mdfind` / `mdls` on your local filesystem
- Embeddings are computed locally (`hashed_v1` provider — pure Python, no network)
- Export targets are local files

What this project *does not* do:
- send any data to any external service
- write to system locations outside your home directory
- modify Spotlight indexes or other system state

What you should still be aware of:
- The memory database may end up containing snippets of file contents (titles, summaries, embeddings). Treat the SQLite file like any other personal data.
- Exported context packs are plain Markdown — if you share them, you're sharing whatever notes/snippets you ingested.

## Terms of Service & responsible use

- The private Apple metadata attributes (`_kMDItem*`) are not contractually exposed. Reading them is technically possible from any process the user runs, but Apple is under no obligation to keep them stable. Don't build production systems on them.
- If you ingest Obsidian vaults, journals, or any other personal corpus, the data ends up in the local SQLite store. Encrypt your disk; don't ship that DB anywhere accidentally.

## No warranty

Provided **"as is"**, with no warranty of any kind. See [LICENSE](LICENSE). The authors are not responsible for data loss, accidental memory store sharing, surprise changes in Apple's metadata APIs across macOS releases, or any other consequences arising from your use of this software.

## Related work

- [Apple File Metadata documentation](https://developer.apple.com/documentation/coreservices/file_metadata) — the public side
- Tools like `mdfind` and `mdls` (already on every Mac) — these are the public APIs `spotlight-memory` builds on

This project is mainly interesting as a demonstration that Spotlight already exposes much of the local context a personal AI agent wants — the work is in **structuring** and **ranking** it, not generating it.
