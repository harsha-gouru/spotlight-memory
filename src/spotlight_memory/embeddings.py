from __future__ import annotations

import hashlib
import json
import math
import re


DEFAULT_PROVIDER = "hashed_v1"
DEFAULT_DIMS = 256
TOKEN_RE = re.compile(r"[a-zA-Z0-9_]+")


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def _stable_index(token: str, dims: int) -> tuple[int, int]:
    digest = hashlib.sha256(token.encode("utf-8")).digest()
    index = int.from_bytes(digest[:4], "big") % dims
    sign = 1 if digest[4] % 2 == 0 else -1
    return index, sign


def _features(title: str, content: str) -> list[tuple[str, float]]:
    title_tokens = tokenize(title)
    body_tokens = tokenize(content)

    weighted: list[tuple[str, float]] = []
    for token in title_tokens:
        weighted.append((f"title:{token}", 2.0))
    for token in body_tokens:
        weighted.append((f"body:{token}", 1.0))

    for a, b in zip(body_tokens, body_tokens[1:]):
        weighted.append((f"bigram:{a}_{b}", 0.5))
    return weighted


def embed_text(title: str, content: str, dims: int = DEFAULT_DIMS) -> list[float]:
    vector = [0.0] * dims
    for feature, weight in _features(title, content):
        index, sign = _stable_index(feature, dims)
        vector[index] += sign * weight

    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


def serialize_vector(vector: list[float]) -> str:
    return json.dumps([round(value, 6) for value in vector])


def deserialize_vector(vector_json: str) -> list[float]:
    return [float(value) for value in json.loads(vector_json)]
