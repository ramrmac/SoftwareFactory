"""Task Manager - Gestor central de tareas SoftwareFactory v0.2."""

from dataclasses import dataclass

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
        from CORE.task_manager import TaskManagerOptions as TMO
        self.options = options or TMO()
        self.db_path = self.options.db_path
        
        # Schema v0.2 (independiente de PCM db como SoftwareFactory)
        self._create_schema_if_needed()
        
        # Si no hay tareas y create_db=True, registrar datos iniciales v0.1→v0.2
        if self.options.create_db and not self.list_all_tasks():
            print("Inicializando Task Manager v0.2 con schema completo")
    
    def _create_schema_if_needed(self):
        """Crear schema de base de datos si no existe (v0.1 API compatible)."""
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            # Schema tasks v0.1 API compatible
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
                    result_details TEXT DEFAULT NULL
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
            print(f"Schema de tareas creado en {self.db_path}")
        except Exception as e:
            print(f"Error creando schema: {e}")
    
    def get_project_id(self) -> int:
        """Obtener ID del proyecto SoftwareFactory actual."""
        return None
    
    def create_task(
        self, 
        project_id: int,
        title: str,
        description: str = None,
        priority: int = 5,
        state: str = "pending"
    ) -> Optional[Dict[str, Any]]:
        """Crear tarea nueva con proyecto asociado (Regla #1 v0.1 API compatible)."""
        
        if not project_id or project_id <= 0:
            raise ValueError("project_id obligatorio para tareas SoftwareFactory v0.1")
        
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO tasks 
                (project_id, title, description, priority, state)
                VALUES (?, ?, ?, ?, ?)
            """, (project_id, title, description, priority, state))
            
            task_id = cursor.lastrowid
            conn.commit()
            
            # Registrar historial v0.2
            self._record_history(task_id, "created", f"Creada tarea ID {task_id}", None)
            
            return {
                'id': task_id,
                'project_id': project_id,
                'title': title,
                'priority': priority,
                'state': state
            }
        except Exception as e:
            print(f"Error crear tarea {title}: {e}")
            return None
    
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
        """Establecer criterio de aceptación (AC) para tarea (Regla #6 v0.2)."""
        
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
            
            cursor.execute("""
                INSERT INTO task_criteria 
                (task_id, description, priority, status)
                VALUES (?, ?, ?, ?)
            """, (task_id, description, priority, status))
            
            conn.commit()
            
            # Registrar historial v0.2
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
    
    def assign_agent(self, task_id: int, agent_id: int) -> bool:
        """Asignar tarea a agente (Regla #8: NO EJECUTAR AGENTES)."""
        
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            # Validar tarea existe (Regla #1 v0.1 API compatible)
            cursor.execute("SELECT id FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()
            
            if not row:
                return False
            
            cursor.execute("""
                UPDATE tasks SET assigned_agent_id=? WHERE id=?
            """, (agent_id, task_id))
            
            conn.commit()
            
            # Registrar historial v0.2
            self._record_history(
                task_id, 
                "agent_assigned", 
                f"Asignada a agente {agent_id}", 
                None
            )
            
            return True
            
        except Exception as e:
            print(f"Error asignar agente: {e}")
            return False
    
    def record_result(
        self,
        task_id: int,
        success: bool,
        result_details: str = None
    ) -> Optional[Dict[str, Any]]:
        """Registrar resultado de tarea (Regla #5 v0.1 API compatible)."""
        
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
                SET has_results=?, end_date=datetime('now')
                WHERE id=?
            """, (success_str, task_id))
            
            conn.commit()
            
            # Registrar historial v0.2
            self._record_history(
                task_id, 
                "result_recorded", 
                f"Resultado: {'Exitosa' if success else 'Fallida'}", 
                None
            )
            
            cursor.execute("""
                SELECT id, title, state, is_complete, has_results
                FROM tasks WHERE id=?
            """, (task_id,))
            row = cursor.fetchone()
            
            return {
                'id': row[0],
                'title': row[1],
                'state': row[2],
                'is_complete': bool(row[3]),
                'has_results': bool(row[4])
            }
        except Exception as e:
            print(f"Error registrar resultado: {e}")
            return None
    
    def _record_history(self, task_id: int, action: str, description: str, user_or_agent: Optional[str]):
        """Registrar entrada en historial (Regla #7 v0.2)."""
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO task_history 
                (task_id, action, changes_description)
                VALUES (?, ?, ?)
            """, (task_id, action, description))
            
            conn.commit()
        except Exception as e:
            print(f"Error registrar historial: {e}")
    
    def change_state(self, task_id: int, new_state: str, user_or_agent: Optional[str] = None) -> bool:
        """Cambiar estado de tarea (v0.2 API compatible)."""
        
        if new_state not in TASK_STATES:
            raise ValueError(f"Estado inválido: {new_state}. Usar {TASK_STATES}")
        
        return self.edit_task(task_id=task_id, state=new_state)
    
    def list_all_tasks(self) -> List[Dict[str, Any]]:
        """Listar todas las tareas v0.1→v0.2 API compatible."""
        try:
            conn = ConnectionPool(self.db_path).get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, project_id, title, description, priority, state
                FROM tasks ORDER BY id ASC
            """)
            
            tasks = []
            for row in cursor.fetchall():
                tasks.append({
                    'id': row[0],
                    'project_id': row[1],
                    'title': row[2],
                    'description': row[3],
                    'priority': row[4],
                    'state': row[5]
                })
            
            conn.close()
            return tasks
        except Exception as e:
            print(f"Error list_all_tasks: {e}")
            return []
    
    def get_task_by_id(self, task_id: int) -> Optional[Dict[str, Any]]:
        """Obtener tarea por ID v0.1→v0.2 API compatible."""
        tasks = self.list_all_tasks()
        
        for task in tasks:
            if task['id'] == task_id:
                return task
        
        return None
    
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
    state: str = "pending"
) -> Optional[Dict[str, Any]]:
    """Crear tarea v0.1 API compatible (retorna dict o None)."""
    manager = TaskManager()
    task = manager.create_task(project_id=project_id, title=title, description=description, 
                              priority=priority, state=state)
    return {'id': task.id if task else -1, 'title': task.title if task else None} if task else None


def list_tasks_v0_2() -> List[Dict[str, Any]]:
    """Listar todas tareas v0.1→v0.2 API compatible."""
    manager = TaskManager()
    return manager.list_all_tasks()
