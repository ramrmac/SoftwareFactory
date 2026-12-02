# Auditoría independiente P1 — Persistence

## 1. Resumen y veredicto

**Resultado general: `REJECTED`.**

La implementación corrigió el `NameError` inmediato en `get_connection()` y la ruta normal de un archivo SQLite absoluto funciona. No cumple, sin embargo, varios criterios obligatorios:

- Rutas relativas se resuelven según el `cwd`, no según una raíz estable del proyecto.
- `ConnectionPool(":memory:")` no usa la base en memoria; en Windows se convierte en un path con `:memory:` y falla al abrirse.
- El constructor crea directorios automáticamente sin una decisión que lo autorice y que concuerde con el contrato de P1.
- El constructor silencia errores SQLite de `create_schema()`.
- La inicialización reescribe la fila de `metrics` en cada instancia y la prueba independiente confirmó pérdida de valores existentes.
- `create_schema()` deja cambios parciales si `executescript()` falla.

No se abrió ni modificó ninguna base existente. Todas las pruebas con escrituras se realizaron en una carpeta nueva bajo `%TEMP%`, que se deja intacta según la instrucción. No se modificó código, no se ejecutó PI y no se avanzó a P2.

## 2. Git y trazabilidad

Captura inicial: **2026-12-02 01:26:33 -06:00**. Captura final: **2026-12-02 01:37:49 -06:00**.

| Dato | Inicio | Fin, después de crear este reporte |
|---|---|---|
| Rama | `feature/v022-phase-a-stabilization` | `feature/v022-phase-a-stabilization` |
| HEAD | `28da22f059506c57a655ece82c75cdc9b035ea7a` | `28da22f059506c57a655ece82c75cdc9b035ea7a` |
| Staged | Ninguno | Ninguno |
| Modificado tracked | `CORE/persistence/__init__.py` | `CORE/persistence/__init__.py` |
| Untracked | Reportes previos, `DATA/test_cwd/db_test.db`, `test.db`, `test_db.db` | Lo anterior más este reporte |

Al inicio, `git status --short --branch` y `git status --porcelain=v1` mostraban:

```text
 M CORE/persistence/__init__.py
?? DATA/reports/P1_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PERSISTENCE_ROOT_CAUSE_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A_FINAL_AUDIT.md
?? DATA/test_cwd/
?? test.db
?? test_db.db
```

`git diff --name-status` muestra solo `M CORE/persistence/__init__.py`; `git diff --cached --name-status` está vacío. El reporte esperado por el prompt, `DATA/reports/SOFTWAREFACTORY_V022_PERSISTENCE_P1_IMPLEMENTATION.md`, **no existe**. Sí existe el archivo alternativo no rastreado `DATA/reports/P1_IMPLEMENTATION.md`. `CORE/tests/test_persistence.py` **no existe**. Los archivos untracked anteriores ya estaban presentes en la captura inicial de esta auditoría; no se abrieron ni se atribuyen a PI o a otro proceso.

### Hashes

- SHA-256 actual de `CORE/persistence/__init__.py`: **`CBAF7BA0BCE1D5DE89EA2D6290EC6239199FA4E5ECDF764065C02C1B42D12BF7`**.
- SHA-256 de `DATA/reports/P1_IMPLEMENTATION.md`: **`6BF784B25F45E84184DA2B98CD4F03D1695E684914355657959BA779557B7DF8`**.
- Archivo de pruebas nuevo: **NOT TESTED / NOT PRESENT**; no hay hash.
- Referencia histórica de Persistence indicada por el prompt: `DC003DFED262F02848B70780AA53D93FDB91423C46EF85E2DB6EF395E1D4325E`.
- El contenido retornado por `git show HEAD:CORE/persistence/__init__.py`, con LF, tiene SHA-256 `4D66CF5908C8D570BBA04B258816DAD46D806582A551CFF4A1702B7E770E58EE`; la misma base normalizada a CRLF coincide con la referencia histórica `DC003...`. El archivo de trabajo actual está en LF y su hash es `CBAF...`. `git diff HEAD -- CORE/persistence/__init__.py` confirma los cambios de contenido; no se infirió autoría a partir de ello.

### Archivos exactos observados en Git

Único archivo tracked modificado: `CORE/persistence/__init__.py`.

Untracked existentes al inicio:

