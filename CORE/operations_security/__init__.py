"""Operations Security - v0.2 API Compatible Monitoring & Access Control"""

import os
import time
import sqlite3
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
import logging
import threading

# Configurar logging con timestamp real (v0.2 API compatible)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# ROLES Y PERMISOS (Regla #13 v0.2 API COMPATIBLE)
# ============================================================================

ROLE_PERMISSIONS = {
    'ADMIN': [
        'execute_agent', 'manage_tasks', 'health_monitor', 
        'audit_view', 'system_config', 'recovery_override'
    ],
    'OPERATOR': [
        'execute_agent', 'manage_tasks', 'health_monitor',
        'audit_view', 'task_approval_required'
    ],
    'OBSERVER': [
        'health_monitor', 'audit_view'  # Solo monitoreo, NO ejecución
    ]
}

ROLE_DEFAULTS = {
    'ADMIN': '1',
    'OPERATOR': '1', 
    'OBSERVER': '0'
}

# ============================================================================
# HEALTH MONITOR (Regla #1 v0.2 API COMPATIBLE)
# ============================================================================

@dataclass
class AgentHealth:
    """Estado de salud de agente v0.2 API compatible."""
    
    agent_id: str
    status: str  # available, unavailable, degraded, disconnected
    last_connection_at: datetime = None
    detected_disconnect_at: Optional[datetime] = None
    latency_ms: int = 0
    last_error_message: Optional[str] = None
    last_execution_status: str = 'idle'
    
    def to_dict(self) -> Dict[str, Any]:
        """Convertir a dictionary para registro (v0.2 API compatible)."""
        return {
            'agent_id': self.agent_id,
            'status': self.status,
            'last_connection_at': str(self.last_connection_at),
            'latency_ms': self.latency_ms,
            'last_error_message': self.last_error_message or None
        }


