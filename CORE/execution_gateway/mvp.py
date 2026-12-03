"""Workspace-confined execution gateway for the local Ollama MVP adapter."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Dict


class WorkspaceExecutionGateway:
    """Call an agent and materialize only README.md under an authorized root."""

    def __init__(self, adapter, workspace_root: str, timeout_seconds: float = 180.0):
        self.adapter = adapter
        self.workspace_root = Path(workspace_root).resolve()
        self.timeout_seconds = timeout_seconds

    def execute(self, instruction: str, workspace: str) -> Dict[str, Any]:
        root = self.workspace_root
        workspace_path = Path(workspace).resolve()
        if workspace_path != root and root not in workspace_path.parents:
            raise PermissionError("Workspace is outside the configured execution root")
        workspace_path.mkdir(parents=True, exist_ok=True)
        if (workspace_path / "README.md").exists():
            raise FileExistsError("Workspace already contains README.md")

        result = self.adapter.execute(instruction, str(workspace_path), self.timeout_seconds)
        payload = result.to_dict()
        payload.update({"workspace": str(workspace_path), "status": "failed"})
        if result.exit_code != 0:
            return payload

        content = result.stdout.strip()
        if content.startswith("```") and content.endswith("```"):
            content = "\n".join(content.splitlines()[1:-1]).strip()
        if not content:
            payload["stderr"] = "Agent returned empty README content"
            payload["exit_code"] = 1
            return payload

        artifact = workspace_path / "README.md"
        artifact.write_text(content.rstrip() + "\n", encoding="utf-8", newline="\n")
        digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        payload.update({
            "status": "result_received",
            "artifact": str(artifact),
            "sha256": digest,
        })
        return payload

    def cancel(self) -> bool:
        """This synchronous Ollama request cannot be cancelled after dispatch."""
        return False
