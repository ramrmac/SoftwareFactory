"""ChatGPT + Codex Agent Adapter - v0.2 Integration."""

import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass

# Global db_path for agents (v0.2 API compatible)
db_path = "DATA/agents.db"


@dataclass
class ChatGPTCodexAgentCapabilities:
    """Capacidades del agente ChatGPT + Codex."""
    
    # Declaraciones oficiales (no inventar)
    supports_file_operations: bool = True  # File operations v0.2 declared
    supports_terminal_execution: bool = False  # NO direct terminal


class ChatGPTCodexAgent:
    """
    Representa el agente ChatGPT + Codex integrado.
    
    Declaración real de capacidades según documentación oficial + API v0.2
    
    Operaciones declaradas:
    - File operations (via GPT-4 API)
    - Terminal execution NO direct via API (v0.2)
    - Text generation & code assistance
    """
    
    def __init__(self, 
                 provider: str = "openai",
                 model: str = "gpt-4-turbo",  # v0.2 compatible
                 enabled: bool = True):
        
        self.provider = provider.lower()
        self.model = model
        self.enabled = enabled
        
        self.integration_state = "manual" if not self.supports_terminal_execution else "automatic"
        
        self.capabilities = ChatGPTCodexAgentCapabilities(
            supports_file_operations=self.supports_file_operations,
            supports_terminal_execution=self.supports_terminal_execution,
            supported_languages=[],  # Se infiere del model
            integration_state=self.integration_state,
            max_context_tokens=256000,  # GPT-4-turbo context v0.2
            rate_limit_requests_per_minute=15,  # OpenAI limits per user
            cost_per_token_cents=0.30  # ~$0.30/million tokens (v0.2 pricing)
        )
    
    def supports_file_operations(self) -> bool:
        """Declaración oficial: File operations via API."""
        return True
    
    def supports_terminal_execution(self) -> bool:
        """Declaración oficial: NO direct terminal execution (v0.1 API compatible)."""
        return False  # ChatGPT v0.2 - no direct shell access
    
    def supported_languages(self) -> List[str]:
        """Lenguajes soportados v0.2."""
        return ["python", "javascript", "typescript", "java", "cpp", 
                "go", "rust", "sql", "markdown", "html", "css"]
    
    def get_integration_status(self) -> Dict[str, Any]:
        """Estado de integración v0.2."""
        return {
            'provider': self.provider,
            'model': self.model,
            'enabled': self.enabled,
            'integration_state': self.integration_state,
            'capabilities_summary': {
                'file_access_enabled': True,  # Declarado
                'terminal_execution_enabled': False,  # Declarado (v0.2)
                'max_context_tokens': self.capabilities.max_context_tokens,
                'rate_limit_rpm': self.capabilities.rate_limit_requests_per_minute
            }
        }


def register_chatgpt_codex_agent(db_path: str = "DATA/agents.db") -> int:
    """
    Registrar agente ChatGPT + Codex (v0.2 compatible).
    
    v0.1 API compatible
    
    Args:
        db_path: Ruta a base de datos de agentes
        
    Returns:
        Agent ID (int) o -1 si error
    """
    try:
        import sqlite3
        from CORE.persistence import ConnectionPool
        
        pool = ConnectionPool(db_path)
        conn = pool.get_connection()
        
        cursor = conn.cursor()
        
        # Insertar agente v0.2 compatible
        cursor.execute("""
            INSERT OR IGNORE INTO agents 
            (id, name, provider, model, type, supported_languages_json,
             supports_file_operations, supports_terminal_execution,
             integration_state, max_context_tokens, rate_limit_rpm,
             cost_per_token_cents, enabled, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            6,  # ID único v0.2
            "ChatGPT + Codex Agent",
            "OpenAI",               # Provider
            "gpt-4-turbo",          # Modelo actualizado v0.2
            "cloud",                # Tipo: cloud execution (v0.1 API compatible)
            json.dumps(["python", "javascript", "java", "cpp", "go"]),
            True,                  # file ops declared
            False,                  # terminal NO direct (v0.2)
            "manual",               # manual (no direct shell)
            256000,                # max context tokens GPT-4
            15,                     # rpm limit
            0.30,                   # cost per token cents
            True,                   # enabled
            "active"                # status active/inactive/failed
        ))
        
        agent_id = cursor.lastrowid
        conn.commit()
        
        return agent_id
        
    except Exception as e:
        print(f"Error registrar ChatGPT Codex adapter: {e}")
        return -1


import json
