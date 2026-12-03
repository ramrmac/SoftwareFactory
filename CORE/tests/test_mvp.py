"""Isolated MVP tests. Fake adapter tests are simulations, not provider evidence."""

import json
import sqlite3
import tempfile
import threading
from contextlib import closing
from pathlib import Path
from urllib.request import Request, urlopen

import pytest

from CORE.adapters.ollama_http import AgentExecution
from CORE.agent_manager import AgentManager, AgentManagerOptions
from CORE.execution_gateway.mvp import WorkspaceExecutionGateway
from CORE.mvp import MVPService, create_dashboard_server
from CORE.validator.mvp import WorkspaceResultValidator


class FakeAdapter:
    agent_id = "fake-test-agent"
    task_agent_id = 9001

    def probe(self):
        return {
            "registered": True, "configured": True, "available": True,
            "status": "available", "agent_id": self.agent_id,
            "task_agent_id": self.task_agent_id, "name": "Fake test adapter",
            "provider": "simulated-test", "model": "fixture",
            "execution_state": "idle",
        }

    def execute(self, instruction, workspace, timeout=180):
        content = "# Demo SoftwareFactory\nA local factory coordinates software tasks and validates their artifacts."
        return AgentExecution(self.agent_id, content, "", 0, 0.001, "fixture")


class InvalidArtifactAdapter(FakeAdapter):
    agent_id = "invalid-artifact-agent"
    task_agent_id = 9002

    def execute(self, instruction, workspace, timeout=180):
        return AgentExecution(self.agent_id, "# Wrong title\nSome generated content.", "", 0, 0.001, "fixture")


@pytest.fixture
def service_bundle():
    original_cwd = Path.cwd()
    with tempfile.TemporaryDirectory(prefix="sf-mvp-test-") as directory:
        root = Path(directory)
        project_root = root / "project"
        project_root.mkdir()
        service = MVPService(str(root / "state"), model="fixture")
        fake = FakeAdapter()
        service.agent_manager.runtime_adapters.clear()
        service.agent_manager._runtime_states.clear()
        service.agent_manager.register_runtime_adapter(fake)
        service.gateway.adapter = fake
        yield service, project_root
        assert Path.cwd() == original_cwd
    assert not Path(directory).exists()


def test_runtime_agent_state_is_not_a_persisted_registration():
    manager = AgentManager(AgentManagerOptions(db_path="unused.sqlite3", create_db=False))
    adapter = FakeAdapter()
    manager.register_runtime_adapter(adapter)
    agents = manager.list_runtime_agents()
    assert agents[0]["registered"] and agents[0]["configured"] and agents[0]["available"]
    claimed, state = manager.claim_runtime_agent()
    assert claimed is adapter and state["execution_state"] == "running"
    assert manager.list_runtime_agents()[0]["status"] == "busy"
    manager.release_runtime_agent(adapter.agent_id)


def test_gateway_refuses_workspace_outside_authorized_root(tmp_path):
    adapter = FakeAdapter()
    root = tmp_path / "allowed"
    outside = tmp_path / "outside"
    gateway = WorkspaceExecutionGateway(adapter, str(root))
    with pytest.raises(PermissionError):
        gateway.execute("make a file", str(outside))
    assert not outside.exists()


def test_end_to_end_flow_with_explicitly_simulated_adapter(service_bundle):
    service, project_root = service_bundle
    project = service.register_project(str(project_root), "isolated test project")
    task = service.create_task(
        project["id"], "Create demo README", "Create the Demo SoftwareFactory README."
    )
    evidence = service.run_task(task["id"])

    assert evidence["agent"]["provider"] == "simulated-test"
    assert evidence["execution"]["exit_code"] == 0
    assert evidence["validation"]["passed"] is True
    assert evidence["task_state"] == "completed"
    artifact = Path(evidence["execution"]["artifact"])
    assert artifact.parent.parent == service.workspace_root
    with closing(sqlite3.connect(service.task_manager.db_path)) as conn:
        row = conn.execute(
            "SELECT state, assigned_agent_id, has_results, validation_state FROM tasks WHERE id = ?",
            (task["id"],),
        ).fetchone()
    assert row == ("completed", FakeAdapter.task_agent_id, 1, "validation_passed")
    saved_evidence = json.loads((artifact.parent / "evidence.json").read_text(encoding="utf-8"))
    assert saved_evidence["validation"]["evidence"]["sha256"] == evidence["execution"]["sha256"]


def test_dashboard_serves_real_service_state(service_bundle):
    service, _ = service_bundle
    server = create_dashboard_server(service, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        with urlopen(f"http://{host}:{port}/api/state", timeout=5) as response:
            state = json.loads(response.read().decode("utf-8"))
        assert state["projects"] == []
        assert state["tasks"] == []
        assert state["agents"][0]["provider"] == "simulated-test"
        with urlopen(f"http://{host}:{port}/", timeout=5) as response:
            page = response.read().decode("utf-8")
        assert "Register project" in page and "Create task" in page
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


def test_dashboard_can_register_project_create_and_run_task(service_bundle):
    service, project_root = service_bundle
    server = create_dashboard_server(service, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        base = f"http://{host}:{port}"
        def post(path, payload):
            request = Request(
                base + path,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(request, timeout=5) as response:
                return json.loads(response.read().decode("utf-8"))

        project = post("/api/projects", {"name": "dashboard project", "path": str(project_root)})
        task = post("/api/tasks", {
            "project_id": project["id"],
            "title": "dashboard demo task",
            "instruction": "Create a short README for Demo SoftwareFactory.",
        })
        result = post(f"/api/tasks/{task['id']}/run", {"agent_id": "fake-test-agent"})
        assert result["validation"]["passed"] is True
        assert result["task_state"] == "completed"
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


def test_received_result_is_not_marked_completed_when_validation_fails(service_bundle):
    service, project_root = service_bundle
    service.agent_manager.runtime_adapters.clear()
    service.agent_manager._runtime_states.clear()
    invalid = InvalidArtifactAdapter()
    service.agent_manager.register_runtime_adapter(invalid)
    service.gateway.adapter = invalid
    project = service.register_project(str(project_root), "validation failure project")
    task = service.create_task(project["id"], "wrong artifact", "Generate the demo README")
    evidence = service.run_task(task["id"])
    assert evidence["execution"]["status"] == "result_received"
    assert evidence["validation"]["passed"] is False
    assert evidence["task_state"] == "failed"
    with closing(sqlite3.connect(service.task_manager.db_path)) as conn:
        row = conn.execute(
            "SELECT has_results, validation_state, state FROM tasks WHERE id = ?",
            (task["id"],),
        ).fetchone()
    assert row == (1, "validation_failed", "failed")


def test_validator_fails_when_hash_differs(tmp_path):
    workspace = tmp_path / "work"
    workspace.mkdir()
    artifact = workspace / "README.md"
    artifact.write_text("# Demo SoftwareFactory\nShort description.\n", encoding="utf-8")
    result = WorkspaceResultValidator(str(tmp_path)).validate({
        "exit_code": 0, "artifact": str(artifact), "sha256": "wrong",
    })
    assert result["passed"] is False
    assert result["evidence"]["checks"]["hash_matches"] is False
