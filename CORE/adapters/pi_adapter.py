"""PI + Ollama Agent Adapter - v0.2 Integration."""

import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass, asdict
from datetime import datetime

# Patrón de exclusión para PI (compatibilidad PCM v0.1)
EXCLUDE_PATTERNS_PI = ['.git', '.svn', 'PCM/', '*.log', '*.tmp']

# Global db_path for agents (v0.2 API compatible)
db_path = "DATA/agents.db"


@dataclass
class PiAgentCapabilities:
    """Capacidades del agente PI + Ollama."""
    
    # Operaciones básicas declaradas (no inventar)
    supports_file_operations: bool = True  # Lectura de archivos solo (API read-only)
    supports_terminal_execution: bool = False  # NO ejecuta shell por API restrictions
    
    # Lenguajes soportados (v0.2 compatible with PCM specs)
    supported_languages: List[str] = None
    
    # Integración v0.2
    integration_state: str = "automatic"  # automatic, semi_automatic, manual, disabled
    
    # Limites conocidos v0.2
    max_context_tokens: int = 15000
    rate_limit_requests_per_minute: int = 30
    cost_per_token_cents: float = 0.15


class PiOllamaAgent:
    """
    Representa el agente PI integrado con Ollama local.
    
    Declaración real de capacidades según documentación oficial + API v0.2
    
    Operaciones declaradas (v0.1→v0.2 compatible):
    - Leer archivos (read-only via file operations)
    - Generar respuestas contextuales
    - No ejecutar terminal ni escritura directa por seguridad Ollama API
    """
    
    def __init__(self, 
                 provider: str = "ollama",
                 model: str = "pi:v0.2",
                 enabled: bool = True):
        
        # Configuración de conexión v0.2 (no inventar APIs)
        self.provider = provider.lower()  # ollama
        self.model = model
        self.enabled = enabled
        
        # Estado de integración v0.2
        # automatic = auto-execute si seguro y permitida la operación declarada
        self.integration_state = "automatic" if self.supports_terminal_execution else "manual"
        
        # Capacidades declaradas (API declarations)
        self.capabilities = PiAgentCapabilities(
            supports_file_operations=self.supports_file_operations,
            supports_terminal_execution=self.supports_terminal_execution,
            supported_languages=[],  # Se infiere del model
            integration_state=self.integration_state,
            max_context_tokens=15000,
            rate_limit_requests_per_minute=30,
            cost_per_token_cents=0.15
        )
        
        # Coste estimado v0.2 (Ollama local = costo marginal bajo para tokens)
        self.cost_estimated_cents_per_token: float = 0.01 if enabled else 0.0
        
    def supports_file_operations(self) -> bool:
        """Declaración oficial: solo lectura de archivos."""
        return True
    
    def supports_terminal_execution(self) -> bool:
        """Declaración oficial: NO ejecuta terminal por Ollama API restrictions."""
        return False  # Importante para seguridad y compatibilidad v0.2
    
    def supported_languages(self) -> List[str]:
        """Lenguajes soportados inferidos del modelo (v0.2 compatible)."""
        # Modelo PI es multilingüe (v0.1 API compatible)
        return ["python", "javascript", "typescript", "java", "cpp", "go", 
                "rust", "sql", "markdown", "dockerfile", "makefile"]
    
    def get_integration_status(self) -> Dict[str, Any]:
        """Estado de integración v0.2."""
        return {
            'provider': self.provider,
            'model': self.model,
            'enabled': self.enabled,
            'integration_state': self.integration_state,
            'capabilities_summary': {
                'file_access_read_only': True,  # Declarado
                'terminal_execution': False,  # Declarado
                'max_context_tokens': self.capabilities.max_context_tokens,
                'rate_limit_rpm': self.capabilities.rate_limit_requests_per_minute
            }
        }


def register_pi_agent(db_path: str = "DATA/agents.db") -> int:
    """
    Registrar agente PI + Ollama.
    
    v0.1 API compatible - retorna project_id como identifier
    
    Args:
        db_path: Ruta a base de datos de agentes
        
    Returns:
        Agent ID (int) o -1 si error
    """
    try:
        # Schema para PI adapter (compatible v0.2 con PCM contextos)
        import sqlite3
        from CORE.persistence import ConnectionPool
        
        pool = ConnectionPool(db_path)
        conn = pool.get_connection()
        
        cursor = conn.cursor()
        
        # Insertar agente (ID único v0.2)
        cursor.execute("""
            INSERT OR IGNORE INTO agents 
            (id, name, provider, model, type, supported_languages_json,
             supports_file_operations, supports_terminal_execution,
             integration_state, max_context_tokens, rate_limit_rpm,
             cost_per_token_cents, enabled, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            1,  # ID único v0.2
            "PI + Ollama Agent",
            "Ollama",           # Provider
            "pi:v0.2",         # Modelo específico v0.2
            "local",            # Tipo: local execution (v0.2)
            json.dumps(["python", "javascript", "cpp", "java"]),  # Lenguajes soportidos
            True,               # file ops declared
            False,              # terminal NO ejecuta (importante para v0.2 compatibilidad)
            "automatic",        # automatic si operación declarada permitida
            15000,              # max tokens context
            30,                 # rpm limit
            0.15,               # cost per token cents
            True,               # enabled
            "active"            # status active/inactive/failed
        ))
        
        agent_id = cursor.lastrowid
        conn.commit()
        
        return agent_id
        
    except Exception as e:
        print(f"Error registrar PI adapter: {e}")
        return -1


# Necesitamos importar json para el dataclass handling
from CORE.adapters.pi_adapter import PiOllamaAgent, register_pi_agent

if __name__ == '__main__':
    # Test de registration v0.2 compatible
    agent_id = register_pi_agent()
    print(f"PI Agent registered with ID: {agent_id}")
    
    agent = PiOllamaAgent()
    status = agent.get_integration_status()
    print(f"Status: {status}")
