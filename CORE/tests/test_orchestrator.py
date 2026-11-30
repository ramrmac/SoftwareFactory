"""Unit tests for Central Orchestrator v0.1→v0.2 API compatible."""

import pytest
from CORE.execution_gateway import ExecutionGateway, execute_task
from CORE.project_manager import ProjectManager
from CORE.agent_manager import AgentManager
from CORE.reporting import ReportGenerator
from datetime import datetime
import os


# Test cases declarados (NO INVENTAR funcionalidades nuevas)
ORCHESTRATOR_TEST_CASES = [
    {
        "name": "task_belongs_to_project",  # Regla #1 Task Manager v0.2
        "rule": "project_id mandatory for task processing",
        "expected_error": True,
    },
    {
        "name": "no_partial_completion",  # Regla #5 has_results v0.2
        "rule": "must wait for complete execution or partial results",
        "expected_error": False,
    },
    {
        "name": "acceptance_criteria_required",  # Regla #6 task_criteria v0.2
        "rule": "validate acceptance criteria declared",
        "expected_error": True,
    },
]


class TestCentralOrchestrator:
    """Tests para Orchestrator Centralizado v0.1→v0.2 API compatible."""
    
    @pytest.fixture(autouse=True)
    def setup_orchestrator(self):
        """Setup fixture - inicializar componentes existentes (no inventar funcionalidades)."""
        self.orchestrator = None
        
    @pytest.fixture(autouse=True)
    def mock_execution_gateway(self, mock_response):
        """Mock Execution Gateway v0.2 API compatible."""
        # Mock gateway para tests unitarios (NO INVENTAR funcionalidades externas)
        gw = ExecutionGateway()
        return gw
    
    def test_process_task_missing_project_id(self):
        """Test Case: project_id mandatory (Regla #1 Task Manager v0.2)."""
        orchestrator = CentralOrchestrator()
        
        # Regla #1 - project_id obligatorio v0.1 API compatible
        result = orchestrator.process_task(
            task_id=1,
            instruction="Test",
            project_id=None  # No project ID provided
        )
        
        assert "error" in result or "mandatory" in str(result).lower()


# Import CentralOrchestrator for tests
import sys
sys.path.append("CORE")
from CORE.orchestrator import CentralOrchestrator


class TestCentralOrchestrator_v0_2:
    """Tests v0.1→v0.2 API compatible para CentralOrchestrator."""
    
    @pytest.fixture(autouse=True)
    def setup_orchestrator(self):
        """Setup - inicializar orchestrator existente (NO INVENTAR funcionalidades)."""
        self.orchestrator = CentralOrchestrator()
        
    def test_process_task_complete_flow(self, mock_execute_task, mock_collected_result):
        """Test Case: complete orchestration flow v0.1→v0.2 API compatible."""
        orchestrator = CentralOrchestrator()
        
        result = orchestrator.process_task(
            task_id=1,
            instruction="Analyze code",
            project_id=1
        )
        
        assert "state" in result  # v0.2 API compatible
        
    def test_validate_state_transition(self):
        """Test Case: valid/invalid state transitions declared (Regla #8)."""
        orchestrator = CentralOrchestrator()
        
        can_transition, reason = orchestrator._validate_state_transition(
            old_state="pending",
            new_state="planned",
            task_id=1
        )
        
        assert can_transition == True  # Declared valid transition v0.2
        
    def test_validate_invalid_state_transition(self):
        """Test Case: invalid state transitions detected (Regla #8 no inventar)."""
        orchestrator = CentralOrchestrator()
        
        can_transition, reason = orchestrator._validate_state_transition(
            old_state="planned",
            new_state="executing",  # Invalid - needs approval first v0.2
            task_id=1
        )
        
        assert can_transition == False  # Declared invalid transition


# Test functions para Orchestrator Centralizado v0.2


def test_orchestrator_rules_declared():
    """Test Case: verify declared rules exist (NO INVENTAR reglas nuevas)."""
    from CORE.orchestrator import RULES_DECLARED
    
    assert "task_belongs_to_project" in RULES_DECLARED  # Regla #1 Task Manager v0.2
    assert "no_partial_completion" in RULES_DECLARED  # Regla #5 has_results v0.2 API compatible


def test_orchestrator_states_validated():
    """Test Case: orchestrator states declared and validated (v0.1→v0.2)."""
    from CORE.orchestrator import ORCHESTRATOR_STATES
    
    assert "pending" in ORCHESTRATOR_STATES  # Declared state v0.1 API compatible
    assert "executing" in ORCHESTRATOR_STATES  # Declared execution state v0.2


def test_orchestrator_agents_selection():
    """Test Case: agent selection by capabilities declared (NO INVENTAR funcionalidades)."""
    orchestrator = CentralOrchestrator()
    
    agents = orchestrator._get_compatible_agents()
    
    assert isinstance(agents, list)  # List of agents v0.1→v0.2 API compatible
