"""Runnable local-first MVP service, HTTP dashboard, and end-to-end demo."""

from __future__ import annotations

import argparse
import json
import sqlite3
import tempfile
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

from CORE.adapters.ollama_http import OllamaHttpAdapter
from CORE.agent_manager import AgentManager, AgentManagerOptions
from CORE.execution_gateway.mvp import WorkspaceExecutionGateway
from CORE.orchestrator.mvp import MVPOrchestrator
from CORE.persistence import ConnectionPool
from CORE.project_manager import ProjectManager
from CORE.task_manager import TaskManager, TaskManagerOptions
from CORE.validator.mvp import WorkspaceResultValidator


DEMO_INSTRUCTION = (
    "Create a file README.md inside the authorized workspace with the title "
    "Demo SoftwareFactory and a brief description of the factory."
)


class MVPService:
    """Compose existing project/task managers with the local Ollama execution path."""

    def __init__(self, state_dir: str, model: str = "qwen3.5:4b"):
        self.state_dir = Path(state_dir).resolve()
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.workspace_root = self.state_dir / "workspaces"
        self.workspace_root.mkdir(parents=True, exist_ok=True)

        projects_db = self.state_dir / "projects.sqlite3"
        tasks_db = self.state_dir / "tasks.sqlite3"
        ConnectionPool(projects_db).create_schema()
        self.project_manager = ProjectManager(str(projects_db))
        self.task_manager = TaskManager(TaskManagerOptions(db_path=str(tasks_db), create_db=True))

        self.adapter = OllamaHttpAdapter(model=model)
        self.agent_manager = AgentManager(
            AgentManagerOptions(db_path=str(self.state_dir / "agents.sqlite3"), create_db=False)
        )
        self.agent_manager.register_runtime_adapter(self.adapter)
        self.gateway = WorkspaceExecutionGateway(self.adapter, str(self.workspace_root))
        self.validator = WorkspaceResultValidator(str(self.workspace_root))
        self.orchestrator = MVPOrchestrator(
            self.project_manager,
            self.task_manager,
            self.agent_manager,
            self.gateway,
            self.validator,
            str(self.workspace_root),
        )

    def register_project(self, path: str, name: str):
        project_path = Path(path).expanduser().resolve()
        if not project_path.is_dir():
            raise ValueError("Project path must be an existing directory")
        project_id = self.project_manager.register_project(str(project_path), name=name)
        project = self.project_manager.get_project(project_id)
        if project is None:
            raise RuntimeError("Project registration did not produce a readable project")
        return project

    def create_task(self, project_id: int, title: str, instruction: str):
        return self.orchestrator.create_task(project_id, title, instruction)

    def run_task(self, task_id: int, agent_id: str = None):
        return self.orchestrator.run_task(task_id, agent_id=agent_id)

    def snapshot(self) -> Dict[str, Any]:
        return {
            "projects": self.project_manager.list_projects(),
            "tasks": self.task_manager.list_all_tasks(),
            "agents": self.agent_manager.list_runtime_agents(),
            "runs": self.orchestrator.list_evidence(),
        }


def _dashboard_page() -> bytes:
    page = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SoftwareFactory MVP</title><style>
