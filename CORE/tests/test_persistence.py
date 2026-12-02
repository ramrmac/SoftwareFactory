import os
import sqlite3
from pathlib import Path
import pytest
from CORE.persistence import ConnectionPool

ROOT = Path(__file__).resolve().parents[2]

def test_absolute_path_and_pathlike(tmp_path):
    db=tmp_path/'plain.sqlite'; pool=ConnectionPool(db); assert pool.db_path==db
    pool.get_connection().close(); assert db.exists()

def test_absolute_path_with_spaces(tmp_path):
    db=tmp_path/'directory with spaces'/'file name.sqlite'; db.parent.mkdir()
    ConnectionPool(str(db)).get_connection().close(); assert db.exists()

def test_relative_path_independent_of_cwd(tmp_path, monkeypatch):
    relative=Path('CORE/tests/p1_2_path.sqlite'); expected=ROOT/relative
    first=ConnectionPool(relative); monkeypatch.chdir(tmp_path); second=ConnectionPool(str(relative))
    assert first.db_path==expected==second.db_path

def test_rejects_memory_string_and_pathlike():
    for path in (':memory:',Path(':memory:')):
        with pytest.raises(ValueError,match='SQLite file path.*in-memory'): ConnectionPool(path)

def test_no_placeholder_created(tmp_path):
    db=tmp_path/'database.sqlite'; ConnectionPool(db).get_connection().close()
    assert not (tmp_path/'.db_placeholder').exists()

def test_no_automatic_parent_directory_creation(tmp_path):
    db=tmp_path/'missing'/'child.sqlite'; ConnectionPool(db)
    assert not db.parent.exists()

def test_missing_parent_error_propagates(tmp_path):
    db=tmp_path/'missing'/'child.sqlite'
    with pytest.raises(sqlite3.OperationalError): ConnectionPool(db).get_connection()
    assert not db.parent.exists()

def test_independent_connections_and_crud_commit_rollback(tmp_path):
    pool=ConnectionPool(tmp_path/'crud.sqlite'); first,second=pool.get_connection(),pool.get_connection()
    assert first is not second
    first.execute('CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT)')
    first.execute('INSERT INTO sample(value) VALUES (?)',('committed',)); first.commit()
    first.execute('INSERT INTO sample(value) VALUES (?)',('rolled back',)); first.rollback()
    assert second.execute('SELECT value FROM sample').fetchall()==[('committed',)]
    first.close(); second.close()

def test_initializes_new_and_empty_existing_database(tmp_path):
    for name in ('new.sqlite','empty.sqlite'):
        db=tmp_path/name
        if name=='empty.sqlite': db.touch()
        ConnectionPool(db).create_schema()
        with sqlite3.connect(db) as conn:
            names={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {'projects','files','analysis','changes','metrics'} <= names

def test_preserves_custom_table_and_data(tmp_path):
    db=tmp_path/'custom.sqlite'
    with sqlite3.connect(db) as conn:
        conn.execute('CREATE TABLE custom (value TEXT)'); conn.execute("INSERT INTO custom VALUES ('keep')")
    ConnectionPool(db).create_schema()
    with sqlite3.connect(db) as conn: assert conn.execute('SELECT value FROM custom').fetchall()==[('keep',)]

def test_preserves_original_metrics_and_values_across_reinitialization(tmp_path):
    db=tmp_path/'metrics.sqlite'; pool=ConnectionPool(db); pool.create_schema()
    with sqlite3.connect(db) as conn:
        conn.execute("INSERT INTO projects(name,path) VALUES ('p','/p')")
        conn.execute("INSERT INTO metrics(project_id,total_files,total_size_bytes,scan_duration_seconds,last_updated) VALUES (1,37,987654,12.75,'2025-03-04 05:06:07')")
        columns_before=[r[1] for r in conn.execute('PRAGMA table_info(metrics)')]
        row_before=conn.execute('SELECT project_id,total_files,total_size_bytes,scan_duration_seconds,last_updated FROM metrics').fetchone()
    pool.create_schema()
    with sqlite3.connect(db) as conn:
        columns_after=[r[1] for r in conn.execute('PRAGMA table_info(metrics)')]
        rows_after=conn.execute('SELECT project_id,total_files,total_size_bytes,scan_duration_seconds,last_updated FROM metrics').fetchall()
        project_count=conn.execute('SELECT count(*) FROM projects').fetchone()[0]
    assert columns_after==columns_before==['id','project_id','total_files','total_size_bytes','scan_duration_seconds','last_updated']
    assert rows_after==[row_before]; assert project_count==1

def test_no_synthetic_rows(tmp_path):
    db=tmp_path/'empty-schema.sqlite'; ConnectionPool(db).create_schema()
    with sqlite3.connect(db) as conn:
        for table in ('projects','files','analysis','changes','metrics'):
            assert conn.execute(f'SELECT count(*) FROM {table}').fetchone()[0]==0

def test_initialization_is_atomic_after_intermediate_sql_error(tmp_path, monkeypatch):
    pool=ConnectionPool(tmp_path/'atomic.sqlite')
    monkeypatch.setattr(pool,'_get_schema',lambda:'CREATE TABLE partial_table (id INTEGER);\nCREATE INDEX partial_index ON partial_table(id);\nINVALID SQL;\n')
    with pytest.raises(sqlite3.Error,match='syntax'): pool.create_schema()
    with sqlite3.connect(pool.db_path) as conn:
        objects={r[0] for r in conn.execute('SELECT name FROM sqlite_master')}
    assert 'partial_table' not in objects; assert 'partial_index' not in objects

def test_connection_closes_after_initialization_error(tmp_path, monkeypatch):
    pool=ConnectionPool(tmp_path/'closed.sqlite')
    monkeypatch.setattr(pool,'_get_schema',lambda:'CREATE TABLE partial_table (id INTEGER);\nINVALID SQL;\n')
    with pytest.raises(sqlite3.Error): pool.create_schema()
    with sqlite3.connect(pool.db_path,timeout=0.1) as conn:
        assert conn.execute('SELECT name FROM sqlite_master').fetchall()==[]

def test_original_initialization_exception_propagates(tmp_path, monkeypatch):
    pool=ConnectionPool(tmp_path/'error.sqlite'); original=ValueError('injected schema failure')
    def fail_schema(): raise original
    monkeypatch.setattr(pool,'_get_schema',fail_schema)
    with pytest.raises(ValueError) as exc: pool.create_schema()
    assert exc.value is original

def test_accepts_os_pathlike(tmp_path):
    class PathLike:
        def __fspath__(self): return os.fspath(tmp_path/'pathlike.sqlite')
    assert ConnectionPool(PathLike()).db_path==tmp_path/'pathlike.sqlite'
