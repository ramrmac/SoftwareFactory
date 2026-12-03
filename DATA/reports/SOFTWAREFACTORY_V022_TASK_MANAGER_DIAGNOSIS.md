# Diagnóstico de recuperación de Task Manager

**Proyecto:** SoftwareFactory v0.2.2  
**Fase:** Recuperación de Fase A — Estabilización  
**Modalidad:** Solo lectura; pruebas limitadas a una base SQLite temporal  
**Estado:** `READY_WITH_RESTRICTIONS`

## 1. Resumen ejecutivo

Task Manager tiene un esquema propio y operaciones CRUD parciales, y utiliza `ConnectionPool` de Persistence para obtener conexiones. La ruta relativa predeterminada `DATA/tasks.db` se entrega sin normalización previa a Persistence, por lo que su destino se resuelve desde la raíz del proyecto. Sin embargo, la implementación no ofrece persistencia fiable en rutas de error: varias funciones no cierran conexiones ni revierten transacciones, el constructor oculta errores de esquema y las consultas convierten errores en listas vacías.

La reproducción aislada confirmó que una tarea válida se insertó y se recuperó desde otra instancia, pero también que se acepta un `project_id` inexistente y un estado inválido. Al rechazar una escritura por prioridad inválida, la siguiente escritura en esa base temporal encontró `database is locked`. El módulo expone además un `assign_agent()` que imprime y devuelve `True` para identificadores inexistentes, sin modificar la base. La prueba heredada que llama `manager.assign_agent(...)` apunta a un método de instancia que no existe.

El alcance P1 (conexiones/transacciones, crear, listar y recuperar tareas) puede implementarse sin cambiar Persistence ni Project Manager. La validación referencial de proyectos y agentes no está definida entre las bases separadas; P2 debe quedar condicionada a una decisión sobre las fuentes de verdad y sus rutas. Las incompatibilidades de Dashboard, Circuit Breaker y Validator requieren decisiones o autorizaciones separadas, no cambios automáticos en esos módulos.

`READY_WITH_RESTRICTIONS` significa que existe evidencia para una implementación P1 limitada; **no** significa que Task Manager funcione correctamente ni que la Fase A esté aprobada.

## 2. Identificación Git y alcance

