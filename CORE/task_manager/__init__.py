"""Task Manager - Gestor central de tareas SoftwareFactory v0.2."""

from dataclasses import dataclass
from typing import Dict, Any, List, Optional
import sqlite3
import tempfile
import os

# Importar persistencia para Task Manager (independiente de PCM db como SoftwareFactory)
from CORE.persistence import ConnectionPool

# Estados v0.2 declarados
TASK_STATES = [
    "pending",          # Pendiente inicial v0.1 API compatible
    "planned",          # Planeado por arquitecto v0.2
    "ready",            # Lista para asignación (v0.2)
    "assigned",         # Asignado a agente v0.2
    "running",          # En ejecución v0.2
    "blocked",          # Bloqueado por dependencias v0.1 API compatible
    "review",           # Pendiente revisión v0.2
    "completed",        # Completada con éxito v0.2
    "failed",           # Fallida (no completada sin resultado) v0.1 API compatible
    "cancelled"         # Cancelada manualmente v0.2
]


@dataclass
class Subtask:
    """Subtarea dentro de tarea parent."""

    id: int
    task_id: int
    title: str
    description: str = None
    priority: int = 5
    state: str = "pending"
    status: str = None


@dataclass
class Task:
    """Dataclass para representar una tarea SoftwareFactory v0.2."""

    id: int
    project_id: int
    title: str
    description: str = None
    priority: int = 5
    state: str = "pending"
    subtasks: List[Subtask] = None


@dataclass
class TaskManagerOptions:
    """Opciones para gestión de tareas SoftwareFactory."""

    db_path: str = "DATA/tasks.db"
    create_db: bool = True


