"""P1 regression tests using only isolated temporary SQLite files."""
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
import pytest
import CORE.task_manager as task_module
from CORE.task_manager import TaskManager, TaskManagerOptions

TABLES = {"tasks", "subtasks", "task_dependencies", "task_criteria", "task_history"}

@pytest.fixture
def temp_db_path():
    cwd = Path.cwd()
    with tempfile.TemporaryDirectory(prefix="sf-task-manager-") as directory:
        path = Path(directory) / "tasks.db"
        yield str(path)
        assert Path.cwd() == cwd
    assert not Path(directory).exists()

@pytest.fixture
def manager(temp_db_path):
    return TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=True))

class Audit:
    opened = closed = commits = rollbacks = 0

class TrackedConnection(sqlite3.Connection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        Audit.opened += 1
        self.audit_closed = False
    def commit(self):
        Audit.commits += 1
        return super().commit()
    def rollback(self):
        Audit.rollbacks += 1
        return super().rollback()
    def close(self):
        if not self.audit_closed:
            self.audit_closed = True
            Audit.closed += 1
        return super().close()

class Pool:
    def __init__(self, path): self.path = path
    def get_connection(self): return sqlite3.connect(self.path, factory=TrackedConnection)

def test_schema_has_five_tables(manager, temp_db_path):
    with closing(sqlite3.connect(temp_db_path)) as conn:
        names = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )}
    assert names == TABLES

def test_create_db_false_does_not_create_tables_or_file(temp_db_path):
    TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=False))
    assert not Path(temp_db_path).exists()

def test_repairs_compatible_partial_schema_without_altering_existing_table(temp_db_path):
    TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=True)).create_task(7, "old")
    with closing(sqlite3.connect(temp_db_path)) as conn:
        before = conn.execute("PRAGMA table_info(tasks)").fetchall()
        before_sql = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='tasks'"
        ).fetchone()[0]
        for table in TABLES - {"tasks"}:
            conn.execute(f"DROP TABLE {table}")
        conn.commit()
    TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=True))
    with closing(sqlite3.connect(temp_db_path)) as conn:
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert TABLES <= names
        assert conn.execute("PRAGMA table_info(tasks)").fetchall() == before
        assert conn.execute(
            "SELECT project_id,title FROM tasks"
        ).fetchone() == (7, "old")
        assert conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='tasks'"
        ).fetchone()[0] == before_sql

def test_rejects_incompatible_tasks_schema_without_changing_data(temp_db_path):
    with closing(sqlite3.connect(temp_db_path)) as conn:
        conn.execute("CREATE TABLE tasks (id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL, title TEXT NOT NULL)")
        conn.execute("INSERT INTO tasks(project_id,title) VALUES (7,'preserve me')")
        conn.commit()
        before_columns = conn.execute("PRAGMA table_info(tasks)").fetchall()
        before_data = conn.execute("SELECT * FROM tasks").fetchall()

    with pytest.raises(ValueError, match="Incompatible existing tasks schema"):
        TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=True))

    with closing(sqlite3.connect(temp_db_path)) as conn:
        names = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )}
        assert names == {"tasks"}
        assert conn.execute("PRAGMA table_info(tasks)").fetchall() == before_columns
        assert conn.execute("SELECT * FROM tasks").fetchall() == before_data

def test_rejects_missing_tasks_check_constraint_without_changing_data(temp_db_path):
    manager = TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=True))
    created = manager.create_task(8, "preserve check-test row", priority=4)
    with closing(sqlite3.connect(temp_db_path)) as conn:
        original_sql = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='tasks'"
        ).fetchone()[0]
        incompatible_sql = original_sql.replace("CREATE TABLE tasks", "CREATE TABLE tasks_incompatible")
        incompatible_sql = incompatible_sql.replace("CHECK(priority BETWEEN 1 AND 10)", "")
        conn.execute(incompatible_sql)
        conn.execute("INSERT INTO tasks_incompatible SELECT * FROM tasks")
        conn.execute("DROP TABLE tasks")
        conn.execute("ALTER TABLE tasks_incompatible RENAME TO tasks")
        before_data = conn.execute("SELECT * FROM tasks").fetchall()
        before_sql = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='tasks'"
        ).fetchone()[0]
        conn.commit()

    with pytest.raises(ValueError, match="Incompatible existing tasks schema"):
        TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=True))

    with closing(sqlite3.connect(temp_db_path)) as conn:
        assert conn.execute("SELECT * FROM tasks").fetchall() == before_data
        assert conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='tasks'"
        ).fetchone()[0] == before_sql
        assert created["id"] == before_data[0][0]

