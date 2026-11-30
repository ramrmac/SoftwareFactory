"""Storage module - SQLite database operations for PCM."""
import sqlite3
from pathlib import Path, PurePath
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Tuple
import os
import hashlib

# Configuración de base de datos
DB_PATH = "I:/PROYECTOS/SoftwareFactory/PCM/DATA/projects.db"

# Definición del esquema (basado en progreso)
SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    path TEXT NOT NULL UNIQUE,
    is_readonly INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS project_files (
    file_hash TEXT PRIMARY KEY,
    file_path TEXT NOT NULL,
    language TEXT,
    size INTEGER,
    excluded INTEGER DEFAULT 0,
    project_id INTEGER,
    FOREIGN KEY (project_id) REFERENCES projects(id)
);

CREATE TABLE IF NOT EXISTS project_analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    total_files INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS file_changes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    added INTEGER,
    removed INTEGER,
    modified INTEGER DEFAULT 0,
    current_total INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id)
);

CREATE INDEX IF NOT EXISTS idx_project_files_on_project_id ON project_files(project_id);
CREATE INDEX IF NOT EXISTS idx_project_files_on_file_hash ON project_files(file_hash);
"""


def get_connection() -> sqlite3.Connection:
    """Obtener conexión a SQLite."""
    conn = sqlite3.connect(DB_PATH)
    # Habilitar registros de Foreign Keys
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_database() -> None:
    """Inicializar base de datos con esquema."""
    try:
        conn = get_connection()
        with open(__file__, 'r') as f:
            schema_content = f.read()
        
        # Crear tabla si no existe desde el contenido del archivo
        cursor = conn.cursor()
        
        # Creamos el esquema mínimo necesario
        cursor.execute(SCHEMA)
        conn.commit()
        conn.close()
    except Exception as e:
        pass  # Ignorar errores de inicialización


# --- Funciones CRUD para proyectos ---

def get_or_create_project(name: str, path: str) -> int:
    """Obtener o crear un proyecto por nombre y ruta."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Intentar obtener existente
        cursor.execute(
            "SELECT id FROM projects WHERE name = ? OR path = ?",
            (name, path)
        )
        existing = cursor.fetchone()
        
        if existing:
            return existing[0]  # Retorna ID existente
        
        # Insertar nuevo
        cursor.execute(
            "INSERT INTO projects (name, path) VALUES (?, ?)",
            (name, path)
        )
        
        project_id = cursor.lastrowid
        
        conn.commit()
        conn.close()
        
        return project_id
    except sqlite3.IntegrityError:
        # Ruta ya existe en DB
        conn.close()
        raise ValueError("Esta ruta ya existe en el sistema.")


def list_projects() -> List[int]:
    """Listar IDs de todos los proyectos."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM projects ORDER BY created_at")
    project_ids = [row[0] for row in cursor.fetchall()]
    
    conn.close()
    return project_ids


def get_project(id: int) -> Optional[Dict[str, Any]]:
    """Obtener proyecto por ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM projects WHERE id = ?", (id,))
    row = cursor.fetchone()
    
    if not row:
        conn.close()
        return None
    
    # Manejar casos donde puede haber menos valores (usar defaultdict-like)
    project_id = row[0] if row else 0
    name = row[1] if len(row) > 1 else ""
    path = row[2] if len(row) > 2 else ""
    is_readonly = row[3] if len(row) > 3 else 0
    created_at = row[4] if len(row) > 4 else ""
    updated_at = row[5] if len(row) > 5 else ""
    
    conn.close()
    
    return {
        'id': project_id,
        'name': name,
        'path': path,
        'is_readonly': 1 if is_readonly else 0,
        'created_at': created_at,
        'updated_at': updated_at
    }


