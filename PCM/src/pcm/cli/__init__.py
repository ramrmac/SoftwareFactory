"""CLI module - Command-line interface for PCM."""
import sys
from pathlib import Path
from typing import List, Optional

# Añadir camino al PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

from core import PCM


def cmd_init(args: List[str] = None) -> int:
    """Comando: pcm init - Inicializar PCM."""
    try:
        print("PCM inicializado correctamente.")
        return 0
    except Exception as e:
        print(f"Error durante la inicialización: {e}", file=sys.stderr)
        return 1


def cmd_add(args: List[str] = None) -> int:
    """Comando: pcm project add "RUTA" - Registrar un proyecto."""
    if not args or len(args) < 2:
        print("Uso: pcm project add \"RUTA\"")
        print("Ejemplo: pcm project add \"C:/MiProyecto\"")
        return 1
    
    path = args[1]
    
    try:
        # Validar que la ruta existe
        root_path = Path(path).resolve()
        if not root_path.exists():
            print(f"Error: Ruta no existe: {path}", file=sys.stderr)
            return 1
        
        # Crear PCM instancia
        pcm = PCM()
        
        # Registrar proyecto
        project_id = pcm.register_project(str(root_path))
        
        if project_id is None:
            print("Error: No se pudo registrar el proyecto.", file=sys.stderr)
            return 1
        
        p = pcm.get_project(project_id)
        
        print(f"\nProyecto registrado exitosamente.")
        print(f"  ID: {project_id}")
        print(f"  Nombre: {p['name']}")
        print(f"  Ruta: {p['path']}")
        print(f"  Fecha de creación: {p['created_at']}")
        
        return 0
        
    except ValueError as e:
        if "ruta duplicada" in str(e).lower():
            print("Error: Esta ruta ya existe en el sistema.", file=sys.stderr)
            return 1
        raise


def cmd_list(args: List[str] = None) -> int:
    """Comando: pcm project list - Listar proyectos."""
    try:
        pcm = PCM()
        project_ids = pcm.list_projects()
        
        if not project_ids:
            print("No hay proyectos registrados.")
            return 0
        
        print("\nProyectos registrados:")
        print("-" * 80)
        
        for pid in sorted(project_ids, key=lambda x: get_project(x)['created_at'] or ''):
            p = pcm.get_project(pid)
            readonly_flag = " (readonly)" if p['is_readonly'] else ""
            print(f"[{pid:3}] {p['name']:20} | {p['path']} {readonly_flag}")
        
        print("-" * 80)
        return 0
        
    except Exception as e:
        print(f"Error al listar proyectos: {e}", file=sys.stderr)
        return 1


def cmd_show(args: List[str] = None) -> int:
    """Comando: pcm project show ID - Mostrar detalles de proyecto."""
    if not args or len(args) < 1:
        print("Uso: pcm project show ID")
        print("Ejemplo: pcm project show 1")
        return 1
    
    try:
        pid = int(args[0])
        
        pcm = PCM()
        p = pcm.get_project(pid)
        
        if not p:
            print(f"Error: Proyecto no encontrado (ID: {pid})", file=sys.stderr)
            return 1
        
        # Obtener análisis reciente
        from storage.database import get_connection, get_file_inventory
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM project_files WHERE project_id = ?", (pid,))
        files = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        print(f"\nProyecto #{pid}: {p['name']}")
        print(f"Ruta: {p['path']}")
        print(f"Creado: {p['created_at']}")
        print(f"Actualizado: {p['updated_at']}")
        print(f"Estado: {'Solo lectura' if p['is_readonly'] else 'Edición permitida'}")
        print(f"\nArchivos analizados: {len(files)}")
        
        # Mostrar último análisis disponible
        from storage.database import get_project_analyses
        analyses = pcm.list_project_analyses(pid)
        if analyses:
            latest = max(analyses, key=lambda x: x['created_at'])
            print(f"\nÚltimo análisis: {latest['created_at']}")
            print(f"  Archivos en inventario: {len(latest.get('files', []))}")
        
        return 0
        
    except ValueError as e:
        print("Error: ID debe ser un número entero.", file=sys.stderr)
        return 1