body{font:15px system-ui,sans-serif;max-width:1100px;margin:32px auto;padding:0 18px;background:#f4f6f8;color:#17212b}
h1{margin-bottom:4px}section{background:white;border:1px solid #dce2e8;border-radius:10px;padding:18px;margin:16px 0}
form{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}input,select,button{padding:9px;border:1px solid #b9c4ce;border-radius:6px}
input{min-width:190px;flex:1}button{background:#185adb;color:white;cursor:pointer}pre{white-space:pre-wrap;overflow-wrap:anywhere}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}.card{border:1px solid #e1e6eb;border-radius:8px;padding:12px}
.muted{color:#586875}.ok{color:#087443}.bad{color:#ad2831}
</style></head><body><h1>SoftwareFactory</h1><div class="muted">Local MVP · project, task, agent execution and artifact validation</div>
<section><h2>Agent</h2><div id="agents"></div></section>
<section><h2>Projects</h2><form id="project-form"><input name="name" placeholder="Project name" required><input name="path" placeholder="Existing project directory" required><button>Register project</button></form><div id="projects"></div></section>
<section><h2>Tasks</h2><form id="task-form"><select name="project_id" id="project-select" required></select><select id="selected-agent" aria-label="Execution agent"></select><input name="title" placeholder="Task title" required><input name="instruction" placeholder="Task instruction" required><button>Create task</button></form><div id="tasks"></div></section>
<section><h2>Executions and evidence</h2><div id="runs"></div></section><div id="message" class="muted"></div>
<script>
const msg=(s,ok=true)=>{let e=document.querySelector('#message');e.textContent=s;e.className=ok?'ok':'bad'};
async function api(url,body){let r=await fetch(url,{method:body?'POST':'GET',headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});let j=await r.json();if(!r.ok)throw Error(j.error||r.statusText);return j}
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
async function refresh(){let d=await api('/api/state');document.querySelector('#agents').innerHTML=d.agents.map(a=>`<div class="card"><b>${esc(a.name)}</b> · ${esc(a.model)} · ${a.available?'<span class="ok">available</span>':'<span class="bad">'+esc(a.status)+'</span>'}</div>`).join('')||'No registered runtime agents';document.querySelector('#projects').innerHTML=d.projects.map(p=>`<div class="card">${esc(p.name)} <span class="muted">${esc(p.path)}</span></div>`).join('')||'No projects';document.querySelector('#project-select').innerHTML=d.projects.map(p=>`<option value="${p.id}">${esc(p.name)} (#${p.id})</option>`).join('');document.querySelector('#tasks').innerHTML=d.tasks.map(t=>`<div class="card"><b>#${t.id} ${esc(t.title)}</b> · ${esc(t.state)} · project ${t.project_id}<button onclick="runTask(${t.id})">Run in isolated workspace</button></div>`).join('')||'No tasks';document.querySelector('#runs').innerHTML=d.runs.map(r=>`<div class="card"><b>Run ${esc(r.run_id)}</b> · task ${r.task_id} · ${esc(r.agent.name)} · ${esc(r.task_state)}<br>exit ${r.execution.exit_code} · ${Number(r.execution.duration_seconds).toFixed(1)}s · validation ${r.validation.passed?'PASS':'FAIL'}<br><code>${esc(r.validation.evidence.sha256||'')}</code><pre>${esc(r.execution.stdout||r.execution.stderr)}</pre></div>`).join('')||'No execution evidence yet'}
async function runTask(id){try{msg('Waiting for local agent…');let r=await api('/api/tasks/'+id+'/run',{});msg('Run '+r.run_id+' finished: '+r.task_state,r.validation.passed);await refresh()}catch(e){msg(e.message,false)}}
async function loadAgentSelector(){let d=await api('/api/state');let a=d.agents.filter(x=>x.available);document.querySelector('#selected-agent').innerHTML=a.map(x=>`<option value="${esc(x.agent_id)}">${esc(x.name)} — ${esc(x.model)}</option>`).join('');document.querySelector('#selected-agent').disabled=!a.length}
runTask=async id=>{try{msg('Waiting for selected agent…');let agent=document.querySelector('#selected-agent').value;let r=await api('/api/tasks/'+id+'/run',{agent_id:agent});msg('Run '+r.run_id+' finished: '+r.task_state,r.validation.passed);await refresh()}catch(e){msg(e.message,false)}};
loadAgentSelector().catch(e=>msg(e.message,false));
document.querySelector('#project-form').onsubmit=async e=>{e.preventDefault();try{let f=new FormData(e.target);await api('/api/projects',{name:f.get('name'),path:f.get('path')});msg('Project registered');e.target.reset();await refresh();await loadAgentSelector()}catch(x){msg(x.message,false)}};
document.querySelector('#task-form').onsubmit=async e=>{e.preventDefault();try{let f=new FormData(e.target);await api('/api/tasks',{project_id:Number(f.get('project_id')),title:f.get('title'),instruction:f.get('instruction')});msg('Task created');e.target.reset();await refresh()}catch(x){msg(x.message,false)}};
refresh().catch(e=>msg(e.message,false));setInterval(()=>refresh().catch(()=>{}),10000);
</script></body></html>'''
    return page.encode("utf-8")


def create_dashboard_server(service: MVPService, host: str = "127.0.0.1", port: int = 8765):
    class Handler(BaseHTTPRequestHandler):
        def _json(self, status: int, value: Any):
            body = json.dumps(value, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if urlparse(self.path).path == "/api/state":
                self._json(200, service.snapshot())
                return
            if urlparse(self.path).path != "/":
                self._json(404, {"error": "Not found"})
                return
            body = _dashboard_page()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length > 64 * 1024:
                    self._json(413, {"error": "Request too large"})
                    return
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                path = urlparse(self.path).path
                if path == "/api/projects":
                    result = service.register_project(data["path"], data["name"])
                elif path == "/api/tasks":
                    result = service.create_task(
                        int(data["project_id"]), data["title"], data["instruction"]
                    )
                elif path.startswith("/api/tasks/") and path.endswith("/run"):
                    task_id = int(path.split("/")[3])
                    result = service.run_task(task_id, data.get("agent_id"))
                else:
                    self._json(404, {"error": "Not found"})
                    return
                self._json(200, result)
            except (KeyError, TypeError, ValueError, RuntimeError, OSError, json.JSONDecodeError) as error:
                self._json(400, {"error": str(error)})

        def log_message(self, format_string, *args):
            print("Dashboard: " + format_string % args)

    server = ThreadingHTTPServer((host, port), Handler)
    return server


def serve_dashboard(service: MVPService, host: str = "127.0.0.1", port: int = 8765):
    server = create_dashboard_server(service, host, port)
    print(f"SoftwareFactory dashboard: http://{host}:{port}")
    print(f"Runtime data: {service.state_dir}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def run_demo(model: str, evidence_path: str) -> Dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="softwarefactory-mvp-") as temporary:
        root = Path(temporary)
        project_path = root / "demo-project"
        project_path.mkdir()
        service = MVPService(str(root / "state"), model=model)
        project = service.register_project(str(project_path), "Demo SoftwareFactory")
        task = service.create_task(project["id"], "Create demo README", DEMO_INSTRUCTION)
        result = service.run_task(task["id"])
        result["project"] = project
        result["task"] = service.task_manager.get_task_by_id(task["id"])
        with closing(sqlite3.connect(service.task_manager.db_path)) as connection:
            result["task_execution_record"] = dict(zip(
                ("state", "assigned_agent_id", "has_results", "validation_state"),
                connection.execute(
                    "SELECT state, assigned_agent_id, has_results, validation_state FROM tasks WHERE id = ?",
                    (task["id"],),
                ).fetchone(),
            ))
        result["artifact_content"] = Path(result["execution"]["artifact"]).read_text(encoding="utf-8")
        if not result["validation"]["passed"]:
            raise RuntimeError("End-to-end validation failed: " + result["validation"]["reason"])

    target = Path(evidence_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="SoftwareFactory local MVP")
    subparsers = parser.add_subparsers(dest="command", required=True)
    serve = subparsers.add_parser("serve", help="Start the local web dashboard")
    serve.add_argument("--state-dir", default="DATA/softwarefactory_mvp")
    serve.add_argument("--model", default="qwen3.5:4b")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)
    status = subparsers.add_parser("status", help="Show current local runtime status")
    status.add_argument("--state-dir", default="DATA/softwarefactory_mvp")
    status.add_argument("--model", default="qwen3.5:4b")
    demo = subparsers.add_parser("demo", help="Run the isolated real-agent end-to-end demo")
    demo.add_argument("--model", default="qwen3.5:4b")
    demo.add_argument(
        "--evidence",
        default="DATA/reports/SOFTWAREFACTORY_V022_MVP_E2E_EVIDENCE.json",
    )
    args = parser.parse_args(argv)

    if args.command == "demo":
        result = run_demo(args.model, args.evidence)
        print(json.dumps({
            "task_state": result["task"]["state"],
            "agent": result["agent"],
            "exit_code": result["execution"]["exit_code"],
            "validation": result["validation"],
            "evidence_file": str(Path(args.evidence).resolve()),
        }, indent=2, ensure_ascii=False))
        return 0

    service = MVPService(args.state_dir, model=args.model)
    if args.command == "status":
        print(json.dumps(service.snapshot(), indent=2, ensure_ascii=False))
        return 0
    serve_dashboard(service, args.host, args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
