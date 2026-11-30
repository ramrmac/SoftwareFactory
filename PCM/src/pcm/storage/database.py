"""SQLite storage layer for PCM."""
import sqlite3
from pathlib import Path
from typing import Optional, List, Tuple, Dict, Any

# ✅ CORRECCIÓN: Rutas Windows funcionales en DB_PATH
DB_PATH = Path("I:/PROYECTOS/SoftwareFactory/PCM/DATA/projects.db")


# Funciones requeridas por PCM core pero inexistentes antes
def get_or_create_project(name: str, path: str) -> int:
    """Crear o obtener proyecto. Retorna el ID."""
    # Normalizar ruta
    normalized_path = Path(path).resolve().as_posix() if Path(path).exists() else path.lower()
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Insertar o fallar si existe
        cursor.execute(
            "INSERT OR FAIL INTO projects (path, name) VALUES (?, ?)",
            (normalized_path, name)
        )
        project_id = cursor.lastrowid
        conn.commit()
        return project_id
    except sqlite3.IntegrityError:
        conn.close()
        raise ValueError(f"Ruta duplicada: {path}")


def get_file_inventory(project_id: int) -> List[Dict[str, Any]]:
    """Obtener inventario actualizado de un proyecto."""
    # Buscar en project_analyses (se llena al escanear)
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT file_hash, detected_languages, frameworks
        FROM project_analyses 
        WHERE project_id = ?
    """, (project_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {
            'file_hash': row[0],
            'detected_languages': row[1] or '',
            'frameworks': row[2] or ''
        }
        for row in rows
    ]

DB_PATH = Path("/i/PROYECTOS/SoftwareFactory/PCM/DATA/projects.db")


def init_db() -> None:
    """Inicializar base de datos con esquemas."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Tabla de proyectos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT UNIQUE NOT NULL,
            name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Tabla de análisis por proyecto
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS project_analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            file_hash TEXT,
            content_sample TEXT,
            detected_languages TEXT,
            frameworks TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        )
    """)
    
    # Índices para búsquedas rápidas
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_analyses_project_id ON project_analyses(project_id)")
    
    conn.commit()
    conn.close()


def get_connection() -> sqlite3.Connection:
    """Obtener conexión a base de datos."""
    return sqlite3.connect(DB_PATH)


def add_project(path: str, name: Optional[str] = None) -> int:
    """Registrar un nuevo proyecto. Retorna el ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT OR FAIL INTO projects (path, name) VALUES (?, ?)",
            (path.lower(), name) if name else None
        )
        project_id = cursor.lastrowid
        conn.commit()
        return project_id
    except sqlite3.IntegrityError:
        conn.close()
        raise ValueError(f"Ruta duplicada: {path}")


def get_project(id: int) -> Optional[Dict[str, Any]]:
    """Obtener proyecto por ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM projects WHERE id = ?", (id,))
    row = cursor.fetchone()
    conn.close()
    
    if row is None:
        return None
    
    return {
        "id": row[0],
        "path": row[1],
        "name": row[2] if row[2] else Path(row[1]).name,
        "created_at": row[3],
        "updated_at": row[4]
    }


def list_projects() -> List[int]:
    """Listar IDs de proyectos registrados."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM projects")
    ids = [row[0] for row in cursor.fetchall()]
    conn.close()
    
    return ids


def remove_project(id: int) -> bool:
    """Eliminar proyecto por ID. Retorna True si se eliminó."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Eliminar análisis relacionados primero
    cursor.execute("DELETE FROM project_analyses WHERE project_id = ?", (id,))
    
    # Eliminar el proyecto
    cursor.execute("DELETE FROM projects WHERE id = ?", (id,))
    rows_deleted = cursor.rowcount
    
    conn.commit()
    conn.close()
    
    return rows_deleted > 0


def get_project_analyses(project_id: int) -> List[Dict[str, Any]]:
    """Obtener análisis para un proyecto específico."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM project_analyses 
        WHERE project_id = ? 
        ORDER BY created_at ASC
    """, (project_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


# Inicializar DB al importar
init_db()
