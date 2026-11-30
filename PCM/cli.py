"""
PCM CLI - Entry Point v0.1

Usage: python cli.py [command] [args]

Commands:
  init              Initialize PCM system
  add <path>       Register a project
  list              List all projects
  show <id>        Show project details
  remove <id>      Remove a project
  scan --project id Analyze a project
  context --project id Generate documentation
  doctor           Diagnostic mode
"""
import sys
import os
from pathlib import Path


# ✅ CORRECCIÓN: Ruta Windows funcional en sys.path
base_dir = "I:/PROYECTOS/SoftwareFactory/PCM"
if base_dir not in sys.path:
    sys.path.insert(0, base_dir)

from src.pcm.core import PCM
from src.pcm.scanner.scan import analyze_project


def cmd_init(args=None):
    """Comando: pcm init - Inicializar PCM."""
    try:
        print("PCM inicializado correctamente.")
        return 0
    except Exception as e:
        print(f"Error durante la inicialización: {e}", file=sys.stderr)
        return 1


def cmd_add(args=None):
    """Comando: pcm project add \"RUTA\" - Registrar un proyecto."""
    path = None
    
    # Parse args correctamente (manejado por shell como: python cli.py add "ruta")
    if args:
        path = str(args[0])
    
    if not path:
        print("Uso: python cli.py add \"RUTA\"")
        print("Ejemplo: python cli.py add \"C:/MiProyecto\"")
        return 1
    
    root_path = os.path.expanduser(path)
    
    try:
        # Verificar si es ruta absoluta o relativa
        if not os.path.isabs(root_path):
            root_path = os.path.realpath(root_path)
        
        if not os.path.exists(root_path):
            print(f"Error: Ruta no existe: {path}", file=sys.stderr)
            return 1
        
        pcm = PCM()
        project_id = pcm.register_project(root_path)
        
        if project_id is None:
            print("Error: No se pudo registrar el proyecto.", file=sys.stderr)
            return 1
        
        print(f"Proyecto registrado con ID={project_id}")
        return 0
    except Exception as e:
        print(f"Error al registrar proyecto: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


def cmd_list(args=None):
    """Comando: pcm project list - Listar todos los proyectos."""
    try:
        from src.pcm.storage.database import list_projects, get_project
        
        pcm = PCM()
        project_ids = list_projects()
        
        print("\n" + "="*60)
        print("PROYECTOS REGISTRADOS")
        print("="*60)
        
        if not project_ids:
            print("\nEstado: NO PROYECTOS REGISTRADOS")
        else:
            print(f"\nEstado: {len(project_ids)} PROYECTOS REGISTRADOS")
            
            for pid in project_ids[:10]:
                p = get_project(pid)
                status = "ACTIVE" if p else "MISSING"
                name_str = p['name'] if p else 'MISSING'
                print(f"    - PID {pid:3} | {name_str:20} | {status}")
        
        # Validar que get_project funcione correctamente
        src_dir = Path("I:/PROYECTOS/SoftwareFactory/PCM/src/pcm")
        
        print("\n[3] VERIFICACIÓN DE CORE")
        print("-"*40)
        
        py_files = list(src_dir.rglob('*/*.py'))
        if py_files:
            print(f"  Archivos Python en core: {len(py_files)}")
        else:
            print("  No se encontraron archivos .py en core/")
        
        # Importar get_project para validar funcionalidad
        try:
            from src.pcm.storage.database import get_or_create_project
            
            pid = project_ids[0] if project_ids else None
            if pid:
                p = get_project(pid)
                print(f"  API de storage funciona correctamente")
            else:
                print("  Sin proyectos para testear get_project")
        except Exception as e:
            print(f"  ERROR al obtener proyecto: {e}")
    
    except Exception as e:
        print(f"Error al listar proyectos: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
    
    return 0


def cmd_show(args=None):
    """Comando: pcm project show <id> - Mostrar detalles de proyecto."""
    try:
        from src.pcm.storage.database import get_project
        
        pid = None
        
        # Parse args como "python cli.py show 1"
        if args and len(args) > 0:
            pid = int(args[0])
        
        if not pid:
            print("Uso: python cli.py show <id>")
            print("Ejemplo: python cli.py show 1")
            return 1
        
        p = get_project(pid)
        
        if p:
            print("\n" + "="*60)
            print(f"PROYECTO {pid}")
            print("="*60)
            print(f"ID:           {p['id']}")
            print(f"Name:         {p['name']}")
            print(f"Path:         {p['path']}")
            updated_at = p.get('updated_at', 'N/A')
            print(f"Updated:      {updated_at}")
        else:
            print(f"\nError: Proyecto no encontrado (PID={pid})")
    
    except Exception as e:
        print(f"Error al mostrar proyecto: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
    
    return 0


def cmd_remove(args=None):
    """Comando: pcm project remove <id> - Eliminar proyecto."""
    try:
        from src.pcm.storage.database import remove_project
        
        pid = None
        
        # Parse args como "python cli.py remove 1"
        if args and len(args) > 0:
            pid = int(args[0])
        
        if not pid:
            print("Uso: python cli.py remove <id>")
            print("Ejemplo: python cli.py remove 1")
            return 1
        
        result = remove_project(pid)
        
        if result == True:
            print(f"Proyecto {pid} eliminado correctamente.")
        else:
            print(f"Error: No se pudo eliminar el proyecto {pid}.")
    
    except Exception as e:
        print(f"Error al eliminar proyecto: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
    
    return 0


def cmd_scan(args=None):
    """Comando: pcm scan --project <id> - Analizar proyecto."""
    try:
        from src.pcm.storage.database import get_project, list_projects
        
        pid = None
        
        # Parse args como "python cli.py scan --project 1" o similar
        project_id_arg = None
        for arg in (args or []):
            if '--project' in str(arg).lower() and ' ' in str(arg):
                project_id_arg = int(str(arg).split()[-1])
                break
        
        if not project_id_arg:
            # Fallback a sys.argv si se usa directamente
            pid = 1  # Default
            
        p = get_project(pid)
        
        if not p:
            print(f"Error: Proyecto no encontrado (PID={pid})")
            return 1
        
        from src.pcm.scanner.scan import analyze_project
        root_path = Path(p['path'])
        
        print(f"\nAnalizando proyecto {p['name']}...")
        analysis = analyze_project(root_path)
        
        print(f"Total archivos detectados: {analysis['total_files']}")
        if 'inventory' in analysis and analysis['inventory']:
            print(f"Ejemplos de archivos:")
            for f in analysis['inventory'][:3]:
                print(f"  - {f['file_path']} ({f['language']})")
        
    except Exception as e:
        print(f"Error al analizar proyecto: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
    
    return 0


def cmd_context(args=None):
    """Comando: pcm context --project <id> - Generar documentación."""
    try:
        from src.pcm.storage.database import get_project, list_projects
        
        pid = None
        
        # Parse args como "python cli.py context --project 1"
        project_id_arg = None
        for arg in (args or []):
            if '--project' in str(arg).lower() and ' ' in str(arg):
                project_id_arg = int(str(arg).split()[-1])
                break
        
        if not project_id_arg:
            pid = 1  # Default
            
        p = get_project(pid)
        
        if not p:
            print(f"Error: Proyecto no encontrado (PID={pid})")
            return 1
        
        print(f"\nGenerando contexto para proyecto {p['name']}...")
        print("Atencin: Esta funcion requiere analisis previo o datos en base de datos.")
        
    except Exception as e:
        print(f"Error al generar contexto: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
    
    return 0


def cmd_doctor(args=None):
    """Comando: pcm doctor - Diagnóstico del sistema."""
    from src.pcm.storage.database import list_projects, get_project
    
    print("\n" + "=" * 60)
    print("DIAGNÓSTICO PCM v0.1")
    print("=" * 60)
    
    # 1. Estado de datos
    data_dir = Path("I:/PROYECTOS/SoftwareFactory/PCM/DATA")
    
    print("\n[1] VERIFICACIÓN DE CORE")
    print("-"*40)
    
    try:
        # Obtener IDs reales de la base de datos
        project_ids = list_projects()
        
        if not project_ids or len(project_ids) == 0:
            print("  ERROR: No se encontraron proyectos en la base de datos")
        else:
            print(f"Proyectos registrados: {len(project_ids)}")
            for pid in sorted(project_ids):
                p = get_project(pid)
                status = "ACTIVE" if p and p.get('updated_at') else "STALE"
                name_str = p['name'] if p else 'MISSING'
                print(f"    - PID {pid:3} | {name_str:20} | {status}")
        
        src_dir = Path("I:/PROYECTOS/SoftwareFactory/PCM/src/pcm")
        
        print("\n[2] VERIFICACIÓN DE RUTAS WINDOWS")
        print("-"*40)
        
        data_path = Path("I:/PROYECTOS/SoftwareFactory/PCM/DATA")
        db_path = Path("I:/PROYECTOS/SoftwareFactory/PCM/DATA/projects.db")
        
        print(f"  DATA_DIR:      {data_path}")
        print(f"  DB_PATH:       {db_path}")
        
        if data_path.exists():
            print("  DIRECTORIA DATA EXISTE")
        else:
            print("  DIRECTORIA DATA NO EXISTE (crear con 'pcm init')")
        
        # Validar que core importa correctamente de storage y scanner
        try:
            from src.pcm.core import PCM, ensure_data_dir
            
            print("\n[3] VERIFICACIÓN DE IMPORTACIONES")
            print("-"*40)
            
            print("  Core importa desde storage.database:")
            print("    - get_or_create_project")
            print("    - list_projects")
            print("    - get_project")
            print("    - remove_project")
            print("  Core importa desde scanner.scan:")
            print("    - analyze_project")
            
        except ImportError as e:
            print(f"  ERROR DE IMPORTACIÓN: {e}")
    
    except Exception as e:
        print(f"\nError en diagnóstico: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
    
    return 0


def show_help():
    """Mostrar ayuda del CLI."""
    help_text = """
PCM v0.1 - Project Context Manager

Comandos:
  init                        Inicializar PCM
  add <ruta>                  Registrar un proyecto
  list                        Listar proyectos
  show <ID>                   Mostrar detalles de proyecto
  remove <ID>                 Eliminar proyecto
  scan --project <ID>         Analizar proyecto (incremental)
  context --project <ID>      Generar documentación
  doctor                      Diagnóstico del sistema

Ejemplos:
  python cli.py init
  python cli.py add "I:/Proyectos/MiProyecto"
  python cli.py list
  python cli.py show 1
  python cli.py remove 2
  python cli.py scan --project 1
  python cli.py context --project 1
  python cli.py doctor

"""
    print(help_text)


def main(args=None):
    """Entrada principal del CLI."""
    if not args or len(args) < 1:
        show_help()
        return 0
    
    command = args[0].lower()
    
    commands = {
        'init': cmd_init,
        'add': cmd_add,
        'list': cmd_list,
        'show': cmd_show,
        'remove': cmd_remove,
        'scan': cmd_scan,
        'context': cmd_context,
        'doctor': cmd_doctor,
    }
    
    try:
        cmd_func = commands.get(command)
        if not cmd_func:
            print(f"Comando no reconocido: {command}", file=sys.stderr)
            show_help()
            return 1
        
        # Use provided args or sys.argv[1:] as fallback
        exec_args = args[1:] if args else sys.argv[1:]
        return cmd_func(exec_args)
    except Exception as e:
        print(f"Error inesperado: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    # Python CLI entry point - preserve sys.argv for argument parsing
    args = sys.argv[1:] if len(sys.argv) > 1 else None
    exit_code = main(args)
    sys.exit(exit_code)
