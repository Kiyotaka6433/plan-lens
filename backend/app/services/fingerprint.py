from __future__ import annotations
import re
import hashlib
from typing import Tuple

def normalize_sql_fingerprint(sql: str) -> Tuple[str, str]:
    """Strips constants from raw SQL and returns (normalized_sql, sha256_hash)."""
    if not sql:
        return "UNKNOWN_QUERY", "0000000000000000"

    # Replace numeric values with placeholders
    normalized = re.sub(r'\b\d+\b', '?', sql)
    # Replace single-quoted string literals
    normalized = re.sub(r"'[^']*'", '?', normalized)
    # Normalize whitespace
    normalized = re.sub(r'\s+', ' ', normalized).strip()

    fingerprint_hash = hashlib.sha256(normalized.encode('utf-8')).hexdigest()[:16]
    return normalized, fingerprint_hash