def test_schema_failure_is_atomic_closes_and_recovers(temp_db_path, monkeypatch):
    def denied(path):
        conn = sqlite3.connect(path, factory=TrackedConnection)
        def authorizer(action, arg1, arg2, db, source):
            if action == sqlite3.SQLITE_CREATE_TABLE and arg1 == "task_criteria":
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        conn.set_authorizer(authorizer)
        return conn
    class BrokenPool:
        def __init__(self, path): self.path = path
        def get_connection(self): return denied(self.path)
    opened, closed = Audit.opened, Audit.closed
    monkeypatch.setattr(task_module, "ConnectionPool", BrokenPool)
    with pytest.raises(sqlite3.DatabaseError):
        TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=True))
    assert Audit.opened-opened == Audit.closed-closed == 1
    with closing(sqlite3.connect(temp_db_path)) as conn:
        assert conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall() == []
    monkeypatch.undo()
    TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=True))

def test_insert_list_get_and_second_instance(manager):
    assert manager.list_all_tasks() == []
    item = manager.create_task(1, "created")
    assert item["id"] > 0
    assert manager.list_all_tasks()[0]["title"] == "created"
    assert manager.get_task_by_id(item["id"])["title"] == "created"
    assert manager.get_task_by_id(-999) is None
    assert TaskManager(TaskManagerOptions(db_path=manager.db_path, create_db=False)).get_task_by_id(item["id"])["title"] == "created"

@pytest.mark.parametrize("values", [
    (True, "x", 5, "pending"), (0, "x", 5, "pending"), (1.2, "x", 5, "pending"),
    (1, " ", 5, "pending"), (1, None, 5, "pending"), (1, "x", True, "pending"),
    (1, "x", 0, "pending"), (1, "x", 11, "pending"), (1, "x", 2.4, "pending"),
    (1, "x", 5, "bogus")
])
def test_invalid_values_rejected_before_database_access(temp_db_path, values):
    manager = TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=False))
    with pytest.raises(ValueError):
        manager.create_task(values[0], values[1], priority=values[2], state=values[3])
    assert not Path(temp_db_path).exists()

def test_trigger_error_rolls_back_closes_and_later_write_works(temp_db_path, monkeypatch):
    Audit.opened = Audit.closed = Audit.commits = Audit.rollbacks = 0
    monkeypatch.setattr(task_module, "ConnectionPool", Pool)
    manager = TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=True))
    with closing(sqlite3.connect(temp_db_path)) as conn:
        conn.execute("CREATE TRIGGER reject_history BEFORE INSERT ON task_history BEGIN SELECT RAISE(ABORT,'controlled failure'); END")
    opened, closed, commits, rollbacks = Audit.opened, Audit.closed, Audit.commits, Audit.rollbacks
    with pytest.raises(sqlite3.IntegrityError, match="controlled failure"):
        manager.create_task(1, "rolled back")
    assert Audit.opened-opened == 1 and Audit.closed-closed == 1
    assert Audit.rollbacks-rollbacks == 1 and Audit.commits == commits
    with closing(sqlite3.connect(temp_db_path)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 0
        conn.execute("DROP TRIGGER reject_history")
    assert manager.create_task(1, "after error")["title"] == "after error"
    assert Audit.opened == Audit.closed

def test_read_sql_errors_propagate(manager, temp_db_path):
    with closing(sqlite3.connect(temp_db_path)) as conn:
        conn.execute("ALTER TABLE tasks RENAME TO tasks_hidden")
    with pytest.raises(sqlite3.OperationalError): manager.list_all_tasks()
    with pytest.raises(sqlite3.OperationalError): manager.get_task_by_id(1)

def test_get_by_id_is_direct_query(manager, monkeypatch):
    row = manager.create_task(1, "target")
    monkeypatch.setattr(manager, "list_all_tasks", lambda: (_ for _ in ()).throw(AssertionError("full scan")))
    assert manager.get_task_by_id(row["id"])["title"] == "target"

def test_wrappers_are_factory_isolated(temp_db_path, monkeypatch):
    original = task_module.TaskManager
    instances = []
    def factory():
        value = original(TaskManagerOptions(db_path=temp_db_path, create_db=True))
        instances.append(value)
        return value
    monkeypatch.setattr(task_module, "TaskManager", factory)
    created = task_module.create_task_v0_2(1, "wrapper")
    assert created == {"id": created["id"], "title": "wrapper"}
    assert any(row["id"] == created["id"] for row in task_module.list_tasks_v0_2())
    assert len(instances) == 2 and Path(temp_db_path).exists()

def test_connections_commit_rollback_and_close_are_counted(temp_db_path, monkeypatch):
    Audit.opened = Audit.closed = Audit.commits = Audit.rollbacks = 0
    monkeypatch.setattr(task_module, "ConnectionPool", Pool)
    manager = TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=True))
    manager.create_task(1, "committed")
    assert Audit.opened == Audit.closed
    assert Audit.commits >= 2 and Audit.rollbacks == 0

def test_temp_cleanup_is_guaranteed_by_fixture(temp_db_path):
    directory = Path(temp_db_path).parent
    assert directory.exists()
    TaskManager(TaskManagerOptions(db_path=temp_db_path, create_db=True)).create_task(1, "temporary")
    assert Path(temp_db_path).exists()