| Dato | Inicio de inspección | Corte final |
|---|---|---|
| Fecha/hora local | 2026-12-02 12:15:36 -06:00 | 2026-12-02 12:32:29 -06:00 |
| Rama | `feature/v022-phase-a-stabilization` | `feature/v022-phase-a-stabilization` |
| HEAD | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` |

Estado inicial (`git status --short --untracked-files=all`):

```text
 M CORE/project_manager/__init__.py
 M CORE/tests/test_project_manager.py
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_DIAGNOSIS.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_IMPLEMENTATION.md
```

Los cambios anteriores son preexistentes y no se atribuyen a este diagnóstico. No había cambios en Task Manager ni en sus pruebas. Este reporte es la única adición de esta tarea. No se modificó código, pruebas, configuración ni bases de datos del repositorio.

Estado final (`git status --short --untracked-files=all`):

```text
 M CORE/project_manager/__init__.py
 M CORE/tests/test_project_manager.py
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_DIAGNOSIS.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_DIAGNOSIS.md
```

Rama, HEAD y hashes de los archivos inspeccionados permanecieron sin cambios. `git diff --check` terminó con código `0`; Git mostró únicamente el aviso existente de conversión LF→CRLF para `CORE/tests/test_project_manager.py`.

### SHA-256

| Archivo inspeccionado | SHA-256 |
|---|---|
| [`CORE/task_manager/__init__.py`](../../CORE/task_manager/__init__.py) | `3124a8ca8b5e6fc797448eac06ac4d4e376eb0a5b5946b56ec772935a6ee296b` |
| [`CORE/tests/test_task_manager.py`](../../CORE/tests/test_task_manager.py) | `4ca6b1c26747bc993b3b1e7f1ca5aef1f0a11733317540c8d7c3c1b3c9f9319b` |
| [`CORE/tests/test_dashboard.py`](../../CORE/tests/test_dashboard.py) | `5b9f9e86d0c2f7b0767df479bceb932ca7a0207e6b5619c0be29fe920e98e858` |
| [`CORE/tests/test_orchestrator.py`](../../CORE/tests/test_orchestrator.py) | `8c2fbbae700a232930bdbccf1f12e8d6888112227572a623c758ca1e4ad420e7` |
| [`CORE/persistence/__init__.py`](../../CORE/persistence/__init__.py) | `fb98deef96e15aaff34149f0af05125068affe4e576d0d918ffaab549ae4165d` |
| [`CORE/project_manager/__init__.py`](../../CORE/project_manager/__init__.py) | `f7a3138f53e7e24834dbf4bf017c7f173991a038ed66125272e5a97735f13dfa` |
| [`CORE/agent_manager/__init__.py`](../../CORE/agent_manager/__init__.py) | `4b50cf2342ac6eb14635e249391dd36a5096a4a2e3bcf2bdb4c5cf0c8a8f3203` |

El único archivo fuente actual dentro de `CORE/task_manager/` es `__init__.py`; también hay bytecode ignorado en `__pycache__`. La prueba específica de Task Manager es `CORE/tests/test_task_manager.py`.

## 3. API pública actual

Las firmas siguientes corresponden al código actual, no a las declaraciones de reportes históricos. Estado observado: `IMPLEMENTED`, `PARTIAL`, `STUB`, `BROKEN` o `UNKNOWN`.

| API | Firma/retorno declarado | Observación y estado |
|---|---|---|
| `TASK_STATES`, `VALIDATION_STATES` | listas de estados | Las constantes existen (10 estados de tarea y 5 de validación). `IMPLEMENTED` como datos; no validan por sí solas las escrituras. |
| `Subtask`, `Task`, `TaskManagerOptions` | dataclasses | Existen; los tipos no se validan en runtime. `TaskManagerOptions.db_path` predetermina `DATA/tasks.db`; `create_db=True`. `IMPLEMENTED` como estructuras. |
| `TaskManager.__init__(options=None)` | sin retorno declarado | Crea esquema sin importar el valor de `create_db`; errores de creación se imprimen y se ocultan. `PARTIAL`. |
| `get_project_id() -> int` | ID de proyecto | Devuelve siempre `None`. `STUB`; además contradice el tipo declarado. |
| `create_task(project_id, title, description=None, priority=5, state="pending") -> Optional[Dict[str, Any]]` | diccionario o `None` | Inserta y hace commit en la ruta válida, pero solo comprueba que `project_id > 0`; no valida proyecto/título/estado y silencia errores como `None`. No cierra ni revierte explícitamente la conexión. `PARTIAL`. |
| `edit_task(task_id, **kwargs) -> bool` | booleano | Actualiza `title`, `description`, `priority` o `state`; no valida estado/prioridad antes del SQL, y oculta errores como `False`. `PARTIAL`. |
| `create_subtask(...) -> Optional[Dict[str, Any]]` | diccionario o `None` | Valida la tarea padre e inserta, pero oculta errores y no cierra conexiones en todos los caminos. `PARTIAL`. |
| `add_dependency(...) -> bool` | booleano | Comprueba que existe `depends_on`, pero no comprueba consistentemente `task_id` ni el tipo declarado. El detector de ciclo no demuestra la detección correcta. `BROKEN` para el contrato de no ciclos. |
| `update_priority(...) -> bool`, `set_criteria(...) -> bool` | booleano | Hay escritura, pero dependen de consultas/errores silenciados y gestión inconsistente del ciclo de conexión. `PARTIAL`. |
| `check_acceptance_criteria_complete(...) -> bool`, `can_mark_as_completed(...) -> bool` | booleano | Implementaciones parciales; en errores retornan `False`, y `can_mark_as_completed` no maneja explícitamente la fila inexistente antes de indexarla. |
| `record_result(...) -> Optional[Dict[str, Any]]` | diccionario o `None` | No persiste `result_details`; asigna `has_results` según `success`, no registra contenido del resultado, y devuelve `None` ante errores. `PARTIAL`. |
| `change_state(task_id, new_state, user_or_agent=None) -> bool` | booleano | Valida `new_state` contra `TASK_STATES` y delega a `edit_task`; no impide completar sin resultado ni aplica transiciones históricas verificadas. `PARTIAL`. |
| `list_all_tasks() -> List[Dict[str, Any]]` | lista de tareas | Consulta y mapea seis columnas, pero devuelve `[]` tanto para lista vacía como para errores. Sin filtros. `PARTIAL`. |
| `get_task_by_id(task_id) -> Optional[Dict[str, Any]]` | diccionario o `None` | Busca recorriendo el resultado completo de `list_all_tasks`; un error de consulta puede parecer “no existe”. `PARTIAL`. |
| `get_subtasks(task_id) -> List[Dict[str, Any]]` | lista | El `SELECT` usa `t.title` como `title` devuelto y no selecciona `s.title`; puede exponer el título padre en vez del título de la subtarea. `BROKEN` para ese campo. |
| `create_task_v0_2(...) -> Optional[Dict[str, Any]]` | firma histórica compatible | El wrapper existe y, según el código, retorna solo `{"id", "title"}`; su ruta predeterminada no permite aislarlo sin sustituir el constructor. Firma estática `IMPLEMENTED`; persistencia del wrapper no verificada en esta auditoría. |
| `list_tasks_v0_2() -> List[Dict[str, Any]]` | lista completa | Delega a `TaskManager.list_all_tasks()`; no acepta filtros. `PARTIAL`. |
| `assign_agent(task_id, agent_id) -> bool` | booleano | Función de módulo que imprime y devuelve `True`, sin consultar ni actualizar SQLite. `STUB` y resultado engañoso. No existe `TaskManager.assign_agent`. |

La mayoría de las operaciones abren conexiones con `ConnectionPool(self.db_path)`. La gestión de cierre está ausente o solo cubre la ruta exitosa; los `except Exception` suelen imprimir y convertir el error a `None`, `False` o `[]`. No se observó un `conn.rollback()` en el módulo. Hay commits explícitos en varias escrituras, pero los errores previos al commit no tienen un rollback/cierre garantizado.

## 4. Persistencia y esquema

### Integración y rutas

- `TaskManagerOptions` predetermina `DATA/tasks.db`; el constructor mantiene esa ruta y la pasa a `ConnectionPool`. No ejecuta `Path(db_path).resolve()` primero.
- Persistence P1.2 resuelve rutas relativas desde la raíz del repositorio y acepta rutas de archivo. La integración usa `get_connection()`, pero Task Manager crea su esquema directamente y no llama a `ConnectionPool.create_schema()`.
- La raíz de Persistence es la raíz del repositorio; por tanto, el default se dirige a `<raíz>/DATA/tasks.db`, no depende del CWD. Esta conclusión se verifica por el código, no por una prueba de CWD independiente en este diagnóstico.
- `DATA/tasks.db` no existía al inicio ni al cierre. No se abrió ni modificó ninguna base real. La prueba funcional temporal recibió una ruta absoluta temporal.

### Esquema declarado actualmente

`_create_schema_if_needed()` declara cinco tablas y no índices:

| Tabla | Campos/relaciones principales |
|---|---|
| `tasks` | `id` PK; `project_id INTEGER NOT NULL`; `title NOT NULL`; `description`; `priority` con `CHECK 1..10`; `state`; `creator_id`; `assigned_agent_id`; fechas; `is_complete`; `has_results`; `validation_state` con CHECK de cinco valores; `requires_human_approval` con CHECK 0/1. No tiene FK a proyectos o agentes ni CHECK para `state`. |
| `subtasks` | `id` PK; `task_id REFERENCES tasks(id)`; título/descrición/prioridad/estado/status/fechas/resultado/validation_type. |
| `task_dependencies` | `id` PK; `task_id REFERENCES tasks(id)`; `dependency_type`; `depends_on` con CHECK `> 0`, pero sin FK declarada para `depends_on` ni CHECK para `dependency_type`. |
| `task_criteria` | `id` PK; `task_id REFERENCES tasks(id)`; descripción; prioridad con CHECK 1..5; estado; `verified_by`. |
| `task_history` | `id` PK; `task_id REFERENCES tasks(id)`; timestamp; acción; descripción/cambio de estado/usuario-agente. |

El esquema no contiene tablas `projects` o `agents`. Las declaraciones `REFERENCES` tampoco se refuerzan explícitamente con `PRAGMA foreign_keys=ON` en las conexiones de Persistence. La inicialización ejecuta varios `CREATE TABLE IF NOT EXISTS`, hace un commit al final, pero no abre una transacción explícita ni revierte/cierra en el bloque de error; el constructor sigue ejecutándose si el esquema falla.

Persistence declara `projects`, `files`, `analysis`, `changes`, `metrics` y sus índices, pero no las tablas de tareas. Project Manager usa la persistencia de proyectos por separado; Agent Manager predetermina `DATA/agents.db`. No existe una FK entre esas bases y `DATA/tasks.db`.

### Comparación documental e histórica

El reporte histórico [`TASK_MANAGER_REPORT.md`](./TASK_MANAGER_REPORT.md) documenta estas mismas cinco tablas, pero su esquema de `tasks` enumera 14 campos; el código actual incluye además `validation_state` y `requires_human_approval`. Ese reporte describe `subtasks`, `task_dependencies`, `task_criteria` y `task_history`, pero no constituye evidencia de una base real.

El historial Git verificado muestra que el commit `037a4c4` incorporó Task Manager, wrappers y un `TaskManager.assign_agent` de instancia. En ese commit la asignación comprobaba que existía la tarea, actualizaba `assigned_agent_id`, hacía commit y registraba historial; no comprobaba la existencia del agente y tampoco cerraba todas las conexiones. En `712afbd^` no se encontraron los wrappers ni `assign_agent`. En `51cc9eb` los wrappers estaban de vuelta, pero `assign_agent` era ya una función de módulo que solo imprimía y devolvía `True`; el método de instancia había desaparecido. El retorno histórico de `create_task_v0_2` era un diccionario con `id` y `title`; la firma actual conserva los parámetros y el mismo conjunto mínimo de claves. `list_tasks_v0_2()` delegaba y sigue delegando en el listado completo.

No se pudo contrastar el esquema con una base histórica de tareas: el archivo de base de datos no existe en el estado auditado. No se deben crear datos ni migrar para resolver esta ausencia.

## 5. Funcionalidades críticas y reproducciones aisladas

La suite no se ejecutó porque sus pruebas instancian `TaskManager()` sin ruta aislada y el constructor crea el esquema en el default `DATA/tasks.db`, que no existía. Ejecutarla habría creado o alterado una base real del proyecto. Se hizo solo `pytest --collect-only` (17 pruebas recolectadas), sin ejecutar sus cuerpos.

Se ejecutó una reproducción con un SQLite absoluto bajo `I:\PROYECTOS\sf_task_audit_aizav8o2\isolated-tasks.sqlite`, fuera del repositorio:

| Escenario | Resultado observado | Estado |
|---|---|---|
| Inicializar esquema con `TaskManagerOptions(create_db=False)` | El constructor igualmente creó las cinco tablas e imprimió “Schema de tareas creado”. | `FAIL` respecto al significado esperado de `create_db=False`; evidencia directa. |
| Crear tarea válida y recuperar desde otra instancia | Inserción, commit y `get_task_by_id` en una segunda instancia superaron las aserciones antes de que el script terminara. | `PASS` para persistencia básica de este caso; no demuestra cierre de conexiones. |
| Crear tarea con `project_id=999` inexistente | La función devolvió una tarea; no existe validación referencial en el esquema ni en el método. | `FAIL` para rechazo de referencias inexistentes. |
| Crear tarea con estado `not-a-state` | La función devolvió una tarea; la columna `state` no tiene CHECK y `create_task` no valida el estado. | `FAIL`. |
| Prioridad 15 | SQLite rechazó la fila por `CHECK`; el método convirtió la excepción en `None`. | `PASS` para rechazo del valor; `FAIL` de higiene transaccional en la secuencia siguiente. |
| Escritura posterior a la prioridad inválida | El siguiente intento informó `database is locked`; el wrapper probado después también falló con el mismo error. | `FAIL`; consistente con conexión/transacción no cerrada o revertida. |
| Rollback y propagación del error controlado | La secuencia se interrumpió por el bloqueo; no se pudo afirmar una reversión limpia ni propagación al consumidor. | `NOT_RUN` / `INCONCLUSIVE`. |
| Consultar un ID inexistente | No se ejecutó como escenario independiente. | `NOT_RUN`. |
| Asignación válida/inválida y persistencia de `assigned_agent_id` | El flujo SQLite de asignación no se probó; se verificó aparte que la función de módulo acepta IDs inexistentes. | `FAIL` para el stub; escritura persistente `NOT_RUN`. |
| Actualizar estado y verificar tras reconexión | No ejecutado de forma aislada. El código de `change_state` sí valida contra `TASK_STATES` antes de editar. | `NOT_RUN`. |

El script falló durante la secuencia y el borrado automático de su `TemporaryDirectory` también falló en Windows (`PermissionError`, WinError 32) porque el archivo SQLite seguía en uso. El directorio `I:\PROYECTOS\sf_task_audit_aizav8o2` permanece fuera del repositorio. No se inspeccionó su contenido ni se eliminó, conforme a la restricción de no limpiar. Esta incidencia limita la prueba de rollback; no afecta ninguna base real.

Una verificación independiente sin base de datos ejecutó `assign_agent(999999, 999999)`: imprimió “Asignando tarea…” y devolvió `True`; además, `hasattr(TaskManager, "assign_agent")` devolvió `False`.

## 6. Auditoría de pruebas existentes

`CORE/tests/test_task_manager.py` contiene 17 pruebas. Todas las que crean `TaskManager()` usan la base predeterminada; no hay fixture temporal ni aislamiento de base. Hallazgos estáticos:

- `test_invalid_state` espera que `create_task` rechace estados inválidos, pero el código los inserta.
- `test_assign_agent_regla_8_no_execute` llama `manager.assign_agent`, método inexistente.
- `test_dependencies_no_cycles` y `test_dependencies_types` esperan comportamiento que el detector y el esquema actuales no demuestran (el tipo no tiene CHECK).
- `test_empty_list_tasks` comprueba solo que el retorno sea `list`, no que esté vacío.
- Varias aserciones de la forma `result is not None or result.get(...)` pueden desreferenciar `None` cuando ocurre un fallo.
- Las pruebas mezclan métodos SQLite con afirmaciones débiles; no demuestran cierre/reapertura, rollback ni ausencia de escritura en la base real.

Resultado de ejecución segura:

```text
python -B -m pytest --collect-only CORE/tests/test_task_manager.py -q -p no:cacheprovider
17 tests collected in 0.03s
```

La suite completa es `NOT_RUN` por el riesgo concreto de crear/escribir `DATA/tasks.db`. No se cambiaron pruebas para hacerlas pasar.

## 7. Mapa de dependencias y compatibilidad

| Consumidor | API utilizada | Compatibilidad observada |
|---|---|---|
| [`CORE/dashboard/__init__.py`](../../CORE/dashboard/__init__.py#L52) | `TaskManager().list_tasks(filter_projects=[None])` | `BROKEN`: `TaskManager` no tiene `list_tasks` ni filtros. La excepción se captura y el Dashboard no recibe tareas. |
| [`CORE/circuit_breaker/__init__.py`](../../CORE/circuit_breaker/__init__.py#L105) | `TaskManager(db_path="DATA/tasks.db")`, luego `_record_history(...)` | `BROKEN`: el constructor actual acepta `options=None`, no keyword `db_path`; además se consume un método privado. Hay otra construcción incompatible cerca de la línea 498. |
| [`CORE/validator/__init__.py`](../../CORE/validator/__init__.py#L701) | `create_task_v0_2(...)` en `create_task_with_validation` | `BROKEN`: el nombre se llama sin importación visible; el import local es solo `TaskManager`. |
| [`CORE/orchestrator/__init__.py`](../../CORE/orchestrator/__init__.py#L84) | Importa `TaskManager`, construye `TaskManager()` | Solo construcción; no se encontró llamada a operaciones de tareas en este archivo. La inicialización toca la DB predeterminada. |
| [`CORE/tests/test_task_manager.py`](../../CORE/tests/test_task_manager.py#L250) | wrappers y `manager.assign_agent(...)` | `BROKEN` para asignación de instancia; sin aislamiento de DB. |
| Project Manager, Agent Manager, Execution Gateway, CLI/scripts | Búsqueda de referencias Python | No se encontraron llamadas directas a Task Manager en esos módulos. Las pruebas específicas de Dashboard y Orchestrator tampoco mencionan `TaskManager`. |

Task Manager importa directamente solo `ConnectionPool`; no se encontró una dependencia circular directa dentro de su módulo. La asignación de agentes requeriría consultar la fuente de agentes, pero Agent Manager mantiene otra base y una resolución de ruta propia; no se asumió que su API sea una integración segura ya autorizada.

## 8. Causas raíz y prioridad

| Prioridad | Causa | Efecto observable y evidencia |
|---|---|---|
| `P1` | Gestión incompleta del ciclo SQLite y errores convertidos en valores ordinarios | Falta cierre/rollback garantizado; tras un INSERT rechazado la siguiente escritura en la base temporal informó `database is locked`. Los errores de listado pueden parecer una lista vacía. |
| `P1` | `get_project_id()` es un stub y `create_task()` solo valida que el ID sea positivo | No se obtiene un ID de proyecto real; un ID inexistente (`999`) se insertó en la prueba aislada. |
| `P1` | `assign_agent()` actual es un stub de módulo, no el método histórico | Retorna `True` incluso para IDs inexistentes y no persiste `assigned_agent_id`; la forma de instancia esperada por pruebas ya no existe. |
| `P1` | Inicialización de esquema atrapa errores y no controla `create_db=False` | El consumidor puede continuar con esquema parcial/inexistente; la opción falsa igualmente creó las tablas en la reproducción. |
| `P2` | Estado sin constraint/validación en `create_task` y `edit_task` | Estado desconocido fue aceptado y persistido en SQLite temporal. |
| `P2` | Relaciones de proyecto/agente no están definidas en el esquema Task Manager | No hay FK ni conexión validada con las bases de proyectos/agentes; las referencias pueden ser huérfanas. La autoridad de esas relaciones requiere decisión. |
| `P2` | Dependencias no validan tipo ni el origen de todas las referencias; detección de ciclo no está demostrada | Pruebas declaran blocking/sequential/optional y no ciclos, pero la estructura actual no impone esos tipos y el algoritmo comprueba la dirección equivocada para el nuevo borde. |
| `P2` | Contratos de consumidores divergentes | Dashboard espera `list_tasks(filter_projects=...)`; Circuit Breaker pasa `db_path=`; Validator llama un wrapper sin importarlo. |
| `P2` | Métodos de resultado/historial incompletos | `record_result` ignora `result_details`; `_record_history` es best-effort y oculta fallos; `change_state` no aplica condición de resultado antes de `completed`. |
| `P3` | Funciones adicionales/documentación incompletas | No hay método de borrado; cancelación solo es un valor de estado. No se recomienda ampliar a nuevas operaciones en la recuperación P1. |

## 9. Propuesta de recuperación mínima

### P1 — Persistencia básica (primera implementación limitada)

- **Archivos candidatos:** `CORE/task_manager/__init__.py` y `CORE/tests/test_task_manager.py`.
- **Cambios:** gestionar cada conexión con cierre garantizado; para escrituras, commit en éxito y rollback antes de devolver/propagar error; evitar que errores SQL se presenten como una consulta vacía o éxito. Mantener el default y pasar la ruta a `ConnectionPool` sin resolverla desde CWD. Hacer que la inicialización sea coherente con `create_db` y no oculte una inicialización incompleta.
- **Alcance de crear/listar:** conservar las firmas y los campos de retorno existentes; validar los campos locales que ya tienen contrato (`project_id > 0`, título requerido, prioridad 1..10 y estados `TASK_STATES`). No afirmar que un ID de proyecto existe hasta decidir cómo consultar la base autoritativa.
- **Prohibido:** modificar Persistence, Project Manager, esquemas existentes mediante migración, consolidar bases o agregar tablas de relación no autorizadas.
- **Aceptación/pruebas:** usar una ruta SQLite temporal. Probar esquema nuevo, inserción, commit, consulta, instancia/conexión reabierta, lista vacía, rechazo de valores inválidos, rollback ante SQL controlado, cierre en todos los caminos y eliminación automática del temporal en Windows. Las pruebas de wrappers deben sustituir el constructor por una instancia configurada a temporal, sin invocar el default real.
- **Riesgos:** cambios de retorno podrían romper consumidores; conservar `Optional[Dict]` y `List[Dict]` mientras se separa claramente error de resultado vacío. El comportamiento de `create_db=False` debe quedar probado antes de cambiarlo.

### P2 — Asignación de agentes (separada)

- **Archivos candidatos iniciales:** `CORE/task_manager/__init__.py` y pruebas nuevas/relacionadas en `CORE/tests/test_task_manager.py`.
- **Contrato histórico:** recuperar la API de instancia `TaskManager.assign_agent(task_id, agent_id) -> bool` y mantener, si se autoriza, el wrapper de módulo actual para compatibilidad. La versión histórica actualizaba `assigned_agent_id` y escribía historial, pero solo comprobaba existencia de la tarea; no prueba un contrato histórico de validación del agente.
- **Decisión bloqueante:** identificar la fuente autoritativa y ruta del agente. Agent Manager usa `DATA/agents.db` separado; el Task Manager no contiene tabla `agents`, y su API actual no garantiza acceso de solo lectura cuando la base falta. No añadir cambios a Agent Manager ni a otra base sin autorización expresa.
- **Aceptación:** tarea/agente válidos producen asignación persistida y visible tras reconexión; tarea/agente inexistentes no devuelven éxito; errores SQL no dejan locks; nunca se ejecuta el agente.

### P3 — Compatibilidad e integración (aprobación por consumidor)

- Conservar firmas/retornos históricos de `create_task_v0_2` y `list_tasks_v0_2`; acordar explícitamente si se requieren filtros antes de agregar `list_tasks`.
- Tratar Dashboard, Circuit Breaker y Validator en cambios separados: sus llamadas actuales no coinciden con la API disponible, y corregirlos está fuera de este diagnóstico y del alcance de P1.
- No crear nuevas transiciones, borrar tareas ni modificar Orchestrator/Validator/Agent Manager/Project Manager/Persistence durante P1.

## 10. Criterios de aceptación consolidados

1. Todos los escenarios funcionales corren solo con SQLite temporal fuera del repositorio; no se crea ni abre `DATA/tasks.db`, `DATA/agents.db` ni `DATA/softwarefactory.db` en pruebas.
2. Tarea válida se persiste, lista y recupera tras crear una nueva instancia/conexión.
3. Las consultas devuelven `[]` solo cuando no hay filas; los errores son identificables y no quedan conexiones bloqueadas.
4. Los valores inválidos definidos por contrato se rechazan sin filas parciales.
5. Commit y rollback se comprueban con lecturas independientes y cierre de conexión.
6. La asignación solo se declara exitosa si su relación está escrita y se puede leer tras reconectar; la prueba cubre ambas referencias inexistentes.
7. El contrato de `create_task_v0_2`/`list_tasks_v0_2` conserva firma y forma de retorno autorizadas.
8. Los tests no usan mocks como prueba de persistencia y aíslan cada caso con una base temporal eliminable en Windows.
9. No se modifica Persistence ni Project Manager; cualquier cambio de otros consumidores requiere aprobación propia.

## 11. Limitaciones, riesgos y estado

- La suite completa de Task Manager no se ejecutó para evitar crear/escribir `DATA/tasks.db`; solo se recolectaron sus 17 pruebas.
- La reproducción temporal terminó antes de cubrir rollback y asignación persistida; causó un bloqueo SQLite y la limpieza automática falló. El directorio temporal identificado se dejó intacto por la restricción de no borrar.
- No existe `DATA/tasks.db` para comparar el esquema real o histórico.
- No se ejecutó Linux; la evidencia funcional temporal procede de Windows.
- El SHA-256 de Persistence se mantuvo en el valor auditado; no se modificó ese módulo.
- No se hicieron commits, migraciones ni cambios de rama.

**Estado final: `READY_WITH_RESTRICTIONS`.** PI puede implementar únicamente P1 con pruebas aisladas y conservar el esquema/API existentes. Antes de P2 se requiere decisión del responsable del proyecto sobre cómo validar referencias de proyectos y agentes; Dashboard, Circuit Breaker y Validator requieren autorización separada. Esta especificación no autoriza la implementación ni declara recuperada la Fase A.
