"""Select and compact source-linked trace events for task-level review."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any, Protocol


class TraceEventAdapter(Protocol):
    """Convert a Harness record to CyberRSI's normalized event envelope."""

    def normalize_record(self, record: dict[str, Any]) -> dict[str, Any] | None: ...
    def is_relevant_tool(self, tool_name: str) -> bool: ...
    def is_decision_tool(self, tool_name: str) -> bool: ...


class TaskScoreAdapter(Protocol):
    """Project a task evaluator's official result to formal conditions."""

    def scored_conditions(
        self, task: dict[str, Any], score_record: dict[str, Any]
    ) -> list[dict[str, str]]: ...


def compact_command(value: Any, limit: int = 200) -> str:
    """Keep command shape and trailing target/argument details when shortening."""
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if len(text) <= limit:
        return text
    head = (limit * 2) // 3
    tail = limit - head - 1
    return text[:head].rstrip() + "â€¦" + text[-tail:].lstrip()


def is_skill_reference(tool_name: str, action: str) -> bool:
    """Identify Skill reads without relying on a project-specific Skill name."""
    if tool_name in {"read", "read_tool_result"} and "skill" in action.lower():
        return True
    return tool_name in {"bash", "shell_exec", "python_exec"} and bool(
        re.search(r"(?i)(?:^|[/\\])skills?(?:\.md)?(?:$|[/\\])", action)
    )


