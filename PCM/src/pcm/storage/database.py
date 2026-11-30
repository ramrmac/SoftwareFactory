"""SQLite storage layer for PCM - v0.2 extension."""
import sqlite3
from pathlib import Path
from typing import Optional, List, Tuple, Dict, Any

# ✅ CORRECCIÓN: Rutas Windows funcionales en DB_PATH
DB_PATH = Path("I:/PROYECTOS/SoftwareFactory/PCM/DATA/projects.db")

# ============================================================================
# SCHEMA V0.2 - Extensiones del schema v0.1 para soporte de contextos por tarea
# ============================================================================
SCHEMA_V02_MIGRATION = """
-- Extensiones a proyectos: añadir columnas semánticas si no existen
ALTER TABLE projects ADD COLUMN IF NOT EXISTS semantic_enabled INTEGER DEFAULT 0;
ALTER TABLE projects ADD COLUMN IF NOT EXISTS default_context_size INTEGER DEFAULT 1000;

-- Tabla NUEVA: contexts - Contextos pregenerados para tareas específicas
CREATE TABLE IF NOT EXISTS contexts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    task_description TEXT NOT NULL,
    priority INTEGER DEFAULT 1 CHECK(priority >= 1 AND priority <= 5),
    content TEXT NOT NULL,
    hash BLOB UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP DEFAULT NULL,
    token_count INTEGER DEFAULT 0 CHECK(token_count >= 0),
    FOREIGN KEY (project_id) REFERENCES projects(id)
);

-- Tabla NUEVA: context_files - Mapeo granular contexto→fragmentos de archivos
CREATE TABLE IF NOT EXISTS context_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    context_id INTEGER NOT NULL,
    file_path TEXT NOT NULL,
    fragment_id INTEGER UNIQUE,
    lines_start INTEGER CHECK(lines_start >= 0),
    lines_end INTEGER CHECK(lines_end >= lines_start),
    relevance_score REAL CHECK(relevance_score >= 0 AND relevance_score <= 1),
    FOREIGN KEY (context_id) REFERENCES contexts(id)
);

-- Índices para búsquedas rápidas v0.2
CREATE INDEX IF NOT EXISTS idx_contexts_project_id ON contexts(project_id);
CREATE INDEX IF NOT EXISTS idx_contexts_task_desc ON contexts(task_description);
CREATE INDEX IF NOT EXISTS idx_contexts_hash ON contexts(hash);
CREATE INDEX IF NOT EXISTS idx_ctx_files_context_id ON context_files(context_id);
CREATE INDEX IF NOT EXISTS idx_ctx_files_file_path ON context_files(file_path);
"""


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

# ============================================================================
# FUNCIONES V0.2 - Gestión de Contextos por Tarea
# ============================================================================

def create_task_context(
    project_id: int,
    task_description: str,
    priority: int = 1,
    content: str = "",
    file_references: List[Dict[str, Any]] = None,
) -> int:
    """
    Crear o actualizar un contexto para una tarea específica.
    
    Args:
        project_id: ID del proyecto
        task_description: Descripción de la tarea
        priority: Prioridad (1-5)
        content: Contenido Markdown del contexto
        file_references: Referencias a archivos con fragmentos
    
    Returns:
        ID del contexto creado o actualizado
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Calcular hash del contenido
    import hashlib
    content_hash = hashlib.sha256(content.encode()).hexdigest()
    hash_blob = bytearray.fromhex(content_hash)
    
    try:
        # Intentar obtener existente (deduplicar por task_description + project_id)
        cursor.execute("""
            SELECT id FROM contexts 
            WHERE project_id = ? AND task_description = ?
        """, (project_id, task_description))
        existing = cursor.fetchone()
        
        if existing:
            # Actualizar si existe
            cursor.execute("""
                UPDATE contexts 
                SET content = ?, priority = ?, hash = ?, token_count = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (content, priority, hash_blob, len(content), existing[0]))
            conn.commit()
            return existing[0]
        
        # Insertar nuevo contexto
        cursor.execute("""
            INSERT INTO contexts (
                project_id, task_description, priority, content, hash, token_count
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (project_id, task_description, priority, content, hash_blob, len(content)))
        
        context_id = cursor.lastrowid
        conn.commit()
        
        # Guardar referencias de archivos si se proporcionan
        if file_references:
            for ref in file_references:
                cursor.execute("""
                    INSERT INTO context_files (
                        context_id, file_path, fragment_id, lines_start, lines_end, relevance_score
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    context_id,
                    ref.get('file_path', ''),
                    ref.get('fragment_id'),
                    ref.get('lines_start', 0),
                    ref.get('lines_end', 0),
                    ref.get('relevance_score')
                ))
        
        return context_id
        
    except Exception as e:
        conn.rollback()
        conn.close()
        raise e
    finally:
        conn.close()