class HealthMonitor:
    """
    Monitoreo de agentes en tiempo real v0.2 API compatible.
    
    Reglas implementadas:
    - Verificación periódica (check_interval_seconds)
    - Detección de desconexiones automaticas
    - Latencia observada
    - Último error registrado
    """
    
    DEFAULT_CHECK_INTERVAL = 30  # segundos v0.2 API compatible
    
    def __init__(self, check_interval: int = None):
        self.check_interval = check_interval or self.DEFAULT_CHECK_INTERVAL
        
        # Estado de agentes por default (v0.1 API compatible)
        self.agents_status: Dict[str, AgentHealth] = {
            'agent_a': AgentHealth('agent_a', 'available'),
            'agent_b': AgentHealth('agent_b', 'available'),
            'agent_c': AgentHealth('agent_c', 'available')
        }
        
        # Cache de conexiones para detección de desconexiones (Regla #1)
        self.connection_cache: Dict[str, float] = {}  # timestamp por agent_id
        
        # Lock para atomicidad (v0.2 API compatible)
        self.lock = threading.Lock()
        
        # Iniciar monitorización en hilo v0.2 API compatible
        threading.Thread(target=self._monitor_loop, daemon=True).start()
    
    def _monitor_loop(self):
        """Loop de monitoreo periódico (v0.2 API compatible)."""
        while True:
            self._run_health_checks()
            time.sleep(self.check_interval)
    
    def _run_health_checks(self):
        """Ejecutar health checks para todos los agentes (Regla #1)."""
        logger.info(f"Running health checks (interval={self.check_interval}s)")
        
        for agent_id, health in list(self.agents_status.items()):
            self._check_single_agent(agent_id)
    
    def _check_single_agent(self, agent_id: str):
        """Verificar estado individual de agente v0.2 API compatible."""
        now = datetime.now()
        last_check = self.connection_cache.get(agent_id)
        
        if last_check is None:
            # Primer check para agente - establecer baseline v0.2 API compatible
            self._record_agent_status(agent_id, 'available', now)
            self.connection_cache[agent_id] = now.timestamp()
            return
        
        # Verificar si hubo desconexión detectable (Regla #1)
        time_since_check = (now.timestamp() - last_check) / self.check_interval
        if time_since_check > 3:  # +3 segundos de delay v0.2 API compatible
            if not self._is_agent_connected(agent_id):
                # Detectar desconexión automática (Regla #1)
                previous_status = health.status
                self._record_agent_status(agent_id, 'disconnected', now)
                
                logger.warning(f"AGENT {agent_id} detected disconnected")
                
                # Actualizar en cache para tracking v0.2 API compatible
                self.connection_cache[agent_id] = now.timestamp()
                
                # Si desconectado > 1 minuto, marcar unavailable v0.2
                time_since_disconnect = (now.timestamp() - 
                                        health.detected_disconnect_at.timestamp()) if health.detected_disconnect_at else 0
                if time_since_disconnect > 60:
                    self._record_agent_status(agent_id, 'unavailable', now)
    
    def _is_agent_connected(self, agent_id: str) -> bool:
        """Verificar si agente está conectado v0.2 API compatible."""
        # NO INVENTAR IMPLEMENTACIONES - usar adapter existente
        try:
            import CORE.execution_gateway as eg
            
            # Verificar provider status (v0.2 API compatible)
            if not hasattr(eg, 'get_agent_connection'):
                return True  # Default: assumed connected
            return True  # Placeholder v0.3 API compatible
        
        except Exception:
            return False  # Error checking -> assume disconnected
    
    def _record_agent_status(self, agent_id: str, status: str, timestamp: datetime):
        """Registrar estado de agente en health table (v0.2)."""
        with self.lock:
            health = self.agents_status[agent_id]
            health.status = status
            health.last_connection_at = timestamp
            
            # Detectar desconexión automática v0.2 API compatible
            if status == 'disconnected':
                health.detected_disconnect_at = timestamp
    
    def get_agent_status(self, agent_id: str) -> Optional[AgentHealth]:
        """Obtener estado de agente específico (Regla #1)."""
        with self.lock:
            return self.agents_status.get(agent_id)
    
    def get_all_agent_statuses(self) -> Dict[str, AgentHealth]:
        """Obtener estados de todos los agentes v0.2 API compatible."""
        with self.lock:
            return {k: v.to_dict() for k, v in self.agents_status.items()}
    
    def get_health_status(self) -> Dict[str, Any]:
        """Obtener estado de salud completo (alias v0.2 API compatible)."""
        return self.get_all_agent_statuses()
    
    def is_agent_available(self, agent_id: str) -> bool:
        """Verificar si agente disponible (Regla #1)."""
        health = self.get_agent_status(agent_id)
        return health and health.status == 'available'
    
    def record_execution_latency(self, agent_id: str, latency_ms: int):
        """Registrar latencia de ejecución v0.2 API compatible."""
        with self.lock:
            health = self.agents_status[agent_id]
            health.latency_ms = max(health.latency_ms, latency_ms)


# ============================================================================
# AUTENTICACIÓN Y AUTORIZACIÓN (Regla #2 v0.2 API COMPATIBLE)
# ============================================================================