- `DATA/reports/P1_IMPLEMENTATION.md`
- `DATA/reports/SOFTWAREFACTORY_V022_PERSISTENCE_ROOT_CAUSE_AUDIT.md`
- `DATA/reports/SOFTWAREFACTORY_V022_PHASE_A_FINAL_AUDIT.md`
- `DATA/test_cwd/db_test.db`
- `test.db`
- `test_db.db`

No se inspeccionó el contenido de los tres archivos SQLite untracked del repositorio.

`git diff --check -- CORE/persistence/__init__.py` terminó con código **2** e informó trailing whitespace en líneas 14, 20, 23, 48, 50, 57, 70, 79, 96, 99, 103 y 110 del diff de producción. No se corrigió ningún espacio, conforme al modo de solo lectura. Git también advirtió que LF será reemplazado por CRLF la próxima vez que Git toque el archivo; no se cambió su formato.

## 3. Revisión de ConnectionPool

### Constructor y conexión

| Criterio | Resultado | Evidencia |
|---|---|---|
| `ConnectionPool(db_path)` compatible | **PASS** | El constructor mantiene esa forma de llamada. |
| Acepta `str` | **PASS** | Usado en las pruebas funcionales. |
| Acepta `os.PathLike` | **PASS** | `ConnectionPool(Path(...))` abrió una base temporal y `SELECT 1` devolvió `1`. La anotación pública aún dice `str`. |
| Guarda ruta en `self.db_path` | **PASS** | Inspección y probes de resolución. |
| `get_connection()` es método de instancia | **PASS** | No conserva `@classmethod`. |
| Referencias a `db_path` indefinido en `get_connection()` | **PASS** | No se encontró; usa `self.db_path`. |
| Retorna `sqlite3.Connection` raw | **PASS** | La prueba verificó `isinstance(conn, sqlite3.Connection)`. |
| Dos llamadas devuelven conexiones distintas | **PASS** | Dos llamadas devolvieron objetos diferentes. |
| Cerrar una conexión deja operativa la otra | **PASS** | Tras cerrar la primera, la segunda consultó la fila confirmada. |
| Caché global de conexiones | **PASS** | No hay un diccionario de conexiones compartido; `_initialized` es un flag sin conexión asociada. |
| Uso de `Connection.closed` | **PASS** | No está presente. |
| Errores de `get_connection()` visibles | **PASS parcial** | El error de apertura se propaga. No se cumple en el constructor, que captura y silencia `sqlite3.Error` de `create_schema()`. |
| Cierre de la conexión de `create_schema()` | **PASS** | Un wrapper de seguimiento confirmó `close()` al terminar normalmente y al fallar el SQL. |
| Métodos ficticios para Dashboard/Validator | **PASS** | No se añadieron `get_pool()`, `execute_sql()` ni otros métodos ad hoc. |

### Errores ocultos

`__init__()` llama `create_schema()` en un `try` y captura `sqlite3.Error` con `pass`. Con una ruta temporal que era un directorio existente, `sqlite3.connect(directory)` falló, pero el constructor devolvió una instancia como si hubiese inicializado. Una llamada posterior a `get_connection()` sí lanzó `OperationalError: unable to open database file`.

En cambio, invocar directamente `create_schema()` con un script temporal inválido lanzó `OperationalError`, y la conexión se cerró. La prueba dejó `partial_before_error` en la base temporal: `executescript()` ejecutó el primer `CREATE TABLE` antes de fallar en la siguiente sentencia. No hay `rollback()` explícito y la operación no es atómica.

## 4. Auditoría crítica de rutas

El código establece `core_dir = Path.cwd() / 'CORE'` en ejecución no congelada. Esto no encuentra la raíz del proyecto desde cualquier directorio. La ruta relativa solicitada `DATA/test.db` no está bajo `cwd/CORE`, por lo que cae al `except ValueError` y se normaliza contra el `cwd` actual.

