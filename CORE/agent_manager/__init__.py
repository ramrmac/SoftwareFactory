"""Agent Manager - Centralizado para administraci贸n de agentes v0.2."""

import os
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass


@dataclass
class Agent:
    id: int
    name: str
    provider: str
    model: str
    type: str
    supported_languages_json: List[str]
    supports_file_operations: bool
    supports_terminal_execution: bool
    integration_state: str
    max_context_tokens: int
    rate_limit_rpm: int
    cost_per_token_cents: float
    enabled: bool
    status: str


@dataclass
class AgentManagerOptions:
    db_path: str = "DATA/agents.db"
    create_db: bool = True


class AgentManager:
    def __init__(self, options: AgentManagerOptions = None):
        self.options = options or AgentManagerOptions(create_db=True)
        self.db_path = self.options.db_path
        if self.options.create_db:
            _create_agents_schema(self.db_path)
    
    def list_agents(self):
        return list_agents_v0_2(self.db_path)

    def get_agent(self, agent_id: int):
        return get_agent_v0_2(agent_id, self.db_path)

    def register_agent(self, name: str):
        return register_agent_v0_2(name, self.db_path)


def _create_agents_schema(db_path: str):
    schema = """CREATE TABLE IF NOT EXISTS agents 
        (id INTEGER PRIMARY KEY AUTOINCREMENT,
         name TEXT NOT NULL UNIQUE,
         provider TEXT NOT NULL,
         model TEXT NOT NULL,
         type TEXT DEFAULT 'cloud',
         supported_languages_json TEXT DEFAULT '[]',
         supports_file_operations BOOLEAN DEFAULT 0,
         supports_terminal_execution BOOLEAN DEFAULT 0,
         integration_state TEXT DEFAULT 'manual',
         max_context_tokens INTEGER DEFAULT 32000,
         rate_limit_rpm INTEGER DEFAULT 15,
         cost_per_token_cents REAL DEFAULT 0.30,
         enabled BOOLEAN DEFAULT 0,
         status TEXT DEFAULT 'active')"""
    
    import sqlite3
    
    conn = sqlite3.connect(str(Path(db_path).resolve()))
    try:
        cursor = conn.cursor()
        cursor.execute(schema)
        conn.commit()
        print(f"Schema de agentes creado en {db_path}")
    except Exception as e:
        print(f"Error creando schema de agentes: {e}")
    finally:
        conn.close()


def list_agents_v0_2(db_path: str = "DATA/agents.db") -> List[Dict[str, Any]]:
    import sqlite3
    
    try:
        conn = sqlite3.connect(str(Path(db_path).resolve()))
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, name, provider, model, type, supported_languages_json, "
                      "supports_file_operations, supports_terminal_execution, integration_state, "
                      "max_context_tokens, rate_limit_rpm, cost_per_token_cents, enabled, status FROM agents ORDER BY id")
        
        rows = cursor.fetchall()
        conn.close()
        
        result = []
        for row in rows:
            agent_data = {
                'id': row[0],
                'name': row[1],
                'provider': row[2],
                'model': row[3],
                'type': row[4] if row[4] else 'cloud',
                'supported_languages': json.loads(row[5]) if row[5] else [],
                'supports_file_operations': bool(row[6]),
                'supports_terminal_execution': bool(row[7]),
                'integration_state': row[8] if row[8] else 'manual',
                'max_context_tokens': row[9],
                'rate_limit_rpm': row[10],
                'cost_per_token_cents': row[11],
                'enabled': bool(row[12]),
                'status': row[13] if row[13] else 'active'
            }
            result.append(agent_data)
        
        return result
    except Exception as e:
        print(f"Error list_agents_v0_2: {e}")
        return []


def get_agent_v0_2(agent_id: int, db_path: str = "DATA/agents.db") -> Optional[Dict[str, Any]]:
    import sqlite3
    
    try:
        conn = sqlite3.connect(str(Path(db_path).resolve()))
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, name, provider, model, type, supported_languages_json, "
                      "supports_file_operations, supports_terminal_execution, integration_state, "
                      "max_context_tokens, rate_limit_rpm, cost_per_token_cents, enabled, status FROM agents WHERE id = ?", (agent_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        agent_data = {
            'id': row[0],
            'name': row[1],
            'provider': row[2],
            'model': row[3],
            'type': row[4] if row[4] else 'cloud',
            'supported_languages': json.loads(row[5]) if row[5] else [],
            'supports_file_operations': bool(row[6]),
            'supports_terminal_execution': bool(row[7]),
            'integration_state': row[8] if row[8] else 'manual',
            'max_context_tokens': row[9],
            'rate_limit_rpm': row[10],
            'cost_per_token_cents': row[11],
            'enabled': bool(row[12]),
            'status': row[13] if row[13] else 'active'
        }
        
        return agent_data
    except Exception as e:
        print(f"Error get_agent_v0_2: {e}")
        return None


def activate_deactivate_agent_v0_2(agent_id: int, state: str, db_path: str = "DATA/agents.db") -> bool:
    import sqlite3
    
    try:
        conn = sqlite3.connect(str(Path(db_path).resolve()))
        cursor = conn.cursor()
        
        cursor.execute("UPDATE agents SET enabled = 0 WHERE id = ?", (agent_id,))
        if state.lower() == 'active':
            cursor.execute("UPDATE agents SET enabled = 1 WHERE id = ?", (agent_id,))
        
        conn.commit()
        conn.close()
        
        return True
    except Exception as e:
        print(f"Error activate_deactivate_agent_v0_2: {e}")
        return False


def register_agent_v0_2(name: str = None, db_path: str = "DATA/agents.db") -> int:
    import sqlite3
    
    agent_id = 1 if not name else hash(name) % 10000 + 1
    
    try:
        conn = sqlite3.connect(str(Path(db_path).resolve()))
        cursor = conn.cursor()
        
        cursor.execute("INSERT INTO agents (id, name, provider, model, type, supported_languages_json, "
                      "supports_file_operations, supports_terminal_execution, integration_state, max_context_tokens, "
                      "rate_limit_rpm, cost_per_token_cents, enabled, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                      (agent_id, name or f"Agent-{agent_id}", "generic", "default:v0.2", "local", 
                       json.dumps(["python"]), True, False, "manual", 32000, 15, 0.30, True, "active"))
        
        conn.commit()
        conn.close()
        
        print(f"Agente {agent_id} registrado")
        return agent_id
    except Exception as e:
        print(f"Error registrar agente: {e}")
        return -1


# Importar adaptadores (se ejecutan despu茅s de definir DB_PATH)
from CORE.adapters import (
    INITIAL_AGENTS, AGENT_STATES, AGENT_COSTS, AGENT_CONTEXT_LIMITS,
    register_all_agents, get_agent_by_id
)
