"""
Storage Layer - Persistencia con SQLite y manejo de proyectos
"""
import sqlite3
from pathlib import Path, PurePath
from typing import Optional, List, Dict, Any, Set

# Configuración del directorio de datos (Windows)
DATA_DIR = Path("I:/PROYECTOS/SoftwareFactory/PCM/DATA")
DB_PATH = DATA_DIR / "projects.db"


def ensure_data_dir() -> None:
    """Asegurar que el directorio DATA exista."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def get_db_connection() -> sqlite3.Connection:
    """Conectar a la base de datos SQLite"""
    ensure_data_dir()
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_database() -> None:
    """Inicializar la estructura de la base de datos"""
    ensure_data_dir()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Tabla de proyectos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            path TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_readonly INTEGER DEFAULT 0
        )
    """)
    
    # Tabla de análisis incremental
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS project_scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            scan_started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT,
            changes_detected INTEGER DEFAULT 0,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        )
    """)
    
    # Tabla de archivos analizados (inventarios)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS project_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            file_path TEXT NOT NULL UNIQUE,
            file_hash TEXT NOT NULL,
            file_size INTEGER DEFAULT 0,
            language TEXT DEFAULT 'unknown',
            is_excluded INTEGER DEFAULT 0,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        )
    """)
    
    # Tabla de cambios detectados
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS file_changes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            file_hash_old TEXT,
            file_hash_new TEXT,
            file_path TEXT NOT NULL,
            action TEXT NOT NULL,  -- 'added', 'modified', 'removed'
            scan_started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        )
    """)
    
    # Índices para búsquedas rápidas
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_projects_path ON projects(path)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_hash ON project_files(file_hash)")
    
    conn.commit()
    conn.close()


def get_or_create_project(name: str, path: str) -> int:
    """Obtener o crear un proyecto. Retorna el ID."""
    ensure_data_dir()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT OR IGNORE INTO projects (name, path) VALUES (?, ?)
        """, (name, Path(path).as_posix()))
        project_id = cursor.lastrowid
        cursor.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
        row = cursor.fetchone()
        conn.close()
        return row["id"] if row else None
    except sqlite3.IntegrityError:
        conn.close()
        raise ValueError(f"Ruta duplicada: {path}")


def list_projects() -> List[Dict[str, Any]]:
    """Listar todos los proyectos registrados"""
    ensure_data_dir()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, name, path, created_at, updated_at, is_readonly 
        FROM projects 
        ORDER BY created_at ASC
    """)
    
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {
            "id": row["id"],
            "name": row["name"],
            "path": str(row["path"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "is_readonly": 1 if row["is_readonly"] else 0
        } for row in rows
    ]


def get_project(id: int) -> Optional[Dict[str, Any]]:
    """Obtener proyecto por ID"""
    ensure_data_dir()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM projects WHERE id = ?", (id,))
    row = cursor.fetchone()
    conn.close()
    
    if row is None:
        return None
    
    return {
        "id": row["id"],
        "name": row["name"],
        "path": str(row["path"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "is_readonly": 1 if row["is_readonly"] else 0
    }


def remove_project(id: int) -> bool:
    """Eliminar un proyecto. Retorna True si se eliminó, False si no existía"""
    ensure_data_dir()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Eliminar análisis primero
    cursor.execute("DELETE FROM project_files WHERE project_id = ?", (id,))
    cursor.execute("DELETE FROM project_scans WHERE project_id = ?", (id,))
    
    # Eliminar proyecto
    cursor.execute("DELETE FROM projects WHERE id = ?", (id,))
    rows_deleted = cursor.rowcount
    
    conn.commit()
    conn.close()
    
    return rows_deleted > 0


def save_file_scan(
    project_id: int,
    file_path: Path,
    file_hash: str,
    language: str = "unknown",
    file_size: int = 0,
    is_excluded: bool = False
) -> None:
    """Guardar un archivo en el inventario"""
    ensure_data_dir()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        """
            INSERT INTO project_files 
            (project_id, file_path, file_hash, file_size, language, is_excluded)
            VALUES (?, ?, ?, ?, ?, ?)
        """,
        (project_id, Path(file_path).as_posix(), file_hash, file_size, language, 1 if is_excluded else 0)
    )
    
    conn.commit()
    conn.close()


def get_file_inventory(project_id: int) -> List[Dict[str, Any]]:
    """Obtener inventario completo de archivos para un proyecto"""
    ensure_data_dir()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM project_files WHERE project_id = ?
        ORDER BY file_path
    """, (project_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {
            "id": row["id"],
            "file_path": str(row["file_path"]),
            "file_hash": row["file_hash"],
            "file_size": row["file_size"],
            "language": row["language"],
            "is_excluded": 1 if row["is_excluded"] else 0
        } for row in rows
    ]


def detect_file_changes(
    project_id: int,
    file_inventory: List[Dict[str, Any]]
) -> Dict[str, List[Dict[str, Any]]]:
    """Detectar cambios comparando con inventario anterior. Retorna categorizado."""
    ensure_data_dir()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Obtener hashes anteriores
    cursor.execute("""
        SELECT file_hash, file_path FROM project_files WHERE project_id = ?
        ORDER BY file_path
    """, (project_id,))
    
    old_hashes = {row["file_hash"]: row["file_path"] for row in cursor.fetchall()}
    
    # Obtener hashes actuales
    new_hashes = {}
    for f in file_inventory:
        if "is_excluded" not in f or not f["is_excluded"]:
            new_hashes[f["file_hash"]] = f["file_path"]
    
    added = []
    modified = []
    removed = []
    
    for old_hash, old_path in old_hashes.items():
        if old_hash not in new_hashes:
            removed.append({
                "file_path": old_path,
                "file_hash": old_hash
            })
    
    for new_hash, new_path in new_hashes.items():
        if new_hash not in old_hashes:
            added.append({
                "file_path": new_path,
                "file_hash": new_hash
            })
        else:
            modified.append({
                "file_path": new_path,
                "file_hash_new": new_hash,
                "file_hash_old": old_hashes[new_hash]
            })
    
    conn.close()
    
    return {
        "added": added,
        "modified": modified,
        "removed": removed
    }


# Inicializar DB al importar
init_database()
