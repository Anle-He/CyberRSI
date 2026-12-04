"""Trace and evaluator feedback projected into reflection records."""

from ..contracts import (
    ProjectedFeedback,
    ScoredCondition,
    TaskContext,
    TraceProfile,
    TraceStep,
    validate_projected_feedback,
    validate_task_context,
    validate_trace_profile,
)
from .pipeline import build_feedback_row
from .projection import project_feedback
from .trace import TaskScoreAdapter, TraceEventAdapter, select_trace_events

__all__ = [
    "ProjectedFeedback",
    "ScoredCondition",
    "TaskContext",
    "TaskScoreAdapter",
    "TraceEventAdapter",
    "TraceProfile",
    "TraceStep",
    "build_feedback_row",
    "project_feedback",
    "select_trace_events",
    "validate_projected_feedback",
    "validate_task_context",
    "validate_trace_profile",
]
