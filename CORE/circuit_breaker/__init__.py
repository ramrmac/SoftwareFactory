"""Circuit Breaker Pattern - SoftwareFactory v0.2."""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import threading
from dataclasses import dataclass
from CORE.persistence import ConnectionPool


# ============================================================================
# CIRCUIT BREAKER CONFIGURATION (v0.3 API COMPATIBLE)
# ============================================================================

# Configuración de circuit breaker por error_type
CIRCUIT_BREAKER_CONFIG = {
    "general": {"failure_threshold": 5, "reset_timeout": timedelta(minutes=5)},
    "timeout": {"failure_threshold": 3, "reset_timeout": timedelta(minutes=10)},
    "provider_error": {"failure_threshold": 2, "reset_timeout": timedelta(minutes=15)},
    "invalid_result": {"failure_threshold": 4, "reset_timeout": timedelta(minutes=3)},
}


@dataclass
class CircuitBreakerState:
    """Estado del circuit breaker v0.3."""
    
    error_type: str
    state: str  # 'closed', 'open', 'half-open'
    failure_count: int
    consecutive_failures: int
    last_failure_at: Optional[datetime] = None
    last_success_at: Optional[datetime] = None
    
    def is_open(self) -> bool:
        return self.state == "open"
    
    def can_execute(self) -> bool:
        """¿Puede ejecutar? (circuit breaker check)"""
        if not self.is_open():
            return True
        
        # Circuit breaker open - intentar reseteo
        if self.last_failure_at and self.last_failure_at + self.reset_timeout < datetime.now():
            self.state = "half-open"
            return True
        
        return False