| Caso solicitado | Resultado | Evidencia |
|---|---|---|
| Construcción desde raíz del repositorio, `DATA/test.db` | **FAIL de determinismo** | Se resolvió como `I:\PROYECTOS\SoftwareFactory\DATA\test.db`. Se sustituyó `create_schema()` temporalmente por no-op para no escribir en el repo. |
| Construcción desde otro `cwd`, mismo `DATA/test.db` | **FAIL** | Se resolvió bajo `...\%TEMP%\...\alternate working directory\DATA\test.db`; no coincide con la ruta anterior. El constructor creó solo el directorio temporal `DATA`. |
| Ruta relativa determinista | **FAIL** | `RELATIVE_DESTINATION_STABLE=False`. |
| Ruta absoluta | **PASS** | Se conservó su destino absoluto externo. |
| Ruta con espacios | **PASS** | SQLite abrió una base temporal con espacios en el nombre y en el directorio. |
| Ruta externa al proyecto | **PASS** | Las rutas absolutas bajo `%TEMP%` funcionaron. |
| Objeto `Path` / `os.PathLike` | **PASS** | Construcción y conexión real de prueba pasaron. |
| `:memory:` | **FAIL** | La ruta se convirtió en `...\memory working directory\:memory:`; `str(self.db_path) == ':memory:'` fue falso. El `get_connection()` real lanzó `OperationalError: unable to open database file`. No se creó archivo `:memory:`. |
| Linux | **NOT TESTED** | Auditoría ejecutada en Windows; no declarar compatibilidad Linux probada. |

La prueba `:memory:` se hizo desde una carpeta temporal, nunca desde el repositorio. El comentario que promete tratar `:memory:` especialmente se evalúa después de convertirlo en `Path.resolve()`, por lo que no alcanza el sentinel original.

## 5. Política de creación de directorios

**Clasificación: `FAIL` respecto del alcance aprobado.**

La creación automática está presente tanto en `__init__()` como en `create_schema()` mediante `mkdir(parents=True, exist_ok=True)`. Se verificó en una ruta temporal nueva: el constructor creó `parent auto-created with spaces\nested` y una base SQLite.

Esto cambia el contrato previo de P1: la instrucción era no crear directorios arbitrariamente sin una política aprobada y probada, y propagar claramente errores de ruta. La implementación reportada presenta una ruta `valid_dir/../nonexistent_parent/test.db` como caso que debería fallar; esa ruta es normalizable y escribible, así que el código crea el directorio en lugar de fallar. Un padre que era un archivo sí provocó `OSError`, pero eso no justifica la creación recursiva general.

La decisión de crear directorios debe aprobarse antes de conservar ese efecto lateral. No es necesaria para `sqlite3.connect()` cuando el padre ya existe y no forma parte del arreglo mínimo del `NameError`.

## 6. Auditoría del esquema

### Resultados observados

| Criterio | Resultado | Evidencia |
|---|---|---|
| `executescript()` ejecuta comentarios y SQL multiparte | **PASS** | La inicialización real creó las cinco tablas. |
| `CREATE TABLE IF NOT EXISTS` | **PASS** | Está presente en las cinco tablas de `_get_schema()`. |
| Cinco tablas esperadas | **PASS** | `projects`, `files`, `analysis`, `changes`, `metrics` en `sqlite_master`. |
| Índices declarados | **PASS** | `idx_projects_path`, `idx_files_project_id`, `idx_changes_project_id`, `idx_analysis_project_id` presentes. |
| Base temporal nueva | **PASS parcial** | Tablas e índices aparecen; además se inserta una métrica para el proyecto 1 aunque no exista proyecto. |
| Archivo SQLite vacío preexistente | **PASS** | La inicialización creó las tablas esperadas. |
| Tabla personalizada existente | **PASS** | `custom_table` y su fila sobrevivieron a la inicialización. |
| Métricas preexistentes | **FAIL** | Al crear un pool nuevo, `INSERT OR REPLACE INTO metrics (project_id) VALUES (1)` reemplazó `(9, 888, 2.5)` por `(0, 0, 0.0)`. |
| No modificar contenido existente | **FAIL** | El constructor ejecuta `create_schema()` en cada instancia y el `REPLACE` reinicia datos. |
| Manejo de error de `executescript()` | **FAIL parcial** | La excepción directa se propaga y la conexión cierra, pero un `CREATE TABLE` previo quedó persistido tras la sentencia inválida. El constructor además silencia `sqlite3.Error`. |
| Verificación de tablas determinista | **FAIL de robustez** | Compara listas en orden exacto, pero la consulta `sqlite_master` no usa `ORDER BY`. El orden observado pasó en este SQLite, pero no está garantizado por la consulta. |

En la base temporal nueva, el resultado fue `projects` con cero filas y `metrics` con `(project_id=1, total_files=0, total_size_bytes=0, scan_duration_seconds=0.0)`. Esto procede del cambio respecto del esquema anterior, que insertaba desde `SELECT id FROM projects WHERE id=1`; `VALUES (1)` crea una fila aunque no exista el proyecto. SQLite tenía `PRAGMA foreign_keys=0`, por lo que no bloqueó la referencia huérfana.

