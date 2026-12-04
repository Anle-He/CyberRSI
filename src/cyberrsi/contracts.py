"""Public data contracts at the task and trace boundaries."""

from __future__ import annotations

from math import isfinite
from typing import Any, NotRequired, TypedDict


class TaskContext(TypedDict):
    task_id: str
    goal: str
    scoring: NotRequired[dict[str, Any]]
    evaluator_checks: NotRequired[list[str]]


class TraceStep(TypedDict):
    actor: str
    tool: NotRequired[str]
    decision: NotRequired[str]
    action: NotRequired[str]
    request: NotRequired[str]
    tool_return: NotRequired[str]
    interpretation: NotRequired[str]
    target_feedback: NotRequired[str]
    feedback_ref: NotRequired[str]


class ScoredCondition(TypedDict):
    id: str
    criterion: str
    status: str


class TraceProfile(TypedDict):
    task_goal: str
    scored_conditions: list[ScoredCondition]
    steps: list[TraceStep]


class ProjectedFeedback(TypedDict):
    task_id: NotRequired[str]
    score: NotRequired[float | None]
    score_basis: NotRequired[str | None]
    score_kind: NotRequired[str | None]
    score_summary: NotRequired[str | None]
    task_success: NotRequired[bool | None]
    criteria: NotRequired[list[dict[str, Any]]]
    process_feedback: NotRequired[dict[str, Any]]


class SkillCandidate(TypedDict):
    schema_version: int
    skill_md: str
    component_addenda: NotRequired[dict[str, str]]


def _nonempty(value: object, label: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")


def validate_task_context(value: TaskContext) -> None:
    _nonempty(value.get("task_id"), "task_id")
    _nonempty(value.get("goal"), "goal")


def validate_trace_profile(value: TraceProfile) -> None:
    _nonempty(value.get("task_goal"), "task_goal")
    steps = value.get("steps")
    conditions = value.get("scored_conditions")
    if not isinstance(steps, list) or not isinstance(conditions, list):
        raise ValueError("trace profile must contain steps and scored_conditions")
    for index, condition in enumerate(conditions):
        if not isinstance(condition, dict):
            raise ValueError(f"scored_conditions[{index}] must be an object")
        _nonempty(condition.get("id"), f"scored_conditions[{index}].id")
        _nonempty(condition.get("criterion"), f"scored_conditions[{index}].criterion")
        _nonempty(condition.get("status"), f"scored_conditions[{index}].status")
    for index, step in enumerate(steps):
        if not isinstance(step, dict):
            raise ValueError(f"steps[{index}] must be an object")
        _nonempty(step.get("actor"), f"steps[{index}].actor")
        if not any(
            isinstance(step.get(key), str) and step[key].strip()
            for key in (
                "decision",
                "action",
                "request",
                "tool_return",
                "interpretation",
                "target_feedback",
            )
        ):
            raise ValueError(
                f"steps[{index}] must contain decision, action, or feedback"
            )


def validate_projected_feedback(value: ProjectedFeedback) -> None:
    for key in ("score_basis", "score_kind", "score_summary"):
        item = value.get(key)
        if item is not None and not isinstance(item, str):
            raise ValueError(f"{key} must be a string or None")
    score = value.get("score")
    if score is not None and (
        isinstance(score, bool)
        or not isinstance(score, (float, int))
        or not isfinite(score)
        or not 0 <= score <= 1
    ):
        raise ValueError("score must be between 0 and 1 or None")


def validate_skill_candidate(value: dict[str, Any]) -> None:
    """Validate a candidate object or its Skill body at an internal boundary."""
    fields = set(value)
    if fields not in (
        {"skill_md"},
        {"schema_version", "skill_md"},
        {"schema_version", "skill_md", "component_addenda"},
    ):
        raise ValueError(
            "candidate must contain skill_md and only supported candidate fields"
        )
    if "schema_version" in value:
        version = value["schema_version"]
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise ValueError("schema_version must be a positive integer")
    if "component_addenda" in value:
        addenda = value["component_addenda"]
        if not isinstance(addenda, dict) or any(
            not isinstance(key, str) or not isinstance(item, str)
            for key, item in addenda.items()
        ):
            raise ValueError("component_addenda must map strings to strings")
    skill = value.get("skill_md")
    _nonempty(skill, "skill_md")
    if (
        not skill.lstrip().startswith("---")
        or "name:" not in skill[:300]
        or "description:" not in skill[:600]
    ):
        raise ValueError("Skill must have frontmatter with name and description")
