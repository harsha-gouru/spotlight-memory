from __future__ import annotations

import plistlib
import subprocess
from pathlib import Path
from typing import Any

from .models import SpotlightFeatures


def _run(args: list[str]) -> str:
    result = subprocess.run(args, check=True, capture_output=True, text=True)
    return result.stdout


def mdfind(query: str, onlyin: str | None = None, count: bool = False) -> str:
    args = ["/usr/bin/mdfind"]
    if count:
        args.append("-count")
    if onlyin:
        args.extend(["-onlyin", onlyin])
    args.append(query)
    return _run(args).strip()


def mdls(path: str, names: list[str] | None = None) -> dict[str, Any]:
    args = ["/usr/bin/mdls", "-plist", "-"]
    if names:
        for name in names:
            args.extend(["-name", name])
    args.append(path)
    output = subprocess.run(args, check=True, capture_output=True).stdout
    return plistlib.loads(output)


def xattrs(path: str) -> str:
    return _run(["/usr/bin/xattr", "-l", path]).strip()


def extract_features(path: str) -> SpotlightFeatures:
    keys = [
        "kMDItemWhereFroms",
        "kMDItemUseCount",
        "kMDItemLatitude",
        "kMDItemLongitude",
        "kMDItemIsScreenCapture",
        "kMDItemEmbeddingVersion",
        "_kMDItemPrimaryTextEmbedding",
    ]
    try:
        raw = mdls(path, keys)
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.decode(errors="ignore") if exc.stderr else ""
        raw = {"_error": stderr.strip() or "mdls failed"}
    where_froms = raw.get("kMDItemWhereFroms") or []
    use_count = raw.get("kMDItemUseCount")
    latitude = raw.get("kMDItemLatitude")
    longitude = raw.get("kMDItemLongitude")
    is_screencapture = raw.get("kMDItemIsScreenCapture")
    embedding_version = raw.get("kMDItemEmbeddingVersion")
    return SpotlightFeatures(
        path=path,
        raw=raw,
        where_froms=list(where_froms),
        use_count=use_count,
        latitude=latitude,
        longitude=longitude,
        is_screencapture=is_screencapture,
        text_embedding_version=embedding_version,
    )


def encode_feature_map(features: SpotlightFeatures) -> dict[str, str]:
    encoded: dict[str, str] = {}
    if "_error" in features.raw:
        encoded["spotlight_error"] = str(features.raw["_error"])
    if features.where_froms:
        encoded["where_froms"] = " | ".join(features.where_froms)
    if features.use_count is not None:
        encoded["use_count"] = str(features.use_count)
    if features.latitude is not None:
        encoded["latitude"] = str(features.latitude)
    if features.longitude is not None:
        encoded["longitude"] = str(features.longitude)
    if features.is_screencapture is not None:
        encoded["is_screencapture"] = str(bool(features.is_screencapture))
    if features.text_embedding_version is not None:
        encoded["text_embedding_version"] = str(features.text_embedding_version)
    return encoded
