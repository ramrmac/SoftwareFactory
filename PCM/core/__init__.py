"""PCM Core - Project Context Manager v0.1"""
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

# Añadir camino al PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

from storage.database import (
    get_or_create_project,
    list_projects,
    get_project,
    remove_project,
)
from scanner.scan import analyze_project


def ensure_data_dir() -> None:
    """Asegurar que el directorio DATA exista."""
    # ✅ CORREGIDO: Rutas Windows funcionales
    DATA_DIR = Path("I:/PROYECTOS/SoftwareFactory/PCM/DATA")
    if not DATA_DIR.exists():
        raise RuntimeError(f"Directorio DATA no existe: {DATA_DIR}")
    DATA_DIR.mkdir(parents=True, exist_ok=True)


class PCM:
    """Project Context Manager - Núcleo principal"""
    
    def __init__(self, data_dir: str = "I:/PROYECTOS/SoftwareFactory/PCM/DATA"):
        """Inicializar PCM."""
        ensure_data_dir()
        self.data_dir = Path(data_dir)
        self.project_id_map: Dict[str, int] = {}
    
    def register_project(self, path: str, name: Optional[str] = None) -> int:
        """Registrar un nuevo proyecto. Retorna el ID."""
        # Normalizar ruta (Windows/Linux compatible)
        root_path = Path(path).resolve()
        
        if not root_path.exists():
            raise ValueError(f"Ruta no existe: {path}")
        
        project_name = name or root_path.name
        
        try:
            project_id = get_or_create_project(project_name, str(root_path))
            # Guardar mapeo local
            self.project_id_map[project_name] = project_id
            return project_id
        except ValueError as e:
            raise  # Propagar error de ruta duplicada
    
    def list_projects(self) -> List[int]:
        """Listar IDs de proyectos."""
        project_ids = list_projects()
        
        # Actualizar mapeo local
        self.project_id_map = {}
        for pid in project_ids:
            p = get_project(pid)
            if p and str(p['path']) in self.project_id_map:
                pass  # Ya existe
            else:
                self.project_id_map[p['name']] = pid
        
        return project_ids
    
    def get_project(self, id: int) -> Optional[Dict[str, Any]]:
        """Obtener proyecto por ID."""
        return get_project(id)
    
    def remove_project(self, id: int) -> bool:
        """Eliminar proyecto por ID."""
        return remove_project(id)
    
    def analyze_project(self, project_id: int, incremental: bool = True) -> Dict[str, Any]:
        """Analizar un proyecto. Si incremental=True, compara con historial."""
        p = get_project(project_id)
        if not p:
            raise ValueError(f"Proyecto no encontrado: {project_id}")
        
        root_path = Path(p['path']).resolve()
        
        # Análisis completo
        analysis = analyze_project(root_path)
        
        # Obtener inventario previo si incremental
        prev_inventory = None
        if incremental and project_id in self.project_id_map:
            from storage.database import get_file_inventory
            prev_inventory = get_file_inventory(project_id)
        
        # Detectar cambios
        changes = {
            'added': 0,
            'removed': 0,
            'modified': 0,
            'current_total': analysis['total_files']
        }
        if prev_inventory and 'inventory' in analysis:
            current_hashes = {f['file_hash'] for f in analysis['inventory']}
            prev_hashes = {f['file_hash'] for f in prev_inventory}
            
            added = current_hashes - prev_hashes
            removed = prev_hashes - current_hashes
            
            # Detectar modificaciones por hash cambiado
            both = current_hashes & prev_hashes
            modified_count = 0
            if both:
                for h1, f1 in analysis['inventory']:
                    for h2, f2 in prev_inventory:
                        if h1 == h2 and f1 != f2:
                            modified_count += 1
                            break
            
            changes = {
                'added': len(added),
                'removed': len(removed),
                'modified': modified_count,
                'current_total': len(current_hashes)
            }
        
        # Actualizar fecha de último análisis en DB
        from storage.database import get_connection
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE projects SET updated_at = ? WHERE id = ?",
            (datetime.now(), project_id)
        )
        conn.commit()
        conn.close()
        
        return {
            'project_id': project_id,
            'root_path': str(root_path),
            'total_files': analysis['total_files'],
            'changes': changes,
            'analysis': analysis
        }


# Instancia global (opcional para usar sin crear PCM())
PCM_INSTANCE: Optional[PCM] = None