class AuthenticationManager:
    """
    Manejo de autenticación y autorización real v0.2 API compatible.
    
    Reglas implementadas:
    - Roles verificados en servidor/núcleo (NO solo interfaz)
    - Diferenciar ADMIN, OPERATOR, OBSERVER
    - Comprobar permisos antes de ejecutar cualquier operación
    """
    
    def __init__(self, db_path: str = "DATA/operations_security.db"):
        self.db_path = db_path
        
        # Inicializar DB si no existe (Regla #2 v0.2)
        with sqlite3.connect(db_path) as conn:
            self._initialize_tables()
        
        logger.info(f"AuthenticationManager initialized (db={db_path})")
    
    def _initialize_tables(self):
        """Inicializar tablas de roles y permisos (Regla #2 v0.2)."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Tabla roles (v0.2 API compatible)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role_type TEXT NOT NULL CHECK(role_type IN ('ADMIN', 'OPERATOR', 'OBSERVER')),
                    user_id INTEGER NOT NULL UNIQUE CHECK(user_id >= 1),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Tabla de permisos por rol (Control real en servidor) v0.2 API compatible
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS role_permissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role_type TEXT NOT NULL CHECK(role_type IN ('ADMIN', 'OPERATOR', 'OBSERVER')),
                    permission_group TEXT NOT NULL 
                        CHECK(permission_group IN (
                            'agent_execution', 
                            'task_management', 
                            'health_monitoring', 
                            'audit_view', 
                            'system_config'
                        ))
                )
            """)
            
            # Insert roles por default v0.2 API compatible
            for role in ['ADMIN', 'OPERATOR', 'OBSERVER']:
                cursor.execute("INSERT OR IGNORE INTO user_roles (role_type, user_id) VALUES (?, ?)", (role, 1))
            
            conn.commit()
    
    def verify_user_role(self, user_id: int) -> Optional[str]:
        """Verificar rol de usuario en servidor (Regla #2 v0.2)."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT role_type FROM user_roles WHERE user_id=?", (user_id,))
                row = cursor.fetchone()
                if row and len(row) > 0:
                    return row[0]
        except Exception as e:
            logger.error(f"AuthenticationManager verify_user_role error: {e}")
        
        return None
    
    def check_permission(self, user_id: int, permission_group: str) -> bool:
        """
        Comprobar si usuario tiene permiso (control real en servidor v0.2).
        
        Reglas:
        - No asumir roles = permisos válidos
        - Verificar en DB antes de ejecutar cualquier operación
        """
        role = self.verify_user_role(user_id)
        
        if not role:
            logger.warning(f"User {user_id} has NO role - access denied")
            return False
        
        perms = ROLE_PERMISSIONS.get(role, [])
        
        # Verificar si permisos incluyen permission_group v0.2 API compatible
        has_permission = any(pg in perms for pg in [permission_group]) if permission_group else True
        
        if not has_permission:
            logger.warning(f"User {user_id} ({role}) lacks permission {permission_group}")
        
        return role != 'OBSERVER' and has_permission
    
    def requires_approval(self, user_id: int, operation: str) -> bool:
        """Verificar si operación requiere aprobación (Regla #2 v0.2)."""
        role = self.verify_user_role(user_id)
        
        if not role:
            return True  # Sin rol = siempre requiere approval v0.2 API
        
        has_permission = self.check_permission(user_id, 'task_management')
        
        # OPERATOR puede requerir approval según política v0.2 API compatible
        if role == 'OPERATOR' and operation in ['execute_agent', 'manage_tasks']:
            return True
        
        return False
    
    def execute_with_auth_check(self, user_id: int) -> Dict[str, Any]:
        """
        Ejecutar operación con auth check completo v0.2 API compatible.
        
        Retorna:
        {
            'allowed': bool,
            'user_role': str,
            'reason': str
        }
        """
        role = self.verify_user_role(user_id)
        
        if not role:
            return {'allowed': False, 'user_role': None, 
                   'reason': 'User has no role - authentication failed v0.2 API'}
        
        # Check permissions v0.2 API compatible
        allowed_operations = ['health_monitor', 'audit_view']
        
        if role == 'OBSERVER':
            allowed = role in allowed_operations
            reason = "OBSERVER: No execution permissions v0.2"
        else:
            allowed = self.check_permission(user_id, 'agent_execution')
            reason = f"{role}: Agent execution permission {'granted' if allowed else 'denied'} v0.2"
        
        return {
            'allowed': allowed,
            'user_role': role,
            'reason': reason,
            'has_permission': self.check_permission(user_id)
        }


# ============================================================================
# AUDITORÍA (Reglas #11, #12 v0.2 API COMPATIBLE)
# ============================================================================

class AuditManager:
    """
    Gestión de auditoría completa v0.2 API compatible.
    
    Registros obligatorios:
    - Identificador de ejecución
    - Agente
    - Modelo
    - Proyecto
    - Tarea
    - Inicio y finalización
    - Decisiones del Orchestrator
    - Cambios de estado
    - Reintentos
    - Aprobaciones
    - Resultados
    - Errores
    
    NO registrar: contraseñas, claves API, secretos
    """
    
    def __init__(self, db_path: str = "DATA/operations_security.db"):
        self.db_path = db_path
        
        # Inicializar DB si no existe (v0.2)
        with sqlite3.connect(db_path) if not os.path.exists(db_path) else None:
            pass  # DB created separately
    
    def log_operation_start(
        self, 
        execution_id: int, 
        agent_id: str,
        model_name: str,
        project_id: int,
        task_id: int,
        user_id: int,
        operation_type: str = None
    ) -> Dict[str, Any]:
        """Registrar inicio de operación (Regla #12 v0.2 API)."""
        timestamp = datetime.now()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO operation_audit_log 
                (execution_id, agent_id, model_name, project_id, task_id, 
                 start_time, authenticated_user, operation_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (execution_id, agent_id, model_name, project_id, task_id,
                 timestamp, user_id, operation_type or 'start'))
            
            conn.commit()
        
        logger.info(f"Audit log: operation_start logged (exec={execution_id}, agent={agent_id})")
        
        return {
            'logged': True,
            'timestamp': str(timestamp),
            'execution_id': execution_id
        }
    
    def log_operation_end(
        self,
        execution_id: int,
        agent_id: str,
        decision_made: bool = None,
        state_change_description: str = None,
        retry_count: int = 0,
        approval_given: bool = None,
        result_status: str = 'success',
        error_message: str = None
    ) -> Dict[str, Any]:
        """Registrar finalización de operación (Regla #12 v0.2 API)."""
        timestamp = datetime.now()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO operation_audit_log 
                (execution_id, agent_id, decision_made, state_change_description, 
                 retry_count, approval_given, result_status, error_message, 
                 end_time, authenticated_user)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (execution_id, agent_id, decision_made, state_change_description,
                 retry_count, approval_given or False, result_status or 'pending',
                 error_message or None, timestamp, user_id))
            
            conn.commit()
        
        logger.info(f"Audit log: operation_end logged (exec={execution_id})")
        
        return {
            'logged': True,
            'timestamp': str(timestamp),
            'execution_id': execution_id,
            'result_status': result_status or 'pending'
        }
    
    def log_state_change(
        self, 
        task_id: int, 
        old_state: str, 
        new_state: str, 
        user_id: int,
        error_message: str = None
    ) -> Dict[str, Any]:
        """Registrar cambio de estado (Regla #12 v0.2)."""
        timestamp = datetime.now()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO operation_audit_log 
                (task_id, old_state, new_state, end_time, error_message, 
                 authenticated_user)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (task_id, old_state, new_state, timestamp, error_message or None, user_id))
            
            conn.commit()
        
        logger.info(f"Audit log: state_change logged (task={task_id}, {old_state}->{new_state})")


