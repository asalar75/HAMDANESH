"""Pure helpers (stdlib only) for idempotency and retry; unit-testable without Django."""

import hashlib
import json
import uuid


def normalize_key(raw: str | None) -> str | None:
    """Return the canonical lowercase UUIDv4 string, or None if ``raw`` is not a valid UUIDv4."""
    if not raw:
        return None
    try:
        parsed = uuid.UUID(raw)
    except ValueError:
        return None
    if parsed.version != 4 or str(parsed) != raw.lower():
        return None
    return str(parsed)


def request_fingerprint(method: str, path: str, body: bytes, query: str = "") -> str:
    """SHA-256 over method, path, query string and the canonical JSON body (raw if not JSON)."""
    try:
        canonical = json.dumps(
            json.loads(body or b"null"), sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
    except ValueError:  # includes JSONDecodeError and UnicodeDecodeError
        canonical = body
    digest = hashlib.sha256()
    for part in (method.upper().encode(), path.encode(), query.encode(), canonical):
        digest.update(len(part).to_bytes(8, "big"))  # length-prefix: no ambiguity between parts
        digest.update(part)
    return digest.hexdigest()


def backoff_seconds(attempts: int, base: int, cap: int = 3600) -> int:
    """Exponential backoff: base * 2**(attempts-1), never above ``cap``."""
    return min(base * 2 ** max(attempts - 1, 0), cap)