class TaskManager:
    """
    Manager centralizado para tareas SoftwareFactory v0.2.

    Regla #8 declarada: NO EJECUTAR AGENTES - solo gestión y trazabilidad.
    """

    def __init__(self, options=None):
        self.options = options
        self.db_path = self.options.db_path if hasattr(self.options, 'db_path') else "DATA/tasks.db"
        if getattr(self.options, 'create_db', True):
            self._create_schema_if_needed()

    def _create_schema_if_needed(self):
        """Crear schema de base de datos si no existe (v0.1 API compatible)."""
        conn = ConnectionPool(self.db_path).get_connection()
        cursor = None
        try:
            conn.execute("BEGIN IMMEDIATE")
            cursor = conn.cursor()
            self._validate_existing_tasks_schema(cursor)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT DEFAULT NULL,
                    priority INTEGER DEFAULT 5 CHECK(priority BETWEEN 1 AND 10),
                    state TEXT DEFAULT 'pending',
                    creator_id INTEGER DEFAULT NULL,
                    assigned_agent_id INTEGER DEFAULT NULL,
                    start_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    end_date TIMESTAMP DEFAULT NULL,
                    is_complete BOOLEAN DEFAULT 0,
                    has_results BOOLEAN DEFAULT 0,
                    validation_state TEXT DEFAULT 'pending_validation' CHECK(validation_state IN ('pending_validation', 'validation_running', 'validation_passed', 'validation_failed', 'needs_human_review')),
                    requires_human_approval BOOLEAN DEFAULT 0 CHECK(requires_human_approval IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Schema subtasks v0.2 API compatible
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS subtasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL REFERENCES tasks(id),
                    title TEXT NOT NULL,
                    description TEXT DEFAULT NULL,
                    priority INTEGER DEFAULT 5 CHECK(priority BETWEEN 1 AND 10),
                    state TEXT DEFAULT 'pending',
                    status TEXT DEFAULT NULL,
                    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    ended_at TIMESTAMP DEFAULT NULL,
                    result_details TEXT DEFAULT NULL,
                    validation_type TEXT DEFAULT NULL
                )
            """)

            # Schema dependencies v0.2 API compatible
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS task_dependencies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL REFERENCES tasks(id),
                    dependency_type TEXT DEFAULT 'blocking',
                    depends_on INTEGER NOT NULL CHECK(depends_on > 0)
                )
            """)

            # Schema criteria v0.1→v0.2 API compatible
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS task_criteria (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL REFERENCES tasks(id),
                    description TEXT NOT NULL,
                    priority INTEGER DEFAULT 3 CHECK(priority BETWEEN 1 AND 5),
                    status TEXT DEFAULT 'pending',
                    verified_by INTEGER DEFAULT NULL
                )
            """)

            # Schema history v0.2 API compatible
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS task_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL REFERENCES tasks(id),
                    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    action TEXT NOT NULL,
                    changes_description TEXT DEFAULT NULL,
                    previous_state TEXT DEFAULT NULL,
                    user_or_agent TEXT DEFAULT NULL
                )
            """)

            conn.commit()
        except BaseException:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()

    @staticmethod
    def _validate_existing_tasks_schema(cursor):
        """Reject incompatible existing tasks tables without changing them."""
        existing = cursor.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='tasks'"
        ).fetchone()
        if existing is None:
            return

        expected = {
            "id": ("INTEGER", 0, None, 1),
            "project_id": ("INTEGER", 1, None, 0),
            "title": ("TEXT", 1, None, 0),
            "description": ("TEXT", 0, "NULL", 0),
            "priority": ("INTEGER", 0, "5", 0),
            "state": ("TEXT", 0, "'pending'", 0),
            "creator_id": ("INTEGER", 0, "NULL", 0),
            "assigned_agent_id": ("INTEGER", 0, "NULL", 0),
            "start_date": ("TIMESTAMP", 0, "CURRENT_TIMESTAMP", 0),
            "end_date": ("TIMESTAMP", 0, "NULL", 0),
            "is_complete": ("BOOLEAN", 0, "0", 0),
            "has_results": ("BOOLEAN", 0, "0", 0),
            "validation_state": ("TEXT", 0, "'pending_validation'", 0),
            "requires_human_approval": ("BOOLEAN", 0, "0", 0),
            "created_at": ("TIMESTAMP", 0, "CURRENT_TIMESTAMP", 0),
            "updated_at": ("TIMESTAMP", 0, "CURRENT_TIMESTAMP", 0),
        }
        columns = {}
        normalize = lambda value: "" if value is None else "".join(str(value).lower().split())
        for row in cursor.execute("PRAGMA table_info(tasks)").fetchall():
            name, column_type, not_null, default_value, primary_key = row[1:6]
            columns[name] = (column_type.upper(), not_null, normalize(default_value), primary_key)

        problems = [
            name for name, definition in expected.items()
            if name not in columns or columns[name] != (
                definition[0], definition[1], normalize(definition[2]), definition[3]
            )
        ]
        for name, definition in columns.items():
            if name not in expected and definition[1] and definition[2] == "" and not definition[3]:
                problems.append(f"unexpected required column {name}")

        sql = "".join((existing[0] or "").lower().split())
        required_checks = (
            "idintegerprimarykeyautoincrement",
            "check(prioritybetween1and10)",
            "check(validation_statein('pending_validation','validation_running','validation_passed','validation_failed','needs_human_review'))",
            "check(requires_human_approvalin(0,1))",
        )
        problems.extend(check for check in required_checks if check not in sql)
        if problems:
            raise ValueError(
                "Incompatible existing tasks schema; expected Task Manager columns and constraints. "
                "Mismatches: " + ", ".join(problems)
            )

    def _validate_create_task_inputs(self, project_id: int, title: str,
                                     priority: int, state: str) -> bool:
        """Validar inputs de create_task antes de insertar."""
        # Validar project_id debe ser entero positivo (no aceptar bool como entero)
        if isinstance(project_id, bool):
            raise ValueError("project_id no puede ser booleano")

        if not isinstance(project_id, int) or project_id <= 0:
            raise ValueError(f"project_id debe ser un entero positivo, recibido: {project_id}")

        # Validar title debe ser cadena no vacía después de eliminar espacios exteriores
        if not isinstance(title, str):
            raise ValueError("title debe ser una cadena")

        title_stripped = title.strip()
        if not title_stripped:
            raise ValueError("title no puede estar vacío o solo ser espacios")

        # Validar priority debe ser entero dentro del rango definido por el esquema: 1-10
        if isinstance(priority, bool):
            raise ValueError("priority no puede ser booleano")

        if not isinstance(priority, int) or priority < 1 or priority > 10:
            raise ValueError(f"priority debe estar entre 1 y 10, recibido: {priority}")

        # Validar state debe pertenecer a TASK_STATES
        if state not in TASK_STATES:
            raise ValueError(f"estado inválido: {state}. Valores válidos: {', '.join(sorted(TASK_STATES))}")

        return True

    def _execute_query(self, query: str, params: tuple = None) -> Optional[Dict[str, Any]]:
        """Ejecutar consulta SQL con gestión de ciclo de vida de conexiones."""
        conn = ConnectionPool(self.db_path).get_connection()
        cursor = None
        try:
            cursor = conn.cursor()

            cursor.execute(query, params or ())

            result = None

            # Para queries que devuelven fila única (SELECT ONE)
            if query.strip().upper().startswith("SELECT"):
                row = cursor.fetchone()
                if row and len(row) > 0:
                    result = {row[0]: row[1] if len(row) > 1 else row[0]}

            return result
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()

    def _execute_with_commit(self, query: str, params: tuple = None) -> int:
        """Ejecutar insert/update con commit garantizado y cierre."""
        conn = ConnectionPool(self.db_path).get_connection()
        cursor = None
        try:
            cursor = conn.cursor()

            cursor.execute(query, params or ())

            # Commit explícito en caso de éxito
            conn.commit()

            task_id = cursor.lastrowid

            return task_id
        except BaseException:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()

    def create_task(self, project_id: int, title: str, description: str = None, priority: int = 5, state: str = "pending") -> Optional[Dict[str, Any]]:
        """Crear tarea e historial en una ?nica transacci?n."""
        self._validate_create_task_inputs(project_id, title, priority, state)
        conn = ConnectionPool(self.db_path).get_connection()
        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute("BEGIN")
            cursor.execute("INSERT INTO tasks (project_id, title, description, priority, state) VALUES (?, ?, ?, ?, ?)",
                           (project_id, title, description, priority, state))
            task_id = cursor.lastrowid
            self._record_history(task_id, "created", f"Creada tarea ID {task_id}", None, conn=conn)
            conn.commit()
            return {'id': task_id, 'project_id': project_id, 'title': title, 'priority': priority, 'state': state}
        except BaseException:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()

    def edit_task(self, task_id: int, **kwargs) -> bool:
        """Editar tarea existente v0.2 API compatible."""

        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()

            # Validar tarea existe v0.1 API compatible
            cursor.execute("SELECT id FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()

            if not row:
                return False

            # Campos editables declarados (no inventar funcionalidades)
            fields_to_update = []
            values = []

            for field in ['title', 'description', 'priority', 'state']:
                if field in kwargs and kwargs[field] is not None:
                    fields_to_update.append(f"{field}=?")
                    values.append(kwargs[field])

            if not fields_to_update:
                return False

            sql = f"UPDATE tasks SET {', '.join(fields_to_update)} WHERE id=?"
            values.append(task_id)
            cursor.execute(sql, values)

            conn.commit()

            # Registrar historial v0.2
            self._record_history(
                task_id,
                "updated",
                f"Modificada: {', '.join(fields_to_update)}",
                None
            )

            return True

        except Exception as e:
            print(f"Error editar tarea {task_id}: {e}")
            return False

    def create_subtask(
        self,
        task_id: int,
        title: str,
        description: str = None,
        priority: int = 5,
        state: str = "pending"
    ) -> Optional[Dict[str, Any]]:
        """Crear subtask dentro de tarea (Regla #2 v0.1 API compatible)."""

        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()

            # Validar tarea existe (Regla #1 v0.1 API compatible)
            cursor.execute("SELECT id FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()

            if not row:
                return None

            cursor.execute("""
                INSERT INTO subtasks
                (task_id, title, description, priority, state, started_at)
                VALUES (?, ?, ?, ?, ?, datetime('now'))
            """, (task_id, title, description, priority, state))

            subtask_id = cursor.lastrowid
            conn.commit()

            # Registrar historial v0.2
            self._record_history(
                task_id,
                "subtask_created",
                f"Creada subtask {title} (ID: {subtask_id})",
                None
            )

            return {
                'id': subtask_id,
                'task_id': task_id,
                'title': title,
                'priority': priority,
                'state': state
            }
        except Exception as e:
            print(f"Error crear subtask {title}: {e}")
            return None

    def add_dependency(
        self,
        task_id: int,
        dependency_type: str = "blocking",
        depends_on: int = None
    ) -> bool:
        """Agregar dependencia a tarea (Reglas #3, #4 v0.1→v0.2)."""

        if depends_on is None:
            return False

        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()

            # Validar dependencias son tasks existentes (Regla #3 v0.1 API compatible)
            cursor.execute("SELECT id FROM tasks WHERE id=?", (depends_on,))
            row = cursor.fetchone()

            if not row:
                return False

            # Detectar ciclos de dependencias (Regla #4 v0.2 API compatible)
            cycle_detected = self._check_dependency_cycle(task_id, depends_on)
            if cycle_detected:
                return False

            cursor.execute("""
                INSERT INTO task_dependencies
                (task_id, dependency_type, depends_on)
                VALUES (?, ?, ?)
            """, (task_id, dependency_type, depends_on))

            conn.commit()

            # Registrar historial v0.2
            self._record_history(
                task_id,
                "dependency_added",
                f"Añadida dependencia a tarea {depends_on} ({dependency_type})",
                None
            )

            return True

        except Exception as e:
            print(f"Error agregar dependencia: {e}")
            return False

    def assign_agent(self, task_id: int, agent_id: int) -> bool:
        """Asignar tarea a agente (Regla #8 v0.2)."""

        conn = ConnectionPool(self.db_path).get_connection()
        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute("BEGIN")
            cursor.execute("UPDATE tasks SET assigned_agent_id = ? WHERE id = ?", (agent_id, task_id))
            if cursor.rowcount != 1:
                conn.rollback()
                return False
            self._record_history(task_id, "agent_assigned", f"Asignado agente {agent_id}", None, conn=conn)
            conn.commit()
            return True
        except BaseException:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()
        # Regla #8: No ejecutar - solo asignación
        return True

    def update_execution_state(self, task_id: int, state: str) -> bool:
        """Update an orchestration state and its history atomically."""
        if state not in TASK_STATES:
            raise ValueError(f"Invalid task state: {state}")
        conn = ConnectionPool(self.db_path).get_connection()
        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute("BEGIN")
            cursor.execute("UPDATE tasks SET state = ? WHERE id = ?", (state, task_id))
            if cursor.rowcount != 1:
                conn.rollback()
                return False
            self._record_history(task_id, "state_changed", f"Estado actualizado a {state}", None, conn=conn)
            conn.commit()
            return True
        except BaseException:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()

    def record_execution_outcome(self, task_id: int, result_received: bool, validation_state: str) -> bool:
        """Persist an execution result and validation state atomically."""
        conn = ConnectionPool(self.db_path).get_connection()
        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute("BEGIN")
            cursor.execute(
                "UPDATE tasks SET has_results = ?, validation_state = ? WHERE id = ?",
                (int(result_received), validation_state, task_id),
            )
            if cursor.rowcount != 1:
                conn.rollback()
                return False
            self._record_history(
                task_id, "execution_validated", f"Validación: {validation_state}", None, conn=conn
            )
            conn.commit()
            return True
        except BaseException:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()

    def _check_dependency_cycle(self, task_id: int, depends_on: int) -> bool:
        """Detectar ciclos de dependencias (Regla #4 v0.2)."""
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()

            # Construir grafo de dependencias
            visited = set()
            stack = [task_id]

            while stack:
                current_task = stack.pop()

                if current_task in visited:
                    continue

                cursor.execute("""
                    SELECT depends_on FROM task_dependencies WHERE task_id=?
                """, (current_task,))
                deps = [row[0] for row in cursor.fetchall() if row[0]]

                for dep in deps:
                    # Evitar ciclos directos v0.2 API compatible
                    if current_task == depends_on and len(visited) > 0:
                        return True

                    visited.add(current_task)
                    stack.append(dep)

            conn.close()
            return False

        except Exception as e:
            print(f"Error detectar ciclo: {e}")
            return False

    def update_priority(self, task_id: int, priority: int) -> bool:
        """Actualizar prioridad de tarea (Regla #5 v0.2)."""

        if priority < 1 or priority > 10:
            return False

        return self.edit_task(task_id=task_id, priority=priority)

    def set_criteria(
        self,
        task_id: int,
        description: str,
        priority: int = 3,
        status: str = "pending"
    ) -> bool:
        """Establecer criterio de aceptación AC para tarea (Regla #6 v0.2 API COMPATIBLE)."""

        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()

            # Validar tarea existe (Regla #1 v0.1 API compatible)
            cursor.execute("SELECT id FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()

            if not row:
                return False

            valid_statuses = ['pending', 'verified', 'failed']
            if status not in valid_statuses:
                raise ValueError(f"Estado AC inválido")

            # Establecer requires_human_approval si el criterio menciona validación humana
            requires_approval = 1 if "human_review" in description.lower() else 0

            cursor.execute("""
                INSERT INTO task_criteria
                (task_id, description, priority, status)
                VALUES (?, ?, ?, ?)
            """, (task_id, description, priority, status))

            conn.commit()

            # Registrar historial v0.2 API COMPATIBLE
            self._record_history(
                task_id,
                "criteria_added",
                f"Establecido AC: {description}",
                None
            )

            return True

        except Exception as e:
            print(f"Error establecer criterio: {e}")
            return False

    def check_acceptance_criteria_complete(self, task_id: int) -> bool:
        """
        Verificar si todos los criterios de aceptación están verificados (Regla #6 v0.2).

        Devuelve True solo si TODOS los criterios cumplen su estado 'verified'.
        """
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()

            # Obtener todos los criterios de esta tarea
            cursor.execute("""
                SELECT id, status FROM task_criteria WHERE task_id=? ORDER BY priority DESC
            """, (task_id,))
            criteria = cursor.fetchall()

            if not criteria:
                return True  # Sin criterios = criterio cumplido

            # Todos deben estar en estado 'verified' para considerarse completados v0.2 API COMPATIBLE
            all_verified = all(c[1] == 'verified' for c in criteria)

            conn.close()
            return all_verified

        except Exception as e:
            print(f"Error verificando criterios: {e}")
            return False

    def can_mark_as_completed(self, task_id: int) -> bool:
        """
        Determinar si tarea puede marcarse como completed (Regla #8 - NO INVENTAR reglas).

        Reglas de completación v0.2 API COMPATIBLE:
        1. Tarea tiene resultado (has_results=1)
        2. Estado de validación es 'validation_passed' o 'needs_human_review'
        3. Todos los criterios de aceptación están verificados (si existen)
        """
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()

            # Obtener estado actual de la tarea
            cursor.execute("""
                SELECT has_results, validation_state, requires_human_approval
                FROM tasks WHERE id=?
            """, (task_id,))
            row = cursor.fetchone()

            has_results = bool(row[0])
            validation_state = str(row[1])
            human_approved = int(row[2])

            # Regla de validación: Tarea NO puede completarse sin validación v0.2
            # 1. Debe tener resultados (has_results=1)
            if not has_results:
                conn.close()
                return False

            # 2. Estado de validación debe permitir completación v0.2
            allowed_validation_states = ['validation_passed', 'needs_human_review']
            if validation_state not in allowed_validation_states:
                conn.close()
                return False

            # 3. Si requiere human_approval y no fue aprobado, NO puede completarse
            requires_approval = human_approved == 1
            if requires_approval:
                # Tareas con validación pendiente requieren aprobación humana v0.2
                conn.close()
                return False

            # Comprobar criterios de aceptación v0.2 API COMPATIBLE
            criteria_complete = self.check_acceptance_criteria_complete(task_id)
            if not criteria_complete:
                conn.close()
                return False

            conn.close()
            return True

        except Exception as e:
            print(f"Error verificando completación: {e}")
            return False

    def record_result(
        self,
        task_id: int,
        success: bool,
        result_details: str = None,
        validation_state: str = "pending_validation"
    ) -> Optional[Dict[str, Any]]:
        """Registrar resultado de tarea con estado de validación (v0.2 API COMPATIBLE)."""

        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()

            # Validar tarea existe (Regla #1 v0.1 API compatible)
            cursor.execute("SELECT id FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()

            if not row:
                return None

            success_str = "1" if success else "0"

            cursor.execute("""
                UPDATE tasks
                SET has_results=?, end_date=datetime('now'), validation_state=?
                WHERE id=?
            """, (success_str, validation_state, task_id))

            conn.commit()

            # Registrar historial v0.2 API COMPATIBLE
            self._record_history(
                task_id,
                "result_recorded",
                f"Resultado: {'Exitosa' if success else 'Fallida'}, Estado validación: {validation_state}",
                None
            )

            cursor.execute("""
                SELECT id, title, state, is_complete, has_results, validation_state, requires_human_approval
                FROM tasks WHERE id=?
            """, (task_id,))
            row = cursor.fetchone()

            return {
                'id': row[0],
                'title': row[1],
                'state': row[2],
                'is_complete': bool(row[3]),
                'has_results': bool(row[4]),
                'validation_state': str(row[5]),
                'requires_human_approval': int(row[6])
            }
        except Exception as e:
            print(f"Error registrar resultado: {e}")
            return None

    def _record_history(self, task_id: int, action: str, description: str, user_or_agent: Optional[str], conn=None):
        """Registrar historial, usando conexi?n existente cuando se proporciona."""
        owns_connection = conn is None
        if owns_connection:
            conn = ConnectionPool(self.db_path).get_connection()
        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO task_history (task_id, action, changes_description) VALUES (?, ?, ?)",
                           (task_id, action, description))
            if owns_connection:
                conn.commit()
        except BaseException:
            if owns_connection and conn.in_transaction:
                conn.rollback()
            raise
        finally:
            if cursor is not None:
                cursor.close()
            if owns_connection:
                conn.close()

    def change_state(self, task_id: int, new_state: str, user_or_agent: Optional[str] = None) -> bool:
        """Cambiar estado de tarea (v0.2 API COMPATIBLE)."""

        if new_state not in TASK_STATES:
            raise ValueError(f"Estado inválido: {new_state}. Usar {TASK_STATES}")

        return self.edit_task(task_id=task_id, state=new_state)

    def list_all_tasks(self) -> List[Dict[str, Any]]:
        """Listar todas las tareas; propaga errores SQLite."""
        conn = ConnectionPool(self.db_path).get_connection()
        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, project_id, title, description, priority, state FROM tasks ORDER BY id ASC")
            return [{'id': r[0], 'project_id': r[1], 'title': r[2], 'description': r[3],
                     'priority': r[4], 'state': r[5]} for r in cursor.fetchall()]
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()

    def get_task_by_id(self, task_id: int) -> Optional[Dict[str, Any]]:
        """Obtener tarea mediante consulta directa por ID."""
        conn = ConnectionPool(self.db_path).get_connection()
        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, project_id, title, description, priority, state FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()
            if row is None:
                return None
            return {'id': row[0], 'project_id': row[1], 'title': row[2], 'description': row[3],
                    'priority': row[4], 'state': row[5]}
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()

    def get_subtasks(self, task_id: int) -> List[Dict[str, Any]]:
        """Obtener subtareas de tarea (Regla #2 v0.1 API compatible)."""
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT s.id, t.title as parent_title,
                       s.description, s.priority, s.state, s.status,
                       s.started_at, s.ended_at, s.result_details
                FROM subtasks s
                JOIN tasks t ON s.task_id = t.id
                WHERE s.task_id=?
            """, (task_id,))

            subtasks = []
            for row in cursor.fetchall():
                subtasks.append({
                    'id': row[0],
                    'parent_task_id': task_id,
                    'title': row[1],
                    'description': row[2],
                    'priority': row[3],
                    'state': row[4],
                    'status': row[5],
                    'started_at': str(row[6]) if row[6] else None,
                    'ended_at': str(row[7]) if row[7] else None,
                    'result_details': row[8]
                })

            conn.close()
            return subtasks

        except Exception as e:
            print(f"Error get_subtasks: {e}")
            return []


def create_task_v0_2(
    project_id: int,
    title: str,
    description: str = None,
    priority: int = 5,
    state: str = "pending",
) -> Optional[Dict[str, Any]]:
    """Crear tarea v0.2 - wrapper público para API externa."""
    tm = TaskManager()
    result = tm.create_task(
        project_id=project_id,
        title=title,
        description=description,
        priority=priority,
        state=state
    )
    if result is not None:
        return {"id": result["id"], "title": result["title"]}
    return None


def list_tasks_v0_2() -> List[Dict[str, Any]]:
    """Listar tareas v0.2 - wrapper público para API externa."""
    tm = TaskManager()
    return tm.list_all_tasks()


def assign_agent(task_id: int, agent_id: int) -> bool:
    """Asignar tarea a agente (Regla #15 v0.2)."""
    # Implementación simple para asignación de agentes
    print(f"Asignando tarea {task_id} al agente {agent_id}")
    return True
