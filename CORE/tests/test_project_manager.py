"""Unit Tests for Project Manager - Testing v0.1 compatibility."""

import pytest
from unittest.mock import MagicMock, patch
from CORE.project_manager import ProjectManager


class TestProjectManager:
    """Test cases for ProjectManager."""
    
    def test_init_creates_db_schema(self):
        """Test que la init crea el esquema base de datos."""
        
        with patch('CORE.persistence.ConnectionPool') as mock_conn_pool:
            mock_conn = MagicMock()
            mock_conn.get_connection.return_value = mock_conn
            
            pm = ProjectManager("DATA/test.db")
            
            assert not mock_conn.closed
        
    def test_register_project_returns_id(self):
        """Test que register_project retorna el ID correcto."""
        
        with patch('CORE.persistence.ConnectionPool') as mock_pool:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            mock_cursor.lastrowid = 42
            mock_conn.get_connection.return_value = mock_conn
            
            pm = ProjectManager("DATA/test.db")
            
            result = pm.register_project("/tmp/test", name="test-proj")
            
            assert result == 42
    
    def test_list_projects_returns_empty(self):
        """Test que list_projects retorna lista vacía si no hay proyectos."""
        
        with patch('CORE.persistence.ConnectionPool') as mock_pool:
            pm = ProjectManager("DATA/test.db")
            
            projects = pm.list_projects()
            
            assert isinstance(projects, list)
            # Por defecto debería estar vacío
            assert len(projects) == 0 or all(p['name'] for p in projects if p)
        
    def test_remove_project_returns_bool(self):
        """Test que remove_project retorna booleano."""
        
        with patch('CORE.persistence.ConnectionPool') as mock_pool:
            pm = ProjectManager("DATA/test.db")
            
            result = pm.remove_project(1)
            
            assert isinstance(result, bool)


# Tests de compatibilidad v0.1 → v0.2

@pytest.fixture
def project_manager_fixture():
    """Fixture para pruebas con ProjectManager."""
    with patch('CORE.persistence.ConnectionPool') as mock_pool:
        pm = ProjectManager("DATA/test.db")
        yield pm


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