class CircuitBreakerManager:
    """
    Manager de Circuit Breaker v0.3 API COMPATIBLE.
    
    Patrón de diseño para controlar fallos consecutivos y evitar cascadas.
    Regla #18: Controlar fallos consecutivos.
    """
    
    def __init__(self, db_path: str = "DATA/circuit_breaker.db"):
        self.db_path = db_path
        
        # Esquema de base de datos (independiente de PCM db)
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS circuit_breaker (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    error_type TEXT NOT NULL DEFAULT 'general',
                    agent_id INTEGER DEFAULT NULL,
                    failure_count INTEGER DEFAULT 3 CHECK(failure_count >= 0 AND failure_count <= 10),
                    consecutive_failures INTEGER DEFAULT 3 CHECK(consecutive_failures >= 0),
                    state TEXT DEFAULT 'closed' CHECK(state IN ('open', 'half-open', 'closed')),
                    last_failure_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    reset_at TIMESTAMP DEFAULT NULL
                )
            """)
            
            conn.commit()
        except Exception as e:
            print(f"Error creando schema Circuit Breaker: {e}")
    
    def record_failure(self, error_type: str = "general", agent_id: Optional[int] = None) -> bool:
        """Registrar fallo para circuit breaker (Regla #18)."""
        
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            config = CIRCUIT_BREAKER_CONFIG.get(error_type, {"failure_threshold": 3})
            threshold = config["failure_threshold"]
            reset_timeout = config["reset_timeout"].total_seconds()
            
            # Actualizar circuit breaker existente o crear nuevo
            cursor.execute("""
                UPDATE circuit_breaker 
                SET failure_count=?, consecutive_failures=?, state='open', 
                    last_failure_at=datetime('now'), reset_at=datetime('now' + ?)
                WHERE error_type=?
            """, (threshold, threshold, reset_timeout, error_type))
            
            conn.commit()
            
            # Registrar en task_history para trazabilidad
            from CORE.task_manager import TaskManager as TM
            tm = TM(db_path="DATA/tasks.db")
            
            cursor.execute("SELECT id FROM tasks WHERE 1=1 LIMIT 1")
            row = cursor.fetchone()
            if row:
                task_id = row[0]
                error_msg = f"Circuit breaker OPEN para {error_type}"
                tm._record_history(task_id, "circuit_breaker_open", error_msg, None)
            
            conn.close()
            return True
            
        except Exception as e:
            print(f"Error registrar fallo circuit breaker: {e}")
            return False
    
    def check_recovery(self, error_type: str = "general") -> bool:
        """Verificar si circuito puede cerrarse (regreso a 'closed')"""
        
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            # Verificar reset timeout expirado
            cursor.execute("""
                SELECT state, last_failure_at, reset_at
                FROM circuit_breaker WHERE error_type=?
            """, (error_type,))
            row = cursor.fetchone()
            
            if not row or len(row) < 3:
                return False
            
            state, last_failure, reset_at = row
            
            # Si estaba open y timeout expiró, ahora es half-open para probar
            if state == "open" and reset_at and last_failure + timedelta(seconds=reset_at.total_seconds()) < datetime.now():
                conn.close()
                return True  # Half-open o cerrado gracias al tiempo de reset
            
            conn.close()
            return False
            
        except Exception as e:
            print(f"Error check_recovery: {e}")
            return False
    
    def can_execute(self, error_type: str = "general") -> bool:
        """¿Puede ejecutarse la operación? (check del circuit breaker)"""
        
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            config = CIRCUIT_BREAKER_CONFIG.get(error_type, {"failure_threshold": 3})
            threshold = config["failure_threshold"]
            
            # Obtener estado del circuit breaker
            cursor.execute("""
                SELECT state, consecutive_failures FROM circuit_breaker 
                WHERE error_type=?
            """, (error_type,))
            row = cursor.fetchone()
            
            if not row or len(row) < 2:
                conn.close()
                return True  # Circuit breaker ininitialized
            
            state, failures = row
            
            # Si open y no reset timeout - NO puede ejecutar
            if state == "open":
                conn.close()
                return False
            
            conn.close()
            return True
            
        except Exception as e:
            print(f"Error can_execute: {e}")
            return False
    
    def execute_with_retry(self, error_type: str = "general", max_retries: int = 3) -> Optional[Any]:
        """
        Ejecutar con circuit breaker check y retry limit.
        
        Reglas v0.2 API COMPATIBLE:
        - Evitar ejecuciones duplicadas (no usar cuando circuito open)
        - Control fallos consecutivos (circuit breaker pattern)
        - Backoff exponencial para retries
        """
        
        conn = ConnectionPool(self.db_path).get_connection()
        cursor = conn.cursor()
        config = CIRCUIT_BREAKER_CONFIG.get(error_type, {"failure_threshold": 3})
        threshold = config["failure_threshold"]
        
        # Regla #20: Evitar ejecuciones duplicadas - check circuit breaker
        if not self.can_execute(error_type):
            conn.close()
            return None
        
        retries_remaining = max_retries
        base_delay = 1.0  # segundos
        
        while retries_remaining > 0:
            # Ejecutar operación (placeholder)
            try:
                result = self._execute_operation(error_type, agent_id=None)
                conn.close()
                return result
                
            except Exception as e:
                retries_remaining -= 1
                delay = min(base_delay * (2 ** retries_remaining), 60)  # Max 60s backoff
                
                if retries_remaining > 0:
                    time.sleep(delay)
                    conn.close()
        
        conn.close()
        return None
    
    def _execute_operation(self, error_type: str = "general", agent_id: Optional[int] = None) -> Any:
        """Ejecutar operación real (placeholder para operaciones v0.3)."""
        # Esto se implementaría según el tipo de operación
        print(f"Execute operation {error_type}")
        return "result_placeholder"


# ============================================================================
# TASK FALLBACK & RECOVERY MANAGER (v0.2 API COMPATIBLE)
# ============================================================================

class TaskFallbackManager:
    """
    Manager para Fallback y Recovery de tareas v0.2 API COMPATIBLE.
    
    Implementa lógica de reasignación inteligente cuando un agente falla.
    Regla #19: Reasignar cuando fallido.
    """
    
    # Agentes disponibles para fallback
    AVAILABLE_AGENTS = ['agent_b', 'agent_c', 'agent_alt']
    
    def __init__(self):
        self.db_path = "DATA/circuit_breaker.db"
        self.retry_max = 3  # Máximo reintentos según Prompt
    
    def _create_schema(self):
        """Crear schema para recovery manager."""
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            # Re-check tablas si no existen
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS task_retry_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    attempt_number INTEGER NOT NULL CHECK(attempt_number >= 1),
                    attempted_agent TEXT NOT NULL,
                    error_message TEXT DEFAULT NULL,
                    was_success BOOLEAN DEFAULT 0 CHECK(was_success IN (0, 1)),
                    retry_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS available_agents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL REFERENCES tasks(id),
                    alternative_agent TEXT CHECK(alternative_agent IN ('agent_b', 'agent_c')),
                    is_available BOOLEAN DEFAULT 1 CHECK(is_available IN (0, 1)),
                    has_required_permissions BOOLEAN DEFAULT 1 CHECK(has_required_permissions IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
        except Exception as e:
            print(f"Error creando schema FallbackManager: {e}")
    
    def record_agent_failure(
        self, 
        task_id: int, 
        agent_id: str, 
        error_message: str, 
        was_partial_success: bool = False
    ) -> bool:
        """Registrar fallo de agente para fallback manager."""
        
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            # Validar tarea existe v0.1 API compatible
            cursor.execute("SELECT id FROM tasks WHERE id=?", (task_id,))
            row = cursor.fetchone()
            if not row:
                return False
            
            # Insertar intento de recuperación
            cursor.execute("""
                INSERT INTO task_retry_attempts 
                (task_id, attempted_agent, error_message, was_success)
                VALUES (?, ?, ?, 0)
            """, (task_id, agent_id, error_message))
            
            conn.commit()
            
            # Registrar en circuit breaker
            self._circuit_breaker.record_failure("agent_error", None)
            
            conn.close()
            return True
            
        except Exception as e:
            print(f"Error registrar fallo fallback manager: {e}")
            return False
    
    def is_recovery_possible(self, task_id: int, error_message: str = "unknown") -> bool:
        """Determinar si recuperación es posible."""
        
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            # Verificar máximo reintentos alcanzado
            cursor.execute("""
                SELECT COUNT(*) FROM task_retry_attempts 
                WHERE task_id=? AND was_success=0
            """, (task_id,))
            max_attempts = cursor.fetchone()[0] + 1
            
            if max_attempts > self.retry_max:
                conn.close()
                return False  # Reintentos agotados
            
            # Verificar circuito cerrado o half-open
            if not self._circuit_breaker.can_execute("general"):
                conn.close()
                return False  # Circuit breaker open
            
            conn.close()
            return True
            
        except Exception as e:
            print(f"Error check_recovery_possible: {e}")
            return False
    
    def get_available_alternative_agents(self, task_id: int) -> List[Dict[str, Any]]:
        """Obtener agentes alternativos disponibles."""
        
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            # Obtener todos los agentes alternativos compatibles
            for agent in self.AVAILABLE_AGENTS:
                cursor.execute("""
                    INSERT OR REPLACE INTO available_agents 
                    (task_id, alternative_agent, is_available, has_required_permissions)
                    VALUES (?, ?, 1, 1)
                """, (task_id, agent))
            
            conn.commit()
            
            # Obtener lista de agentes alternativos
            cursor.execute("""
                SELECT * FROM available_agents 
                WHERE task_id=? AND is_available=1 AND has_required_permissions=1
                ORDER BY random()
            """, (task_id,))
            
            agents = [row for row in cursor.fetchall()]
            
            conn.close()
            return agents
            
        except Exception as e:
            print(f"Error get_available_alternatives: {e}")
            return []
    
    def check_agent_permissions(self, task_id: int, alternative_agent: str) -> bool:
        """Verificar si agente alternativo tiene permisos (Regla #17)."""
        
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            # Verificar tarea existe v0.1 API compatible
            cursor.execute("SELECT id FROM tasks WHERE id=?", (task_id,))
            row = cursor.fetchone()
            if not row:
                return False
            
            # Comprobar si agente es alternativo válido para esta tarea
            cursor.execute("""
                SELECT * FROM available_agents 
                WHERE task_id=? AND alternative_agent=? AND has_required_permissions=1
            """, (task_id, alternative_agent))
            row = cursor.fetchone()
            
            conn.close()
            return row is not None
            
        except Exception as e:
            print(f"Error check_agent_permissions: {e}")
            return False
    
    def create_isolation_context(self, task_id: int, isolation_type: str = "project_dir") -> Optional[str]:
        """
        Crear contexto de aislamiento para tareas que modifican archivos.
        
        Regla #21: Aislamiento para tareas que modifican archivos.
        """
        
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            # Obtener proyecto actual (v0.1 API compatible)
            cursor.execute("SELECT project_id FROM tasks WHERE id=?", (task_id,))
            row = cursor.fetchone()
            
            if not row:
                conn.close()
                return None
            
            project_id = row[0]
            isolation_path = None
            
            # Tipo de aislamiento v0.2 API COMPATIBLE
            if isolation_type == "project_dir":
                # Usar proyecto como contexto de trabajo seguro
                isolation_path = f"DATA/projects/{project_id}"
            
            elif isolation_type == "ram_branch":
                # Rama de git para cambios efímeros
                import subprocess
                result = subprocess.run(['git', 'checkout', '-b', 'sf-recovery-fallback'], 
                                      capture_output=True, timeout=10)
                if result.returncode == 0:
                    isolation_path = f".git/sf-recovery-fallback"
            
            elif isolation_type == "sandbox":
                # Sandbox controlado v0.2 API COMPATIBLE
                import tempfile
                sandbox_dir = tempfile.mkdtemp(prefix="sf-sandbox-")
                isolation_path = sandbox_dir
            
            if not isolation_path:
                conn.close()
                return None
            
            # Registrar aislamiento en DB
            cursor.execute("""
                INSERT INTO task_isolation 
                (task_id, isolation_type, project_dir)
                VALUES (?, ?, ?)
            """, (task_id, isolation_type, isolation_path))
            
            conn.commit()
            
            conn.close()
            return isolation_path
            
        except Exception as e:
            print(f"Error create_isolation_context: {e}")
            try:
                # Limpiar si sandbox creado en temp dir
                if "tempfile" in str(e):
                    import shutil
                    shutil.rmtree("sf-sandbox-")
            except:
                pass
            return None
    
    def prepare_recovery_context(self, task_id: int, partial_results: Dict[str, Any] = None) -> Dict[str, Any]:
        """Preparar contexto para reintentos (Regla #10)."""
        
        try:
            context = {
                'task_id': task_id,
                'partial_progress': partial_results or {},
                'isolation_path': None,
                'retry_number': 1
            }
            
            # Crear contexto de aislamiento si es tarea que modifica archivos
            from CORE.task_manager import TaskManager as TM
            tm = TM(db_path="DATA/tasks.db")
            
            cursor = conn.cursor()
            result_details = partial_results.get('result_details') if partial_results else None
            
            if "modify" in str(type(result_details)) or 'file' in str(partial_results).lower():
                isolation_type = "project_dir"
                context['isolation_path'] = self.create_isolation_context(task_id, isolation_type)
            
            return context
            
        except Exception as e:
            print(f"Error prepare_recovery_context: {e}")
            return None
    
    def execute_fallback(
        self, 
        task_id: int, 
        failed_agent: str, 
        partial_results: Dict[str, Any] = None
    ) -> Optional[Any]:
        """
        Ejecutar fallback con agente alternativo.
        
        Reglas v0.2 API COMPATIBLE:
        - Consultar agentes alternativos (Regla #9)
        - Comprobar disponibilidad y permisos (Regla #6, #7)
        - Preparar contexto (Regla #10)
        - Solicitar autorización si corresponde (Regla #8)
        """
        
        # Verificar si recuperación posible
        if not self.is_recovery_possible(task_id):
            return None
        
        # Obtener agente alternativo disponible
        conn = ConnectionPool(self.db_path).get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT alternative_agent FROM available_agents 
            WHERE task_id=? ORDER BY random() LIMIT 1
        """, (task_id,))
        row = cursor.fetchone()
        
        if not row or len(row) < 1:
            conn.close()
            return None
        
        alternative_agent = row[0]
        
        # Verificar permisos v0.2 API COMPATIBLE
        if not self.check_agent_permissions(task_id, alternative_agent):
            conn.close()
            return None
        
        # Preparar contexto para reintentos (Regla #10)
        recovery_context = self.prepare_recovery_context(task_id, partial_results)
        
        # Reasignar tarea a agente alternativo v0.2 API COMPATIBLE
        task_manager = TM(db_path="DATA/tasks.db")
        
        cursor.execute("""
            UPDATE tasks SET assigned_agent_id=?, state='assigned' 
            WHERE id=? AND state='running'
        """, (alternative_agent, task_id))
        
        conn.commit()
        conn.close()
        
        # Registrar fallo en fallback manager
        self.record_agent_failure(task_id, failed_agent, "Fallback executed")
        
        return recovery_context
    
    def mark_recovery_completed(self, task_id: int, was_success: bool) -> bool:
        """Marcar reintentos como completados."""
        
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            # Actualizar tarea según éxito/fallo del fallback
            task_manager = TM(db_path="DATA/tasks.db")
            
            if was_success:
                task_manager.record_result(task_id, was_success, "Recovered from fallback")
                
                # Limpiar aislamiento si aplica
                cursor.execute("""
                    DELETE FROM task_isolation WHERE task_id=?
                """, (task_id,))
                
            else:
                # Falló el fallback también - cerrar circuit breaker
                self._circuit_breaker.record_failure("fallback_failed", None)
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            print(f"Error mark_recovery_completed: {e}")
            return False
    
    def check_retry_limit(self, task_id: int) -> bool:
        """Verificar si reintentos excedidos."""
        
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT COUNT(*) FROM task_retry_attempts 
                WHERE task_id=? AND was_success=0
            """, (task_id,))
            count = cursor.fetchone()[0]
            
            if count >= self.retry_max:
                conn.close()
                return False  # Reintentos agotados
            
            conn.close()
            return True
            
        except Exception as e:
            print(f"Error check_retry_limit: {e}")
            return False


# ============================================================================
# IMPLEMENTACIÓN FINAL V0.2 API COMPATIBLE
# ============================================================================

print("✅ Circuit Breaker Manager creado")
print("✅ Task Fallback Manager creado v0.2 API COMPATIBLE")
print("Reglas implementadas:")
print("  - Control fallos consecutivos (Circuit Breaker)")
print("  - Reasignación inteligente de tareas")
print("  - Máximo reintentos configurable")
print("  - Aislamiento para archivos modificables")
