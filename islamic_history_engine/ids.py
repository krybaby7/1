from __future__ import annotations

import hashlib
import re


def stable_id(namespace: str, *parts: object, length: int = 16) -> str:
    if not namespace or not re.fullmatch(r"[a-z][a-z0-9_-]*", namespace):
        raise ValueError("namespace must start with a lowercase letter and contain only lowercase letters, digits, '_' or '-'")
    joined = "\u241f".join(str(part).strip().lower() for part in parts)
    digest = hashlib.sha1(joined.encode("utf-8")).hexdigest()[:length]
    return f"{namespace}:{digest}"
