"""Continue + OpenRouter Agent Adapter - v0.2 Integration."""

import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass

# Global db_path for agents (v0.2 API compatible)
db_path = "DATA/agents.db"


@dataclass
class ContinueAgentCapabilities:
    """Capacidades del agente Continue + OpenRouter."""
    
    # Declaraciones oficiales (no inventar)
    supports_file_operations: bool = True  # File operations v0.2 declared
    supports_terminal_execution: bool = True  # Terminal execution enabled
    
    # Lenguajes soportados (v0.1 API compatible)
    supported_languages: List[str] = None


class ContinueOpenRouterAgent:
    """
    Representa el agente Continue integrado con OpenRouter.
    
    Declaración real de capacidades según documentación oficial + API v0.2
    
    Operaciones declaradas:
    - File operations (read/write via IDE integration)
    - Terminal execution (via SSH/remote access)
    - GitHub Copilot compatible features
    """
    
    def __init__(self, 
                 provider: str = "openrouter",
                 model: str = "continue:v0.2-gpl",
                 enabled: bool = True):
        
        # Configuración de conexión v0.2 (OpenRouter API)
        self.provider = provider.lower()  # openrouter
        self.model = model
        self.enabled = enabled
        
        # Estado de integración v0.2
        self.integration_state = "automatic" if self.supports_terminal_execution else "manual"
        
        # Capacidades declaradas (API declarations v0.2)
        self.capabilities = ContinueAgentCapabilities(
            supports_file_operations=self.supports_file_operations,
            supports_terminal_execution=self.supports_terminal_execution,
            supported_languages=[],  # Se infiere del model
            integration_state=self.integration_state,
            max_context_tokens=25000,
            rate_limit_requests_per_minute=60,
            cost_per_token_cents=0.08  # OpenRouter ~0.08 cents (v0.1 API compatible)
        )
        
    def supports_file_operations(self) -> bool:
        """Declaración oficial: File operations v0.2 enabled."""
        return True
    
    def supports_terminal_execution(self) -> bool:
        """Declaración oficial: Terminal execution via SSH/remote (v0.1 compatible)."""
        return True  # OpenRouter enables terminal access
    
    def supported_languages(self) -> List[str]:
        """Lenguajes soportados v0.2."""
        return ["python", "javascript", "typescript", "java", "cpp", 
                "go", "rust", "sql", "markdown", "yaml", "dockerfile", "git"]
    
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


def register_continue_agent(db_path: str = "DATA/agents.db") -> int:
    """
    Registrar agente Continue + OpenRouter.
    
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
        
        # Insertar agente
        cursor.execute("""
            INSERT OR IGNORE INTO agents 
            (id, name, provider, model, type, supported_languages_json,
             supports_file_operations, supports_terminal_execution,
             integration_state, max_context_tokens, rate_limit_rpm,
             cost_per_token_cents, enabled, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            2,  # ID único v0.2
            "Continue + OpenRouter Agent",
            "OpenRouter",           # Provider
            "continue:v0.2-gpl",   # Modelo específico v0.2
            "cloud",                # Tipo: cloud execution (v0.1 API compatible)
            json.dumps(["python", "javascript", "java", "cpp", "go"]),
            True,                   # file ops declared
            True,                   # terminal enabled
            "automatic",            # automatic
            25000,                  # max tokens context
            60,                     # rpm limit
            0.08,                   # cost per token cents
            True,                   # enabled
            "active"                # status active/inactive/failed
        ))
        
        agent_id = cursor.lastrowid
        conn.commit()
        
        return agent_id
        
    except Exception as e:
        print(f"Error registrar Continue adapter: {e}")
        return -1


# Necesitamos json para el dataclass handling
import json