def get_task_context(
    project_id: int,
    task_description: str,
    include_file_refs: bool = True,
) -> Optional[Dict[str, Any]]:
    """
    Obtener contexto para una tarea específica.
    
    Args:
        project_id: ID del proyecto
        task_description: Descripción de la tarea
        include_file_refs: Incluir referencias a archivos
    
    Returns:
        Dict con información del contexto o None si no existe
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Obtener contexto base
    cursor.execute("""
        SELECT c.*, COUNT(cf.id) as files_count, 
               COALESCE(AVG(cf.relevance_score), 0) as avg_relevance
        FROM contexts c
        LEFT JOIN context_files cf ON c.id = cf.context_id
        WHERE c.project_id = ? AND c.task_description = ?
        GROUP BY c.id
    """, (project_id, task_description))
    
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return None
    
    context_id = row[0]
    content = row[1]
    priority = row[2] if len(row) > 2 else 1
    created_at = row[3] if len(row) > 3 else ""
    expires_at = row[4] if len(row) > 4 else ""
    token_count = row[5] if len(row) > 5 else 0
    files_count = row[6] if len(row) > 6 else 0
    avg_relevance = row[7] if len(row) > 7 else 0.0
    
    context_data = {
        'id': context_id,
        'project_id': project_id,
        'task_description': task_description,
        'priority': priority,
        'content': content,
        'created_at': created_at,
        'expires_at': expires_at,
        'token_count': token_count,
        'files_count': files_count,
        'avg_relevance': avg_relevance
    }
    
    # Incluir referencias si se pidió
    if include_file_refs:
        cursor.execute("""
            SELECT cf.*, p.file_path, f.file_hash, f.language, f.size
            FROM context_files cf
            JOIN project_files f ON f.file_hash = cf.file_path
            JOIN projects p ON f.project_id = p.id
            WHERE cf.context_id = ?
        """, (context_id,))
        
        file_refs = []
        for ref in cursor.fetchall():
            file_ref = {
                'fragment_id': ref[0],
                'file_path': ref[1],  # context_files.file_path (ruta relativa)
                'full_file_path': ref[6],  # project_files.file_path
                'file_hash': ref[2],
                'language': ref[3],
                'size': ref[4],
                'lines_start': ref[5],
                'lines_end': ref[6],
                'relevance_score': ref[7] if len(ref) > 7 else None
            }
            file_refs.append(file_ref)
        
        context_data['file_references'] = file_refs
    
    return context_data


def list_task_contexts(
    project_id: int,
    order_by: str = "created_at",
) -> List[Dict[str, Any]]:
    """
    Listar todos los contextos de un proyecto.
    
    Args:
        project_id: ID del proyecto
        order_by: Orden (default: created_at DESC)
    
    Returns:
        Lista de dicts con información de contextos
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Determinar orden
    order_clause = f"ORDER BY {order_by}"
    
    cursor.execute(f"""
        SELECT c.*, p.name as project_name
        FROM contexts c
        JOIN projects p ON c.project_id = p.id
        WHERE c.project_id = ?
        {order_clause}
    """, (project_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    contexts = []
    for row in rows:
        context = {
            'id': row[0],
            'project_id': row[1],
            'task_description': row[2],
            'priority': row[3] if len(row) > 3 else 1,
            'content_preview': row[4][:500] + "..." if len(row) > 4 else "",
            'created_at': row[5] if len(row) > 5 else "",
            'expires_at': row[6] if len(row) > 6 else "",
            'token_count': row[7] if len(row) > 7 else 0
        }
        contexts.append(context)
    
    return contexts


def delete_task_context(
    project_id: int,
    context_id: int,
) -> bool:
    """
    Eliminar un contexto para una tarea específica.
    
    Args:
        project_id: ID del proyecto
        context_id: ID del contexto a eliminar
    
    Returns:
        True si se eliminó, False si no existía
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Eliminar referencias primero
        cursor.execute("DELETE FROM context_files WHERE context_id = ?", (context_id,))
        
        # Eliminar contexto
        cursor.execute("DELETE FROM contexts WHERE id = ?", (context_id,))
        
        rows_deleted = cursor.rowcount
        conn.commit()
        
        return rows_deleted > 0
        
    except Exception:
        conn.rollback()
        conn.close()
        raise e
    finally:
        conn.close()


# Inicializar DB al importar
init_db()
