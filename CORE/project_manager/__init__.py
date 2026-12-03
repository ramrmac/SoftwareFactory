"""Project Manager - Gestión de proyectos independientes de PCM."""

import os
import json
import fnmatch
from pathlib import Path
from typing import Dict, List, Optional, Set, Any
from datetime import datetime


# Patrón de exclusión por tipo de archivo
EXCLUDE_PATTERNS = [
    '.git', '.svn', '.hg', '.DS_Store',
    'Thumbs.db', 'desktop.ini',
    '*.log', '*.tmp', '*.swp', '.pyc',
    '__pycache__', '.env', '.idea', '.vscode'
]


class ProjectManager:
    """Gestor de proyectos con persistencia e inventario."""
    
    def __init__(self, db_path: str = "DATA/softwarefactory.db"):
        """Inicializar gestor de proyectos."""
        from CORE.persistence import ConnectionPool
        
        self.connection_pool = ConnectionPool(db_path)
        self.db_path = self.connection_pool.db_path
        
        # Proyects cache
        self.projects_cache: Dict[str, 'ProjectInfo'] = {}
        self._projects_cache_expires = 0
    
    def _get_project_info(self, project_id: int) -> Optional[Dict[str, Any]]:
        """Obtener información de proyecto desde DB."""
        if len(self.projects_cache) >= 100 and datetime.now() > self._projects_cache_expires:
            # Limpiar cache expirado
            self.projects_cache.clear()
            self._projects_cache_expires = datetime.now() + os.environ.get("CACHE_TIMEOUT_SECONDS", 3600)
        
        conn = self.connection_pool.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, name, path, created_at, updated_at, status, category
                FROM projects 
                WHERE id = ?
            """, (project_id,))
            
            row = cursor.fetchone()
            if not row:
                return None
            
            conn.commit()
            self.projects_cache[project_id] = {
                'id': row[0],
                'name': row[1],
                'path': str(row[2]),
                'created_at': row[3],
                'updated_at': row[4],
                'status': row[5],
                'category': row[6]
            }
            
            return dict(self.projects_cache[project_id])
        finally:
            conn.close()

    def get_project(self, project_id: int) -> Optional[Dict[str, Any]]:
        """Return one registered project by ID."""
        return self._get_project_info(project_id)

    def list_projects(self) -> List[Dict[str, Any]]:
        """List registered projects using the manager's configured database."""
        conn = self.connection_pool.get_connection()
        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, name, path, created_at, updated_at, status, category "
                "FROM projects ORDER BY id"
            )
            return [
                {
                    'id': row[0], 'name': row[1], 'path': str(row[2]),
                    'created_at': row[3], 'updated_at': row[4],
                    'status': row[5], 'category': row[6],
                }
                for row in cursor.fetchall()
            ]
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()
    
    def register_project(
        self,
        path: str,
        name: Optional[str] = None,
        category: str = "generic",
        exclude_patterns: Optional[List[str]] = None
    ) -> int:
        """Registrar nuevo proyecto. Retorna ID."""
        
        if exclude_patterns is None:
            exclude_patterns = EXCLUDE_PATTERNS
        
        # Normalizar paths
        root_path = Path(path).resolve()
        normalized_path = str(root_path)
        
        conn = self.connection_pool.get_connection()
        cursor = None
        try:
            cursor = conn.cursor()
            
            # Insertar proyecto
            cursor.execute("""
                INSERT OR IGNORE INTO projects 
                (path, name, created_at, updated_at, status, category, exclude_patterns)
                VALUES (?, ?, datetime('now'), datetime('now'), 'active', ?, ?)
            """, (normalized_path, name or root_path.name, category, json.dumps(exclude_patterns)))
            
            project_id = cursor.lastrowid
            
            # Inicializar inventario inicial
            self._scan_project_for_inventory(root_path, project_id)
            
            conn.commit()
            return project_id
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()
    
    def _scan_project_for_inventory(self, root_path: Path, project_id: int):
        """Escanear proyecto para generar inventario inicial.
        
        Este método NO crea ni cierra conexiones - esas operaciones
        pertenecen a register_project(). Devuelve una lista de diccionarios
        con información del proyecto e inventario local.
        """
        
        inventory = []
        
        # Filtrar directorios excluidos EXACTAMENTE (por nombre)
        excluded_dirs_exact = {
            '.git', '.svn', '.hg', '__pycache__', 'node_modules',
            '.idea', '.vscode'
        }
        
        def should_exclude_file(filename: str) -> bool:
            """Determinar si un archivo debe ser excluido.
            
            Reglas:
                - .git, .svn, .hg, __pycache__, node_modules, .idea, .vscode: exact match
                - .env, Thumbs.db, desktop.ini: exact match
                - *.log, *.tmp, *.swp, *.pyc: glob pattern match using fnmatch
            """
            # Check exact directory exclusions
            if filename in excluded_dirs_exact:
                return True
            
            # Check exact file exclusions (files that are NOT directories)
            exclude_files_exact = {'.DS_Store', '.gitignore', '.env', 'Thumbs.db', 'desktop.ini'}
            if filename in exclude_files_exact:
                return True
            
            # Check glob patterns using fnmatch for proper pattern matching
            exclude_patterns_glob = ['*.log', '*.tmp', '*.swp', '*.pyc']
            for pattern in exclude_patterns_glob:
                if fnmatch.fnmatch(filename, pattern):
                    return True
            
            return False
        
        total_files = 0
        total_bytes = 0

        for root, dirs, files in os.walk(root_path):
            # Filtrar directorios excluidos EXACTAMENTE (por nombre)
            dirs[:] = [d for d in dirs if d not in excluded_dirs_exact]

            # Filtrar archivos usando función de exclusión
            files_to_process = [f for f in files if not should_exclude_file(f)]
            
            for file in files_to_process:
                full_path = Path(root) / file
                
                # Skip symlinks si existen
                if full_path.is_symlink():
                    continue
                
                try:
                    with open(full_path, 'rb') as f:
                        size = f.seek(0, 2)
                        f.seek(0)
                        content_sample = f.read(min(size, 1024))

                        # Hash SHA-256 simple para inventario
                        import hashlib
                        file_hash = hashlib.sha256(content_sample).hexdigest()

                    inventory.append({
                        'project_id': project_id,
                        'file_path': str(full_path.relative_to(root_path)),
                        'full_path': str(full_path),
                        'size_bytes': size,
                        'language': self._detect_language(str(full_path)),
                        'hash_sha256': file_hash,
                        'created_at': datetime.now().isoformat(),
                    })
                    
                except (IOError, PermissionError):
                    pass

        total_files = len(inventory)

        return inventory
    
    def _detect_language(self, file_path: str) -> str:
        """Determinar lenguaje de programación por extensión del archivo.
        
        Extensiones soportadas:
            Python (.py)
            JavaScript (.js, .mjs)
            TypeScript (.ts)
            Java (.java)
            C/C++ (.c, .cpp, .hpp)
            C# (.cs)
            Rust (.rs)
            Go (.go)
            Ruby (.rb)
            PHP (.php)
            Shell/Bash (.sh, .bash)
            SQL (.sql)
            HTML (.html)
            CSS (.css)
            XML (.xml, .json)
            Markdown (.md)
        
        Fallback: 'unknown'
        """
        try:
            path = Path(file_path)
            suffix = path.suffix.lower()
            # Mapeo de extensiones a lenguajes
            language_map = {
                '.py': 'python',
                '.js': 'javascript', 
                '.mjs': 'javascript',
                '.ts': 'typescript',
                '.java': 'java',
                '.c': 'cpp',
                '.cpp': 'cpp',
                '.hpp': 'cpp',
                '.cs': 'csharp',
                '.rs': 'rust',
                '.go': 'golang',
                '.rb': 'ruby',
                '.php': 'php',
                '.sh': 'shell',
                '.bash': 'shell',
                '.sql': 'sql',
                '.html': 'html',
                '.css': 'css',
                '.xml': 'xml',
                '.json': 'json',
                '.md': 'markdown'
            }
            return language_map.get(suffix, 'unknown')
        except Exception:
            return 'unknown'


if __name__ == "__main__":
    # Test mode
    pm = ProjectManager(db_path="DATA/softwarefactory.db")
    print("ProjectManager initialized successfully")
