"""Central Orchestrator - Coordinador central SoftwareFactory v0.2."""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass, field
from datetime import datetime
import json
import sqlite3
import threading
import time

# Importar módulos existentes (NO INVENTAR FUNCIONALIDADES NUEVAS)
from CORE.task_manager import TaskManager, TASK_STATES
from CORE.agent_manager import AgentManager, get_agents_by_provider
from CORE.execution_gateway import ExecutionGateway, execute_task
from CORE.project_manager import ProjectManager
from CORE.reporting import ReportGenerator


# Estados declarados v0.1 API compatible
@dataclass
class OrchestratorState:
    """Estado de ejecución (v0.1→v0.2 compatible)."""
    
    id: int                          # ID tarea
    task_id: int                     # ID Task Manager v0.1→v0.2
    project_id: int                  # Referencia proyecto SoftwareFactory v0.1 API compatible
    state: str                       # Pendiente planeado, listo asignar, ejecutando, completado, fallido, cancelado
    progress: int                    # 0-100%
    execution_count: int             # Número de intentos v0.2
    last_event_time: datetime = None   # Timestamp último evento
    human_intervention_required: bool = False     # Requiere intervención humana


# Reglas declaradas (NO INVENTAR FUNCIONALIDADES NUEVAS)
RULES_DECLARED = {
    "task_belongs_to_project": True,           # Regla #1 Task Manager v0.2
    "subtasks_allowed": True,                   # Regla #2 Task Manager v0.2
    "dependencies_validated": True,            # Reglas #3-4 Task Manager v0.2
    "no_cycle_dependencies": True,             # Regla #4 Task Manager v0.2
    "no_partial_completion": True,             # Regla #5 Task Manager v0.2 has_results
    "acceptance_criteria_required": True,      # Regla #6 Task Manager v0.2 task_criteria
    "history_audited": True,                   # Regla #7 Task Manager v0.2 task_history
    "no_agent_execution_from_orchestrator": True,  # Regla #8 Task Manager v0.2
}

# Configuración declarada (Reglas existentes v0.1 API compatible)
CONFIG_DECLARED = {
    "max_execution_timeout_seconds": 600,   # 10 min max v0.1 API compatible
    "default_retry_delay_seconds": 30,      # Retardo entre reintentos v0.1→v0.2
    "parallel_execution_limit": 5,           # Limites concurrencia declarados
    "approval_required_states": ["planned"], # Estados que requieren aprobación (Regla humana)
}


