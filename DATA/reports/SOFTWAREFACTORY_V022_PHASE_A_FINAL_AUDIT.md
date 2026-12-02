# Auditoría integral de cierre de Fase A — SoftwareFactory v0.2.2

## Alcance y método

Auditoría de solo lectura de los seis módulos solicitados y de sus consumidores directos. No se modificó código, configuración, bases de datos ni cachés. El único archivo creado es este reporte. Las pruebas que requerían almacenamiento usaron SQLite en memoria o rutas temporales fuera del repositorio. Se usaron `python -B` y `PYTHONDONTWRITEBYTECODE=1`.

Fecha/hora de la captura final previa a crear este reporte: **2026-12-02 00:32:49 -06:00**.

## Estado Git y trazabilidad

| Dato | Inicio de auditoría | Captura final previa al reporte |
|---|---|---|
| Rama | `feature/v022-phase-a-stabilization` | `feature/v022-phase-a-stabilization` |
| HEAD | `28da22f059506c57a655ece82c75cdc9b035ea7a` | `28da22f059506c57a655ece82c75cdc9b035ea7a` |
| `git status --short --branch` | Rama indicada, sin cambios | Rama indicada, sin cambios |
| `git status --porcelain=v1` | Vacío | Vacío |
| Staged / unstaged / untracked | Ninguno | Ninguno |

Comandos de captura: `git branch --show-current`, `git rev-parse HEAD`, `git status --short --branch`, `git status --porcelain=v1`, `git diff --cached --name-status` y `git diff --name-status`. Los seis archivos auditados estaban limpios respecto de HEAD. Los hashes siguientes se calcularon con `Get-FileHash -Algorithm SHA256`:

Después de crear este entregable se repitió la captura: rama y HEAD permanecieron iguales; staged y unstaged siguen vacíos. `git status --short --branch` muestra únicamente `?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A_FINAL_AUDIT.md`, y `git status --porcelain=v1` contiene únicamente ese reporte autorizado.

| Archivo | SHA-256 |
|---|---|
| `CORE/task_manager/__init__.py` | `3124A8CA8B5E6FC797448EAC06AC4D4E376EB0A5B5946B56EC772935A6EE296B` |
| `CORE/validator/__init__.py` | `970F40DC4B48AA445B294251AA4A3AC0EEC1B42AA00293813A21C3F6D8844644` |
| `CORE/dashboard/__init__.py` | `662912F82CA075D0CC1F64E2A4D2D12FA47EDC783A8976F7593177F25211DB4B` |
| `CORE/project_manager/__init__.py` | `9D67BC9E06FA8743FF1E0813219C881D55167B18A42DE33C4FF7521657D5D34A` |
| `CORE/configuration/__init__.py` | `52429AA3FC578F0185F54CF9B49586A4E49941C8774E844AB7ED2C46B31D1E38` |
| `PCM/src/pcm/utils/helpers.py` | `A04EFED08D2BDD04EE736FA5968A4C494C3429DE1A6454FDA52E5F4D5EA23EE5` |

La auditoría no encontró cambios de `.pyc`, `__pycache__`, bases SQLite, `DATA/config.json` ni otros archivos atribuibles a sus pruebas. No se ejecutó una suite que escribiera en datos existentes.

## Resultado técnico por módulo

### 1. Task Manager — **FAIL**

- AST e importación dirigida pasan, pero no demuestran que la persistencia funcione.
- La prueba con ruta SQLite temporal reprodujo `NameError: name 'db_path' is not defined` en `ConnectionPool.get_connection()` de `CORE/persistence`. Por ello, llamadas de persistencia del Task Manager no completan su operación: el probe obtuvo `None` de creación y `[]` al listar, en vez de una creación/consulta verificable.
- `TaskManager.get_project_id()` devuelve `None` aunque declara retorno `int`.
- No existe `TaskManager.assign_agent`. La función global `assign_agent(0, 0)` devolvió `True` sin asignar nada: éxito ficticio y sin validación de IDs.
- `list_tasks_v0_2()` no acepta filtros; el Dashboard lo sustituye por una llamada inexistente a `tm.list_tasks(filter_projects=[None])`. `create_task_v0_2()` existe, pero su funcionamiento queda bloqueado por la persistencia.
- El test existente intenta llamar `manager.assign_agent`, método que no está definido. No se ejecutó la suite completa por sus efectos sobre bases predeterminadas.

