"""Real local Ollama HTTP adapter; it never receives shell or filesystem tools."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from typing import Any, Dict
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass
class AgentExecution:
    agent_id: str
    stdout: str
    stderr: str
    exit_code: int
    duration_seconds: float
    model: str
    error: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class OllamaHttpAdapter:
    """Generate a single README artifact using the local Ollama API."""

    agent_id = "ollama-local"
    task_agent_id = 1
    name = "Ollama local"
    provider = "ollama-http"
    supports_cancel = False

    def __init__(self, model: str = "qwen3.5:4b", base_url: str = "http://127.0.0.1:11434"):
        self.model = model
        self.base_url = base_url.rstrip("/")

    def probe(self, timeout: float = 3.0) -> Dict[str, Any]:
        try:
            with urlopen(self.base_url + "/api/tags", timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            models = [item.get("name", "") for item in payload.get("models", [])]
            available = self.model in models or any(
                name.split(":", 1)[0] == self.model.split(":", 1)[0] for name in models
            )
            return {
                "registered": True,
                "configured": bool(self.model),
                "available": available,
                "status": "available" if available else "model_missing",
                "agent_id": self.agent_id,
                "task_agent_id": self.task_agent_id,
                "name": self.name,
                "provider": self.provider,
                "model": self.model,
                "models": models,
                "execution_state": "idle",
            }
        except (OSError, URLError, HTTPError, ValueError) as error:
            return {
                "registered": True,
                "configured": bool(self.model),
                "available": False,
                "status": "unavailable",
                "agent_id": self.agent_id,
                "task_agent_id": self.task_agent_id,
                "name": self.name,
                "provider": self.provider,
                "model": self.model,
                "error": str(error),
                "execution_state": "idle",
            }

    def execute(self, instruction: str, workspace: str, timeout: float = 180.0) -> AgentExecution:
        prompt = (
            "You are a documentation agent. Produce only the complete Markdown contents "
            "for a file named README.md. Do not call tools, claim to have written files, "
            "or use a code fence. The authorized output workspace is: " + workspace + "\n\n"
            "Task instruction:\n" + instruction
        )
        body = json.dumps({
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "think": False,
            "options": {"temperature": 0.2},
        }).encode("utf-8")
        request = Request(
            self.base_url + "/api/generate",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        started = time.monotonic()
        try:
            with urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            return AgentExecution(
                self.agent_id, payload.get("response", ""), "", 0,
                time.monotonic() - started, self.model,
            )
        except Exception as error:
            return AgentExecution(
                self.agent_id, "", str(error), 1,
                time.monotonic() - started, self.model, str(error),
            )