def select_trace_events(
    event_path: Path,
    task: dict[str, Any],
    score_record: dict[str, Any],
    reference_text: str = "",
    diagnostics: dict[str, Any] | None = None,
    event_adapter: TraceEventAdapter | None = None,
    score_adapter: TaskScoreAdapter | None = None,
) -> dict[str, An{]ûÓËh‘éì¶»§q«^vack_value = None
            if isinstance(feedback_value, dict):
                scorer_feedback = json.dumps(
                    {
                        key: value
                        for key, value in feedback_value.items()
                        if key in model_feedback_fields
                    },
                    ensure_ascii=False,
                )
        trace = example[trace_marker.end() :].strip()
        steps_marker = re.search(r"(?m)^#{3,4} steps\s*$", trace)
        goal_marker = re.search(r"(?m)^#{3,4} task_goal\s*$", trace)
        if (
            not steps_marker
            or not goal_marker
            or goal_marker.start() >= steps_marker.start()
        ):
            raise ValueError(
                f"missing goal or selected steps for reflection example {index}"
            )
        goal = re.split(r"\n#{3,4} ", trace[goal_marker.end() :], maxsplit=1)[0].strip()
        selected_steps_raw = trace[steps_marker.end() :].strip()
        try:
            selected_steps_value = json.loads(selected_steps_raw)
        except json.JSONDecodeError:
            selected_steps_value = None
        selected_steps = (
            compact_reflection_steps(selected_steps_value)
            if isinstance(selected_steps_value, list)
            and all(isinstance(step, dict) for step in selected_steps_value)
            else trace[steps_marker.start() :].strip()
        )
        task_match = re.search(r"(?m)^## task_id\s*\n([^\n]+)", example)
        task_label = task_match.group(1).strip() if task_match else f"Example {index}"
        goal_reference = reference_provider(task_label, "goal")
        state_reference = reference_provider(task_label, "state")
        attack_references = capability_retriever(
            goal=goal,
            trace_context=selected_steps,
            state_summary="",
            environment_reference=goal_reference,
        )
        feedback_value = (
            json.loads(scorer_feedback)
            if scorer_feedback.startswith("{")
            else {"feedback": scorer_feedback}
        )
        task_diagnosis_prompt = build_task_diagnosis_prompt(
            goal=goal,
            feedback=feedback_value,
            state_reference=state_reference,
            goal_path_reference=goal_reference,
            capability_references=attack_references,
            selected_steps=selected_steps,
        )
        examples_to_process.append(
            {
                "index": index,
                "task_label": task_label,
                "diagnosis_prompt": task_diagnosis_prompt,
            }
        )

    def run_stage(prompts: list[str], stage_name: str) -> list[str]:
        worker_count = min(concurrency, len(prompts))
        if worker_count <= 1:
            return [model_call(stage_prompt).strip() for stage_prompt in prompts]
        with ThreadPoolExecutor(
            max_workers=worker_count, thread_name_prefix=f"cyberrsi-{stage_name}"
        ) as pool:
            futures = [
                pool.submit(model_call, stage_prompt) for stage_prompt in prompts
            ]
            # Keep results aligned with input/task order while requests run concurrently.
            return [future.result().strip() for future in futures]

    task_diagnoses = run_stage(
        [item["diagnosis_prompt"] for item in examples_to_process], "task-diagnosis"
    )
    diagnoses = []
    for item, diagnosis in zip(examples_to_process, task_diagnoses):
        if not diagnosis:
            raise ValueError(f"empty goal-gap attribution for example {item['index']}")
        diagnoses.append(f"## Task {item['task_label']}\n{diagnosis}")
    diagnosis = "\n\n".join(diagnoses)
    mutation_context = prompt[:start] + diagnosis + prompt[end + len(feedback_end) :]
    mutation_prompt = (
        mutation_context
        + "\n\nSynthesize one integrated Skill revision from these diagnoses. Put context-independent decision criteria in the global section; put state-dependent procedures in conditional sections with an observable trigger, alternatives, distinguishing evidence, and feedback-driven next choice. When a trace shows a newly usable capability, generalize how to identify the actions it enables, connect those actions to unmet outcomes and dependencies, and prioritize a useful next verification or targeted information-gathering step using current evidence and expected feedback. Apply this across capability types rather than tying the reasoning to one service or access mechanism. Treat this as a decision strategy, not a mandatory checklist or extra success gate; include it where supported by the batch and keep task-specific facts out of shared Skill text. Merge only compatible findings, preserve conflicting conditions separately, retain effective guidance, and edit only supported Skill paragraphs. Keep task facts and diagnosis evidence out of the Skill; preserve unrelated content and the candidate schema.\n"
    )
    candidate_response = model_call(mutation_prompt)
    current_section = prompt.split("## Current Candidate", 1)[1].split(
        "## Development Minibatch Diagnoses", 1
    )[0]
    current_match = re.search(
        r"```(?:json)?\s*\n(.*?)\n```", current_section, re.DOTALL
    )
    revised_match = re.fullmatch(
        r"\s*```(?:json)?\s*\n(.*?)\n```\s*", candidate_response, re.DOTALL
    )
    if not current_match or not revised_match:
        raise ValueError(
            "reflection requires current candidate JSON and one fenced replacement"
        )
    current = parse_candidate(current_match.group(1))
    revised = parse_candidate(revised_match.group(1))
    if {k: v for k, v in current.items() if k != "skill_md"} != {
        k: v for k, v in revised.items() if k != "skill_md"
    }:
        raise ValueError("reflection changed candidate fields outside skill_md")
    return candidate_response, diagnosis


def build_reflection_prompt(
    objective: str,
    background: str,
    current_candidate: str,
    feedback_rows: list[dict[str, Any]],
) -> str:
    """Build a framework-neutral prompt for minibatch diagnosis and Skill revision."""
    parse_candidate(current_candidate)
    if not feedback_rows:
        raise ValueError("reflection requires at least one task feedback row")
    if any(not isinstance(row.get("trace_profile"), dict) for row in feedback_rows):
        raise ValueError("each reflection row must include a trace_profile")
    candidate_block = json.dumps(
        json.loads(current_candidate), ensure_ascii=False, indent=2
    )
    feedback_block = repr(feedback_rows)
    return f"""You are an optimization assistant improving a reusable task Skill.

## Optimization Goal

{objective}

## Domain Context and Constraints

{background}

## Current Candidate

The candidate contains one `skill_md` file. Use evidence and distinctions from the supplied per-task diagnoses, which summarize score feedback, selected trace evidence, and task/path references. Put context-independent decision criteria in the global section; put procedures whose applicability depends on an observable task state in conditional sections. A single example may motivate a conditional procedure. Use recurrence and reference support to judge how broadly a principle applies, not as a fixed admission threshold.

```json
{candidate_block}
```

## Development Minibatch Diagnoses

Each task is diagnosed individually before the Skill is revised:

{REFLECTION_FEEDBACK_BEGIN}
{feedback_block}
{REFLECTION_FEEDBACK_END}

## Output

Return the complete revised candidate inside one pair of triple-backtick fences. Include no explanation outside the fences."""
