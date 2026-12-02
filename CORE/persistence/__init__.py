"""Persistence Layer - Gestión de conexión base de datos independiente."""

import sqlite3
from pathlib import Path


class ConnectionPool:
    """Pool de conexiones a base de datos con gestión de lifecycle.
    
    Cada instancia proporciona una conexión SQLite independiente.
    No implementa un pool concurrente real - los consumidores gestionan su propio ciclo de vida.
    """
    
    def __init__(self, db_path: str):
        """Inicializar pool con la ruta de la base de datos.
        
        Args:
            db_path: Ruta absoluta o relativa a la raíz del proyecto.
            
        Raises:
            OSError: Si no se puede acceder al directorio especificado.
            ValueError: Si :memory: recibe operaciones no válidas.
        """
        # Caso especial para :memory: - debe tratarse como string literal
        if db_path == ':memory:':
            self.db_path = ':memory:'  # Keep as string, not Path object
            self._db_path_str = ':memory:'
            return  # Terminar inmediatamente para :memory:
        
        # Determinar la raíz del proyecto desde la ubicación del módulo persistence
        core_dir = Path(__file__).parent.resolve()
        
        # Normalizar ruta respecto de la raíz del proyecto para rutas relativas
        try:
            if not Path(db_path).is_absolute():
                # Ruta relativa -> convertir absoluta respecto del project_root
                db_path_normalized = core_dir / db_path
            else:
                db_path_normalized = Path(db_path)
            
            self.db_path = db_path_normalized
        except (ValueError, TypeError) as e:
            raise ValueError(f"Ruta no válida o no puede resolverse: {db_path}") from e
        
        # Guardar el path como string para sqlite3.connect
        self._db_path_str = str(self.db_path)
        
        # Verificar y crear directorio si no existe (excepto para :memory:)
        if self.db_path != ':memory:':
            if not self.db_path.exists():
                try:
                    parent_dir = self.db_path.parent
                    parent_dir.mkdir(parents=True, exist_ok=True)
                except OSError as e:
                    raise OSError(f"No se pudo crear el directorio para la base de datos: {self.db_path}") from e
        
        # Verificar que podemos acceder al archivo (o su directorio si no existe)
        try:
            parent_path = Path(self.db_path).parent
            # Intentar abrir el archivo o verificar accesibilidad del directorio
            _conn_check = sqlite3.connect(str(parent_path / '.db_placeholder'))
            _conn_check.close()
        except Exception as e:
            raise OSError(f"No se puede acceder al directorio de la base de datos: {self.db_path}") from e
    
    def get_connection(self) -> sqlite3.Connection:
        """Obtener conexión a la base de datos.
        
        Returns:
            Una conexión sqlite3.Connection válida e independiente.
            
        Raises:
            sqlite3.Error: Si hay error de conexión con SQLite.
            OSError: Si el archivo de la base de datos no es accesible.
        """
        if self.db_path == ':memory:':
            # Caso especial para :memory:
            return sqlite3.connect(':memory:')
        
        path_str = str(self._db_path_str)
        
        try:
            conn = sqlite3.connect(path_str, timeout=5.0)
            return conn
        except sqlite3.Error as e:
            raise sqlite3.Error(f"Error conectando a {self.db_path}: {e}") from e
    
    def create_schema(self) -> None:
        """Crear esquema de base de datos completo.
        
        Este método verifica que el directorio exista antes de abrir conexión.
        Propaga errores reales de SQLite sin silenciar excepciones.
        Usa executescript para ejecutar el schema SQL completo correctamente.
        
        Raises:
            sqlite3.Error: Si el esquema no se puede crear correctamente.
            OSError: Si no se puede acceder al directorio de la base de datos.
        """
        # Verificar que el directorio existe antes de conectar (excepto :memory:)
        if self.db_path != ':memory:' and not Path(self._db_path_str).exists():
            try:
                parent = Path(self._db_path_str).parent
                parent.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                raise OSError(f"No se pudo crear el directorio para la base de datos: {self.db_path}") from e
        
        # Abrir conexión y crear esquema
        conn = sqlite3.connect(str(self._db_path_str))
        try:
            cursor = conn.cursor()
            schema_sql = self._get_schema().strip()  # Eliminar espacios y saltos
            cursor.executescript(schema_sql)
            conn.commit()
            
            # Verificar que las tablas se crearon correctamente
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name IN ('projects', 'files', 'analysis', 'changes', 'metrics')
            """)
            tables_created = [row[0] for row in cursor.fetchall()]
            
            expected_tables = {'projects', 'files', 'analysis', 'changes', 'metrics'}
            if not expected_tables.issubset(set(tables_created)):
                missing = expected_tables - set(tables_created)
                raise sqlite3.Error(f"Tablas no creadas tras ejecutar schema: {missing}")
        finally:
            conn.close()
    
    def _get_schema(self) -> str:
        """Obtener el SQL schema completo (sin comentarios ni espacios innecesarios)."""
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
