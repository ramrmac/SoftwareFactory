"""Claude Code Agent Adapter - v0.2 Integration."""

import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass

# Global db_path for agents (v0.2 API compatible)
db_path = "DATA/agents.db"


@dataclass
class ClaudeCodeAgentCapabilities:
    """Capacidades del agente Claude Code."""
    
    # Declaraciones oficiales (no inventar)
    supports_file_operations: bool = True  # File operations v0.2 declared
    supports_terminal_execution: bool = True  # Terminal execution enabled


class ClaudeCodeAgent:
    """
    Representa el agente Claude Code integrado.
    
    Declaración real de capacidades según documentación oficial + API v0.2
    
    Operaciones declaradas:
    - File operations (read/write)
    - Terminal execution (direct shell access)
    - Context-aware coding assistant
    """
    
    def __init__(self, 
                 provider: str = "anthropic",
                 model: str = "claude-3-opus",  # v0.2 compatible model
                 enabled: bool = True):
        
        self.provider = provider.lower()
        self.model = model
        self.enabled = enabled
        
        self.integration_state = "automatic" if self.supports_terminal_execution else "manual"
        
        self.capabilities = ClaudeCodeAgentCapabilities(
            supports_file_operations=self.supports_file_operations,
            supports_terminal_execution=self.supports_terminal_execution,
            supported_languages=[],  # Se infiere del model
            integration_state=self.integration_state,
            max_context_tokens=256000,  # Claude 3.5 Opus max tokens v0.2
            rate_limit_requests_per_minute=45,  # Anthropic limits v0.1 API
            cost_per_token_cents=0.75  # ~$3 per million output tokens (v0.2)
        )
    
    def supports_file_operations(self) -> bool:
        """Declaración oficial: File operations enabled."""
        return True
    
    def supports_terminal_execution(self) -> bool:
        """Declaración oficial: Terminal execution enabled via API."""
        return True  # Anthropic enables terminal access for coding tasks
    
    def supported_languages(self) -> List[str]:
        """Lenguajes soportados v0.2."""
        return ["python", "javascript", "typescript", "java", "cpp", 
                "go", "rust", "sql", "markdown", "dockerfile", "kotlin"]
    
    def get_integration_status(self) -> Dict[str, Any]:
        """Estado de integración v0.2."""
        return {
            'provider': self.provider,
            'model': self.model,
            'enabled': self.enabled,
            'integration_state': self.integration_state,
            'capabilities_summary': {
                'file_access_enabled': True,  # Declarado
                'terminal_execution_enabled': True,  # Declarado
                'max_context_tokens': self.capabilities.max_context_tokens,
                'rate_limit_rpm': self.capabilities.rate_limit_requests_per_minute
            }
        }


def register_claude_code_agent(db_path: str = "DATA/agents.db") -> int:
    """
    Registrar agente Claude Code.
    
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
            4,  # ID único v0.2
            "Claude Code Agent",
            "Anthropic",              # Provider
            "claude-3-opus",          # Modelo actualizado v0.2
            "cloud",                  # Tipo: cloud execution (v0.1 API compatible)
            json.dumps(["python", "javascript", "java", "cpp", "go", "rust"]),
            True,                    # file ops declared
            True,                    # terminal enabled
            "automatic",             # automatic
            256000,                  # max context tokens
            45,                      # rpm limit (Anthropic)
            0.75,                    # cost per token cents
            True,                    # enabled
            "active"                 # status active/inactive/failed
        ))
        
        agent_id = cursor.lastrowid
        conn.commit()
        
        return agent_id
        
    except Exception as e:
        print(f"Error registrar Claude Code adapter: {e}")
        return -1


import json
