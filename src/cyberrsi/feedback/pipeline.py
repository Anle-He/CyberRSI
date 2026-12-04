"""Connect trace selection and evaluator projection to reflection input."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .projection import project_feedback
from .trace import TaskScoreAdapter, TraceEventAdapter, select_trace_events


def build_feedback_row(
    *,
    event_path: Path,
    task: dict[str, Any],
    score_record: dict[str, Any],
    evaluator_feedback: dict[str, Any],
    reference_text: str = "",
    diagnostics: dict[str, Any] | None = None,
    event_adapter: TraceEventAdapter | None = None,
    score_adapter: TaskScoreAdapter | None = None,
) -> dict[str, Any]:
    """Create one isolated task row for the development minibatch."""
    trace_profile = select_trace_events(
        event_path,
        task,
        score_record,
        reference_text,
        diagnostics,
        event_adapter,
        score_adapter,
    )
    feedback = project_feedback(evaluator_feedback)
    task_id = evaluator_feedback.get("task_id", task.get("id", task.get("task_id")))
    if isinstance(task_id, str) and task_id:
        feedback["task_id"] = task_id
    return {**feedback, "trace_profile": trace_profile}