**Conclusión:** contratos públicos y persistencia no están estabilizados; asignar agentes puede reportar un éxito falso.

### 2. Validator — **FAIL**

Pruebas con SQLite en memoria y evidencia simulada, sin tocar la base real:

- `_create_schema()` construyó columnas incorrectas (`a`, `v`, `a`) al usar partes de las definiciones como SQL.
- `get_connection()` devolvió `None`; `create_validation()` falló al referirse a `conn` no definido y devolvió `None`.
- `get_validation_status()` falló con `name 'row' is not defined`.
- `validate()` aceptó un hash incorrecto y un `task_id` no relacionado y guardó el estado `validation_passed`.
- `validate_compilation(..., success=False)` devolvió `True`; `validate_file_existence()` también devolvió `True` cuando el generador controlado no produjo evidencia.
- `ValidationState` no se puede ordenar: la comparación intentó indexar una lista con el valor string del estado y lanzó `TypeError`.
- `create_task_with_validation()` lanzó `NameError: create_task_v0_2 is not defined`.

Los cinco valores declarados son `pending_validation`, `validation_running`, `needs_human_review`, `validation_passed` y `validation_failed`; no se encontró una comprobación fiable de transiciones que evite asignar `validation_passed` ante evidencia inválida. No hay un `CORE/tests/test_validator.py` específico. Las declaraciones de éxito no están respaldadas por evidencia válida y los fallos de conexión/estado impiden el flujo normal.

### 3. Dashboard — **FAIL**

- La importación dirigida pasa, pero `_refresh_all_data()` invoca métodos ausentes: `ProjectManager.list_projects()` y `TaskManager.list_tasks()`.
- La ruta de ejecución referencia `os.listdir` sin importar `os`; falla con `NameError`. Después intenta usar `ConnectionPool.get_pool()` y `execute_sql()`, APIs que no existen en la clase inspeccionada.
- Con un estado real `ready`, `render_all()` lanzó `ValueError: 'READY' is not in list`; los estados del Task Manager no coinciden con los que maneja el Dashboard.
- Las pruebas existentes esperan `render_projects`, `render_agents`, `render_tasks` y `render_executions`, métodos no definidos.

Se probaron rutas controladas; no se inició el Dashboard contra bases reales.

### 4. Project Manager — **PASS (sin regresión comprobada; evidencia funcional heredada)**

- El SHA-256 actual coincide exactamente con el aceptado en la auditoría A.1.10: `9D67BC9E06FA8743FF1E0813219C881D55167B18A42DE33C4FF7521657D5D34A`. Al conservarse el mismo archivo aceptado, no se repitió el fixture funcional de inventario.
- La inspección confirma que `_scan_project_for_inventory()` retorna `inventory` después del recorrido y fuera de su ciclo; no contiene `finally: pass`. Las responsabilidades de conexión permanecen en `register_project()`.
- La firma inspeccionada mantiene `ProjectManager(db_path: str = "DATA/softwarefactory.db")`; no se abrió la base real.
- AST e importación dirigida pasan. Esta decisión significa que no se detectó regresión respecto de A.1.10; no es una nueva demostración funcional independiente del escaneo.

### 5. Configuration — **PASS (pruebas aisladas)**

Pruebas con rutas temporales fuera del repositorio pasaron para valores predeterminados, conversión del campo legacy `name` a `app_name`, precedencia de `app_name` cuando ambos existen y serialización/deserialización de ida y vuelta. JSON sin ambos nombres produjo el `KeyError` esperado; ruta inexistente produjo `FileNotFoundError`. No se invocó la escritura predeterminada a `DATA/config.json`.

### 6. PCM Helpers — **FAIL**

