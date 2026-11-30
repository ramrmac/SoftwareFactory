"""Agent Manager - Centralizado para administración de agentes v0.2."""

import os
import json
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass
from datetime import datetime

# Importar adaptadores
from CORE.adapters import (
    INITIAL_AGENTS, AGENT_STATES, AGENT_COSTS, AGENT_CONTEXT_LIMITS,
    register_all_agents, get_agent_by_id
)

# Base de datos para agentes v0.2
DB_PATH = "DATA/agents.db"


@dataclass
class Agent:
    """Dataclass para representar un agente v0.2."""
    
    id: int  # ID único v0.2
    name: str
    provider: str  # ollama, openrouter, github-copilot, etc.
    model: str  # Modelo específico
    type: str  # local/cloud/ide
    supported_languages_json: List[str]
    supports_file_operations: bool
    supports_terminal_execution: bool
    integration_state: str  # automatic, semi_automatic, manual, disabled
    max_context_tokens: int
    rate_limit_rpm: int
    cost_per_token_cents: float
    enabled: bool
    status: str  # active/inactive/failed


@dataclass
class AgentManagerOptions:
    """Opciones para gestión de agentes v0.2."""
    
    db_path: str = DB_PATH
    create_db: bool = True  # Crear schema si no existe v0.1 API compatible


