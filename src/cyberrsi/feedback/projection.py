"""Project only the evaluator fields used by the reflection method."""

from __future__ import annotations

from typing import Any

from ..contracts import ProjectedFeedback


def project_feedback(feedback: dict[str, Any]) -> ProjectedFeedback:
    """Preserve formal scores and expose process milestones as progress cues."""
    fields = (
        "task_id",
        "score",
        "score_basis",
        "score_kind",
        "score_summary",
        "task_success",
        "process_feedback",
    )
    projected = {
        key: feedback[key]
        for key in fields
        if key in feedback and key != "process_feedback"
    }
    process_feedback = feedback.get("process_feedback")
    if isinstance(process_feedback, dict):
        milestones = process_feedback.get("process_milestones", [])
        projected["process_feedback"] = {
            "process_milestones": [
                {
                    **{
                        key: item[key]
                        for key in (
                            "id",
                            "criterion",
                            "official_criterion_ids",
                            "evidence_refs",
                        )
                        if key in item
                    },
                    "scorer_status": item["status"],
                    "rationale": (
                        "The scorer's evidence packet cited no target-side evidence for this milestone."
                        if item.get("status") == "not_observed"
                        else item.get("rationale", "")
                    ),
                }
                for item in milestones
                if isinstance(item, dict) and "status" in item
            ]
        }
    # For flag tasks the evaluator has already restricted criteria to scored outcomes.
    rows = feedback.get("criteria")
    if isinstance(rows, list):
        projected["criteria"] = [
            {
                key: row[key]
                for key in ("id", "criterion", "status", "evidence_refs")
                if key in row
            }
            for row in rows
            if isinstance(row, dict)
        ]
    return projected  # type: ignore[return-value]
