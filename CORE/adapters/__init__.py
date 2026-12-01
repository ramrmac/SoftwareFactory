"""Agent Adapters - v0.2 Integration Module."""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from CORE.persistence import ConnectionPool

db_path = "DATA/agents.db"  # Global db path for agents v0.2

# Adaptadores de agentes declarados (no inventar APIs ni capacidades)
from CORE.adapters.pi_adapter import PiOllamaAgent, register_pi_agent as register_pi
from CORE.adapters.continue_adapters import ContinueOpenRouterAgent, register_continue_agent as register_continue
from CORE.adapters.github_copilot_adapter import GitHubCopilotAgent, register_github_copilot_agent as register_github_copilot
from CORE.adapters.claude_code_adapter import ClaudeCodeAgent, register_claude_code_agent as register_claude
from CORE.adapters.antigravity_adapter import AntigravityAgent, register_antigravity_agent as register_antigravity  # v0.3 experimental
from CORE.adapters.codex_adapter import ChatGPTCodexAgent, register_chatgpt_codex_agent as register_gpt  # Codex/GPT-4

# Definición de agentes iniciales (para selección)
INITIAL_AGENTS = [
    {"name": "pi:ollama", "id": 1},           # PI + Ollama local v0.2
    {"name": "continue:openrouter", "id": 2}, # Continue + OpenRouter v0.2
    {"name": "github-copilot", "id": 3},      # Copilot GPT-4 v0.2
    {"name": "claude-code:anthropic", "id": 4},  # Claude Code v0.2
    {"name": "antigravity:v0.3", "id": 5},     # Antigravity (experimental)
    {"name": "chatgpt:gpt-4-turbo", "id": 6}, # ChatGPT + Codex v0.2
]

# Estado de integración por agente v0.2
AGENT_STATES = {
    "pi:ollama": "automatic",       # automatic si operación declarada permitida
    "continue:openrouter": "automatic",  # terminal enabled → automatic
    "github-copilot": "manual",      # direct terminal NO (v0.2)
    "claude-code:anthropic": "automatic",  # terminal enabled → automatic
    "antigravity:v0.3": "manual",    # experimental, terminal NO (v0.2)
    "chatgpt:gpt-4-turbo": "manual",  # direct shell NO (v0.2)
}

# Costes estimados v0.2
AGENT_COSTS = {
    "pi:ollama": 0.01,              # Ollama local marginal
    "continue:openrouter": 0.08,    # OpenRouter ~$0.08/million
    "github-copilot": 0.25,         # GPT-4 cost per million
    "claude-code:anthropic": 0.75,  # Claude ~$3/million output
    "antigravity:v0.3": 1.5,        # Premium pricing
    "chatgpt:gpt-4-turbo": 0.30,    # GPT-4-turbo
}

# Límites de tokens context v0.2
AGENT_CONTEXT_LIMITS = {
    "pi:ollama": 15000,
    "continue:openrouter": 25000,
    "github-copilot": 32000,
    "claude-code:anthropic": 256000,  # Claude 3.5 Opus max
    "antigravity:v0.3": 32000,       # v0.3 beta (experimental)
    "chatgpt:gpt-4-turbo": 256000,   # GPT-4 max
}


def register_all_agents(db_path: str = "DATA/agents.db") -> List[Dict[str, int]]:
    """
    Registrar todos los agentes iniciales v0.2.
    
    Args:
        db_path: Ruta a base de datos de agentes
        
    Returns:
        Lista de dicts {name: agent_id} para todos los agentes registrados
    """
    registered_agents = []
    
    for agent_info in INITIAL_AGENTS:
        agent_name = agent_info["name"]
        agent_id = -1
        
        # Mapeo name → función de registro v0.2 API compatible
        if "pi" in agent_name.lower():
            agent_id = register_pi()
        elif "continue" in agent_name.lower():
            agent_id = register_continue()
        elif "github-copilot" in agent_name.lower():
            agent_id = register_github_copilot()
        elif "claude-code" in agent_name.lower():
            agent_id = register_claude()
        elif "antigravity" in agent_name.lower():
            agent_id = register_antigravity()
        elif "chatgpt" in agent_name.lower() or "codex" in agent_name.lower():
            agent_id = register_gpt()
        
        if agent_id >= 0:
            registered_agents.append({
                'name': agent_name,
                'id': agent_id,
                'provider': agent_info.get('provider', ''),
                'model': agent_info.get('model', ''),
                'type': 'v0.2_integration' if agent_id > 3 else 'v0.1_api_compatible'
            })
        else:
            print(f"Error registrar agente {agent_name}")
    
    return registered_agents


def get_agent_by_id(agent_id: int) -> Optional[Dict[str, Any]]:
    """
    Obtener agente por ID (v0.2 API compatible).
    
    Args:
        agent_id: ID del agente v0.2
        
    Returns:
        Dict con info del agente o None si no existe
    """
    conn = ConnectionPool(db_path="DATA/agents.db").get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM agents WHERE id = ?", (agent_id,))
        row = cursor.fetchone()
        
        if not row:
            return None
        
        # Devolver dict con todos los campos v0.2
        return {
            'id': row[0],
            'name': row[1],
            'provider': row[2],
            'model': row[3],
            'type': row[4],
            'supported_languages_json': json.loads(row[5]),
            'supports_file_operations': bool(row[6]),
            'supports_terminal_execution': bool(row[7]),
            'integration_state': row[8],
            'max_context_tokens': row[9],
            'rate_limit_rpm': row[10],
            'cost_per_token_cents': row[11],
            'enabled': bool(row[12]),
            'status': row[13]
        }
    except Exception as e:
        print(f"Error obtener agente: {e}")
        return None
    
    finally:
        conn.close()
