"""Injected, real-result orchestration path for the SoftwareFactory MVP."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Dict


class MVPOrchestrator:
    def __init__(self, project_manager, task_manager, agent_manager, gateway, validator, workspace_root: str):
        self.projects = project_manager
        self.tasks = task_manager
        self.agents = agent_manager
        self.gateway = gateway
        self.validator = validator
        self.workspace_root = Path(workspace_root).resolve()

    def create_task(self, project_id: int, title: str, instruction: str, priority: int = 5) -> Dict[str, Any]:
        project = self.projects.get_project(project_id)
        if project is None:
            raise ValueError(f"Project {project_id} is not registered")
        created = self.tasks.create_task(
            project_id=project_id,
            title=title,
            description=instruction,
            priority=priority,
            state="pending",
        )
        return created

    def run_task(
        self, task_id: int, expected_title: str = "Demo SoftwareFactory", agent_id: str = None
    ) -> Dict[str, Any]:
        task = self.tasks.get_task_by_id(task_id)
        if task is None:
            raise ValueError(f"Task {task_id} does not exist")
        if task["state"] not in {"pending", "planned", "ready"}:
            raise ValueError(f"Task {task_id} cannot run from state {task['state']}")
        if self.projects.get_project(task["project_id"]) is None:
            raise ValueError(f"Task {task_id} references an unregistered project")

        adapter, agent = self.agents.claim_runtime_agent(agent_id)
        if adapter is None:
            raise RuntimeError("No configured and available runtime agent")
        try:
            task_agent_id = agent["task_agent_id"]
            if not self.tasks.assign_agent(task_id, task_agent_id):
                raise RuntimeError(f"Could not assign task {task_id} to agent {agent['agent_id']}")
            if not self.tasks.update_execution_state(task_id, "assigned"):
                raise RuntimeError(f"Task {task_id} disappeared during assignment")
            if not self.tasks.update_execution_state(task_id, "running"):
                raise RuntimeError(f"Task {task_id} disappeared before execution")

            run_id = uuid.uuid4().hex
            workspace = (self.workspace_root / run_id).resolve()
            execution = self.gateway.execute(task.get("description") or task["title"], str(workspace))
            validation = self.validator.validate(execution, expected_title=expected_title)
            passed = bool(validation["passed"])
            validation_state = "validation_passed" if passed else "validation_failed"
            result_received = execution.get("status") == "result_received"
            if not self.tasks.record_execution_outcome(task_id, result_received, validation_state):
                raise RuntimeError(f"Task {task_id} disappeared while recording validation")
            final_state = "completed" if passed else "failed"
            if not self.tasks.update_execution_state(task_id, final_state):
                raise RuntimeError(f"Task {task_id} disappeared while finalizing")

            evidence = {
                "run_id": run_id,
                "task_id": task_id,
                "project_id": task["project_id"],
                "agent": agent,
                "execution": execution,
                "validation": validation,
                "task_state": final_state,
            }
            workspace.mkdir(parents=True, exist_ok=True)
            (workspace / "evidence.json").write_text(
                json.dumps(evidence, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            return evidence
        finally:
            self.agents.release_runtime_agent(agent["agent_id"])

    def list_evidence(self, limit: int = 20):
        evidence_files = sorted(
            self.workspace_root.glob("*/evidence.json"),
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        )
        rows = []
        for path in evidence_files[:limit]:
            try:
                rows.append(json.loads(path.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                continue
        return rows
