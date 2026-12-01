"""Project Manager - Gestión de proyectos independientes de PCM."""

import os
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
        
        self.db_path = Path(db_path).resolve()
        self.connection_pool = ConnectionPool(self.db_path)
        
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
        try:
            cursor = conn.cursor()
            
            # Insertar proyecto
            cursor.execute("""
                INSERT OR IGNORE INTO projects 
                (path, name, created_at, updated_at, status, category, exclude_patterns)
                VALUES (?, ?, datetime('now'), datetime('now'), 'active', ?, json())
            """, (normalized_path, name or root_path.name, json.dumps(exclude_patterns)))
            
            project_id = cursor.lastrowid
            
            # Inicializar inventario inicial
            self._scan_project_for_inventory(root_path, normalized_path)
            
            conn.commit()
            return project_id
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def _scan_project_for_inventory(self, root_path: Path, project_id: int):
        """Escanear proyecto para generar inventario inicial."""
        
        inventory = []
        # Inicializar exclusiones correctamente (corregir defecto de auto-consulta)
        excluded_dirs = set(EXCLUDE_PATTERNS)
        
        try:
            total_files = 0
            total_bytes = 0
            
            for root, dirs, files in os.walk(root_path):
                # Filtrar directorios excluidos (usar patrones completos desde EXCLUDE_PATTERNS)
                excluded_dirs_list = [d + '/' for d in excluded_dirs if not d.startswith('/')]
                dirs[:] = [d for d in dirs if not any(excluded in (f"/{d}/", f"/{d}\\") for excluded in excluded_dirs_list)]
                
                for file in files:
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
                
        finally:
            conn.close()