def cmd_remove(args: List[str] = None) -> int:
    """Comando: pcm project remove ID - Eliminar proyecto."""
    if not args or len(args) < 1:
        print("Uso: pcm project remove ID")
        print("Ejemplo: pcm project remove 1")
        return 1
    
    try:
        pid = int(args[0])
        
        pcm = PCM()
        success = pcm.remove_project(pid)
        
        if not success:
            print(f"Error: No se pudo eliminar proyecto (ID: {pid})", file=sys.stderr)
            return 1
        
        print(f"\nProyecto eliminado exitosamente (ID: {pid}).")
        return 0
        
    except ValueError as e:
        print("Error: ID debe ser un número entero.", file=sys.stderr)
        return 1


def cmd_scan(args: List[str] = None) -> int:
    """Comando: pcm scan --project ID - Analizar proyecto."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Analizar un proyecto",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplo: pcm scan --project 1

Detecta archivos, lenguajes y frameworks.
Mantiene inventario con hashes SHA-256 para comparaciones posteriores.
"""
    )
    parser.add_argument(
        "--project", "-p",
        required=True,
        help="ID del proyecto a analizar"
    )
    parser.add_argument(
        "--incremental", "-i",
        action='store_true',
        default=True,
        help="Ejecutar análisis incremental (comparar con historial)"
    )
    
    parsed_args = parser.parse_args(args)
    
    try:
        pid = int(parsed_args.project)
        
        pcm = PCM()
        p = pcm.get_project(pid)
        
        if not p:
            print(f"Error: Proyecto no encontrado (ID: {pid})", file=sys.stderr)
            return 1
        
        # Analizar proyecto
        analysis = pcm.analyze_project(pid, incremental=parsed_args.incremental)
        
        # Guardar análisis en base de datos
        from storage.database import save_scan_result
        save_scan_result(
            project_id=pid,
            total_files=analysis['total_files'],
            changes=analysis['changes'],
            datetime_now=datetime.now()
        )
        
        print(f"\nAnálisis completado para proyecto {p['name']} (ID: {pid})")
        print("=" * 50)
        print(f"Archivos analizados: {analysis['total_files']}")
        if analysis['changes']:
            changes = analysis['changes']
            print(f"Cambios detectados:")
            print(f"  Nuevos archivos: {changes['added']}")
            print(f"  Archivos eliminados: {changes['removed']}")
        
        # Inventario resumido
        root_path = Path(analysis['root_path'])
        from scanner.scan import analyze_project
        inv_analysis = analyze_project(root_path)
        
        languages = {}
        for f in inv_analysis['inventory']:
            lang = f['language']
            languages[lang] = languages.get(lang, 0) + 1
        
        print(f"\nLenguajes detectados:")
        for lang, count in sorted(languages.items()):
            print(f"  {lang}: {count}")
        
        return 0
        
    except Exception as e:
        print(f"Error durante el análisis: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


def cmd_context(args: List[str] = None) -> int:
    """Comando: pcm context --project ID - Generar documentación."""
    from pathlib import Path
    
    parser = argparse.ArgumentParser(
        description="Generar documentación de contexto",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplo: pcm context --project 1

Genera PROJECT_CONTEXT.md, PROJECT_STATUS.md y CODEBASE_MAP.md.
"""
    )
    parser.add_argument(
        "--project", "-p",
        required=True,
        help="ID del proyecto"
    )
    
    parsed_args = parser.parse_args(args)
    
    try:
        pid = int(parsed_args.project)
        
        pcm = PCM()
        p = pcm.get_project(pid)
        
        if not p:
            print(f"Error: Proyecto no encontrado (ID: {pid})", file=sys.stderr)
            return 1
        
        # Analizar proyecto primero
        analysis = pcm.analyze_project(pid, incremental=False)
        
        # Generar documentación en DATA/PROJECTS/{nombre}/context/
        context_dir = Path(analysis['root_path']) / 'context'
        context_dir.mkdir(parents=True, exist_ok=True)
        
        # GENERAR DOCUMENTOS
        from context.context import generate_context
        
        generate_context(
            project_id=pid,
            project_name=p['name'],
            root_path=analysis['root_path'],
            analysis=analysis,
            output_dir=str(context_dir),
            data_base="I:/PROYECTOS/SoftwareFactory/PCM/DATA"
        )
        
        print(f"\nDocumentación generada para proyecto {p['name']}:")
        print(f"  Ruta de contexto: {context_dir.absolute()}")
        print(f"\nArchivos generados:")
        print("  - PROJECT_CONTEXT.md")
        print("  - PROJECT_STATUS.md")
        print("  - CODEBASE_MAP.md")
        
        return 0
        
    except Exception as e:
        print(f"Error al generar documentación: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


def cmd_doctor(args: List[str] = None) -> int:
    """Comando: pcm doctor - Diagnóstico del sistema."""
    from pathlib import Path
    
    print("\n" + "=" * 60)
    print("DIAGNÓSTICO PCM v0.1")
    print("=" * 60)
    
    # 1. Estado de datos
    data_dir = Path("I:/PROYECTOS/SoftwareFactory/PCM/DATA")
    
    print("\n[1] ESTADO DE DATOS")
    print("-" * 40)
    
    if not data_dir.exists():
        print("  ERROR: Directorio DATA no existe.")
    else:
        files = list(data_dir.rglob('*'))
        files = [f for f in files if f.is_file()]
        
        print(f"  Directorio DATA existe")
        print(f"  Archivos totales: {len(files)}")
        
        db_path = data_dir / "projects.db"
        if db_path.exists():
            print(f"  Base de datos: {db_path} - EXISTS")
        else:
            print(f"  Base de datos: {db_path} - MISSING")
    
    # 2. Estado de PCM
    from core import PCM_INSTANCE
    from core.core import PCM as PCMClass
    
    print("\n[2] ESTADO DE PCM")
    print("-" * 40)
    
    pcm_instance = PCM()
    project_ids = pcm_instance.list_projects()
    
    if not project_ids:
        print(f"  Tipo de proyecto_ids: {type(project_ids)}")
        print(f"  Valor: {project_ids}")
        # Si es None, intentamos obtenerlo directamente del storage
        from storage.database import list_projects as get_list_projects
        project_ids = get_list_projects()
    
    if isinstance(project_ids, list) and len(project_ids) > 0:
        print(f"  Estado: {len(project_ids)} PROYECTOS REGISTRADOS")
        
        for pid in project_ids[:3]:  # Solo mostrar los primeros 3
            p = pcm.get_project(pid)
            status = "ACTIVE" if p['updated_at'] else "STALE"
            print(f"    - PID {pid:3} | {p['name']:20} | {status}")
    else:
        print(f"  ERROR: project_ids es de tipo: {type(project_ids)}")
        # Fallback para depuración
        from storage.database import list_projects, get_project
        raw_ids = list_projects()
        print(f"  Raw IDs: {raw_ids}")
    
    # 3. Código fuente
    src_dir = Path("I:/PROYECTOS/SoftwareFactory/PCM/src/pcm")
    
    print("\n[3] CÓDIGO FUENTE")
    print("-" * 40)
    
    py_files = list(src_dir.rglob('*/*.py'))
    if py_files:
        print(f"  Archivos Python encontrados: {len(py_files)}")
        for f in py_files:
            print(f"    - {f.relative_to(src_dir)}")
    else:
        print("  ERROR: No se encontraron archivos de código.")
    
    print("\n[4] RECOMENDACIONES")
    print("-" * 40)
    print("  - Ejecute 'pcm init' para inicializar el sistema si es necesario.")
    print("  - Use 'pcm project add' para registrar nuevos proyectos.")
    print("  - Ejecute 'pcm scan --project ID' después de cada análisis importante.")
    
    return 0


# Función principal
def main(args: List[str] = None) -> int:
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
        
        return cmd_func(args[1:])
    except Exception as e:
        print(f"Error inesperado: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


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
  pcm init
  pcm project add "C:/MiProyecto"
  pcm project list
  pcm project show 1
  pcm scan --project 1
  pcm context --project 1
  pcm doctor

"""
    print(help_text)


if __name__ == '__main__':
    sys.argv[1:] = args if args else sys.argv[1:]
    exit_code = main()
    sys.exit(exit_code)