def remove_project(id: int) -> bool:
    """Eliminar proyecto por ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Verificar si existe referencias a project_files
        cursor.execute("SELECT COUNT(*) FROM project_files WHERE project_id = ?", (id,))
        count = cursor.fetchone()[0]
        
        if count > 0:
            raise ValueError("El proyecto tiene archivos asociados. Elimínelos primero.")
        
        # Eliminar archivos del proyecto
        cursor.execute(
            "DELETE FROM project_files WHERE project_id = ?",
            (id,)
        )
        
        # Eliminar el proyecto
        cursor.execute("DELETE FROM projects WHERE id = ?", (id,))
        
        conn.commit()
        conn.close()
        return True
        
    except Exception:
        conn.rollback()
        conn.close()
        raise


# --- Funciones de inventario y análisis ---

def save_file_scan(project_id: int, file_path: str, file_hash: str, language: Optional[str], size: int, excluded: bool = False) -> None:
    """Guardar un archivo en el inventario del proyecto."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        "INSERT OR REPLACE INTO project_files (project_id, file_hash, file_path, language, size, excluded) VALUES (?, ?, ?, ?, ?, ?)",
        (project_id, file_hash, file_path, language, size, 1 if excluded else 0)
    )
    
    conn.commit()
    conn.close()


def get_file_inventory(project_id: int, include_analyses: bool = True) -> Optional[Dict[str, Any]]:
    """Obtener inventario completo de un proyecto."""
    conn = get_connection()
    cursor = conn.cursor()
    
    if include_analyses:
        # Obtener también información de análisis
        cursor.execute("""
            SELECT * FROM project_files WHERE project_id = ? 
            ORDER BY file_hash
        """, (project_id,))
        
        files = []
        for row in cursor.fetchall():
            file_hash, file_path, language, size, excluded, created_at = row
            
            # Verificar si tiene análisis asociado
            cursor.execute(
                "SELECT project_id, total_files FROM project_analyses WHERE id = ?",
                (file_hash,)
            )
            analysis_row = cursor.fetchone()
            
            if not analysis_row:
                analysis_row = [None, None]
            
            files.append({
                'file_hash': file_hash,
                'file_path': file_path,
                'language': language,
                'size': size,
                'excluded': 1 if excluded else 0,
                'analysis_id': analysis_row[0],
                'total_files': analysis_row[1] if analysis_row[0] else None
            })
        
        conn.close()
    else:
        cursor.execute("""
            SELECT * FROM project_files WHERE project_id = ? 
            ORDER BY file_hash
        """, (project_id,))
        
        files = [dict(row) for row in cursor.fetchall()]
        conn.close()
    
    if not files:
        return None
    
    return {
        'project_id': project_id,
        'total_files': len(files),
        'inventory': files
    }


