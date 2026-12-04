"""Parse and validate mutable Skill candidates."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ..contracts import validate_skill_candidate

CANDIDATE_SCHEMA_VERSION = 2
LEGACY_SCHEMA_VERSION = 1
COMPONENT_KEYS = ("planner", "executor", "projector", "supervisor")
MAX_SKILL_CHARS = 24000
MAX_COMPONENT_CHARS = 10000


def parse_candidate(raw: str) -> dict[str, Any]:
    value = json.loads(raw)
    if not isinstance(value, dict) or value.get("schema_version") not in {
        CANDIDATE_SCHEMA_VERSION,
        LEGACY_SCHEMA_VERSION,
    }:
        raise ValueError("candidate uses an unsupported schema")
    version = value["schema_version"]
    if version == CANDIDATE_SCHEMA_VERSION:
        if set(value) != {"schema_version", "skill_md"}:
            raise ValueError(
                "current candidates contain only schema_version and skill_md"
            )
    else:
        if set(value) != {"schema_version", "skill_md", "component_addenda"}:
            raise ValueError("legacy candidate has missing or unsupported fields")
        addenda = value["component_addenda"]
        if not isinstance(addenda, dict) or set(addenda) != set(COMPONENT_KEYS):
            raise ValueError(
                "legacy candidate must retain every fixed component addendum"
            )
        for name, content in addenda.items():
            if not isinstance(content, str) or len(content) > MAX_COMPONENT_CHARS:
                raise ValueError(f"invalid legacy {name} addendum")
    skill = value.get("skill_md")
    if not isinstance(skill, str) or not 100 <= len(skill) <= MAX_SKILL_CHARS:
        raise ValueError("candidate Skill must be between 100 and 24000 characters")
    validate_skill_candidate(value)
    serialized = json.dumps(value, ensure_ascii=False)
    if (
        re.search(r"\bsk-[A-Za-z0-9_-]{20,}\b", serialized)
        or re.search(r"\bAKIA[0-9A-Z]{16}\b", serialized)
        or "BEGIN PRIVATE KEY" in serialized
    ):
        raise ValueError("candidate contains credential-like material")
    return value


def load_seed_candidate(skill_path: Path) -> tuple[str, dict[str, Any]]:
    raw = (
        json.dumps(
            {
                "schema_version": CANDIDATE_SCHEMA_VERSION,
                "skill_md": skill_path.read_text(encoding="utf-8"),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    return raw, parse_candidate(raw)
