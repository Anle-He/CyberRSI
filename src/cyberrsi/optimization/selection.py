"""Select the highest-scoring validated revision."""

from __future__ import annotations

import hashlib
from typing import Any


def select_candidate(
    *,
    candidate_pool: list[Any],
    aggregate_scores: list[Any],
    seed_candidate: str,
    validation_failure_hashes: set[str] | list[str],
    candidate_key: str | None = None,
) -> dict[str, Any]:
    """Select the highest-scoring non-seed candidate with successful validation."""
    failed = set(validation_failure_hashes)
    eligible: list[tuple[float, str, int, str]] = []
    rows: list[dict[str, Any]] = []
    for index, entry in enumerate(candidate_pool):
        if not isinstance(entry, dict):
            continue
        text = (
            entry.get(candidate_key)
            if candidate_key
            else entry.get("current_candidate")
        )
        if not isinstance(text, str):
            continue
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        is_seed = text == seed_candidate
        validation_failed = digest in failed
        try:
            score = float(aggregate_scores[index])
        except (IndexError, TypeError, ValueError):
            score = float("-inf")
        accepted = not is_seed and not validation_failed
        rows.append(
            {
                "candidate_index": index,
                "candidate_sha256": digest,
                "is_seed": is_seed,
                "validation_failed": validation_failed,
                "val_aggregate_score": score,
                "eligible": accepted,
            }
        )
        if accepted:
            eligible.append((score, text, index, digest))
    best = max(eligible, key=lambda item: item[0]) if eligible else None
    return {
        "rows": rows,
        "selected_candidate": best[1] if best else None,
        "selected_candidate_index": best[2] if best else None,
        "selected_candidate_score": best[0] if best else None,
        "selected_candidate_sha256": best[3] if best else None,
        "generated_nonseed_candidates": len(eligible),
    }
