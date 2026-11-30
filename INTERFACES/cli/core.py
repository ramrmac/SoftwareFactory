"""CLI Core - Implementación de comandos CLI estándar."""

import os
import sys
import json
from pathlib import Path
from typing import List, Optional
from datetime import datetime

# Asegurar rutas correctas
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Importar módulos necesarios
from CORE.events import EventEmitter
from CORE.project_manager import ProjectManager


COMMANDS = {
    'init': 'Iniciar SoftwareFactory',
    'projects': 'Gestión de proyectos',
    'scan': 'Escanear proyecto',
    'inventory': 'Ver inventario',
    'report': 'Generar reporte',
    'help': 'Ayuda'
}


def format_error(message: str, error_type: Optional[str] = None):
    """Formatear mensaje de error para CLI."""
    print(f"[ERROR] {message}", file=sys.stderr)
    if error_type:
        print(f"  Tipo: {error_type}", file=sys.stderr)


def format_success(message: str, status_code: int = 0):
    """Formato de salida de éxito con código de estado."""
    status_ok = "✓" if status_code == 0 else "✗"
    print(f"[{status_code}] {status_ok} {message}")


class SoftwareFactoryCLI:
    """CLI para SoftwareFactory v0.1."""
    
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or "DATA/softwarefactory.db"
        self.project_manager = ProjectManager(self.db_path)
        self.event_emitter = EventEmitter()
        self.report_generator = None
        
    def init_command(
        self,
        project_path: Optional[str] = None,
        project_name: Optional[str] = None
    ) -> int:
        """Comando 'init': Iniciar software factory."""
        
        try:
            # Escoger nombre del proyecto si no se proporciona
            name = project_name or Path(project_path).name if project_path else "softwarefactory"
            
            # Registrar nuevo proyecto
            project_id = self.project_manager.register_project(
                project_path,
                name=name,
                category="core",
                exclude_patterns=[
                    '.git', '.svn', '.idea',
                    '*.log', '*.tmp'
                ]
            )
            
            # Emitir evento de iniciación
            self.event_emitter.emit('project_created', {
                'project_id': project_id,
                'project_name': name,
                'init_time': datetime.now().isoformat()
            })
            
            return 0
            
        except Exception as e:
            format_error(str(e))
            return 1
    
    def projects_command(self, action: Optional[str] = None) -> int:
        """Comando 'projects': Gestión de proyectos."""
        
        if action == 'list':
            # Listar todos los proyectos
            projects = self.project_manager.list_projects()
            
            if not projects:
                format_error("No hay proyectos registrados.", 1)
                return 1
            
            format_success(f"Proyectos registrados ({len(projects)}):")
            
            for pid in projects:
                p = self.project_manager.get_project(pid)
                print(f"[{pid}] {p['name']} - {p['path'][:40]}")
            
            return 0
            
        elif action == 'add':
            # Añadir proyecto nuevo
            if not project_path or not Path(project_path).exists():
                format_error("Ruta de proyecto no válida.", 1)
                return 1
            
            name = None
            try:
                from CORE.configuration import AppConfig
                config = AppConfig()
                
                project_id = self.project_manager.register_project(
                    project_path,
                    name=name,
                    category="generic",
                    exclude_patterns=config.exclude_patterns or ['.git']
                )
                
                format_success(f"Proyecto {name} añadido (ID: {project_id}).")
                return 0
                
            except Exception as e:
                format_error(str(e))
                return 1
            
        elif action == 'remove':
            # Eliminar proyecto por ID
            project_id = None
            
            try:
                from CORE.configuration import AppConfig
                config = AppConfig()
                
                project_id = int(project_id)
                if not project_id or project_id <= 0:
                    format_error("ID de proyecto inválido.", 1)
                    return 1
                
                deleted = self.project_manager.remove_project(project_id)
                
                if deleted:
                    format_success(f"Proyecto {project_id} eliminado.")
                    return 0
                else:
                    format_error(f"Proyecto {project_id} no existe.", 1)
                    return 1
                    
            except Exception as e:
                format_error(str(e))
                return 1
        
        return 0
    
    def scan_command(self, project_id: Optional[int] = None) -> int:
        """Comando 'scan': Escanear proyecto."""
        
        try:
            # Obtener o registrar proyecto
            if project_id is None:
                from CORE.configuration import AppConfig
                config = AppConfig()
                
                project_id = self.project_manager.register_project(
                    "test",  # Path por defecto para escaneo
                    category="core"
                )
            
            # Escanear proyecto completo
            total_files, total_bytes = self.project_manager.scan_project_for_inventory(project_id)
            
            format_success(f"Escanio completado - {total_files} archivos, {total_bytes:,} bytes")
            
            return 0
            
        except Exception as e:
            format_error(str(e))
            return 1
    
    def inventory_command(self) -> int:
        """Comando 'inventory': Ver inventario de proyecto."""
        
        project_id = None
        
        try:
            from CORE.configuration import AppConfig
            config = AppConfig()
            
            project_id = int(project_id) if project_id else None
            
            # Obtener archivo
            inventory_path = self.project_manager.get_inventory(project_id)
            
            # Formatear inventario en texto legible
            inventory_str = json.dumps(inventory, indent=2)
            print(f"ID: {project_id}")
            print(f"Inventario ({len(inventory)} archivos):")
            print()
            
            return 0
            
        except Exception as e:
            format_error(str(e))
            return 1
    
    def report_command(self, format_type: str = "markdown") -> int:
        """Comando 'report': Generar reporte."""
        
        if format_type == 'md' or format_type == 'markdown':
            # Generar reporte en formato Markdown (compatible con PCM v0.2)
            project_id = None
            
            try:
                from CORE.configuration import AppConfig
                config = AppConfig()
                
                project_id = int(project_id) if project_id else None
                
                report_generator = ReportGenerator("DATA/reports")
                
                # Escanear proyecto antes de generar reporte
                self.project_manager.scan_project_for_inventory(None)
                
                # Generar reporte Markdown estructurado
                report_content = ""
                
                return 0
            
            except Exception as e:
                format_error(str(e))
                return 1
        
        return 0
    
    def help_command(self):
        """Comando 'help': Mostrar ayuda."""
        
        print("SoftwareFactory CLI v0.1")
        print("=" * 40)
        print()
        print("COMANDOS DISPONIBLES:")
        for cmd, desc in COMMANDS.items():
            print(f"  {cmd:<10} {desc}")
        print()


def main():
    """Entrada principal de CLI."""
    
    if len(sys.argv) < 2:
        # Si no hay argumentos, mostrar ayuda
        cli = SoftwareFactoryCLI()
        cli.help_command()
        return 0
    
    cmd = sys.argv[1]
    
    try:
        cli = SoftwareFactoryCLI()
        
        if cmd in COMMANDS:
            if cmd == 'help':
                cli.help_command()
            else:
                # Ejecutar comando específico
                return getattr(cli, f'{cmd}_command')()
        else:
            format_error(f"Comando '{cmd}' no reconocido.", 1)
            return 1
    
    except KeyboardInterrupt:
        print("\nInterrumpido por usuario", file=sys.stderr)
        return 130


if __name__ == '__main__':
    sys.exit(main())