- La prueba de `should_exclude()`/`get_files_to_analyze()` confirmó exclusiones para nombres y patrones contemplados, pero `requirements*.txt` está en `EXCLUDE_DIRS` y se trata como nombre literal de componente, no como glob de archivo. `requirements.txt` y `requirements-dev.txt` quedaron incluidos.
- La implementación real de `pcm.scanner.scan` duplica reglas en vez de consumir este helper; su lista `EXCLUDE_FILES` no se aplica. El fixture de escaneo incluyó `Thumbs.db`, `desktop.ini`, `debug.log`, archivos `.tmp`/`.swp`, `requirements.txt` y contenido bajo `node_modules`.
- En Windows el scanner divide la ruta relativa por `/`; con separadores `\` no reconoce `node_modules` como componente y permite el archivo anidado.
- La importación pública `import pcm.scanner` con `PCM/src` como ruta falla con `ModuleNotFoundError: No module named 'scanner'`, debido al import interno `from scanner.scan import ...`. La implementación pudo probarse agregando la ruta interna del paquete, pero eso no corrige el fallo de importación normal.

## Integración entre módulos

- Contratos públicos relevantes: Task Manager expone `create_task_v0_2(project_id, title, ...)` y `list_tasks_v0_2()` sin filtros; el Dashboard espera métodos de lista distintos. Validator declara los cinco estados indicados arriba. Project Manager mantiene el constructor con ruta predeterminada. Configuration normaliza `name`/`app_name` y usa `app_name` como clave canónica. PCM Helpers expone `should_exclude(filepath, root_path)` y `get_files_to_analyze(root_path)`.
- Los seis módulos auditados pasan AST e importación dirigida con bytecode desactivado; no se observó un ciclo que impida importarlos en ese entorno. Esto **no** constituye una prueba de integración funcional.
- La integración sí falla en contratos concretos: Dashboard llama APIs inexistentes de Project Manager/Task Manager; sus estados no coinciden; la capa de persistencia compartida referencia `db_path` inexistente; Validator tampoco logra crear/consultar validaciones y no prueba correctamente la evidencia.
- La API de asignación de agentes declara éxito sin operación real. PCM Helpers y PCM Scanner tienen reglas duplicadas y resultados distintos; además, falla la importación del paquete público del scanner.
- Configuration funciona de forma aislada, pero no compensa ni desbloquea los defectos de los otros componentes.

## Pruebas y alcance no ejecutado

**Ejecutadas:** AST de los seis archivos; importación dirigida con `python -B` y `PYTHONDONTWRITEBYTECODE=1`; pruebas aisladas de Configuration; probes de Task Manager contra ruta temporal; pruebas de Validator con SQLite en memoria y evidencia controlada; rutas controladas del Dashboard; pruebas de PCM Helpers y del scanner sobre fixture temporal; comparación de hash del Project Manager con A.1.10; captura de Git y hashes.

**No ejecutadas:** suite completa de `CORE/tests`, operaciones contra bases de datos o archivos de configuración reales, y pruebas end-to-end sobre módulos integrados. Se omitieron para evitar efectos laterales en datos persistentes. No existe prueba específica de Validator. No se afirma que estas pruebas no ejecutadas hayan pasado.

## Diferencias frente a antecedentes y limitaciones

La única afirmación histórica usada como criterio de regresión es el cierre A.1.10 de Project Manager: el hash actual coincide exactamente. Para los otros cinco módulos, los reportes previos no sustituyen la evidencia del código actual; los defectos descritos arriba se reprodujeron o inspeccionaron en el estado actual. La auditoría no atribuye cambios locales a personas o procesos: el árbol estaba limpio al inicio y los seis archivos coinciden con HEAD.

La cobertura de integración está limitada por la necesidad de no escribir en bases/configuración reales. Aun con esa limitación, los errores reproducibles en almacenamiento temporal, evidencia controlada, fixture PCM y contratos ausentes son suficientes para bloquear el cierre.

## Veredicto

# REJECTED

La Fase A **no está terminada**. Task Manager, Validator, Dashboard y PCM presentan defectos funcionales reproducibles o incompatibilidades de contrato que impiden considerar estabilizados los seis módulos. Project Manager conserva el estado aprobado en A.1.10 y Configuration pasó pruebas aisladas, pero eso no compensa los bloqueos restantes. **No avanzar a Fase B.**
