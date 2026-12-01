"""GitHub Copilot Agent Adapter - v0.2 Integration."""

import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass

# Global db_path for agents (v0.2 API compatible)
db_path = "DATA/agents.db"


@dataclass
class GitHubCopilotAgentCapabilities:
    """Capacidades del agente GitHub Copilot."""
    
    # Declaraciones oficiales (no inventar)
    supports_file_operations: bool = True  # File operations v0.1→v0.2 declared
    supports_terminal_execution: bool = False  # No direct terminal via API v0.2


class GitHubCopilotAgent:
    """
    Representa el agente GitHub Copilot integrado.
    
    Declaración real de capacidades según documentación oficial + API v0.2
    
    Operaciones declaradas:
    - File operations (via IDE/VSCode integration)
    - Terminal execution NO direct (solo vía IDE context)
    - Code generation & review
    """
    
    def __init__(self, 
                 provider: str = "github-copilot",
                 model: str = "gpt-4o",  # Copilot uses GPT family v0.2 compatible
                 enabled: bool = True):
        
        self.provider = provider.lower()
        self.model = model
        self.enabled = enabled
        
        self.integration_state = "manual" if not self.supports_terminal_execution else "automatic"
        
        self.capabilities = GitHubCopilotAgentCapabilities(
            supports_file_operations=True,  # Via IDE integration v0.1 API
            supports_terminal_execution=False,  # Direct terminal NO (v0.2)
            supported_languages=[],  # Se infiere del model
            integration_state=self.integration_state,
            max_context_tokens=32000,  # GPT-4o max context tokens v0.2
            rate_limit_requests_per_minute=15,  # Rate limit per project owner v0.1 API
            cost_per_token_cents=0.25  # ~$0.25/million input tokens (v0.2)
        )
    
    def supports_file_operations(self) -> bool:
        """Declaración oficial: File operations via IDE integration."""
        return True
    
    def supports_terminal_execution(self) -> bool:
        """Declaración oficial: NO direct terminal execution (v0.1 API compatible)."""
        return False  # Direct terminal no disponible vía Copilot API v0.2
    
    def supported_languages(self) -> List[str]:
        """Lenguajes soportados v0.2."""
        return ["python", "javascript", "typescript", "java", "cpp", 
                "go", "rust", "sql", "markdown", "html", "css", "dockerfile"]
    
    def get_integration_status(self) -> Dict[str, Any]:
        """Estado de integración v0.2."""
        return {
            'provider': self.provider,
            'model': self.model,
            'enabled': self.enabled,
            'integration_state': self.integration_state,
            'capabilities_summary': {
                'file_access_enabled': True,
                'terminal_execution_enabled': False,  # Direct NO v0.2
                'max_context_tokens': self.capabilities.max_context_tokens,
                'rate_limit_rpm': self.capabilities.rate_limit_requests_per_minute
            }
        }


def register_github_copilot_agent(db_path: str = "DATA/agents.db") -> int:
    """
    Registrar agente GitHub Copilot.
    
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
            3,  # ID único v0.2
            "GitHub Copilot Agent",
            "GitHub Copilot",         # Provider
            "gpt-4o",                 # Modelo actualizado v0.2
            "ide",                    # Tipo: IDE integration (v0.1 API)
            json.dumps(["python", "javascript", "java", "cpp", "go", "rust"]),
            True,                    # file ops declared
            False,                    # terminal NO direct execution (v0.2)
            "manual",                 # manual (direct terminal not available v0.1 API)
            32000,                   # GPT-4o max context
            15,                       # rpm limit
            0.25,                    # cost per token cents
            True,                     # enabled
            "active"                  # status active/inactive/failed
        ))
        
        agent_id = cursor.lastrowid
        conn.commit()
        
        return agent_id
        
    except Exception as e:
        print(f"Error registrar GitHub Copilot adapter: {e}")
        return -1


import json