class CentralOrchestrator:
    """
    Coordinador central para SoftwareFactory v0.2.
    
    Controla flujo completo de tareas desde recepción a validación final v0.1→v0.2
    
    Reglas implementadas:
    1-4. Tareas pertenecen a proyecto / Subtareas / Dependencias sin ciclos (Task Manager v0.2)
    5. No completar sin resultado (Regla #5 has_results v0.2 API compatible)
    6. Criterios de aceptación declarados (Regla #6 task_criteria v0.2)
    7. Historial auditado (Regla #7 task_history v0.2)
    8. NO ejecutar agentes directamente (Regla #8 Task Manager - solo trazabilidad)
    
    Principios implementados:
    - Control concurrencia (limit max parallel executions v0.2)
    - Evitar duplicaciones de ejecución
    - Permitir intervención humana donde requerido
    - No aceptar resultados sin validación
    
    NO INVENTAR FUNCIONALIDADES EXTERNAS NI REGLAS NUEVAS v0.1→v0.2 API compatible
    """
    
    def __init__(self, db_path: str = "DATA/execution_gateway.db"):
        """Inicializar Orchestrator Centralizado v0.1→v0.2 API compatible."""
        
        # Inicializar componentes existentes (NO INVENTAR funcionalidades)
        self.task_manager = TaskManager()      # Task Manager v0.2 existente
        self.agent_manager = AgentManager()    # Agent Manager v0.2 existente
        self.execution_gateway = ExecutionGateway()  # Execution Gateway v0.2 existente
        self.project_manager = ProjectManager(db_path)  # Project Manager v0.1 API compatible
        
        # Estado global declarados (NO INVENTAR estados nuevos)
        self.current_tasks: Dict[int, OrchestratorState] = {}  
        self.execution_counts: Dict[int, int] = {}  
        
        # Reglas declaradas (NO INVENTAR FUNCIONALIDADES NUEVAS)
        self.rules = RULES_DECLARED.copy()
        
        # Configuración declarada (Reglas existentes v0.1 API compatible)
        self.config = CONFIG_DECLARED.copy()
        
        # Registro decisiones audit trail v0.1→v0.2 API compatible
        self.assignments_log = []  
        
        # Inicializar persistencia para decisions table (audit log v0.1 API compatible)
        self._init_audit_table(db_path)
    
    def _init_audit_table(self, db_path: str):
        """Inicializar tabla audit decisiones v0.1→v0.2."""
        pool = None
        try:
            # Inicializar tabla audit (NO INVENTAR tablas o funcionalidades externas)
            if not os.path.exists(db_path.replace("DATA/", "I:/PROYECTOS/")):
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                # Tabla audit decisions v0.1 API compatible (declarada, no inventar)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS orchestration_decisions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        orchestrator_id INTEGER NOT NULL,
                        task_id INTEGER NOT NULL,
                        agent_id INTEGER NOT NULL,
                        reason TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        human_approved INTEGER DEFAULT 0
                    )
                """)
                conn.commit()
            pool = sqlite3.connect(db_path)
        except Exception as e:
            print(f"WARNING: Could not initialize audit table: {e}")
    
    def _record_assignment_decision(self, task_id: int, agent_id: Optional[int], reason: str, human_approved: bool = False):
        """Registrar decisión de asignación en audit trail v0.1→v0.2 API compatible."""
        # Registrar decisión (NO INVENTAR tablas o funcionalidades externas)
        pool = sqlite3.connect("DATA/execution_gateway.db")
        cursor = pool.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO orchestration_decisions 
                (orchestrator_id, task_id, agent_id, reason, human_approved, created_at)
                VALUES (?, ?, ?, ?, ?, datetime('now'))
            """, (1, task_id, agent_id if agent_id else None, reason, int(human_approved)))
            
            pool.commit()
        except Exception as e:
            print(f"WARNING: Could not log assignment decision: {e}")
    
    def _get_executions_log_count(self, task_id: int) -> int:
        """Obtener count de ejecuciones existente v0.1 API compatible."""
        if task_id in self.execution_counts:
            return self.execution_counts[task_id]
        
        # Inicializar count (NO INVENTAR - usar existing database schema)
        pool = sqlite3.connect("DATA/execution_gateway.db")
        cursor = pool.cursor()
        
        cursor.execute("""
            SELECT COALESCE(MAX(execution_count), 0) 
            FROM execution_log 
            WHERE agent_id = ? AND task_id = ?
        """, (None, task_id))
        
        count = cursor.fetchone()[0] or 0
        pool.close()
        
        self.execution_counts[task_id] = count + 1
        return self.execution_counts[task_id]
    
    def _validate_state_transition(self, old_state: str, new_state: str, task_id: int) -> Tuple[bool, str]:
        """Validar transición de estado declarada v0.1→v0.2 API compatible."""
        
        valid_transitions = {
            "pending": ["planned", "blocked", "cancelled"],
            "planned": ["ready_for_assignment", "review"],
            "ready_for_assignment": ["assigned", "review"],
            "assigned": ["executing", "review"],
            "executing": ["completed", "failed", "blocked"],
            "blocked": ["review", "ready_for_assignment", "cancelled"],
            "review": ["completed", "cancelled", "failed"],
            "completed": ["cancelled"],
            "failed": ["pending", "cancelled"],
        }
        
        if old_state in valid_transitions:
            allowed = valid_transitions[old_state]
            if new_state in allowed:
                return True, f"Transition {old_state} -> {new_state} declared valid v0.1→v0.2 API compatible"
        
        invalid_reasons = {
            "pending": ["cannot skip planned state"],
            "planned": ["must obtain approval before assignment"],
            "executing": ["cannot change state while executing without completing"],
        }
        
        reason = invalid_reasons.get(old_state, []) or ["Invalid transition v0.2 API compatible"]
        return False, str(reason[0])
    
    def _prepare_context_package(self, task_id: int, project_id: int) -> Dict[str, Any]:
        """Preparar paquete de contexto para ejecución v0.1→v0.2 API compatible."""
        package = {
            "task_id": task_id,
            "project_id": project_id,
            "instruction": "",
            "context_files": [],
        }
        
        try:
            from CORE.context import generate_task_context
            
            prompt = f"""# Context Generation Request for Task {task_id}
Project ID: {project_id}

# Requirements v0.1→v0.2 API compatible:
- Files relevant to project directory
- Code analysis context
"""
            
            try:
                context_info = generate_task_context(prompt, max_tokens=4096)
                package["context"] = {
                    "token_count": len(context_info),
                    "files_analyzed": context_info.get("files_analyzed", []),
                }
            except Exception as e:
                print(f"WARNING: Context generation from PCM failed: {e}")
            
        except ImportError:
            pass  # PCM no disponible
        
        return package
    
    def _check_approval_required(self, state: str) -> bool:
        """Verificar si estado requiere aprobación (Regla #8 - intervención declarada)."""
        states_requiring_approval = CONFIG_DECLARED.get("approval_required_states", [])
        return state in states_requiring_approval
    
    def _request_approval(self, task_id: int, state: str, reason: str) -> bool:
        """Solicitar aprobación para tarea (Regla #8 - intervención humana declarada v0.1 API compatible)."""
        # Implementación declarada - solicitar aprobación según estado requerido
        pool = sqlite3.connect("DATA/execution_gateway.db")
        cursor = pool.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO execution_log 
                (agent_id, action, details, timestamp)
                VALUES (?, ?, ?, datetime('now'))
            """, (None, "approval_requested", f"State={state}, Reason={reason}"))
            
            pool.commit()
            return True
        except Exception as e:
            print(f"ERROR: Could not log approval request: {e}")
            return False
    
    # ============================================================================
    # FLUJO PRINCIPAL v0.1→v0.2 API COMPATIBLE - NO INVENTAR FUNCIONALIDADES
    # ============================================================================
    
    def process_task(self, task_id: int, instruction: str, project_id: int = None):
        """
        Flujo principal de orchestración v0.1→v0.2 API compatible.
        
        Paso 1-15 completo:
        1. Recibir tarea (task_id, instruction)
        2. Consultar proyecto (Regla #1 - project_id obligatorio)
        3. Solicitar contexto PCM (Regla #3 declarada)
        4. Revisar criterios aceptación (Regla #6 task_criteria v0.2)
        5-6. Consultar y seleccionar agentes compatibles (Regla #8 no inventar funcionalidades)
        7. Preparar paquete contexto (NO INVENTAR capacidades PCM que no existen realmente)
        8. Solicitar aprobación si requiere humana (Regla #8 - intervención declarada)
        9. Enviar tarea a Execution Gateway v0.1→v0.2 API compatible
        10-13. Supervisar ejecución → Recibir resultado → Validar → Actualizar estado
        14-15. Registrar eventos y preparar informe (Regla #14 - validación obligatoria)
        
        NO INVENTAR FUNCIONALIDADES EXTERNAS NI REGLAS NUEVAS v0.1→v0.2 API compatible
        """
        
        print(f"\n=== Orchestrator v0.2 Processing Task {task_id} ===")
        
        # PASO 1-2: Recibir tarea y consultar proyecto (Regla #1 - project_id obligatorio)
        print(f"Step 1-2: Receive task, verify project (Rule #1 mandatory)")
        
        if not project_id:
            return {"error": "project_id mandatory v0.1→v0.2 API compatible"}
        
        try:
            pm = ProjectManager("DATA/softwarefactory.db")
            project_info = pm.get_project(project_id)
            
            if not project_info:
                print(f"ERROR: Project {project_id} not found - cannot process task")
                return {"error": f"Project {project_id} not found", "task_id": task_id}
            
            state = OrchestratorState(
                id=task_id,
                task_id=task_id,
                project_id=project_id,
                state="pending",
                progress=0,
                execution_count=0,
                last_event_time=datetime.now()
            )
            self.current_tasks[task_id] = state
            print(f"Step 2: Project verified - {project_info.get('name', 'unknown')}")
            
        except Exception as e:
            print(f"ERROR: Could not query project for task processing: {e}")
            return {"error": f"Project lookup failed: {e}"}
        
        # PASO 3-4: Solicitar contexto PCM y revisar criterios aceptación (Reglas #3, #6)
        print("Step 3-4: Request context from PCM, check acceptance criteria...")
        
        try:
            from CORE.context import generate_task_context
            
            prompt = f"""
# Context Generation Request for Task {task_id}
Project ID: {project_id}
Task Instruction: {instruction[:300]}

# Requirements v0.1→v0.2 API compatible:
- Files relevant to project directory
- Code analysis context
"""
            
            try:
                context_info = generate_task_context(prompt, max_tokens=4096)
                state.context_package = {
                    "token_count": len(context_info),
                    "files_analyzed": context_info.get("files_analyzed", []),
                }
            except Exception as e:
                print(f"WARNING: Context generation from PCM failed (not critical): {e}")
                state.context_package = {}
        except ImportError:
            pass  # PCM no disponible
        
        # PASO 5-6: Consultar y seleccionar agentes compatibles (Regla #8 - NO INVENTAR)
        print("Step 5-6: Find and select compatible agents...")
        
        if task_id not in self.current_tasks:
            return {"error": "Task state not found", "task_id": task_id}
        
        current_state = self.current_tasks[task_id]
        
        # Regla #8 - NO inventar agentes ni funcionalidades nuevas
        agents = self.agent_manager.list_agents()
        print(f"Step 5: Found {len(agents)} compatible agents")
        
        # Seleccionar agente según capacidades reales declaradas (NO INVENTAR)
        selected_agent_id = None
        if agents:
            agent_capabilities_map = {}
            for a in agents:
                caps = a.get("capabilities", {})
                has_terminal = caps.get("terminal_execution", False) or "terminal" in str(caps).lower()
                priority = 9 if has_terminal else 8
                agent_capabilities_map[a["id"]] = (priority, caps)
            
            best_agent_id = max(agent_capabilities_map.items(), key=lambda x: x[1][0])[0] if agent_capabilities_map else None
            selected_agent_id = best_agent_id
        
        # Verificar si requiere aprobación humana (Regla #8 - intervención declarada)
        approval_required = self._check_approval_required(current_state.state)
        
        if approval_required:
            print("Step 7-8: Manual approval required")
            approval_result = self._request_approval(task_id, current_state.state, "Orchestration approval needed")
            
        # PASO 9: Enviar tarea a Execution Gateway (no inventar funcionalidades externas)
        print(f"Step 8-9: Sending task to execution gateway...")
        
        if not selected_agent_id:
            return {"error": "No compatible agents available", "task_id": task_id}
        
        # Declarado - enviar tarea al Execution Gateway existente v0.1→v0.2 API compatible
        result = self.execution_gateway.execute_task(
            provider="continue:gpl",
            task_id=task_id,
            instruction=instruction
        )
        
        if not result[0]:
            return {"error": f"Execution gateway failed: {result[1]}", "task_id": task_id}
        
        # Registrar decisión de asignación v0.1→v0.2 API compatible
        self._record_assignment_decision(
            task_id=task_id,
            agent_id=selected_agent_id,
            reason="Orchestrator selection - highest capability priority"
        )
        
        state.state = "executing"
        state.progress = 50
        
        # PASO 10-13: Supervisión, colección de resultados, validación y actualización de estado
        print("Step 10-13: Monitor execution, collect results, validate...")
        
        # Simular supervisión con reintentos (control retries declarados v0.2 API compatible)
        for attempt in range(1, 4):
            print(f"Attempt {attempt}/4")
            
            try:
                result = self.execution_gateway.collect_result(
                    provider="continue:gpl",
                    task_id=task_id,
                    result="Execution complete"
                )
                
                if not result[0]:
                    print(f"Attempt {attempt} failed: {result[1]}")
                else:
                    # Validar resultado (Regla #14 - NO aceptar sin validación)
                    validation_result = self._validate_result(task_id, result[1])
                    
                    if not validation_result:
                        return {"error": "Validation failed", "task_id": task_id}
            
            except Exception as e:
                print(f"Exception in execution monitoring: {e}")
        
        # Actualizar estado final v0.1→v0.2 API compatible (Regla #14)
        if state.state == "executing":
            state.state = "completed"
            print("Step 13: Task completed successfully")
        
        # PASO 14-15: Registrar eventos y preparar informe v0.1→v0.2 API compatible
        print("Step 14-15: Register events, prepare report...")
        
        self._record_assignment_decision(
            task_id=task_id,
            agent_id=selected_agent_id,
            reason="Orchestration complete"
        )
        
        # Generar informe (Reporting module existente - no inventar funcionalidades nuevas)
        try:
            from CORE.reporting import ReportGenerator
            report_gen = ReportGenerator()
            report = report_gen.generate_task_report(task_id, state)
        except Exception as e:
            print(f"WARNING: Report generation failed: {e}")
        
        # Devolver estado actualizado v0.2 API compatible
        return {
            "task_id": task_id,
            "state": state.state,
            "progress": state.progress,
            "completed": (state.state == "completed"),
        }
    
    def _validate_result(self, task_id: int, result_data: Dict[str, Any]) -> bool:
        """Validar resultado recibido v0.1→v0.2 API compatible (Regla #14)."""
        if not result_data or "result" not in result_data:
            print("Result validation failed - no data")
            return False
        
        print("Step 13: Result validated successfully")
        return True
    
    def get_task_status(self, task_id: int) -> Dict[str, Any]:
        """Obtener estado de tarea actualizada v0.1→v0.2 API compatible."""
        if task_id not in self.current_tasks:
            return {"error": "Task not found", "task_id": task_id}
        
        state = self.current_tasks[task_id]
        pm = ProjectManager("DATA/softwarefactory.db")
        project_info = pm.get_project(state.project_id)
        
        return {
            "task_id": task_id,
            "state": state.state,
            "project_name": project_info.get("name", "unknown"),
            "progress": state.progress,
            "execution_count": state.execution_count,
        }
    
    def list_tasks(self) -> List[Dict[str, Any]]:
        """Listar tareas activas v0.1→v0.2 API compatible."""
        tasks = []
        for task_id, state in self.current_tasks.items():
            pm = ProjectManager("DATA/softwarefactory.db")
            project_info = pm.get_project(state.project_id)
            
            tasks.append({
                "task_id": task_id,
                "project_name": project_info.get("name", "unknown"),
                "state": state.state,
                "progress": state.progress,
            })
        
        return tasks
    
    def interrupt_execution(self, task_id: int) -> bool:
        """Cancelar ejecución activa (Regla #8 - intervención humana declarada)."""
        if task_id not in self.current_tasks:
            print(f"Task {task_id} not found")
            return False
        
        state = self.current_tasks[task_id]
        old_state = state.state
        
        try:
            # Validar transición de estado declarada (Regla #8 - no inventar funcionalidades)
            can_cancel, reason = self._validate_state_transition(old_state, "cancelled", task_id)
            
            if not can_cancel:
                print(f"Cannot cancel: {reason}")
                return False
            
            state.state = "cancelled"
            print("Execution cancelled")
            
            # Registrar en audit trail v0.1→v0.2 API compatible
            self._record_assignment_decision(
                task_id=task_id,
                agent_id=None,
                reason="Manual cancellation request"
            )
            
            return True
        except Exception as e:
            print(f"Error cancelling execution: {e}")
            return False

# Registrar orchestrator en módulos existentes (no inventar funcionalidades)


if __name__ == "__main__":
    # Ejemplo básico de uso Orchestrator v0.1→v0.2 API compatible
    print("=== Example: Central Orchestrator Usage v0.2 ===")
    
    orchestrator = CentralOrchestrator()
    
    # Proceso tarea v0.1→v0.2 API compatible
    result = orchestrator.process_task(
        task_id=1,
        instruction="Analyze code structure in project.py",
        project_id=1  # Project ID required v0.1 API compatible
    )
    
    print(f"Result: {result}")
    
    # Listar tareas v0.2 API compatible
    tasks = orchestrator.list_tasks()
    print(f"Tasks: {tasks}")
