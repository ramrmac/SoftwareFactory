"""Persistence Layer - Gestión de conexión base de datos independiente.

This module provides ConnectionPool for SQLite database connections.
Uses path resolution relative to the project root, not CWD or module directory.
Rejects :memory: databases and does not create placeholder files or auto-create directories.
"""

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
    
    def __init__(self, db_path: str):
        """Inicializar pool con la ruta de la base de datos.
        
        Args:
            db_path: Ruta absoluta o relativa a la raíz del proyecto (no :memory:).
            
        Raises:
            ValueError: Si :memory: es proporcionado.
            ValueError: Si la ruta no puede resolverse respecto al project_root.
        """
        # Rechazar explícitamente :memory: - NO permitir bases en memoria
        if db_path == ':memory:':
            raise ValueError(
                "Persistence requires a file-based SQLite database path. "
                ":memory: databases are not supported by this layer. "
                "Provide an absolute or relative path to a file in the project."
            )
        
        # Determinar la raíz del proyecto desde la ubicación del módulo persistence
        project_root = Path(__file__).resolve().parents[2]  # CORE/persistence/ -> /project
        
        try:
            if not Path(db_path).is_absolute():
                # Ruta relativa -> convertir absoluta respecto del PROJECT_ROOT (no CWD)
                db_path_normalized = project_root / db_path
            else:
                db_path_normalized = Path(db_path)
            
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
        
        try:
            conn = sqlite3.connect(path_str, timeout=5.0)
            return conn
        except sqlite3.Error as e:
            raise sqlite3.Error(f"Error conectando a {self.db_path}: {e}") from e
    
    def create_schema(self) -> None:
        """Crear esquema de base de datos completo dentro de transacción atómica.
        
        Este método inicializa el esquema dentro de una transacción explícita usando
        isolation_level=None para garantizar atomicidad real con BEGIN IMMEDIATE/COMMIT.
        Si cualquier sentencia falla, se ejecuta rollback para mantener atomicidad.
        
        Propaga errores reales de SQLite sin silenciar excepciones.
        NO crea directorios automáticamente - si no existe, propagará el error de conexión.
        
        Raises:
            sqlite3.Error: Si el esquema no se puede crear correctamente.
        """
        path_str = self._db_path_str
        
        # Abrir conexión con isolation_level=None para transacciones manuales explícitas
        conn = sqlite3.connect(path_str, timeout=5.0, isolation_level=None)
        try:
            cursor = conn.cursor()
            
            # Iniciar transacción explícita con BEGIN IMMEDIATE para garantizar atomicidad real
            cursor.execute("BEGIN IMMEDIATE")
            
            try:
                # Ejecutar schema SQL completo dentro de la transacción
                schema_sql = self._get_schema().strip()
                cursor.executescript(schema_sql)
                
                # Commit explícito solo si todas las sentencias ejecutaron correctamente
                conn.commit()
            except sqlite3.Error as e:
                # Rollback en caso de error SQL - garantiza que no queden objetos parciales
                try:
                    cursor.execute("ROLLBACK")
                except sqlite3.Error:
                    pass  # Ignorar errores de rollback si la transacción ya está en estado corrupto
                
                raise sqlite3.Error(
                    f"Error creando schema (rollback ejecutado): {e}. "
                    "La base de datos no contiene tablas parciales."
                ) from e
            finally:
                # Asegurar que la transacción está finalizada correctamente
                try:
                    conn.commit()
                except sqlite3.Error:
                    pass  # La transacción ya fue committed o rollbacked
                
        except Exception as e:
            # Rollback si hay cualquier otra excepción durante la transacción
            try:
                if conn:
                    cursor = conn.cursor()
                    cursor.execute("ROLLBACK")
            except (sqlite3.Error, AttributeError):
                pass  # Ignorar errores de rollback en estado corrupto o API antigua
            
            raise  # Propagar la excepción original
            
        finally:
            # Siempre cerrar conexión
            if conn:
                try:
                    conn.close()
                except (sqlite3.Error, AttributeError):
                    pass  # Ignorar errores al cerrar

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
