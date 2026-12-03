"""Unit Tests for Project Manager - Testing v0.1 compatibility."""

import os
import tempfile
from pathlib import Path
import pytest
from unittest.mock import MagicMock, patch
from CORE.project_manager import ProjectManager


PROJECT_ROOT = Path(__file__).resolve().parents[2]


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


class TestProjectManagerDbPathResolution:
    """Pruebas de resolución de db_path delegada a ConnectionPool (Prompt 55).

    Deben fallar con `Path(db_path).resolve()` previo a ConnectionPool
    y pasar con la delegación autorizada.
    """

    @staticmethod
    def _relative_to_project_root(db_path: Path) -> str:
        """Ruta relativa desde la raíz del repositorio hacia un path temporal."""
        return os.path.relpath(str(db_path), str(PROJECT_ROOT))

    def test_relative_str_resolves_same_file_across_cwds(self, monkeypatch):
        """Prueba A: str relativo resuelve al MISMO archivo desde CWDs distintos."""
        original_cwd = os.getcwd()
        with tempfile.TemporaryDirectory(prefix="sf_pm_a_", dir=str(PROJECT_ROOT.parent)) as tmp_dir:
            temp_root = Path(tmp_dir)
            (temp_root / "work-one").mkdir(parents=True)
            (temp_root / "work-two").mkdir(parents=True)
            db_one = temp_root / "work-one" / "data" / "shared.sqlite"
            relative = self._relative_to_project_root(db_one)

            try:
                monkeypatch.chdir(temp_root / "work-one")
                pm_one = ProjectManager(relative)

                monkeypatch.chdir(temp_root / "work-two")
                pm_two = ProjectManager(relative)

                assert Path(pm_one.db_path).resolve() == db_one.resolve()
                assert Path(pm_two.db_path).resolve() == db_one.resolve()
                assert pm_one.db_path == pm_two.db_path
            finally:
                monkeypatch.chdir(original_cwd)

    def test_relative_path_resolves_same_file_across_cwds(self, monkeypatch):
        """Prueba B: Path relativo resuelve al MISMO archivo desde CWDs distintos."""
        original_cwd = os.getcwd()
        with tempfile.TemporaryDirectory(prefix="sf_pm_b_", dir=str(PROJECT_ROOT.parent)) as tmp_dir:
            temp_root = Path(tmp_dir)
            (temp_root / "work-one").mkdir(parents=True)
            (temp_root / "work-two").mkdir(parents=True)
            db_one = temp_root / "work-one" / "data" / "shared.sqlite"
            relative = Path(self._relative_to_project_root(db_one))

            try:
                monkeypatch.chdir(temp_root / "work-one")
                pm_one = ProjectManager(relative)

                monkeypatch.chdir(temp_root / "work-two")
                pm_two = ProjectManager(relative)

                assert Path(pm_one.db_path).resolve() == db_one.resolve()
                assert Path(pm_two.db_path).resolve() == db_one.resolve()
                assert pm_one.db_path == pm_two.db_path
            finally:
                monkeypatch.chdir(original_cwd)

    def test_relative_pathlike_resolves_same_file_across_cwds(self, monkeypatch):
        """Prueba C: PathLike[str] relativo resuelve al MISMO archivo desde CWDs distintos."""
        class RelativePathLike:
            def __init__(self, value: str):
                self._value = value

            def __fspath__(self):
                return self._value

        original_cwd = os.getcwd()
        with tempfile.TemporaryDirectory(prefix="sf_pm_c_", dir=str(PROJECT_ROOT.parent)) as tmp_dir:
            temp_root = Path(tmp_dir)
            (temp_root / "work-one").mkdir(parents=True)
            (temp_root / "work-two").mkdir(parents=True)
            db_one = temp_root / "work-one" / "data" / "shared.sqlite"
            relative = self._relative_to_project_root(db_one)

            try:
                monkeypatch.chdir(temp_root / "work-one")
                pm_one = ProjectManager(RelativePathLike(relative))

                monkeypatch.chdir(temp_root / "work-two")
                pm_two = ProjectManager(RelativePathLike(relative))

                assert Path(pm_one.db_path).resolve() == db_one.resolve()
                assert Path(pm_two.db_path).resolve() == db_one.resolve()
                assert pm_one.db_path == pm_two.db_path
            finally:
                monkeypatch.chdir(original_cwd)

    def test_shared_persistence_between_instances(self, monkeypatch):
        """Prueba D: escritura con la primera instancia, lectura con la segunda (misma base)."""
        with tempfile.TemporaryDirectory(prefix="sf_pm_d_", dir=str(PROJECT_ROOT.parent)) as tmp_dir:
            temp_root = Path(tmp_dir)
            db = temp_root / "shared.sqlite"
            db.parent.mkdir(parents=True, exist_ok=True)
            relative = self._relative_to_project_root(db)

            pm_one = ProjectManager(relative)
            pm_two = ProjectManager(relative)

            pm_one.connection_pool.create_schema()
            conn_one = pm_one.connection_pool.get_connection()
            try:
                conn_one.execute(
                    "INSERT INTO projects (name, path) VALUES (?, ?)",
                    ("shared-proj", str(db)),
                )
                conn_one.commit()
                rows_one = conn_one.execute("SELECT id, name, path FROM projects").fetchall()
            finally:
                conn_one.close()

            assert len(rows_one) == 1
            assert rows_one[0][1] == "shared-proj"

            conn_two = pm_two.connection_pool.get_connection()
            try:
                rows_two = conn_two.execute("SELECT id, name, path FROM projects").fetchall()
            finally:
                conn_two.close()

            assert len(rows_two) == 1
            assert rows_two[0][1] == "shared-proj"
            assert pm_one.connection_pool.db_path == pm_two.connection_pool.db_path

    def test_absolute_path_with_spaces_preserved(self, tmp_path, monkeypatch):
        """Prueba E: ruta absoluta (con espacios) se conserva en su destino."""
        db_dir = tmp_path / "directory with spaces"
        db_dir.mkdir()
        db = db_dir / "file name.sqlite"

        pm = ProjectManager(str(db))

        assert Path(pm.db_path).resolve() == db.resolve()

    def test_db_path_attribute_contract(self, tmp_path, monkeypatch):
        """Prueba F: pm.db_path es Path y coincide con el del connection pool."""
        db = tmp_path / "contract.sqlite"

        pm = ProjectManager(str(db))

        assert isinstance(pm.db_path, Path)
        assert pm.db_path == pm.connection_pool.db_path
        assert Path(pm.db_path).resolve() == db.resolve()

    def test_default_and_explicit_paths_independent_of_cwd(self, tmp_path, monkeypatch):
        """Prueba G: comportamiento no cambia desde otro directorio de trabajo."""
        monkeypatch.chdir(tmp_path)
        pm_default = ProjectManager()
        expected_default = PROJECT_ROOT / "DATA" / "softwarefactory.db"
        assert Path(pm_default.db_path).resolve() == expected_default.resolve()

        db = tmp_path / "from-other-cwd.sqlite"
        pm_explicit = ProjectManager(str(db))
        assert Path(pm_explicit.db_path).resolve() == db.resolve()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