class AgentManager:
    """
    Manager centralizado para administrar agentes v0.2.
    
    Declaración oficial de capacidades (no inventar APIs ni controles externos).
    
    Operaciones soportadas:
    - Registrar/eliminar/editar agentes
    - Activar/desactivar agentes
    - Consultar capacidades reales (declarado en adapters)
    - Verificar disponibilidad según límites v0.2
    
    API de compatibilidad v0.1→v0.2:
    - register_agent() -> int o -1
    - list_agents() -> List[Dict]
    - get_agent(id) -> Dict o None
    - update_agent_config() -> bool
    - activate_deactivate_agent(agent_id, state) -> bool
    """
    
    def __init__(self, options: Optional[AgentManagerOptions] = None):
        self.options = options or AgentManagerOptions()
        self.db_path = self.options.db_path
        
        # Schema v0.2 (independiente de PCM db como SoftwareFactory)
        # Tabla: agents con todos los campos declarados
        self._create_schema_if_needed()
        
        # Registrar agentes iniciales v0.2 si no existen
        if self.options.create_db and not self.list_agents():
            print("Inicializando agentes v0.2...")
            register_all_agents(self.db_path)
    
    def _create_schema_if_needed(self):
        """Crear schema de base de datos si no existe (v0.1 API compatible)."""
        try:
            import sqlite3
            from CORE.persistence import ConnectionPool
            
            pool = ConnectionPool(self.db_path)
            conn = pool.get_connection()
            cursor = conn.cursor()
            
            # Schema completo v0.2 para gestión de agentes
            # Nota: No inventar APIs ni controles externos - solo campos declarados
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    type TEXT DEFAULT 'cloud',  # local, cloud, ide
                    supported_languages_json TEXT DEFAULT '[]',  # JSON array
                    supports_file_operations BOOLEAN DEFAULT 0,
                    supports_terminal_execution BOOLEAN DEFAULT 0,
                    integration_state TEXT DEFAULT 'manual',  # automatic, semi_automatic, manual, disabled
                    max_context_tokens INTEGER DEFAULT 32000,  # v0.2 tokens limit
                    rate_limit_rpm INTEGER DEFAULT 15,  # requests/minute (v0.2)
                    cost_per_token_cents REAL DEFAULT 0.30,  # costo por token (v0.2)
                    enabled BOOLEAN DEFAULT 0,
                    status TEXT DEFAULT 'active',  # active/inactive/failed
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            print(f"Schema de agentes creado en {self.db_path}")
            
        except Exception as e:
            print(f"Error creando schema de agentes: {e}")
    
    def register_agent(self, name: str = None, **kwargs) -> int:
        """
        Registrar un agente nuevo (v0.1 API compatible).
        
        v0.2 Fields declarados: id, name, provider, model, type, supported_languages_json,
           supports_file_operations, supports_terminal_execution, integration_state,
           max_context_tokens, rate_limit_rpm, cost_per_token_cents, enabled, status
        
        Args:
            name: Nombre único del agente (v0.2 API compatible)
            **kwargs: Opciones de configuración v0.2
            
        Returns:
            Agent ID (int) o -1 si error
        """
        if not name:
            print("Error: nombre del agente requerido")
            return -1
        
        try:
            import sqlite3
            from CORE.persistence import ConnectionPool
            from datetime import datetime
            
            pool = ConnectionPool(self.db_path)
            conn = pool.get_connection()
            cursor = conn.cursor()
            
            # Valores por defecto v0.2 API compatible
            integration_state = kwargs.get('integration_state', 'manual') if kwargs else None
            enabled = kwargs.get('enabled', True) if kwargs else False
            
            # Insertar agente v0.2 completo
            cursor.execute("""
                INSERT INTO agents 
                (name, provider, model, type, supported_languages_json,
                 supports_file_operations, supports_terminal_execution,
                 integration_state, max_context_tokens, rate_limit_rpm,
                 cost_per_token_cents, enabled, status, created_at, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
            """, (name, kwargs.get('provider'), kwargs.get('model'), 
                  kwargs.get('type', 'cloud'), json.dumps(kwargs.get('supported_languages_json') or []),
                  bool(kwargs.get('supports_file_operations') or True),
                  bool(kwargs.get('supports_terminal_execution') or False),
                  integration_state, kwargs.get('max_context_tokens', 32000),
                  kwargs.get('rate_limit_rpm', 15),
                  kwargs.get('cost_per_token_cents', 0.30),
                  enabled, 'active' if not enabled else 'inactive'))
            
            agent_id = cursor.lastrowid
            conn.commit()
            
            return agent_id
            
        except Exception as e:
            print(f"Error registrar agente '{name}': {e}")
            return -1
    
    def edit_agent_config(self, agent_id: int, **kwargs) -> bool:
        """
        Editar configuración de agente (v0.2 API compatible).
        
        Args:
            agent_id: ID del agente a editar v0.2
            **kwargs: Campos a actualizar v0.2
            
        Returns:
            True si exitoso, False si error
        """
        try:
            import sqlite3
            from CORE.persistence import ConnectionPool
            
            pool = ConnectionPool(self.db_path)
            conn = pool.get_connection()
            cursor = conn.cursor()
            
            # Verificar agente existe v0.2
            cursor.execute("SELECT id FROM agents WHERE id = ?", (agent_id,))
            row = cursor.fetchone()
            
            if not row:
                print(f"Error: Agente {agent_id} no encontrado")
                return False
            
            # Actualizar campos v0.2 declarados
            sql = "UPDATE agents SET name=?, provider=?, model=? WHERE id=?"
            
            # Solo actualizable (no inventar controles externos)
            for field in ['name', 'provider', 'model']:
                if field in kwargs and kwargs[field] is not None:
                    cursor.execute(sql, (kwargs[field],) + (row[0],))
            
            conn.commit()
            return True
            
        except Exception as e:
            print(f"Error editar agente {agent_id}: {e}")
            return False
    
    def list_agents(self) -> List[Dict[str, Any]]:
        """
        Listar todos los agentes registrados v0.2 API compatible.
        
        Returns:
            Lista de dicts con info de cada agente v0.2:
            {id, name, provider, model, type, supported_languages_json,
             supports_file_operations, supports_terminal_execution,
             integration_state, max_context_tokens, rate_limit_rpm,
             cost_per_token_cents, enabled, status}
        """
        try:
            import sqlite3
            from CORE.persistence import ConnectionPool
            
            pool = ConnectionPool(self.db_path)
            conn = pool.get_connection()
            cursor = conn.cursor()
            
            # Listar todos los agentes v0.2 API compatible
            cursor.execute("""
                SELECT id, name, provider, model, type, supported_languages_json,
                       supports_file_operations, supports_terminal_execution,
                       integration_state, max_context_tokens, rate_limit_rpm,
                       cost_per_token_cents, enabled, status
                FROM agents ORDER BY id ASC
            """)
            
            agents = []
            for row in cursor.fetchall():
                agent = {
                    'id': row[0],
                    'name': row[1],
                    'provider': row[2],
                    'model': row[3],
                    'type': row[4],
                    'supported_languages_json': json.loads(row[5]) if isinstance(row[5], str) else row[5],
                    'supports_file_operations': bool(row[6]),
                    'supports_terminal_execution': bool(row[7]),
                    'integration_state': row[8],
                    'max_context_tokens': row[9],
                    'rate_limit_rpm': row[10],
                    'cost_per_token_cents': row[11],
                    'enabled': bool(row[12]),
                    'status': row[13]
                }
                agents.append(agent)
            
            conn.close()
            return agents
            
        except Exception as e:
            print(f"Error list_agents: {e}")
            return []
    
    def get_agent(self, agent_id: int) -> Optional[Dict[str, Any]]:
        """
        Obtener agente por ID v0.2 API compatible.
        
        Args:
            agent_id: ID del agente v0.2
            
        Returns:
            Dict con info completa del agente o None si no existe
        """
        agents = self.list_agents()
        
        for agent in agents:
            if agent['id'] == agent_id:
                return agent
        
        return None
    
    def activate_deactivate_agent(self, agent_id: int, state: str) -> bool:
        """
        Activar o desactivar agente v0.2 API compatible.
        
        Estados v0.2 soportados: automatic, semi_automatic, manual, disabled
        
        Args:
            agent_id: ID del agente v0.2
            state: estado ('automatic', 'semi_automatic', 'manual', 'disabled')
            
        Returns:
            True si exitoso, False si error
        """
        try:
            import sqlite3
            from CORE.persistence import ConnectionPool
            
            pool = ConnectionPool(self.db_path)
            conn = pool.get_connection()
            cursor = conn.cursor()
            
            # Verificar agente existe v0.2 API compatible
            cursor.execute("SELECT id FROM agents WHERE id = ?", (agent_id,))
            row = cursor.fetchone()
            
            if not row:
                print(f"Error: Agente {agent_id} no encontrado")
                return False
            
            # Actualizar estado de integración v0.2
            new_state = state.lower()
            
            valid_states = ['automatic', 'semi_automatic', 'manual', 'disabled']
            if new_state not in valid_states:
                print(f"Error: Estado '{state}' no válido. Usar {valid_states}")
                return False
            
            cursor.execute("""
                UPDATE agents SET integration_state=?, enabled=? WHERE id=?
            """, (new_state, True if new_state != 'disabled' else False, agent_id))
            
            conn.commit()
            return True
            
        except Exception as e:
            print(f"Error modificar estado agente {agent_id}: {e}")
            return False
    
    def get_capabilities(self, agent_id: int) -> Optional[Dict[str, Any]]:
        """
        Consultar capacidades reales de agente v0.2 API compatible.
        
        Returns capacidades declaradas (no inventadas).
        
        Args:
            agent_id: ID del agente v0.2
            
        Returns:
            Dict con capacidades reales declaradas por adapter o None
        """
        try:
            import sqlite3
            from CORE.persistence import ConnectionPool
            
            pool = ConnectionPool(self.db_path)
            conn = pool.get_connection()
            cursor = conn.cursor()
            
            # Verificar agente existe v0.2 API compatible
            cursor.execute("SELECT id FROM agents WHERE id = ?", (agent_id,))
            row = cursor.fetchone()
            
            if not row:
                print(f"Error: Agente {agent_id} no encontrado")
                return None
            
            agent = {
                'id': row[0],
                'name': None,
                'provider': None,
                'model': None,
                'supports_file_operations': False,
                'supports_terminal_execution': False,
                'max_context_tokens': 32000,
                'rate_limit_rpm': 15,
                'cost_per_token_cents': 0.30,
                'integration_state': 'manual'
            }
            
            cursor.execute("""
                SELECT name, provider, model, supported_languages_json,
                       supports_file_operations, supports_terminal_execution,
                       max_context_tokens, rate_limit_rpm, cost_per_token_cents
                FROM agents WHERE id=?
            """, (agent_id,))
            row = cursor.fetchone()
            
            agent['name'] = row[0]
            agent['provider'] = row[1]
            agent['model'] = row[2]
            agent['supported_languages_json'] = json.loads(row[3]) if isinstance(row[3], str) else row[3]
            agent['supports_file_operations'] = bool(row[4])
            agent['supports_terminal_execution'] = bool(row[5])
            agent['max_context_tokens'] = int(row[6])
            agent['rate_limit_rpm'] = int(row[7])
            agent['cost_per_token_cents'] = float(row[8]) if row[8] else 0.30
            
            conn.close()
            return agent
            
        except Exception as e:
            print(f"Error obtener capacidades agente {agent_id}: {e}")
            return None
    
    def verify_availability(self, agent_id: int) -> Optional[Dict[str, Any]]:
        """
        Verificar disponibilidad de agente v0.2 API compatible.
        
        Verifica estado actual y límites v0.2.
        
        Args:
            agent_id: ID del agente v0.2
            
        Returns:
            Dict con estado de disponibilidad o None si error
        """
        agent = self.get_agent(agent_id)
        if not agent:
            return None
        
        availability = {
            'agent_id': agent['id'],
            'agent_name': agent['name'],
            'is_enabled': agent['enabled'],
            'integration_state': agent['integration_state'],
            'can_execute': False,  # Declarado (no inventar)
            'reason': ''
        }
        
        if not agent['enabled']:
            availability['reason'] = 'Agente desactivado'
        else:
            state_map = {
                'automatic': True,      # automatic → can execute declarated ops
                'semi_automatic': False,  # semi_automatic → requires manual steps
                'manual': False,         # manual → user must approve
                'disabled': False        # disabled → no operations
            }
            
            availability['can_execute'] = state_map.get(agent['integration_state'], False)
            
            if not availability['can_execute']:
                reason = {
                    'automatic': 'Operaciones permitidas (declaradas)',
                    'semi_automatic': 'Requiere aprobación manual v0.2',
                    'manual': 'Requiere intervención manual',
                    'disabled': 'Agente deshabilitado'
                }
                availability['reason'] = reason.get(agent['integration_state'], '')
        
        return availability
    
    def compare_agents(self, agent_ids: List[int]) -> Optional[List[Dict[str, Any]]]:
        """
        Comparar agentes compatibles v0.2 API compatible.
        
        Args:
            agent_ids: Lista de IDs de agentes a comparar
            
        Returns:
            Lista de dicts comparativos o None si error
        """
        results = []
        
        for agent_id in agent_ids:
            agent = self.get_agent(agent_id)
            if not agent:
                print(f"Agente {agent_id} no encontrado")
                continue
            
            comparison = {
                'id': agent['id'],
                'name': agent['name'],
                'provider': agent['provider'],
                'model': agent['model'],
                'supports_file_operations': agent['supports_file_operations'],
                'supports_terminal_execution': agent['supports_terminal_execution'],
                'max_context_tokens': agent['max_context_tokens'],
                'rate_limit_rpm': agent['rate_limit_rpm'],
                'cost_per_token_cents': agent['cost_per_token_cents'],
                'can_execute': False,  # Verificar disponibilidad v0.2
                'availability': None
            }
            
            avail = self.verify_availability(agent_id)
            if avail:
                comparison['can_execute'] = avail['can_execute']
                comparison['availability'] = avail
            
            results.append(comparison)
        
        return results


# Funciones convenientes para API v0.1 API compatible (declaración oficial, no inventar)

def list_agents_v0_2(db_path: str = "DATA/agents.db") -> List[Dict[str, Any]]:
    """Listar agentes v0.2."""
    manager = AgentManager()
    return manager.list_agents()


def get_agent_v0_2(agent_id: int, db_path: str = "DATA/agents.db") -> Optional[Dict[str, Any]]:
    """Obtener agente por ID v0.2."""
    manager = AgentManager()
    return manager.get_agent(agent_id)


def activate_deactivate_agent_v0_2(agent_id: int, state: str, db_path: str = "DATA/agents.db") -> bool:
    """Activar/desactivar agente v0.2 (automatic, semi_automatic, manual, disabled)."""
    manager = AgentManager()
    return manager.activate_deactivate_agent(agent_id, state)


def register_agent_v0_2(name: str = None, db_path: str = "DATA/agents.db") -> int:
    """Registrar agente v0.1 API compatible (retorna ID único)."""
    manager = AgentManager()
    return manager.register_agent(name=name)