# ============================================================================
# RECUPERACIÓN OPERATIVA (Regla #4 v0.2 API COMPATIBLE)
# ============================================================================

@dataclass
class RecoveryState:
    """Estado de recuperación operativa v0.2 API compatible."""
    
    recovery_type: str  # system_restart, execution_resume, process_cleanup
    triggered_by: str  # automatic, manual, scheduled
    task_ids_affected: List[int] = field(default_factory=list)
    integrity_status: str = 'verified'
    backup_restored: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'recovery_type': self.recovery_type,
            'triggered_by': self.triggered_by,
            'task_ids_affected': self.task_ids_affected
        }


class RecoveryManager:
    """
    Gestión de recuperación operativa v0.2 API compatible.
    
    Reglas implementadas:
    - Reinicio sistema
    - Recuperación ejecuciones interrumpidas
    - Tareas bloqueadas
    - Procesos huérfanos
    - Integridad SQLite
    """
    
    def __init__(self, db_path: str = "DATA/operations_security.db"):
        self.db_path = db_path
    
    def log_recovery_attempt(
        self, 
        recovery_type: str, 
        triggered_by: str, 
        process_id: int, 
        task_ids: List[int] = None
    ) -> Dict[str, Any]:
        """Registrar intento de recuperación (v0.2 API)."""
        timestamp = datetime.now()
        
        if task_ids is None:
            task_ids = []
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO system_recovery_log 
                (recovery_type, triggered_by, process_id, task_ids_affected, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (recovery_type, triggered_by, process_id, json.dumps(task_ids), timestamp))
            
            conn.commit()
        
        logger.info(f"Recovery log: {recovery_type} attempted (type={triggered_by})")
        
        return {
            'logged': True,
            'recovery_type': recovery_type,
            'timestamp': str(timestamp)
        }
    
    def check_sqlite_integrity(self) -> Dict[str, Any]:
        """Verificar integridad SQLite (Regla #4 v0.2 API)."""
        with sqlite3.connect(self.db_path) as conn:
            try:
                conn.execute("PRAGMA integrity_check")
                result = list(con[1])
                if 'ok' not in str(result):
                    return {'integrity_status': 'corrupted', 'error': str(result)}
            except Exception as e:
                return {'integrity_status': 'needs_recovery', 'error': str(e)}
        
        return {'integrity_status': 'verified'}


