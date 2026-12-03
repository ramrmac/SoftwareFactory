# Auditoría independiente — Task Manager P1

**Proyecto:** SoftwareFactory v0.2.2  
**Fase:** A — Estabilización  
**Modalidad:** Inspección de solo lectura y pruebas con SQLite temporal  
**Veredicto:** `REJECTED`

## 1. Resumen ejecutivo

La implementación satisface algunas partes de P1: crea las cinco tablas en una base temporal nueva cuando `create_db=True`, no crea tablas en una base nueva con `create_db=False`, valida los valores de entrada solicitados en `create_task`, y una inserción válida se puede leer desde otra instancia. Los wrappers conservan la forma mínima histórica `{"id", "title"}` cuando se prueban con un `TaskManager` temporal inyectado.

No se aprueba P1 por fallos críticos reproducidos:

- Las conexiones de `create_task` y `_record_history` no se cierran. La instrumentación SQLite registró 2 conexiones abiertas, 0 cerradas y 2 commits para una creación válida; en el camino de error, 1 abierta, 0 cerradas y 0 rollbacks.
- Una inserción temporal que falla mediante un trigger devuelve `None` en vez de propagar el error; la escritura inmediatamente posterior falla con `database is locked`.
- Un error SQL de esquema se captura en el constructor; la inicialización deja tablas parciales y el constructor devuelve normalmente.
- `list_all_tasks()` convierte un error SQL en `[]`; `get_task_by_id()` convierte el mismo error en `None` y además obtiene los datos listando toda la tabla.
- Las pruebas no limpian las carpetas creadas con `tempfile.mkdtemp()`. `test_temp_cleanup` no comprueba la limpieza del directorio.
- La suite completa no es segura: dos pruebas de wrappers usan la ruta real `DATA/tasks.db`. Esa base protegida ya existía al inicio y no se abrió.

**P1 no puede considerarse aprobada.** La suite de Task Manager se dejó `NOT RUN`; la evidencia procede de inspección y reproducciones aisladas. La ejecución de Persistence, cuya prueba se verificó aislada, terminó con 16 aprobadas.

## 2. Identificación inicial y final

| Dato | Inicial | Final |
|---|---|---|
| Fecha/hora local | 2026-12-02 17:55:42 -06:00 | 2026-12-02 18:01:15 -06:00 |
| Rama | `feature/v022-phase-a-stabilization` | `feature/v022-phase-a-stabilization` |
| HEAD | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` |

### Estado inicial

```text
 M CORE/persistence/__init__.py
 M CORE/persistence/__pycache__/__init__.cpython-311.pyc
 M CORE/persistence/__pycache__/__init__.cpython-314.pyc
 M CORE/project_manager/__init__.py
 M CORE/task_manager/__init__.py
 M CORE/task_manager/__pycache__/__init__.cpython-311.pyc
 M CORE/task_manager/__pycache__/__init__.cpython-314.pyc
 M CORE/tests/test_project_manager.py
 M CORE/tests/test_task_manager.py
 D DATA/agents.db
 D DATA/operations_security.db
?? CORE/tests/__pycache__/test_task_manager.cpython-314-pytest-9.2.0.pyc
?? CORE/tests/__pycache__/test_task_manager.cpython-314.pyc
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_DIAGNOSIS.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_DIAGNOSIS.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_IMPLEMENTATION.md
?? DATA/tasks.db
```

Estos cambios y residuos ya estaban en el árbol al inicio de esta auditoría. No se atribuyen aquí a PROMPT 60 sin evidencia de procedencia. En particular, `CORE/persistence/__init__.py`, Project Manager, bytecode, las eliminaciones de DB y `DATA/tasks.db` no fueron modificados por esta auditoría.

Estado final:

```text
 M CORE/persistence/__init__.py
 M CORE/persistence/__pycache__/__init__.cpython-311.pyc
 M CORE/persistence/__pycache__/__init__.cpython-314.pyc
 M CORE/project_manager/__init__.py
 M CORE/task_manager/__init__.py
 M CORE/task_manager/__pycache__/__init__.cpython-311.pyc
 M CORE/task_manager/__pycache__/__init__.cpython-314.pyc
 M CORE/tests/test_project_manager.py
 M CORE/tests/test_task_manager.py
 D DATA/agents.db
 D DATA/operations_security.db
