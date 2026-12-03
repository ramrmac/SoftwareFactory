"""Filesystem evidence checks used by the executable MVP flow."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Dict


class WorkspaceResultValidator:
    def __init__(self, authorized_root: str):
        self.authorized_root = Path(authorized_root).resolve()

    def validate(self, execution: Dict[str, Any], expected_title: str = "Demo SoftwareFactory") -> Dict[str, Any]:
        artifact_value = execution.get("artifact")
        if not artifact_value:
            return {"passed": False, "reason": "No artifact was written", "evidence": {}}

        artifact = Path(artifact_value).resolve()
        if self.authorized_root not in artifact.parents:
            return {"passed": False, "reason": "Artifact escaped the authorized workspace", "evidence": {}}
        if execution.get("exit_code") != 0 or not artifact.is_file():
            return {"passed": False, "reason": "Agent execution or file check failed", "evidence": {}}

        content = artifact.read_text(encoding="utf-8")
        actual_hash = hashlib.sha256(artifact.read_bytes()).hexdigest()
        checks = {
            "process_succeeded": execution.get("exit_code") == 0,
            "artifact_exists": artifact.is_file(),
            "workspace_authorized": self.authorized_root in artifact.parents,
            "title_matches": content.splitlines()[0:1] == [f"# {expected_title}"],
            "description_present": len(content.splitlines()) > 1 and len(content.strip()) > len(expected_title) + 2,
            "hash_matches": actual_hash == execution.get("sha256"),
        }
        passed = all(checks.values())
        return {
            "passed": passed,
            "reason": "All artifact checks passed" if passed else "One or more artifact checks failed",
            "evidence": {
                "artifact": str(artifact),
                "workspace": str(artifact.parent),
                "sha256": actual_hash,
                "checks": checks,
            },
        }
