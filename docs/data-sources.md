# Data Sources

## Tier 1: Durable and app-controlled

These should be the backbone of the system:

- Obsidian notes
- hand-written project memories
- session summaries
- agent traces we choose to persist
- extracted entities and graph edges
- our own embeddings

## Tier 2: Stable macOS metadata

These are strong enrichment signals:

- `kMDItemWhereFroms`
- `kMDItemDownloadedDate`
- `kMDItemUseCount`
- `kMDItemLastUsedDate`
- `kMDItemContentCreationDate`
- `kMDItemContentModificationDate`
- `kMDItemLatitude`
- `kMDItemLongitude`
- `kMDItemAcquisitionMake`
- `kMDItemAcquisitionModel`
- `kMDItemLensModel`
- `kMDItemIsScreenCapture`
- `kMDItemScreenCaptureType`
- `kMDItemScreenCaptureGlobalRect`

## Tier 3: Useful but unstable/private

These should be treated as bonus features:

- `_kMDItemPrimaryTextEmbedding`
- `_kMDItemPhotoEmbedding`
- `kMDItemAestheticScore`
- `kMDItemPhotosSceneClassificationTypedIdentifiers`
- `kMDItemContentRating`
- `kMDItemKeyphraseVersion`

## What This Means In Practice

- store Tier 1 in SQLite as canonical memory
- ingest Tier 2 whenever a file path is known
- use Tier 3 only when present
- always degrade gracefully when a field is missing