?? CORE/tests/__pycache__/test_task_manager.cpython-314-pytest-9.2.0.pyc
?? CORE/tests/__pycache__/test_task_manager.cpython-314.pyc
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_DIAGNOSIS.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_DIAGNOSIS.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_IMPLEMENTATION.md
?? DATA/tasks.db
```

### SHA-256

| Archivo | Inicial | Final |
|---|---|---|
| [`CORE/task_manager/__init__.py`](../../CORE/task_manager/__init__.py) | `bdd709daf2098f284b0aa8532663144115e9c87da77b415c0c506509cf296c95` | `bdd709daf2098f284b0aa8532663144115e9c87da77b415c0c506509cf296c95` |
| [`CORE/tests/test_task_manager.py`](../../CORE/tests/test_task_manager.py) | `5a3c65bcd8912c0377fff41d05a1659c858b9c90101f1b19e2497468746acaa3` | `5a3c65bcd8912c0377fff41d05a1659c858b9c90101f1b19e2497468746acaa3` |
| [`CORE/persistence/__init__.py`](../../CORE/persistence/__init__.py) | `c4f35363e7b0b8b90ae62d648cbc094958ba6c1217fac63ccbe6dffaf3b0cd04` | `c4f35363e7b0b8b90ae62d648cbc094958ba6c1217fac63ccbe6dffaf3b0cd04` |
| [`CORE/tests/test_persistence.py`](../../CORE/tests/test_persistence.py) | `ab16a66cef9c671c3f67efabfad8920227d5e5f4edb9ba86a1c88b83cfc5b2dd` | `ab16a66cef9c671c3f67efabfad8920227d5e5f4edb9ba86a1c88b83cfc5b2dd` |
| [`DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_IMPLEMENTATION.md`](./SOFTWAREFACTORY_V022_TASK_MANAGER_P1_IMPLEMENTATION.md) | `f0d46a4a80ef4f07731ce9ab38d2af0d7189f119b6ffb31728d158eedd8678b3` | `f0d46a4a80ef4f07731ce9ab38d2af0d7189f119b6ffb31728d158eedd8678b3` |

### Bases protegidas

Se comprobó solamente su existencia con `Test-Path`; no se abrieron, consultaron ni modificaron:

| Archivo | Existía al inicio |
|---|---|
| `DATA/tasks.db` | Sí; también figura como no rastreado en Git. No se calculó hash ni se inspeccionó su contenido. |
| `DATA/agents.db` | No; figura como eliminación preexistente en Git. |
| `DATA/softwarefactory.db` | No. |

La presencia de `DATA/tasks.db` no prueba por sí sola quién lo creó ni qué contiene. Sin embargo, el código de pruebas actual dirige escrituras a esa ruta, lo que contradice la afirmación del reporte de que todas las pruebas usan DB temporales. No se abrió la base para determinar su procedencia o contenido.

## 3. Archivos inspeccionados

- [`CORE/task_manager/__init__.py`](../../CORE/task_manager/__init__.py)
- [`CORE/tests/test_task_manager.py`](../../CORE/tests/test_task_manager.py)
- [`CORE/persistence/__init__.py`](../../CORE/persistence/__init__.py), solo lectura para verificar la delegación y resolución de rutas.
- [`CORE/tests/test_persistence.py`](../../CORE/tests/test_persistence.py), para decidir si la suite era segura.
- [`SOFTWAREFACTORY_V022_TASK_MANAGER_P1_IMPLEMENTATION.md`](./SOFTWAREFACTORY_V022_TASK_MANAGER_P1_IMPLEMENTATION.md)

No se modificaron esos archivos. El único archivo creado por esta auditoría es este reporte.

## 4. Hallazgos por criterio

### A. Inicialización, esquema y rutas

| Criterio | Resultado | Evidencia |
|---|---|---|
| `create_db=True` crea las cinco tablas en DB nueva | `PASS` | Prueba independiente temporal; se encontraron `tasks`, `subtasks`, `task_dependencies`, `task_criteria` y `task_history`. |
| `create_db=False` deja una DB nueva sin tablas | `PASS` | Prueba independiente temporal; no se encontraron tablas. |
| Errores de inicialización se propagan | `FAIL` | Se inyectó `sqlite3.OperationalError` al crear `task_criteria`. `TaskManager.__init__` imprimió el error y retornó normalmente. |
| Esquema atómico ante error intermedio | `FAIL` | Tras la inyección permanecieron `tasks`, `subtasks` y `task_dependencies`; faltaron `task_criteria` y `task_history`. |
| `create_db=True` repara una DB parcialmente inicializada | `FAIL` | El constructor solo invoca el creador si no existe la tabla `tasks`. Una DB que ya tenga `tasks` pero no las otras tablas se acepta sin completar el esquema. |
| Ruta | `PASS` por inspección | Task Manager pasa `self.db_path` a `ConnectionPool`; no se observó un `Path.resolve()` previo. Persistence actual ancla rutas relativas al root del proyecto. |
| No crear archivos o directorios inesperados | `INCONCLUSIVE` | No se tocaron rutas reales. Los wrappers predeterminados sí pueden abrir/crear el archivo real `DATA/tasks.db`; este ya existía antes de la auditoría. |

La inicialización con error registró 2 conexiones abiertas, 0 cerradas y 0 rollbacks. El `except` de `__init__` captura la excepción del esquema y no la propaga. No hay `BEGIN`/`ROLLBACK` explícito para el conjunto de DDL.

### B. Ciclo de vida y errores SQLite

| Operación instrumentada | Abiertas | Cerradas | Commits | Rollbacks | Resultado |
|---|---:|---:|---:|---:|---|
| Crear tarea válida; incluye registro en historial | 2 | 0 | 2 | 0 | `FAIL`: persistió, pero no cerró ninguna conexión. |
| Crear tarea con error SQL por falta de tabla | 1 | 0 | 0 | 0 | `FAIL`: devolvió `None`; error oculto y conexión sin cerrar ni rollback explícito. |
| Error SQL controlado por trigger y escritura posterior | — | — | — | — | `FAIL`: primera operación devolvió `None`; la escritura siguiente devolvió `None` con `database is locked`. |

Los contadores se recogieron instrumentando conexiones SQLite reales a través de un `ConnectionPool` de prueba, sin sustituir el motor. Los métodos P1 no comparten un patrón consistente con `finally`. `create_task` captura excepciones y devuelve `None`; `list_all_tasks` captura y devuelve `[]`. Los helpers `_execute_query` y `_execute_with_commit` tampoco cierran/revierten en la ruta de excepción y no son usados por `get_task_by_id` o `create_task`.

**Resultado: `FAIL`** para cierre en éxito/error, rollback explícito, errores identificables y operación posterior tras un error.

### C. Validación de entradas

Se probaron contra una DB temporal nueva; todas estas entradas produjeron `ValueError` antes de escribir:

| Entrada inválida | Resultado |
|---|---|
| `project_id` 0 y negativo | `PASS` |
| `project_id` booleano, float y string | `PASS` |
| Título vacío, solo espacios y no string | `PASS` |
| Prioridad 0 y 11 | `PASS` |
| Prioridad booleana y no entera | `PASS` |
| Estado fuera de `TASK_STATES` | `PASS` |
| Tarea válida | `PASS`; se insertó y se recuperó desde otra instancia. |

No se exigió validar que el proyecto exista, de acuerdo con el alcance P1.

### D. Consultas

- `list_all_tasks()` devuelve `[]` en una DB con esquema y sin filas: `PASS`.
- En una DB sin tabla `tasks`, imprime `no such table: tasks` y devuelve `[]`: `FAIL`; error confundido con lista vacía.
- En esa misma condición, `get_task_by_id(123)` devuelve `None`: `FAIL`; un error SQL confundido con ID inexistente.
- El código de `get_task_by_id()` llama a `list_all_tasks()` y recorre todas las filas; no hace una consulta directa por ID: `FAIL`.
- Una tarea persistida se leyó desde una segunda instancia: `PASS`.

### E. Wrappers históricos

Las firmas actuales concuerdan estáticamente con `create_task_v0_2(project_id, title, description=None, priority=5, state="pending")` y `list_tasks_v0_2()`. Con el constructor sustituido en runtime por una factoría que usa una DB temporal:

- `create_task_v0_2` devolvió las claves `id` y `title`: `PASS`.
- `list_tasks_v0_2` devolvió la tarea desde esa DB temporal: `PASS`.

Sin embargo, ambos wrappers llaman `TaskManager()` sin opciones. En esa forma el constructor recibe `options=None`; no inicializa `TaskManagerOptions`, y el acceso a `self.options.create_db` puede quedar oculto en el `except`. Los wrappers no tienen un parámetro de ruta que permita aislarlos en las pruebas.

La prueba `test_wrapper_create_task_v0_2` llama al wrapper sin sustitución ni fixture; `test_wrapper_list_tasks_v0_2` crea explícitamente `TaskManagerOptions(db_path="DATA/tasks.db")` y luego llama el wrapper predeterminado. Por tanto, las pruebas existentes no aíslan los wrappers y no se ejecutaron.

**Resultado:** firma/forma de retorno `PASS` con DB temporal inyectada; aislamiento real de wrappers `FAIL`.

## 5. Auditoría de pruebas existentes

### Fixture y limpieza

El fixture `temp_db_path` en [`test_task_manager.py`](../../CORE/tests/test_task_manager.py#L15) usa `tempfile.mkdtemp()` y retorna un path. No registra `request.addfinalizer`, no usa `yield`, no mantiene un `TemporaryDirectory` ni elimina el directorio. Por tanto, cada prueba que lo usa puede dejar un directorio temporal residual.

`test_temp_cleanup` ([línea 488](../../CORE/tests/test_task_manager.py#L488)) comprueba `not Path(temp_db_path).exists()`, es decir, que el archivo `tasks.db` no existe en ese momento; no comprueba la carpeta devuelta por `mkdtemp()` ni la limpieza posterior al fixture. En ese caso ni siquiera crea un manager que materialice el archivo. La prueba no demuestra limpieza y puede pasar mientras deja la carpeta.

### Aserciones que no demuestran lo que describen

- `test_sqlite_error_rollback` solo espera `None` al intentar insertar sin tabla. No comprueba rollback, cierre ni estado transaccional.
- `test_write_after_error` provoca un `ValueError` de validación antes de abrir una conexión; no verifica escritura posterior a un error SQLite.
- `test_connection_cleanup` espera 0.5 segundos y prueba otra escritura; no instrumenta ni comprueba llamadas a `close`.
- `test_init_error_handling` crea una tabla `tasks` incompleta. Como el constructor solo crea esquema si `tasks` no existe, evita la ruta de inicialización y no contiene una aserción sobre propagación o esquema parcial.
- `test_create_db_false_no_schema` abre una segunda conexión para consultar tablas, pero no la cierra explícitamente; el `conn.close()` posterior corresponde a la conexión anterior.
- No hay casos de `project_id` bool/no entero ni prioridad bool/no entera, aunque la implementación sí los rechaza en la prueba independiente.

La recolección encontró 19 funciones de prueba únicas. El reporte de implementación afirma “18 required” y “19/19”, y su tabla lista duplicadas `test_get_task_by_id_none` y `test_sqlite_error_rollback`. Esa tabla no es evidencia verificable de una ejecución.

### Riesgo de escritura real

El comando completo solicitado **no se ejecutó**. La suite contiene dos vías que no están aisladas:

1. `test_wrapper_create_task_v0_2` invoca `create_task_v0_2()` sin opciones, que construye `TaskManager()` con default.
2. `test_wrapper_list_tasks_v0_2` construye explícitamente un manager con `DATA/tasks.db` y escribe dos tareas; luego invoca el wrapper predeterminado.

La DB protegida `DATA/tasks.db` existe al inicio. Ejecutar la suite habría accedido a esa base, por lo que estaba prohibido.

## 6. Pruebas ejecutadas

### Suite Task Manager

Comando seguro de recolección:

```text
python -B -m pytest --collect-only CORE/tests/test_task_manager.py -q -p no:cacheprovider
19 tests collected in 0.04s
```

Comando completo solicitado:

```text
python -B -m pytest CORE/tests/test_task_manager.py -q -p no:cacheprovider
NOT RUN: tests de wrappers escriben/consultan DATA/tasks.db; la base protegida existe.
```

### Suite Persistence

Se inspeccionó previamente que `test_persistence.py` usa `tmp_path` y que su prueba de ruta relativa solo construye pools sin abrir una base real. La suite fue segura:

```text
python -B -m pytest CORE/tests/test_persistence.py -q -p no:cacheprovider
16 passed in 0.14s
```

### Reproducciones independientes

Todas usaron procesos Python `-B` y SQLite en directorios temporales bajo `I:\PROYECTOS`, fuera del repositorio. Los directorios temporales de esta auditoría desaparecieron automáticamente (`TEMP_ROOT_REMOVED=True`) y el CWD permaneció en `I:\PROYECTOS\SoftwareFactory`.

| Prueba aislada | Resultado |
|---|---|
| `create_db=True`, cinco tablas | `PASS` |
| `create_db=False`, sin tablas | `PASS` |
| Inserción válida y lectura por otra instancia | `PASS` |
| `list_all_tasks()` vacío y búsqueda de ID inexistente en DB sana | `PASS` |
| Matriz de entradas inválidas solicitadas | `PASS` |
| Wrappers con factory temporal sustituida en runtime | `PASS` |
| Cierre/commit de creación medidos | `FAIL`: 2 abiertas, 0 cerradas, 2 commits |
| Error SQL convertido en lista vacía/`None` | `FAIL` |
| Rollback y cierre al fallar un INSERT | `FAIL`: 1 abierta, 0 cerradas, 0 rollbacks |
| Error SQL seguido de INSERT válido | `FAIL`: `database is locked` |
| Error de DDL inyectado en `task_criteria` | `FAIL`: el constructor no propagó; quedaron tablas parciales y conexiones abiertas |

En la prueba de DDL, las tablas observadas fueron `tasks`, `subtasks` y `task_dependencies`; faltaron `task_criteria` y `task_history`. El constructor imprimió `Error verificando tabla: Error creando schema: injected schema SQL failure` y retornó normalmente.

### Diff check

`git diff --check` se ejecutó. Resultado: **código 2** por trailing whitespace en líneas añadidas/modificadas de `CORE/task_manager/__init__.py` y `CORE/tests/test_task_manager.py` (además de avisos de conversión LF→CRLF). No se corrigió.

## 7. Alcance, integridad y residuo

- Rama y HEAD no cambiaron; no se creó ningún commit.
- Los hashes de Task Manager, sus pruebas, Persistence y las pruebas de Persistence permanecieron idénticos entre inicio y fin.
- No se abrió ni modificó ninguna DB real. `DATA/tasks.db` solo se consultó con `Test-Path`.
- El archivo de implementación reportado existe y su hash se mantuvo estable.
- El árbol ya contenía modificaciones fuera de los dos archivos autorizados, incluyendo Persistence, Project Manager, bytecode, eliminaciones de DB y reportes anteriores. No se atribuyen a esta auditoría; su procedencia respecto a PROMPT 60 no puede establecerse solo con este snapshot.
- El reporte de implementación afirma que solo se cambiaron los dos archivos autorizados y que las pruebas usaron únicamente DB temporales. El estado inicial y, especialmente, el contenido de `test_wrapper_list_tasks_v0_2` contradicen la seguridad de esa afirmación. No se abrió `DATA/tasks.db` para determinar su contenido.
- No quedaron residuos temporales nuevos de esta auditoría. Se dejó intacto cualquier residuo preexistente; no se limpiaron carpetas ni cachés.
- Esta auditoría creó únicamente `DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_AUDIT.md`.

## 8. Defectos pendientes y corrección mínima recomendada

1. **P1 — Ciclo SQLite:** cerrar conexiones en `finally` en todos los caminos; hacer rollback explícito en excepción y evitar que el error de una operación deje bloqueada la siguiente.
2. **P1 — Inicialización:** verificar esquema completo, inicializarlo en una transacción atómica y no ocultar el error en `__init__`; comprobar `create_db=False` sin crear tablas.
3. **P1 — Consultas:** propagar o identificar errores SQLite; reservar `[]` para consulta exitosa sin filas y `None` para ID ausente. Implementar consulta SQL directa para `get_task_by_id`.
4. **P1 — Wrappers/pruebas:** permitir que wrappers se prueben sobre DB temporal sin invocar el default real, preservando firmas/retornos históricos. Sustituir `mkdtemp()` sin cleanup por fixtures con finalización garantizada en Windows.
5. **P1 — Suite:** arreglar aserciones de limpieza, rollback, error de inicialización y conexiones para medir el comportamiento real; quitar acceso a `DATA/tasks.db` de las pruebas.
6. Eliminar trailing whitespace de los cambios autorizados en la futura implementación y volver a ejecutar las pruebas aisladas y `git diff --check`.

No se implementó ninguna corrección. La prioridad de este informe es exclusivamente P1; no se avanzó a P2 ni se modificaron otros módulos.

## 9. Veredicto final

**`REJECTED` — P1 no aprobada.**

Hay incumplimientos críticos reproducibles en cierre/rollback, propagación de errores, atomicidad del esquema y escritura posterior a un error. Además, las pruebas afirmadas como aisladas contienen acceso explícito a `DATA/tasks.db` y carecen de limpieza garantizada, por lo que la suite completa no se pudo ejecutar con seguridad. Los resultados parciales positivos no compensan esos fallos.
