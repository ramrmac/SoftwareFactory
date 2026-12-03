"""Persistence Layer - Gestión de conexión base de datos independiente.

This module provides ConnectionPool for SQLite database connections.
Uses path resolution relative to the project root, not CWD or module directory.
Rejects :memory: databases and does not create placeholder files or auto-create directories.
"""

import os
import sqlite3
from pathlib import Path


# Project root is two levels up from CORE/persistence/
_PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ConnectionPool:
    """Pool de conexiones a base de datos con gestión de lifecycle.
    
    Cada instancia proporciona una conexión SQLite independiente.
    No implementa un pool concurrente real - los consumidores gestionan su propio ciclo de vida.
    
    RESTRICCIONES DE P1.2:
    - Rechaza :memory: (ValueError)
    - No crea .db_placeholder ni archivos auxiliares
    - No crea directorios automáticamente
    - Inicialización atómica con transacciones explícitas
    - Preserva esquema de métricas original
    """
    
    def __init__(self, db_path: str | os.PathLike[str]):
        """Inicializar pool con la ruta de la base de datos.
        
        Args:
            db_path: Ruta absoluta o relativa a la raíz del proyecto (no :memory:).
            
        Raises:
            ValueError: Si :memory: es proporcionado.
            ValueError: Si la ruta no puede resolverse respecto al project_root.
        """
        # Rechazar explícitamente :memory: - NO permitir bases en memoria
        raw_path = os.fspath(db_path)
        if raw_path == ':memory:':
            raise ValueError(
                "Persistence requires a SQLite file path and does not support "
                "in-memory databases (:memory:). "
                "Provide an absolute or relative path to a file in the project."
            )
        
        # Determinar la ruta de la base de datos
        module_path = Path(__file__).resolve()
        project_root = module_path.parents[2]
        
        try:
            path = Path(raw_path)
            # On Windows, paths like 'C:/Users/...' are absolute (have drive letter)
            # We should NOT prepend PROJECT_ROOT to absolute paths
            if not path.is_absolute():
                # Ruta relativa -> convertir absoluta respecto del PROJECT_ROOT (no CWD)
                db_path_normalized = project_root / path
            else:
                # Ruta ya es absoluta (incluyendo Windows con drive letter)
                db_path_normalized = path
            
            self.db_path = Path(db_path_normalized)
        except (ValueError, TypeError, OSError) as e:
            raise ValueError(f"Ruta no válida o no puede resolverse: {db_path}") from e
        
        # Guardar el path como string para sqlite3.connect
        self._db_path_str = str(self.db_path)
        
        # NO crear directorios automáticamente - dejar que SQLite maneje errores de directorio

    def get_connection(self) -> sqlite3.Connection:
        """Obtener conexión a la base de datos.
        
        Returns:
            Una conexión sqlite3.Connection válida e independiente.
            
        Raises:
            sqlite3.Error: Si hay error de conexión con SQLite o archivo inaccesible.
        """
        path_str = self._db_path_str
        
        return sqlite3.connect(path_str, timeout=5.0)
    
    def create_schema(self) -> None:
        """Create the original schema atomically, propagating initialization errors."""
        conn = sqlite3.connect(self._db_path_str, timeout=5.0, isolation_level=None)
        try:
            conn.execute("BEGIN IMMEDIATE")
            statement = ""
            for line in self._get_schema().splitlines(keepends=True):
                statement += line
                if sqlite3.complete_statement(statement):
                    if statement.strip():
                        conn.execute(statement)
                    statement = ""
            if statement.strip():
                raise sqlite3.OperationalError("Incomplete SQL statement in schema")
            conn.commit()
        except BaseException:
            if conn.in_transaction:
                try:
                    conn.rollback()
                except sqlite3.Error:
                    # Preserve the original initialization exception.
                    pass
            raise
        finally:
            conn.close()

    def _get_schema(self) -> str:
        """Obtener el SQL schema completo (sin comentarios ni espacios innecesarios).
        
        Schema limpio para executescript(). Preserva exactamente las definiciones originales
        de tablas y índices incluyendo la tabla metrics con su esquema original.
        NO introduce columnas nuevas ni modifica métricas existentes.
        """
        # Schema limpio sin comentarios -- para evitar problemas con executescript()
        return '''CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    path TEXT NOT NULL,
    category TEXT DEFAULT 'generic',
    status TEXT DEFAULT 'active' CHECK(status IN ('active', 'paused', 'archived')),
    exclude_patterns TEXT DEFAULT '[]',
    inventory_json TEXT DEFAULT '[]',
    total_files INTEGER DEFAULT 0,
    total_size_bytes INTEGER DEFAULT 0,
    last_scan TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    full_path TEXT NOT NULL,
    relative_path TEXT NOT NULL,
    size_bytes INTEGER NOT NULL CHECK(size_bytes >= 0),
    hash_sha256 TEXT NOT NULL UNIQUE,
    language TEXT DEFAULT 'unknown',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id)
);

CREATE TABLE IF NOT EXISTS analysis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    file_path TEXT NOT NULL UNIQUE,
    content_summary TEXT,
    dependencies JSON DEFAULT '[]',
    imports_json TEXT DEFAULT '[]',
    last_analyzed TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id)
);

CREATE TABLE IF NOT EXISTS changes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    file_path TEXT NOT NULL,
    action TEXT CHECK(action IN ('created', 'modified', 'deleted', 'renamed')) NOT NULL,
    hash_old TEXT,
    hash_new TEXT,
    size_old_bytes INTEGER DEFAULT 0,
    size_new_bytes INTEGER DEFAULT 0,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id),
    FOREIGN KEY (file_path) REFERENCES files(relative_path)
);

CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL UNIQUE,
    total_files INTEGER DEFAULT 0,
    total_size_bytes INTEGER DEFAULT 0,
    scan_duration_seconds REAL DEFAULT 0.0,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id)
);

CREATE INDEX IF NOT EXISTS idx_projects_path ON projects(path);
CREATE INDEX IF NOT EXISTS idx_files_project_id ON files(project_id);
CREATE INDEX IF NOT EXISTS idx_changes_project_id ON changes(project_id);
CREATE INDEX IF NOT EXISTS idx_analysis_project_id ON analysis(project_id);
'''