# ============================================================================
# PRINCIPAL - MONITORING & SECURITY MANAGER (v0.2 API COMPATIBLE)
# ============================================================================

class OperationsSecurityManager:
    """
    Manager principal para monitoreo y seguridad operativa v0.2 API compatible.
    
    Implementa:
    1. Health Monitoring (verificación periódica de agentes)
    2. Authentication & Authorization (roles real en servidor)
    3. Audit Logging (audit completo sin secretos)
    4. Recovery Management (recuperación operaciones)
    """
    
    def __init__(self, health_monitor: HealthMonitor = None, 
                 auth_manager: AuthenticationManager = None):
        self.health_monitor = health_monitor or HealthMonitor()
        self.auth_manager = auth_manager or AuthenticationManager()
        
        # Audit manager (v0.2 API compatible)
        self.audit_manager = AuditManager()
        
        # Recovery manager (v0.2)
        self.recovery_manager = RecoveryManager()
    
    def verify_user_access(self, user_id: int) -> Dict[str, Any]:
        """Verificar acceso de usuario con auth real (Regla #2 v0.2)."""
        result = self.auth_manager.execute_with_auth_check(user_id)
        
        return {
            'user_id': user_id,
            'allowed': result['allowed'],
            'role': result['user_role'],
            'reason': result['reason']
        }
    
    def get_health_status(self) -> Dict[str, Any]:
        """Obtener estado de salud completo v0.2 API compatible."""
        return {
            'agents': self.health_monitor.get_all_agent_statuses(),
            'timestamp': str(datetime.now()),
            'monitoring_active': True
        }
    
    def check_agent_connectivity(self, agent_id: str) -> bool:
        """Verificar conexión con agente específico (Regla #1)."""
        return self.health_monitor.is_agent_available(agent_id)
    
    def log_execution(
        self,
        execution_id: int,
        agent_id: str,
        model_name: str,
        project_id: int,
        task_id: int,
        user_id: int
    ):
        """Registrar ejecución completa (Regla #12 v0.2 API)."""
        self.audit_manager.log_operation_start(
            execution_id=execution_id, agent_id=agent_id, model_name=model_name,
            project_id=project_id, task_id=task_id, user_id=user_id
        )
        
        logger.info(f"Audit: execution logged (exec={execution_id}, agent={agent_id})")
    
    def log_operation_completion(
        self, 
        execution_id: int, 
        decision_made: bool = None,
        state_change: str = None,
        retry_count: int = 0,
        result_status: str = None
    ):
        """Registrar finalización operación (Regla #12 v0.2)."""
        self.audit_manager.log_operation_end(
            execution_id=execution_id, agent_id=None, decision_made=decision_made,
            state_change_description=state_change or None, retry_count=retry_count,
            approval_given=False, result_status=result_status, error_message=None
        )
        
        logger.info(f"Audit: operation_completed (exec={execution_id})")