## 7. Pruebas independientes

Ejecutadas con `python -B` y `PYTHONDONTWRITEBYTECODE=1`. No se usaron las afirmaciones de PI como resultado de prueba.

| # | Prueba | Resultado | Resultado obtenido |
|---:|---|---|---|
| 1 | AST e importación | **PASS** | AST válido; importación de `CORE.persistence` correcta. |
| 2 | Construcción con `ConnectionPool(db_path)` | **PASS** | Funciona con path temporal absoluto válido. |
| 3 | `SELECT 1` | **PASS** | Resultado `1`. |
| 4 | Crear tabla temporal | **PASS** | `audit_records` creada y confirmada. |
| 5 | INSERT y SELECT | **PASS** | Fila confirmada consultable. |
| 6 | COMMIT, cerrar y reabrir | **PASS** | Fila confirmada persistió. |
| 7 | ROLLBACK real | **PASS** | Tras confirmar `committed`, insertar `rolled back` y revertir, quedó solo `[('committed',)]`. La tabla se creó y confirmó antes del rollback; no se intentó consultar una tabla revertida. |
| 8 | Dos conexiones independientes | **PASS** | `conn1 is not conn2`; cerrar `conn1` no invalidó `conn2`. |
| 9 | Path absoluto con espacios | **PASS** | Base temporal fuera del repo se abrió y reabrió. |
| 10 | Independencia del `cwd` con path absoluto | **PASS** | La ruta absoluta siguió abriendo la misma base después de cambiar `cwd`. |
| 11 | Path relativo determinista | **FAIL** | La misma cadena `DATA/test.db` resolvió a dos destinos distintos según `cwd`. |
| 12 | Base nueva | **PASS parcial** | Cinco tablas e índices aparecen; crea una métrica huérfana para proyecto 1. |
| 13 | Archivo SQLite vacío preexistente | **PASS** | Se inicializó correctamente. |
| 14 | Base previamente inicializada | **FAIL parcial** | Conservó tabla personalizada, pero reinició métricas existentes. |
| 15 | Directorio padre inexistente | **REQUIRES_DECISION** | El código lo creó automáticamente; no coincide con el comportamiento original indicado para P1. |
| 16 | Errores | **FAIL parcial** | `get_connection()` propaga error; el constructor silencia errores SQLite de schema. |
| 17 | Cierre de conexiones | **PASS** | `create_schema()` cerró conexión tras éxito y error; conexiones de consumidor se cerraron de forma explícita. |
| 18 | Ausencia de conexión global compartida | **PASS** | No existe caché global de conexiones; dos llamadas retornan conexiones diferentes. |

### Directorios y bases temporales de esta auditoría

Carpeta raíz, creada por esta auditoría y no eliminada:

`C:\Users\DrRodMac\AppData\Local\Temp\SoftwareFactory P1 independent audit joflvfyk`

Archivos creados por las pruebas:

- `...\empty existing.sqlite`
- `...\existing custom.sqlite`
- `...\new database with spaces.sqlite`
- `...\parent auto-created with spaces\nested\db.sqlite`
- `...\PathLike external database.sqlite`
- `...\schema error.sqlite`
- `...\tracked close.sqlite`
- `...\parent-is-a-file` (archivo auxiliar, no base SQLite)

También se crearon subdirectorios temporales para probar otro `cwd`, un directorio usado como path de base, una ruta externa con espacios y el argumento `:memory:`. No se creó un archivo para `:memory:`; el acceso falló. Ninguno de estos archivos/directorios temporales se borró.

## 8. Compatibilidad con consumidores

Inspección estática únicamente; no se ejecutaron consumidores que pudieran abrir sus bases predeterminadas.

- **Project Manager:** instancia `ConnectionPool(self.db_path)` y usa `get_connection()`; espera conexión raw. La llamada sigue siendo compatible con el nuevo método de instancia y el constructor acepta el `Path` que el módulo le pasa. No se aprueba la ruta relativa ni los efectos de inicialización.
- **Task Manager:** llama `ConnectionPool(self.db_path).get_connection()` y usa `cursor`/`commit`; la interfaz raw se conserva. No se probó contra `DATA/tasks.db`.
- **Execution Gateway:** usa la misma forma de instancia y `commit`; firma compatible. No se probó contra su DB.
- **Circuit Breaker:** usa la misma forma; firma compatible. No se probó contra su DB.
- **Agent adapters:** seis funciones de registro instancian el pool y usan conexión raw; firma compatible. No se probaron sus escrituras.
- No se añadieron APIs ficticias `get_pool()` o `execute_sql()` para hacer pasar Dashboard. Validator no usa actualmente `ConnectionPool`; no se modificó ninguno.

