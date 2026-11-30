"""Persistence Layer - Gestión de conexión base de datos independiente."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional, List, Tuple
from datetime import datetime


class ConnectionPool:
    """Pool de conexiones a base de datos con gestión de lifecycle."""
    
    _instances: dict = {}
    
    def __init__(self, db_path: str):
        self.db_path = Path(db_path).resolve()
        
        if not hasattr(ConnectionPool, '_initialized'):
            ConnectionPool._initialized = True
        
        # Verificar y crear base de datos si no existe
        if not self.db_path.exists():
            self.create_schema()
    
    @classmethod
    def get_connection(cls) -> sqlite3.Connection:
        """Obtener conexión fresca o existente."""
        try:
            conn = ConnectionPool._instances.get(id(db_path))
            if conn and not conn.closed:
                return conn
        except Exception:
            pass
        
        return sqlite3.connect(str(Path(db_path).resolve()))
    
    def create_schema(self):
        """Crear esquema de base de datos completo (independiente de PCM)."""
        
        schema = """
-- Tabla PROJECTS - Gestión centralizada v0.1
CREATE TABLE IF NOT EXISTS projects (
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

-- Tabla FILES - Inventario detallado de archivos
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

-- Tabla ANALYSIS - Análisis estructurado de archivos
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

-- Tabla CHANGES - Registro de cambios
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

-- Tabla METRICS - Métricas de proyecto
CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL UNIQUE,
    total_files INTEGER DEFAULT 0,
    total_size_bytes INTEGER DEFAULT 0,
    scan_duration_seconds REAL DEFAULT 0.0,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id)
);

-- Índices para rendimiento
CREATE INDEX IF NOT EXISTS idx_projects_path ON projects(path);
CREATE INDEX IF NOT EXISTS idx_files_project_id ON files(project_id);
CREATE INDEX IF NOT EXISTS idx_changes_project_id ON changes(project_id);
CREATE INDEX IF NOT EXISTS idx_analysis_project_id ON analysis(project_id);

INSERT OR REPLACE INTO metrics (project_id) SELECT id FROM projects WHERE id = 1;
"""
        
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            for statement in schema.strip().split(';'):
                if not statement.strip():
                    continue
                
                # Detectar si es CREATE TABLE o INSERT
                if statement.upper().startswith('CREATE'):
                    parts = statement.split('(')
                    table_name = parts[0].strip().upper().replace('TABLE', '').strip()
                    
                    if len(parts) > 1:
                        columns_part = parts[1]
                        
                    cursor.execute(statement)
                elif statement.upper().startswith('INSERT'):
                    cursor.execute(statement)
            
            conn.commit()
        finally:
            conn.close()
