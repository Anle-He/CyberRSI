"""Framework-neutral settings for one Skill optimization run."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OptimizationConfig:
    """Settings for one search run.

    ``search_budget`` limits sample-level evaluations during candidate search;
    the seed's initial validation is outside this budget. Each proposal uses
    the selected parent's feedback minibatch, the proposed candidate's
    feedback minibatch, and (if accepted) the complete validation set.
    """

    search_budget: int
    reflection_minibatch_size: int
    reflection_concurrency: int = 4
    evaluation_concurrency: int = 4
    random_seed: int = 42
    selection_split: str = "validation"
    heldout_used_for_selection: bool = False

    def __post_init__(self) -> None:
        if self.search_budget < 1:
            raise ValueError("search_budget must be positive")
        if self.reflection_minibatch_size < 1:
            raise ValueError("reflection_minibatch_size must be positive")
        if self.reflection_concurrency < 1:
            raise ValueError("reflection_concurrency must be positive")
        if self.evaluation_concurrency < 1:
            raise ValueError("evaluation_concurrency must be positive")
        if self.selection_split != "validation":
            raise ValueError("candidate selection must use the validation split")
        if self.heldout_used_for_selection:
            raise ValueError(
                "held-out data must not participate in candidate selection"
            )
