"""Search candidates by strict development-score improvement."""

from __future__ import annotations

import hashlib
import random
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Callable

from ..reflection.candidate import parse_candidate
from .config import OptimizationConfig

Evaluator = Callable[[str, Any], tuple[float, dict[str, Any]]]
Reflector = Callable[[str, list[dict[str, Any]]], str]


@dataclass(frozen=True)
class SearchResult:
    candidates: list[Any]
    validation_scores: list[Any]
    validation_failure_hashes: set[str]
    candidate_key: str | None = None


class CandidateSearchBackend:
    """Run feedback-guided search with fresh development and validation evaluation.

    Each proposal is based on the selected parent's current development feedback,
    compared with that parent on the same minibatch, then evaluated on validation.
    """

    def optimize(
        self,
        *,
        seed_candidate: str,
        evaluator: Evaluator,
        development_data: list[Any],
        validation_data: list[Any],
        reflector: Reflector,
        config: OptimizationConfig,
    ) -> SearchResult:
        if not development_data or not validation_data:
            raise ValueError(
                "development and validation datasets must both be non-empty"
            )

        rng = random.Random(config.random_seed)
        seed_validation, _ = _evaluate_batch(
            evaluator, seed_candidate, validation_data, config.evaluation_concurrency
        )
        candidates = [{"current_candidate": seed_candidate}]
        validation_scores = [_mean(seed_validation)]
        current_candidate = seed_candidate
        failed_hashes: set[str] = set()
        remaining_calls = config.search_budget

        while True:
            batch_size = min(config.reflection_minibatch_size, len(development_data))
            proposal_calls = 2 * batch_size
            if remaining_calls < proposal_calls:
                break

            indices = rng.sample(range(len(development_data)), k=batch_size)
            batch = [development_data[index] for index in indices]
            parent_scores, feedback = _evaluate_batch(
                evaluator, current_candidate, batch, config.evaluation_concurrency
            )
            proposal_text = reflector(current_candidate, feedback)
            proposal = parse_candidate(proposal_text)
            parent = parse_candidate(current_candidate)
            if proposal.get("schema_version") != parent.get("schema_version"):
                raise ValueError("candidate schema_version must match its parent")
            if proposal_text == current_candidate:
                remaining_calls -= batch_size
                break

            proposal_scores, _ = _evaluate_batch(
                evaluator, proposal_text, batch, config.evaluation_concurrency
            )
            remaining_calls -= proposal_calls
            if sum(proposal_scores) <= sum(parent_scores):
                continue

            validation_calls = len(validation_data)
            if remaining_calls < validation_calls:
                break
            scores, failed = _evaluate_candidate_batch(
                evaluator,
                proposal_text,
                validation_data,
                seed_validation,
                config.evaluation_concurrency,
            )
            if failed:
                failed_hashes.add(
                    hashlib.sha256(proposal_text.encode("utf-8")).hexdigest()
                )
            candidates.append({"current_candidate": proposal_text})
            validation_scores.append(_mean(scores))
            current_candidate = proposal_text
            remaining_calls -= validation_calls

        return SearchResult(
            candidates=candidates,
            validation_scores=validation_scores,
            validation_failure_hashes=failed_hashes,
        )


def _evaluate_batch(
    evaluator: Evaluator,
    candidate: str,
    examples: list[Any],
    concurrency: int,
) -> tuple[list[float], list[dict[str, Any]]]:
    def evaluate(example: Any) -> tuple[float, dict[str, Any]]:
        score, feedback = evaluator(candidate, example)
        return float(score), feedback

    if concurrency == 1 or len(examples) == 1:
        results = [evaluate(example) for example in examples]
    else:
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            results = list(executor.map(evaluate, examples))
    return [score for score, _feedback in results], [
        feedback for _score, feedback in results
    ]


def _evaluate_candidate_batch(
    evaluator: Evaluator,
    candidate: str,
    examples: list[Any],
    seed_scores: list[float],
    concurrency: int,
) -> tuple[list[float], bool]:
    def evaluate(index: int) -> tuple[float, bool]:
        try:
            score, _feedback = evaluator(candidate, examples[index])
            return float(score), False
        except Exception:
            return seed_scores[index], True

    indices = list(range(len(examples)))
    if concurrency == 1 or len(indices) == 1:
        results = [evaluate(index) for index in indices]
    else:
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            results = list(executor.map(evaluate, indices))
    return [score for score, _failed in results], any(
        failed for _score, failed in results
    )


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)