def detect_file_changes(project_id: int, current_inventory: List[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Detectar cambios entre inventarios anteriores."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Obtener inventario actual para comparar
    if not current_inventory:
        inventory_result = get_file_inventory(project_id, include_analyses=False)
        if not inventory_result or 'inventory' not in inventory_result:
            raise ValueError("No hay inventario disponible para comparar.")
        
        current_hashes = {f['file_hash'] for f in inventory_result['inventory']}
    else:
        current_hashes = {f['file_hash'] for f in current_inventory}
    
    # Obtener histórico de proyectos_analyses
    cursor.execute("""
        SELECT id, created_at FROM project_analyses 
        WHERE project_id = ? 
        ORDER BY created_at DESC LIMIT 10
    """, (project_id,))
    
    analyses = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    if not analyses:
        # No hay historial - return resultados base
        return {
            'current_total': len(current_hashes),
            'added': 0,
            'removed': 0,
            'modified': 0
        }
    
    # Analizar histórico más reciente
    latest_analysis = max(analyses, key=lambda x: x['created_at'])
    
    # Extraer hashes de análisis anteriores
    prev_hash_set = None
    
    if analyses:
        # Si hay análisis previos, extraer hashes
        cursor.execute(
            "SELECT id FROM project_analyses WHERE project_id = ? ORDER BY created_at LIMIT 10",
            (project_id,)
        )
        
        prev_ids = [row[0] for row in cursor.fetchall()]
        
        # Si no hay información en el análisis, return resultados simples
        if not prev_ids or 'total_files' not in latest_analysis:
            return {
                'current_total': len(current_hashes),
                'added': 0,
                'removed': 0,
                'modified': 0
            }
    
    # Comprobación simplificada - detectar cambios por análisis reciente
    changes = {
        'current_total': len(current_hashes),
        'added': len(current_hashes) - latest_analysis['total_files'],
        'removed': latest_analysis['total_files'] - len(current_hashes),
        'modified': 0
    }
    
    conn.close()
    return changes


# --- Funciones de análisis y escaneos ---

def save_scan_result(
    project_id: int,
    total_files: int,
    changes: Dict[str, Any],
    datetime_now: Optional[datetime] = None
) -> None:
    """Guardar resultados de un análisis en base de datos."""
    if datetime_now is None:
        datetime_now = datetime.now()
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # Insertar resultado del análisis
    cursor.execute(
        "INSERT INTO project_analyses (project_id, total_files, created_at) VALUES (?, ?, ?)",
        (project_id, total_files, datetime_now)
    )
    
    # Registrar cambios si existen
    if changes and 'added' in changes:
        cursor.execute(
            "INSERT INTO file_changes (project_id, added, removed, modified, current_total) VALUES (?, ?, ?, ?, ?)",
            (project_id, changes.get('added', 0), changes.get('removed', 0), changes.get('modified', 0), changes.get('current_total', 0))
        )
    
    conn.commit()
    conn.close()


def list_project_analyses(project_id: int) -> List[Dict[str, Any]]:
    """Listar análisis de un proyecto."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM project_analyses 
        WHERE project_id = ? 
        ORDER BY created_at DESC
    """, (project_id,))
    
    analyses = []
    for row in cursor.fetchall():
        analysis_id, project_id_, total_files, created_at = row
        
        # Obtener información de archivos asociados
        cursor.execute(
            "SELECT * FROM project_files WHERE id IN ({})".format(' '.join(['?'] * len(analysis_id.split()))),
            (analysis_id,) if isinstance(analysis_id, int) else analysis_id
        )
        
        files = [dict(row) for row in cursor.fetchall()]
        
        analyses.append({
            'id': analysis_id,
            'project_id': project_id_,
            'total_files': total_files,
            'created_at': created_at,
            'files': files if files else []
        })
    
    conn.close()
    return analyses


# --- Funciones de escaneo y análisis ---

def scan_project(project_path: str) -> List[Dict[str, Any]]:
    """Escanear un proyecto (path relativo a DATA)."""
    from pathlib import Path
    
    project_root = Path("I:/PROYECTOS/SoftwareFactory/PCM/DATA") / "projects" / "project-1"
    
    # Buscar archivos
    files = []
    for root, dirs, filenames in os.walk(project_root):
        # Filtrar exclusiones básicas
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        
        for filename in filenames:
            file_path = Path(root) / filename
            
            try:
                # Calcular hash simple del contenido (no completo para rendimiento)
                file_hash = sha256_content(file_path)
                
                language = detect_language(file_path)
                size = file_path.stat().st_size
                
                files.append({
                    'file_path': str(file_path.relative_to(project_root)),
                    'file_hash': file_hash,
                    'language': language,
                    'size': size
                })
            except (IOError, PermissionError):
                pass
    
    return files


# --- Funciones de detección y análisis completo ---

def detect_language(path: Path) -> str:
    """Detectar lenguaje basado en extensión."""
    suffix = path.suffix.lower()
    
    language_map = {
        '.py': 'python',
        '.js': 'javascript',
        '.ts': 'typescript',
        '.jsx': 'javascript',
        '.tsx': 'typescript',
        '.java': 'java',
        '.c': 'c',
        '.cpp': 'cpp',
        '.cc': 'cpp',
        '.h': 'c',
        '.hpp': 'cpp',
        '.cs': 'csharp',
        '.go': 'golang',
        '.rb': 'ruby',
        '.php': 'php',
        '.pl': 'perl',
        '.rs': 'rust',
        '.swift': 'swift',
        '.kt': 'kotlin',
        '.scala': 'scala',
        '.sh': 'shell',
        '.bash': 'shell',
        '.conf': 'config',
        '.cfg': 'config',
        '.ini': 'config',
        '.xml': 'xml',
        '.json': 'json',
        '.yaml': 'yaml',
        '.yml': 'yaml',
        '.toml': 'toml',
        '.sql': 'sql',
        '.md': 'markdown',
        '.txt': 'text',
        '.html': 'html',
        '.css': 'css',
    }
    
    return language_map.get(suffix, 'unknown')


def sha256_content(filepath: Path) -> str:
    """Calcular SHA-256 hash del contenido de un archivo."""
    try:
        with open(filepath, 'rb') as f:
            content = f.read()
        return hashlib.sha256(content).hexdigest()
    except (IOError, PermissionError):
        return "_PERMISSION_ERROR_"


# Importar os para scan_project
import os
import json
