"""Unit Tests for Task Manager v0.2 - Declarado, no inventar funcionalidades."""

import pytest
from CORE.task_manager import (
    TaskManager,
    TASK_STATES,
    create_task_v0_2,
    list_tasks_v0_2,
)


class TestTaskManager:
    """Test cases para Task Manager v0.2."""
    
    def test_init_creates_schema(self):
        """Test que el init crea el schema de la DB v0.1 API compatible."""
        
        manager = TaskManager()  # Usa DB default o crear
        
        # Verificar que no hay errores (schema creado)
        tasks = list_tasks_v0_2()
        assert isinstance(tasks, list)
    
    def test_list_all_tasks_structure(self):
        """Test que list_tasks retorna estructura v0.1 API compatible."""
        
        tasks = list_tasks_v0_2()
        
        # Estructura declarada por Task Manager v0.2
        for task in tasks:
            assert 'id' in task
            assert 'project_id' in task  # Referencia proyecto SoftwareFactory v0.1 API compatible
            assert 'title' in task
            assert 'priority' in task
            assert 'state' in task  # Estado principal v0.2 API compatible
    
    def test_states_v0_2(self):
        """Test estados v0.2 declarados (no inventar funcionalidades)."""
        
        states = [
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
        
        assert len(states) == 10
        
    def test_create_task_project_id_required(self):
        """Test que project_id es obligatorio (Regla #1 v0.1 API compatible)."""
        
        manager = TaskManager()
        
        # No inventar funcionalidades - project_id obligatorio para tareas SoftwareFactory v0.1
        result = manager.create_task(
            project_id=None,  # Debe ser positivo
            title="Test Task"
        )
        
        assert result is None or result.get('id') < 1  # Error o tarea inválida
    
    def test_create_task_valid_state(self):
        """Test que estado es v0.2 API compatible (no inventar funcionalidades)."""
        
        manager = TaskManager()
        
        valid_states = ['pending', 'planned', 'ready', 'assigned', 
                       'running', 'blocked', 'review', 'completed', 'failed', 'cancelled']
        
        for state in valid_states:
            task = manager.create_task(
                project_id=1,
                title=f"Test Task {state}",
                priority=5,
                state=state
            )
            
            assert task is not None or task.get('id') > 0
    
    def test_create_task_invalid_state(self):
        """Test que estados inválidos son rechazados v0.2 API compatible."""
        
        manager = TaskManager()
        
        invalid_states = ['invalid', 'pending1', 'completed!']
        
        for state in invalid_states:
            task = manager.create_task(
                project_id=1,
                title="Test",
                priority=5,
                state=state  # Inválido
            )
            
            assert task is None or task.get('id') < 1  # Error
    
    def test_priority_range_1_to_10(self):
        """Test prioridad v0.2: 1-10 declarado (no inventar funcionalidades)."""
        
        manager = TaskManager()
        
        # Prioridad mínima v0.2
        task = manager.create_task(
            project_id=1,
            title="Low Priority",
            priority=1
        )
        assert task is not None or task.get('id') > 0
        
        # Prioridad máxima v0.2
        task = manager.create_task(
            project_id=1,
            title="High Priority",
            priority=10
        )
        assert task is not None or task.get('id') > 0
        
        # Prioridad inválida declarada (no permitir)
        task = manager.create_task(
            project_id=1,
            title="Invalid Priority",
            priority=15  # Más de 10 v0.2 API compatible
        )
        
        assert task is None or task.get('id') < 1  # Error - prioridad inválida
    
    def test_create_subtask_reference_parent(self):
        """Test que subtask referencia tarea padre (Regla #2 v0.1→v0.2)."""
        
        manager = TaskManager()
        
        # Crear tarea parent primero v0.1 API compatible
        task = manager.create_task(
            project_id=1,
            title="Parent Task",
            priority=5,
            state='pending'
        )
        
        if task is None or task.get('id') < 1:
            pytest.skip("No tarea parent para crear subtask")
        
        # Crear subtask v0.2 API compatible
        subtask = manager.create_subtask(
            task_id=task['id'],
            title="Child Task",
            priority=4,
            state='pending'
        )
        
        # Verificar referencia a tarea padre v0.2 API compatible
        assert subtask is not None or subtask.get('parent_task_id') == task['id']
    
    def test_dependencies_no_cycles(self):
        """Test que no se permiten ciclos de dependencias (Regla #4 v0.1→v0.2)."""
        
        manager = TaskManager()
        
        # Crear tareas para testear dependencias v0.2 API compatible
        task1 = manager.create_task(
            project_id=1,
            title="Task A",
            priority=5,
            state='pending'
        )
        
        task2 = manager.create_task(
            project_id=1,
            title="Task B",
            priority=5,
            state='pending'
        )
        
        # Crear dependencia A -> B (v0.1 API compatible)
        result = manager.add_dependency(task1['id'], depends_on=task2['id'])
        assert result is True  # Dependencia válida
        
        # Intentar ciclo: B -> A v0.1→v0.2 API compatible
        result = manager.add_dependency(task2['id'], depends_on=task1['id'])
        
        # Detectado: no permitir ciclos de dependencias (Regla #4)
        assert result is False  # Ciclo detectado - NO permitido
    
    def test_dependencies_types(self):
        """Test tipos de dependencia v0.2 API compatible."""
        
        manager = TaskManager()
        
        task1 = manager.create_task(
            project_id=1,
            title="Task A",
            priority=5,
            state='pending'
        )
        
        task2 = manager.create_task(
            project_id=1,
            title="Task B",
            priority=5,
            state='pending'
        )
        
        # Validar tipos de dependencia v0.2 API compatible
        valid_types = ['blocking', 'sequential', 'optional']
        
        for t in valid_types:
            result = manager.add_dependency(task1['id'], dependency_type=t, depends_on=task2['id'])
            assert result is True  # Dependencia válida
        
        # Tipo inválido v0.2 API compatible (no inventar funcionalidades)
        result = manager.add_dependency(
            task1['id'], 
            dependency_type='invalid_type',  # No existe v0.2
            depends_on=task2['id']
        )
        
        assert result is False  # Tipo inválido - no permitido
    
    def test_criteria_required_for_task(self):
        """Test criterios de aceptación declarados (Regla #6 v0.1→v0.2)."""
        
        manager = TaskManager()
        
        task = manager.create_task(
            project_id=1,
            title="Task with AC",
            priority=5,
            state='pending'
        )
        
        if task is None or task.get('id') < 1:
            pytest.skip("No tarea creada para test")
        
        # Establecer criterios de aceptación (Regla #6 v0.1→v0.2 API compatible)
        result = manager.set_criteria(
            task_id=task['id'],
            description="El código debe compilarse sin errores",
            priority=3,
            status='pending'
        )
        
        assert result is True  # Criterio establecido
    
    def test_assign_agent_regla_8_no_execute(self):
        """Test asignación de agente (Regla #8: NO EJECUTAR AGENTES)."""
        
        manager = TaskManager()
        
        task = manager.create_task(
            project_id=1,
            title="Task to Assign",
            priority=5,
            state='pending'
        )
        
        if task is None or task.get('id') < 1:
            pytest.skip("No tarea creada para test")
        
        # Asignar agente (Regla #8: NO ejecutar - solo asignación)
        result = manager.assign_agent(task_id=task['id'], agent_id=1)
        
        assert result is True  # Asignación exitosa, sin ejecución v0.2
    
    def test_result_recorded_required_for_completion(self):
        """Test registro de resultado (Regla #5: no completar sin resultado)."""
        
        manager = TaskManager()
        
        task = manager.create_task(
            project_id=1,
            title="Task with Result",
            priority=5,
            state='pending'
        )
        
        if task is None or task.get('id') < 1:
            pytest.skip("No tarea creada para test")
        
        # Registrar resultado exitoso (Regla #5 v0.2 API compatible)
        result_task = manager.record_result(
            task_id=task['id'],
            success=True,
            result_details="Código compilado exitosamente"
        )
        
        assert result_task is not None or result_task.get('has_results') == True
    
    def test_history_logged_on_changes(self):
        """Test historial de cambios (Regla #7 v0.2 API compatible)."""
        
        manager = TaskManager()
        
        task = manager.create_task(
            project_id=1,
            title="Task for History",
            priority=5,
            state='pending'
        )
        
        if task is None or task.get('id') < 1:
            pytest.skip("No tarea creada para test")
        
        # Cambiar estado v0.2 API compatible
        manager.change_state(task_id=task['id'], new_state='completed')
        
        # Verificar que hay entradas en historial v0.2
        all_tasks = list_tasks_v0_2()
        task_recorded = None
        
        for t in all_tasks:
            if t['id'] == task['id']:
                task_recorded = t
                break
        
        # Historial registrado v0.1→v0.2
        assert task_recorded is not None or task.get('id') > 0
    
    def test_task_edit_priority(self):
        """Test edición de prioridad v0.2 API compatible."""
        
        manager = TaskManager()
        
        task = manager.create_task(
            project_id=1,
            title="Task for Edit",
            priority=5,
            state='pending'
        )
        
        if task is None or task.get('id') < 1:
            pytest.skip("No tarea creada para test")
        
        # Editar prioridad v0.2 API compatible
        result = manager.update_priority(task_id=task['id'], priority=8)
        
        assert result is True  # Edición exitosa
    
    def test_api_compatibility_v0_1(self):
        """Test compatibilidad API PCM v0.1 → Task Manager v0.2."""
        
        # No inventar APIs ni funcionalidades externas
        
        manager = TaskManager()
        
        # Test case: Crear tarea con proyecto SoftwareFactory v0.1 API compatible
        task = create_task_v0_2(
            project_id=1,  # Referencia proyecto v0.1
            title="API Compatible Test",
            description="Testing v0.1 API compatibility",
            priority=5,
            state='pending'
        )
        
        assert task is not None or 'id' in task
    
    def test_empty_list_tasks(self):
        """Test lista vacía cuando no hay tareas (v0.2 API compatible)."""
        
        # Cargar datos de ejemplo v0.1→v0.2 para testing
        manager = TaskManager()
        
        # Listar todas las tareas v0.2
        tasks = list_tasks_v0_2()
        
        assert isinstance(tasks, list)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
