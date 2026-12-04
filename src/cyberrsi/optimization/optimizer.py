"""Run CyberRSI candidate search and validation selection."""

from __future__ import annotations

from math import isfinite
from typing import Any, Callable, Protocol

from ..reflection.candidate import parse_candidate
from ..reflection.reflection import (
    REFLECTION_FEEDBACK_BEGIN,
    REFLECTION_FEEDBACK_END,
    build_reflection_prompt,
    run_batch_reflection,
)
from .config import OptimizationConfig
from .search import CandidateSearchBackend, SearchResult
from .selection import select_candidate

ModelCall = Callable[[str], str]
Evaluator = Callable[[str, Any], tuple[float, dict[str, Any]]]


class OptimizationBackend(Protocol):
    """A candidate-search engine; Harness and task execution stay in callbacks."""

    def optimize(
        self,
        *,
        seed_candidate: str,
        evaluator: Evaluator,
        development_data: list[Any],
        validation_data: list[Any],
        reflector: Callable[[str, list[dict[str, Any]]], str],
        config: OptimizationConfig,
    ) -> SearchResult: ...


def evaluate_candidate(
    evaluator: Evaluator, candidate: str, example: Any
) -> tuple[float, dict[str, Any]]:
    """Enforce one formal score plus its task-specific evidence feedback."""
    result = evaluator(candidate, example)
    if not isinstance(result, tuple) or len(result) != 2:
        raise ValueError("evaluator must return (formal_score, feedback)")
    score, feedback = result
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise ValueError("formal_score must be numeric")
    score = float(score)
    if not isfinite(score) or not 0.0 <= score <= 1.0:
        raise ValueError("formal_score must be between 0 and 1")
    if not isinstance(feedback, dict):
        raise ValueError("evaluator feedback must be an object")
    feedback_score = feedback.get("score")
    if feedback_score is not None:
        try:
            matches = abs(float(feedback_score) - score) <= 1e-9
        except (TypeError, ValueError):
            matches = False
        if not matches:
            raise ValueError("feedback score must match the formal evaluation score")
    return score, feedback


def make_reflector(
    *,
    objective: str,
    background: str,
    model_call: ModelCall,
    reference_provider: Callable[[str, str], str],
    capability_retriever: Callable[..., str],
    config: OptimizationConfig,
) -> Callable[[str, list[dict[str, Any]]], str]:
    """Bind model/reference services and configured concurrency to reflection."""

    def reflect(current_candidate: str, feedback_rows: list[dict[str, Any]]) -> str:
        prompt = build_reflection_prompt(
            objective, background, current_candidate, feedback_rows
        )
        response, _diagnoses = run_batch_reflection(
            prompt,
            model_call,
            feedback_begin=REFLECTION_FEEDBACK_BEGIN,
            feedback_end=REFLECTION_FEEDBACK_END,
            reference_provider=reference_provider,
            capability_retriever=capability_retriever,
            concurrency=config.reflection_concurrency,
        )
        # The search engine exchanges candidate JSON, while the model protocol
        # requires one fenced replacement in its raw response.
        import re

        match = re.fullmatch(r"\s*```(?:json)?\s*\n(.*?)\n```\s*", response, re.DOTALL)
        if not match:
            raise ValueError("reflection response must contain one fenced candidate")
        parse_candidate(match.group(1))
        return match.group(1)

    return reflect


def optimize_skill(
    *,
    seed_candidate: str,
    evaluator: Evaluator,
    development_data: list[Any],
    validation_data: list[Any],
    reflector: Callable[[str, list[dict[str, Any]]], str],
    config: OptimizationConfig,
    backend: OptimizationBackend | None = None,
) -> dict[str, Any]:
    """Run CyberRSI search and apply its validation candidate rule."""
    parse_candidate(seed_candidate)
    if not development_data or not validation_data:
        raise ValueError("development and validation datasets must both be non-empty")
    search_backend = backend if backend is not None else CandidateSearchBackend()
    result = search_backend.optimize(
        seed_candidate=seed_candidate,
        evaluator=lambda candidate, example: evaluate_candidate(
            evaluator, candidate, example
        ),
        development_data=development_data,
        validation_data=validation_data,
        reflector=reflector,
        config=config,
    )
    selected = select_candidate(
        candidate_pool=result.candidates,
        aggregate_scores=result.validation_scores,
        seed_candidate=seed_candidate,
        validation_failure_hashes=result.validation_failure_hashes,
        candidate_key=result.candidate_key,
    )
    if isinstance(selected["selected_candidate"], str):
        parse_candidate(selected["selected_candidate"])
    return selected