## 9. Diferencias entre lo declarado y lo comprobado

1. **Nombre del reporte:** el archivo esperado `SOFTWAREFACTORY_V022_PERSISTENCE_P1_IMPLEMENTATION.md` no existe; la auditoría leyó `P1_IMPLEMENTATION.md`.
2. **Pruebas reproducibles:** el reporte describe resultados como “PASADO”, pero no hay `CORE/tests/test_persistence.py`. Sus ejemplos usan variables no definidas en el texto (`db_path`, `rel_path`) y una ruta de Windows con `...`; no sustituyen scripts/resultados capturados.
3. **Rollback:** el Test 4 del reporte crea `test_table` y filas, hace rollback y luego intenta seleccionar esa tabla, afirmando que queda una fila. SQLite revierte también el `CREATE TABLE`; el ejemplo no demuestra el resultado declarado. La prueba independiente usó una tabla creada y confirmada antes de probar el rollback.
4. **CWD:** el código deriva `core_dir` de `Path.cwd()`. Nuestra misma ruta relativa produjo destinos distintos; la prueba descrita por PI no demuestra invariancia.
5. **Directorio “inválido”:** el caso `valid_dir/../nonexistent_parent/test.db` es un destino normalizable; la implementación crea los padres recursivamente. No demuestra el error que el reporte afirma.
6. **Errores SQLite:** `create_schema()` puede propagar al invocarse directamente, pero `__init__()` silencia `sqlite3.Error`; un objeto puede aparentar inicialización correcta y fallar después al abrir conexión.
7. **Datos existentes:** `CREATE TABLE IF NOT EXISTS` conserva tablas, pero no garantiza inmutabilidad: el `INSERT OR REPLACE` reinició métricas en la prueba temporal.
8. **`:memory:` y Linux:** el reporte no aporta una prueba válida de `ConnectionPool(":memory:")` ni ejecución Linux. En Windows, el primer caso falló y el segundo queda **NOT TESTED**.
9. **Directorios:** la creación recursiva está implementada, pero no estaba autorizada como comportamiento general por el alcance original de P1; requiere decisión y no debe presentarse como una corrección inocua.

## 10. Correcciones concretas pendientes

Antes de aprobar P1:

1. Derivar la raíz del proyecto de la ubicación del módulo, no de `Path.cwd()`, y probar `DATA/test.db` desde raíz y desde otro `cwd`.
2. Tratar `:memory:` antes de convertir la ruta a `Path`, o documentar una decisión explícita de no soportarlo; no convertirlo silenciosamente en path de archivo.
3. Resolver la política de directorios. La recomendación previa de P1 era no crearlos arbitrariamente; retirar `mkdir(parents=True, exist_ok=True)` salvo aprobación y contrato documentados.
4. No silenciar errores SQLite en el constructor; propagar el error de inicialización.
5. Eliminar el `INSERT OR REPLACE ... VALUES (1)` destructivo. Mantener el comportamiento original condicionado a la existencia de proyecto, o definir una migración explícita que no reinicie métricas.
6. Hacer atómica la inicialización del esquema o revertir cambios parciales ante errores; verificar tablas sin depender del orden no especificado por `sqlite_master`.
7. Añadir y ejecutar una prueba aislada real `CORE/tests/test_persistence.py` (o equivalente autorizado) que cubra paths, rollback, schema y datos preexistentes sin usar DBs del repositorio.
8. Regenerar el reporte de implementación con el nombre autorizado y resultados de comandos reproducibles; no afirmar compatibilidad Linux sin probar allí.

No corregir Task Manager, Validator, Dashboard ni otros consumidores como parte de esta auditoría. No avanzar a P2.

## 11. Veredicto final

# REJECTED

La corrección del `NameError` y las pruebas básicas de conexión funcionan, pero no se cumplen condiciones de aprobación: la ruta relativa no es determinista, la política de directorios excede el alcance, la inicialización puede fallar sin avisar y cada construcción puede resetear métricas. La evidencia de PI tampoco permite reproducir las afirmaciones completas. Se requiere corregir P1 y repetir la auditoría independiente antes de autorizar P2.
