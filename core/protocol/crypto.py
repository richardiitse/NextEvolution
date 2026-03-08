"""
Cryptographic utilities for NextEvolution asset identification.

Provides deterministic asset ID computation using SHA-256 hashing.
"""

import hashlib
import json
from typing import Dict, Any


def compute_asset_id(content: Dict[str, Any]) -> str:
    """
    Compute a deterministic asset ID from content dictionary.

    Args:
        content: Dictionary containing asset data

    Returns:
        SHA-256 hash encoded as hexadecimal string (first 16 characters)

    Example:
        >>> gene_data = {"type": "Gene", "category": "repair", "summary": "Fix bug"}
        >>> asset_id = compute_asset_id(gene_data)
        >>> len(asset_id)
        16
    """
    # Normalize the content for consistent hashing
    normalized = json.dumps(content, sort_keys=True, separators=(',', ':'))

    # Compute SHA-256 hash
    hash_obj = hashlib.sha256(normalized.encode('utf-8'))

    # Return first 16 characters of hex digest (64 bits of entropy)
    return hash_obj.hexdigest()[:16]
