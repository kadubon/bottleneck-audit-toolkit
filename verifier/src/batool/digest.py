import hashlib
import json
from typing import Iterable

CANONICALIZATION = "KEYSORT_UTF8"


def canonical_json_bytes(obj: object) -> bytes:
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return text.encode("utf-8")


def compute_input_digest(events: Iterable[dict]) -> dict:
    parts = []
    for event in events:
        parts.append(canonical_json_bytes(event))
    joined = b"\n".join(parts)
    digest = hashlib.sha256(joined).hexdigest()
    return {
        "alg": "sha256",
        "canonicalization": CANONICALIZATION,
        "value": digest,
    }
