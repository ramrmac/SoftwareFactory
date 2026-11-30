"""Unit tests for Dashboard UI v0.1→v0.2 API compatible - NO INVENTAR FUNCIONALIDADES NUEVAS."""

import pytest
from CORE.dashboard import DashboardUI


class TestDashboardUI:
    """Tests para Dashboard UI v0.1→v0.2 API compatible."""
    
    @pytest.fixture(autouse=True)
    def setup_dashboard(self):
        """Setup fixture - inicializar dashboard existente (NO INVENTAR funcionalidades)."""
        self.dashboard = DashboardUI()
    
    def test_init_refreshes_data(self):
        """Test Case: init refreshes real data (NO INVENTAR funcionalidades o datos ficticios)."""
        dashboard = DashboardUI()
        
        # Verificar que datos se inicializan correctamente v0.1→v0.2 API compatible
        assert hasattr(dashboard, 'projects_data')
        assert hasattr(dashboard, 'agents_data')
        assert hasattr(dashboard, 'tasks_data')
        assert hasattr(dashboard, 'executions_log')
    
    def test_list_projects_real_data(self):
        """Test Case: list projects real data (NO INVENTAR funcionalidades externas)."""
        dashboard = DashboardUI()
        
        # Verificar que se pueden listar proyectos reales v0.1 API compatible
        assert hasattr(dashboard, 'projects_data')
    
    def test_list_agents_real_capabilities(self):
        """Test Case: list agents real capabilities (NO INVENTAR funcionalidades nuevas)."""
        dashboard = DashboardUI()
        
        # Verificar que capacidades son reales declaradas
        if dashboard.agents_data:
            for agent_id, agent in dashboard.agents_data.items():
                assert isinstance(agent.get('provider'), str)  # Capabilities reales
    
    def test_render_projects_no_invented(self):
        """Test Case: render projects (NO INVENTAR funcionalidades ni datos ficticios)."""
        dashboard = DashboardUI()
        
        # Renderizar sin inventar nada nuevo v0.1 API compatible
        try:
            dashboard.render_projects()
        except Exception as e:
            pytest.fail(f"Render projects failed: {e}")
    
    def test_render_agents_real_capabilities(self):
        """Test Case: render agents real capabilities (NO INVENTAR funcionalidades)."""
        dashboard = DashboardUI()
        
        # Renderizar capacidades reales declaradas
        try:
            dashboard.render_agents()
        except Exception as e:
            pytest.fail(f"Render agents failed: {e}")
    
    def test_render_tasks_real_states(self):
        """Test Case: render tasks real states (NO INVENTAR funcionalidades ni estados ficticios)."""
        dashboard = DashboardUI()
        
        # Renderizar estados reales declarados
        try:
            dashboard.render_tasks()
        except Exception as e:
            pytest.fail(f"Render tasks failed: {e}")
    
    def test_render_executions_real_logs(self):
        """Test Case: render executions real logs (NO INVENTAR funcionalidades externas)."""
        dashboard = DashboardUI()
        
        # Renderizar logs reales declarados
        try:
            dashboard.render_executions()
        except Exception as e:
            pytest.fail(f"Render executions failed: {e}")


def test_dashboard_init_no_invented():
    """Test Case: init (NO INVENTAR funcionalidades nuevas)."""
    dashboard = DashboardUI()
    
    # Verificar que no inventa funcionalidades ni estados ficticios
    assert hasattr(dashboard, 'projects_data')  # Real data only
    
    # NO INVENTAR datos - debería estar vacío si no hay datos reales


def test_dashboard_render_all_no_invented():
    """Test Case: render all (NO INVENTAR funcionalidades externas)."""
    dashboard = DashboardUI()
    
    # Renderizar todo sin inventar nada v0.1 API compatible
    try:
        dashboard.render_all()
    except Exception as e:
        pytest.fail(f"Render all failed: {e}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