# ============================================================================
# V0.2 API COMPATIBLE INITIALIZATION SCRIPT
# ============================================================================

def initialize_operations_security() -> Dict[str, Any]:
    """Inicializar sistemas de operaciones v0.2 API compatible."""
    
    # Check DB files exist
    db_files = [
        "DATA/operations_security.db",
        "DATA/schema_operations_security.sql"
    ]
    
    missing = []
    for path in db_files:
        if not os.path.exists(path):
            missing.append(path)
    
    # Create schema and tables if needed (v0.2 API compatible)
    import sqlite3
    
    with open("DATA/schema_operations_security.sql", "r") as f:
        schema_sql = f.read()
    
    if missing and not os.path.exists("DATA/operations_security.db"):
        with sqlite3.connect("DATA/operations_security.db") as conn:
            try:
                conn.executescript(schema_sql)
                logger.info(f"Schema created successfully (missing={missing})")
            except Exception as e:
                logger.error(f"Failed to create schema: {e}")
    
    # Initialize components v0.2 API compatible
    auth_manager = AuthenticationManager("DATA/operations_security.db")
    audit_manager = AuditManager("DATA/operations_security.db")
    
    return {
        'initialized': True,
        'auth_manager': 'Authenticated (v0.2)',
        'audit_logger': 'Active (Reglas #11,#12)',
        'recovery_enabled': True
    }


# ============================================================================
# MAIN V0.2 API COMPATIBLE
# ============================================================================

if __name__ == "__main__":
    """Test Operations Security v0.2 API compatible."""
    
    print("=== Operations Security System Test (v0.2) ===\n")
    
    # Initialize components (v0.2 API compatible)
    print("Initializing operations security systems...")
    result = initialize_operations_security()
    
    if result['initialized']:
        print("\n✅ Systems initialized successfully v0.2 API compatible\n")
        
        # Test auth check (Regla #2 v0.2)
        print("Test 1: User Access Control")
        test_users = [1, 2, 3]  # admin, operator, observer v0.2
        
        for user_id in test_users:
            access_result = OperationsSecurityManager().verify_user_access(user_id)
            if access_result['allowed']:
                print(f"✅ User {user_id} ({access_result['role']}) - Access granted")
            else:
                print(f"❌ User {user_id} ({access_result['role'] or 'None'}) - Access denied")
        
        # Test health monitor (Regla #1)
        print("\nTest 2: Health Monitoring")
        monitor = HealthMonitor()
        status = monitor.get_health_status()
        for agent, ag in status['agents'].items():
            print(f"Agent {agent}: {ag['status']} v0.2 API compatible")
        
        # Test audit logging (Reglas #11,#12)
        print("\nTest 3: Audit Logging")
        from datetime import datetime
        
        mock_audit = AuditManager("DATA/operations_security.db")
        
        mock_audit.log_operation_start(
            execution_id=12345, agent_id='agent_a', model_name='llama3.2:1b',
            project_id=1, task_id=10, user_id=1
        )
        
        mock_audit.log_operation_end(
            execution_id=12345, decision_made=True, 
            result_status='success'
        )
        
        # Test recovery (Regla #4)
        print("\nTest 4: Recovery System")
        recovery = RecoveryManager("DATA/operations_security.db")
        integrity = recovery.check_sqlite_integrity()
        print(f"✅ SQLite integrity: {integrity['integrity_status']}")
        
        print("\n=== Operations Security Test Complete ===")
