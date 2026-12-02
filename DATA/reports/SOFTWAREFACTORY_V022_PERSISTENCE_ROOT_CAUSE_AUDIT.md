# Diagnóstico de causa raíz — Persistence / SQLite

## 1. Resumen ejecutivo

**Veredicto: `READY_FOR_IMPLEMENTATION`.**

Hay dos defectos reproducibles dentro de `CORE/persistence/__init__.py` que bastan para explicar por qué la capa no sirve a sus consumidores:

1. `ConnectionPool.get_connection()` es un `classmethod` que referencia `db_path`, nombre que no existe en el método ni en el módulo. No usa el `self.db_path` almacenado por el constructor. Una llamada real termina con `NameError: name 'db_path' is not defined`.
2. `create_schema()` separa el script por `;` y luego comprueba `statement.upper().startswith(...)` sin quitar espacios iniciales ni comentarios SQL. La prueba del método real sobre una conexión en memoria terminó sin excepción, pero creó **cero tablas**.

Ambos defectos son reproducibles sin abrir bases existentes. La API mínima necesaria puede mantenerse compatible con los consumidores que instancian `ConnectionPool(db_path)` y esperan una conexión `sqlite3.Connection`. El arreglo inicial puede limitarse a `CORE/persistence/__init__.py`; no es necesario migrar los módulos consumidores ni cambiar el motor SQLite. Hay decisiones de organización de las bases y trabajo independiente en Validator/Dashboard que deben quedar expresamente fuera de P1.

**No se implementó ningún cambio ni se ejecutó PI.** Este reporte contiene el diagnóstico y las instrucciones para que PI implemente exclusivamente P1.

## 2. Alcance, fecha y estado Git

Investigación de solo lectura ejecutada en Windows con Python **3.11.9**, `python -B` y `PYTHONDONTWRITEBYTECODE=1`. Se inspeccionaron Persistence, sus consumidores directos, rutas de configuración y las implementaciones de almacenamiento PCM. Las pruebas SQLite usaron memoria o un archivo creado por la prueba en `%TEMP%`; no se abrió ninguna base existente.

Fecha/hora de inicio: **2026-12-02 00:40:11 -06:00**. Captura previa al reporte: **2026-12-02 00:52:49 -06:00**.

| Dato | Inicio | Fin, después de crear este reporte |
|---|---|---|
| Rama | `feature/v022-phase-a-stabilization` | `feature/v022-phase-a-stabilization` |
| HEAD | `28da22f059506c57a655ece82c75cdc9b035ea7a` | `28da22f059506c57a655ece82c75cdc9b035ea7a` |
| Staged | Ninguno | Ninguno |
| Modificados tracked | Ninguno | Ninguno |
| Untracked | `DATA/reports/SOFTWAREFACTORY_V022_PHASE_A_FINAL_AUDIT.md` | El reporte anterior y este reporte |

Al inicio, tanto `git status --short --branch` como `git status --porcelain=v1` mostraban únicamente el reporte de la auditoría anterior. Al final muestran además `?? DATA/reports/SOFTWAREFACTORY_V022_PERSISTENCE_ROOT_CAUSE_AUDIT.md`. `git diff --cached --name-status` y `git diff --name-status` no muestran cambios. No se cambiaron rama ni HEAD.

### SHA-256 de los archivos inspeccionados

Calculados con `Get-FileHash -Algorithm SHA256`:

| Archivo | SHA-256 |
|---|---|
| `CORE/persistence/__init__.py` | `DC003DFED262F02848B70780AA53D93FDB91423C46EF85E2DB6EF395E1D4325E` |
| `CORE/task_manager/__init__.py` | `3124A8CA8B5E6FC797448EAC06AC4D4E376EB0A5B5946B56EC772935A6EE296B` |
| `CORE/validator/__init__.py` | `970F40DC4B48AA445B294251AA4A3AC0EEC1B42AA00293813A21C3F6D8844644` |
| `CORE/dashboard/__init__.py` | `662912F82CA075D0CC1F64E2A4D2D12FA47EDC783A8976F7593177F25211DB4B` |
| `CORE/project_manager/__init__.py` | `9D67BC9E06FA8743FF1E0813219C881D55167B18A42DE33C4FF7521657D5D34A` |
| `CORE/configuration/__init__.py` | `52429AA3FC578F0185F54CF9B49586A4E49941C8774E844AB7ED2C46B31D1E38` |
| `CORE/circuit_breaker/__init__.py` | `CACDFC1CCFA10C3E88892A68B6417D3A7299D2075C04195341382FE29FA72E2E` |
| `CORE/execution_gateway/__init__.py` | `709F2448EBDA31FA104F7DFC57179485EC9B3B152D678A0E2E8855B06FDDC1D5` |
| `CORE/adapters/__init__.py` | `9D9DF39547F010F3309ED0B0259567232584C668E6F154E891054E32DFCE5DDB` |
| `CORE/adapters/pi_adapter.py` | `58AC6A41314D91DBE16E06204963F2F35F45A277CB734EBFB027AF58044AD4A6` |
| `CORE/adapters/continue_adapters.py` | `40A0077A7D91DFB93B0A17A8C43168C064AD1CECFF7F9B9D28E27E062F1C89F6` |
| `CORE/adapters/github_copilot_adapter.py` | `A0CA3DEC25166133D63D7C53B5B3ED9BB86BA97ED0236F9DEB128A92CAEFF489` |
| `CORE/adapters/claude_code_adapter.py` | `870019A3114850889A2E5725AA864E8AEF0C706A3A5888AB2575AEC56B27D023` |
| `CORE/adapters/antigravity_adapter.py` | `00883E3D941E0632D08C300244CEAF4D151CD3B94C18C41D480D082CB419A447` |
| `CORE/adapters/codex_adapter.py` | `4FCE86CA74748D9823A9C2D4C1777B92BB52C6EF8BB37F68A9E2667142AB75ED` |
| `PCM/storage/__init__.py` | `F05206A37281544AF3148CD7CA37DC81A7DA604573E30916EA377626136BC682` |
| `PCM/src/pcm/storage/database.py` | `3FA1B82554608664495E6806D771F8238B2820783AE1FD789C0ED7B91EDDF51E` |
| `DATA/config.json` | `56CFE64E7F0C0976E8AD0D6DAC879F74C390B3EC5FA7E97002E18E20BDAAAECC` |

## 3. Persistence: contrato y causa raíz

### API observada

En `CORE/persistence/__init__.py`:

- `ConnectionPool.__init__(db_path: str)` convierte la ruta en `Path(db_path).resolve()` y guarda el resultado en `self.db_path`.
- Si esa ruta no existe, el constructor llama automáticamente a `self.create_schema()`.
- `get_connection(cls)` está decorado con `@classmethod`, aunque el uso normal de los consumidores es `ConnectionPool(db_path).get_connection()`.
- `_instances` se declara como diccionario, pero no se almacena ninguna conexión en él.
- No hay métodos `release()`, `close()`, `get_pool()` ni `execute_sql()`.
- `create_schema()` intenta separar SQL por `;`, ejecuta `commit()` y cierra la conexión con `finally`. Importa `contextmanager`, pero no implementa un context manager.

### Defecto reproducido: `db_path` no existe

El método consulta `ConnectionPool._instances.get(id(db_path))` y, después del `except`, ejecuta `sqlite3.connect(str(Path(db_path).resolve()))`. `db_path` no es argumento ni variable local/global del módulo. La variable de instancia `self.db_path` no está disponible en un `classmethod`; el método tampoco recibe ruta.

La excepción inicial se oculta con un `except Exception: pass`; inmediatamente se repite la referencia fuera del `try`, que sí falla. Traza real al invocar el método sobre una instancia con ruta existente:

```text
CORE/persistence/__init__.py, line 35, in get_connection
    return sqlite3.connect(str(Path(db_path).resolve()))
NameError: name 'db_path' is not defined
```

La construcción de `ConnectionPool` con una ruta nueva temporal también falló en `__init__ → create_schema → get_connection` con el mismo `NameError`; no se creó el archivo de base de datos. Esto confirma que el error no depende de la plataforma, de permisos ni de la sintaxis de SQLite: es una referencia de Python a un nombre inexistente.

Además, `sqlite3.Connection` no tiene atributo `closed` en el runtime comprobado (`hasattr(..., "closed")` dio `False`). Aunque se arreglara únicamente el nombre `db_path`, esa comprobación no implementaría correctamente un pool. El diccionario nunca se llena y no hay liberación de conexiones compartidas. El comportamiento real previsto por los consumidores es una fábrica de conexiones, no un pool funcional.

### Defecto reproducido: inicialización de esquema silenciosamente vacía

La inspección de `create_schema()` mostró que cada segmento SQL puede empezar con saltos de línea o comentarios `--`. La comprobación `statement.upper().startswith("CREATE")` no los elimina. Se invocó el método real sobre una conexión de captura que delegaba operaciones a `sqlite3.connect(":memory:")`; el método retornó sin error, pero la consulta posterior de `sqlite_master` devolvió:

```text
CREATE_SCHEMA_TABLES= []
```

Es, por tanto, un falso éxito de inicialización: no hay tablas base. No se abrió ni modificó una base persistente.

Otras observaciones estáticas:

- La creación del esquema solo se intenta si la ruta no existe. Un archivo SQLite preexistente pero vacío no dispara `create_schema()`.
- No se crea el directorio padre de la base. SQLite responde `OperationalError: unable to open database file` cuando el padre no existe.
- El cierre está en `finally`, pero no hay `rollback()` explícito ante fallo parcial del esquema.
- El código no configura `PRAGMA foreign_keys=ON`. En la conexión SQLite aislada, `PRAGMA foreign_keys` devolvió `0`; las declaraciones `FOREIGN KEY` del esquema no se aplican por defecto.
- No hay timeout explícito, WAL ni evidencia de que se necesite concurrencia/pooling. No se recomienda agregarlos en P1.

## 4. Pruebas ejecutadas

Todos los probes que importaron módulos usaron `python -B` y `PYTHONDONTWRITEBYTECODE=1`. AST se analizó para Persistence, Task Manager, Validator, Dashboard, Project Manager, Configuration, Circuit Breaker y Execution Gateway.

| Prueba | Resultado | Evidencia |
|---|---|---|
| AST de 8 archivos Core | **PASS** | `ast.parse` terminó para todos. |
| Instancia `ConnectionPool` con ruta temporal existente y `get_connection()` | **FAIL reproducido** | `NameError: name 'db_path' is not defined`. |
| Constructor de `ConnectionPool` con ruta nueva temporal | **FAIL reproducido** | Mismo `NameError` en el camino de `create_schema`; `Test-Path` confirmó que no creó el archivo. |
| Método real `create_schema()` con backend SQLite en memoria | **FAIL funcional** | Retornó sin excepción, pero no creó tablas en `sqlite_master`. |
| `sqlite3.connect(":memory:")`, `SELECT 1` | **PASS** | Resultado `1`. |
| Tabla/insert/commit/insert/rollback/consulta | **PASS** | Solo quedó la fila confirmada. |
| SQLite con nombre de archivo que contiene espacios, cierre y reapertura desde otro `cwd` | **PASS (driver SQLite)** | Se recuperó la fila confirmada por ruta absoluta. Esto no hace pasar `ConnectionPool`; el método de este aún falla por `db_path`. |
| Resolución de `Path(".")` desde dos `cwd` distintos | **Riesgo reproducido** | La ruta absoluta resultante cambió (`RELATIVE_PATH_DEPENDS_ON_CWD=True`). |
| Ruta cuyo directorio padre no existe, usando `sqlite3.connect` directamente | **PASS de error esperado** | `OperationalError: unable to open database file`; Pool no llega a esa validación porque falla antes por `NameError`. |
| Atributo `sqlite3.Connection.closed` | **No existe** | `hasattr` devolvió `False`. |
| `Validator.get_connection()` sobre instancia aislada con conexión en memoria | **FAIL reproducido** | El método real devolvió `None`. No se llamó a su constructor ni se escribió en `DATA`. |
| Estado de FK por defecto | **Riesgo confirmado** | `PRAGMA foreign_keys` dio `0`; Persistence no lo habilita. |

La prueba SQLite con ruta y espacios creó fuera del repositorio un archivo temporal llamado `sf prompt47 sqlite spaces 25a795c027714ece948b49db6679752b.db`. Se deja intacto para respetar la prohibición de borrar archivos. No se abrió ni modificó ninguna base preexistente. En la captura por existencia, `DATA/agents.db` y `PCM/DATA/projects.db` ya existían; `DATA/softwarefactory.db`, `DATA/tasks.db`, `DATA/validator.db`, `DATA/execution_gateway.db`, `DATA/circuit_breaker.db` y `PCM/DATA/pcm.db` no existían. Esta comprobación solo consultó existencia, no contenido.

No se ejecutó la suite completa. `CORE/tests` no contiene una prueba específica de Persistence; `test_project_manager.py` sustituye `ConnectionPool` por mocks y no ejerce la implementación real. No se ejecutó ningún test sobre bases reales ni se intentó leer su contenido.

## 5. Rutas y compatibilidad Windows/Linux

| Hallazgo | Clasificación | Evidencia / efecto |
|---|---|---|
| `Path(db_path).resolve()` convierte rutas relativas usando el `cwd` | **Defecto reproducido** | Dos directorios de trabajo generaron rutas diferentes. La invocación depende accidentalmente de dónde se inicia Python. |
| Ruta absoluta de SQLite con espacios | **Sin problema en SQLite de Windows** | El driver estándar creó, confirmó, cerró y reabrió el archivo temporal. La prueba no valida el `ConnectionPool` roto. |
| Directorio padre inexistente | **Comportamiento confirmado; política pendiente** | SQLite da `OperationalError` al driver. Persistence no crea el padre; esto no debe convertirse en éxito y P1 debe documentar/probar el error o acordar explícitamente crear el directorio. |
| `:memory:` | **Defecto confirmado por inspección** | Persistence convierte el valor en `Path(...).resolve()`, por lo que pierde el significado especial de SQLite. La prueba directa de `sqlite3` en memoria sí pasó; no equivale a `ConnectionPool(":memory:")`. |
| Código Core con rutas relativas `DATA/...` | **Riesgo** | Funciona según el `cwd`; no todas las rutas vienen de `AppConfig` ni de una raíz común. |
| Linux | **NOT RUN** | La auditoría se ejecutó solo en Windows. `pathlib` y `sqlite3` estándar son portables, pero eso no demuestra la aplicación completa en Linux. |
| Paths PCM `I:/...` y `/i/...` | **Defecto de portabilidad confirmado por inspección** | `PCM/storage/__init__.py` fija una ruta Windows absoluta. `PCM/src/pcm/storage/database.py` declara una ruta `I:/...` y luego reasigna `DB_PATH` a `/i/...`; esa ruta no representa el mismo archivo en Linux. Son defectos PCM separados y fuera de P1. |
| Sensibilidad a mayúsculas y separadores | **Riesgo** | En Linux, `/i` y `I:` son rutas distintas; separadores Windows escritos en strings no se normalizan como rutas POSIX. No se ejecutó Linux para reproducirlo. |

La lógica SQLite no necesita migrarse a otro motor. No hay fundamento para añadir WAL ni un pool concurrente en esta fase.

## 6. Contratos y dependencias de consumidores

El contrato que los llamadores Core usan realmente es: crear `ConnectionPool(db_path)`, obtener un objeto compatible con `sqlite3.Connection`, trabajar con `cursor()`, administrar `commit()`/`rollback()` y cerrar la conexión. El método actual no lo satisface.

| Consumidor | Uso y firma esperada | Resultado actual / compatibilidad | Trabajo pendiente fuera de P1 |
|---|---|---|---|
| **Project Manager** | Conserva `ProjectManager(db_path="DATA/softwarefactory.db")`; guarda un `ConnectionPool(self.db_path)` y llama `self.connection_pool.get_connection()`. Espera conexión raw. | **FAIL** por `NameError`. Sus métodos sí hacen `commit()`/`rollback()` y `close()` en `finally`. Depende además de que el pool inicialice el esquema de proyectos cuando la base es nueva. | Verificar con fixture temporal después de P1; no cambiar el módulo durante P1. |
| **Task Manager** | `TaskManagerOptions.db_path="DATA/tasks.db"`; usa `ConnectionPool(self.db_path).get_connection()` en creación, consulta y escritura de historial. | **FAIL** por el mismo `NameError`; las operaciones convierten el fallo en `None` o `[]`. Algunas rutas no cierran conexión en `finally`. | P2: contratos de resultado, cierre en todos los caminos, `get_project_id()` y asignación ficticia. |
| **Validator** | **No consume `ConnectionPool`**: usa `sqlite3.connect()` directamente. Constructor acepta `DATA/validator.db`; `get_connection()` usa un path fijo. | **No es causado por el `NameError` de Persistence.** En el código, `__init__` llama `_create_schema()` antes de asignar `self.connection`; `_create_schema()` consulta el atributo inexistente y atrapa el error. Después, `get_connection()` puede abrir la ruta fija pero no retorna la conexión; la instancia aislada confirmó retorno `None`. | P3: decidir si migra al contrato Persistence y corregir esquema, path, commit/rollback y evidencia; no hacerlo en P1. |
| **Dashboard** | Llama `Pool.get_pool(db_path)`, consulta `pool.connections` y espera `pool.execute_sql(...)`. | **FAIL de contrato independiente**: ninguno de esos tres miembros existe en Persistence. El Dashboard además usa APIs ausentes de los gestores y `os` sin importar. | P4: ajustar API/estados después de estabilizar dependencias; no crear métodos ficticios en Persistence para ocultar el desacople. |
| **Execution Gateway** | En `connect()` y `cancel()` crea `ConnectionPool("DATA/execution_gateway.db")`, obtiene conexión y hace `commit()`. | **FAIL** por el `NameError`; las rutas mostradas no cierran la conexión ni en `finally`. | Dejar corrección de lifecycle del consumidor para una etapa autorizada posterior. |
| **Circuit Breaker** | Múltiples métodos instancian `ConnectionPool(self.db_path)` y esperan conexión raw. | **FAIL** por el `NameError`. Hay cierres manuales en varias ramas, pero no un `finally` uniforme; las excepciones pueden dejar conexiones abiertas después de arreglar Persistence. | P2/P3 posterior; no ampliar P1. |
| **Agent adapters** | Seis `register_*_agent(db_path="DATA/agents.db")` usan `ConnectionPool(db_path).get_connection()`, insertan y confirman. `get_agent_by_id()` también usa la API. | **FAIL** por el `NameError`. Los seis registradores no cierran la conexión en el código inspeccionado; `get_agent_by_id()` sí usa `finally: conn.close()`. | Corregir lifecycle en el módulo consumidor después de P1, sin ocultar errores de escritura. |
| **Configuration** | `DB_PATH` usa `SOFTWAREFACTORY_DB_PATH` o `DATA/softwarefactory.db`; `DATA/config.json` declara `DATA/softwarefactory.db`. | **Desacoplado**: Persistence no lee `AppConfig` ni ese JSON. La configuración no es la fuente efectiva de todos los consumidores. | Mantener P1 basado en el `db_path` explícito; decidir centralización más adelante. |
| **PCM Storage** | Usa `sqlite3.connect()` directamente y paths `PCM/DATA/projects.db`; no usa `CORE.persistence.ConnectionPool`. | **Separación observada; portabilidad defectuosa en paths absolutos.** No es la causa del fallo Core. | Fuera de P1. La ruta real en el código es `projects.db`, no la hipótesis `PCM/DATA/pcm.db`; no cambiarla en esta etapa. |

### Bases Core: decisión arquitectónica aplazada

La hipótesis del prompt declara `DATA/softwarefactory.db` como base Core, pero los consumidores actuales pasan también `DATA/tasks.db`, `DATA/validator.db`, `DATA/execution_gateway.db`, `DATA/circuit_breaker.db` y `DATA/agents.db`. `DATA/config.json` solo declara la primera. El `ConnectionPool` actual intenta agregar su esquema base a cualquier ruta nueva que recibe.

Para no bloquear P1 ni ampliar su alcance, la recomendación es mantener `ConnectionPool` neutral respecto a la organización: abrir exactamente la ruta que recibe y no migrar ni fusionar bases en esta etapa. Antes de consolidar o cambiar rutas de consumidores, se requiere una decisión explícita sobre base única versus bases Core separadas. Esto no impide corregir el método de conexión ni probarlo con una ruta temporal.

## 7. Arquitectura mínima recomendada

1. **Objeto por ruta:** `ConnectionPool(db_path)` conserva una ruta normalizada en la instancia. Aceptar `str` y `os.PathLike` en runtime y tipado.
2. **Resolución determinista:** preservar paths absolutos; resolver `DATA/...` relativo a la raíz del proyecto (derivada de `__file__`), no al `cwd`. Mantener paths externos absolutos. Tratar `:memory:` como caso especial o documentar expresamente que el pool solo se prueba con base temporal: la apertura independiente de conexiones in-memory no comparte estado.
3. **Conexión simple:** implementar `get_connection(self) -> sqlite3.Connection` usando la ruta de esa instancia. Cada llamada devuelve una conexión real y nueva, sin cache global. Esto coincide con los llamadores que cierran conexiones; no crear un pool complejo ni comprobar un atributo `closed` inexistente.
4. **Transacciones:** no confirmar ni revertir implícitamente operaciones del consumidor. Cada consumidor conserva la responsabilidad de `commit()`/`rollback()` y `close()`. El fallo al abrir debe propagarse con contexto; no ocultarlo con `except Exception: pass`.
5. **Esquema:** conservar la inicialización de esquema que Project Manager espera, pero ejecutar el script completo de forma correcta (p. ej. `executescript` con manejo explícito de transacción/error), incluidas líneas comentadas y con espacios. No reportar éxito si las tablas no existen. En P1 no rediseñar tablas ni consolidar DBs.
6. **Errores de ruta:** no convertir un padre inválido en éxito; crear directorios solo si esa política se fija y prueba explícitamente. En caso contrario propagar `OperationalError`.
7. **Concurrencia:** mantener el timeout estándar de SQLite y el modelo de conexión individual hasta tener una necesidad medida. No añadir WAL, thread sharing ni caché de conexiones en P1.
8. **Integridad:** evaluar `PRAGMA foreign_keys=ON` como cambio separado; no activarlo a ciegas sobre bases existentes sin verificar compatibilidad de datos. El valor predeterminado observado es desactivado.

## 8. Plan para PI

### P1 — Persistence (única etapa autorizada para implementar)

**Archivos autorizados:** `CORE/persistence/__init__.py` para implementación; `CORE/tests/test_persistence.py` solo para pruebas aisladas nuevas si se guardan en el repositorio. No modificar código ni pruebas de los consumidores.

**Métodos a revisar/corregir:** `ConnectionPool.__init__`, `get_connection` y `create_schema`; añadir una función privada de resolución de ruta solo si evita duplicación y respeta el contrato anterior.

**Preservar:**

- Firma de construcción `ConnectionPool(db_path)` y las llamadas por instancia presentes en el repositorio.
- Un `sqlite3.Connection` raw que permita `cursor`, `commit`, `rollback` y `close`.
- Esquema Core esperado por Project Manager al inicializar una base nueva, sin migrar las rutas de los consumidores en P1.
- Separación entre Core y PCM.
- Errores reales de SQLite explícitos, sin retornar conexiones `None` ni éxitos ficticios.

**Pruebas obligatorias para la implementación:**

1. `python -B` + `PYTHONDONTWRITEBYTECODE=1`; AST e importación de Persistence sin cachés.
2. Construir Pool con un archivo temporal externo cuyo nombre y directorio tengan espacios; verificar conexión, `SELECT 1`, tabla, inserción, `commit`, cierre y reapertura.
3. Insertar una segunda fila y hacer `rollback`; verificar que no persiste.
4. Ejecutar el mismo archivo por path absoluto tras cambiar `cwd`; verificar que se abre la misma base.
5. Pasar una ruta relativa conocida y demostrar que su resolución no cambia por `cwd`.
6. Crear una base temporal nueva y confirmar en `sqlite_master` las tablas e índices esperados; repetir con un archivo vacío preexistente para definir y verificar la semántica de inicialización.
7. Probar ruta con padre inexistente/inválido y comprobar error explícito; no tocar `DATA/*.db`.
8. Verificar que la ruta de la conexión es la del objeto (`self.db_path`), que no depende de una global, y que dos llamadas no comparten una conexión cerrada o inválida.
9. Usar `sqlite3.connect(":memory:")` para pruebas estándar SQLite; no anunciar soporte de `ConnectionPool(":memory:")` sin definir y probar su ciclo de vida.
10. Comprobar que el único código de producción modificado sea `CORE/persistence/__init__.py`; no cambiar Task Manager, Validator, Dashboard, configuración, PCM ni bases reales.

**Criterios de aceptación:** error `db_path` eliminado; `get_connection()` retorna conexión operativa a la ruta de instancia; esquema real verificable, no vacuo; transacciones y cierres pasan en ruta temporal; path relativo determinista respecto del proyecto; errores inválidos visibles; sin cachés, WAL ni archivos de datos nuevos en el repo.

### P2 — Task Manager (identificado, no autorizado)

Tras P1, comprobar todas las rutas que obtienen conexión y asegurar `close()` en éxito y excepción. Separadamente corregir `get_project_id()` (retorno `None` bajo anotación `int`), las operaciones que convierten errores de persistencia en `None`/`[]`, y decidir el contrato real de `assign_agent()`; no mantener el `True` ficticio ni ampliar el pool para ocultar errores.

### P3 — Validator (identificado, no autorizado)

No comparte actualmente el `ConnectionPool`. Decide si se migra a él antes de corregir: orden de inicialización (`self.connection`), `get_connection()` sin retorno/ruta fija, esquema `table[1]`, referencia `conn` indefinida, `row` indefinida, commits/rollbacks/cierres y verificación real de evidencia/hash. El error de Persistence no explica estos defectos independientes.

### P4 — Dashboard (identificado, no autorizado)

No implementar APIs ad hoc `get_pool`/`execute_sql` en Persistence. Ajustar el Dashboard a métodos y estados que existan, importar correctamente `os`, y definir una consulta de ejecución compatible con el dueño real de esa base. Sus incompatibilidades con PM/Task Manager son adicionales al defecto de Persistence.

**P2, P3 y P4 no quedan autorizadas por este informe. No iniciar Fase B.**

## 9. Limitaciones y riesgos pendientes

- Linux no está disponible en este entorno; compatibilidad se evaluó por inspección, no por ejecución.
- No se inspeccionó el contenido de bases existentes. `DATA/agents.db` y `PCM/DATA/projects.db` solo se detectaron por existencia; no se abrieron.
- Una base temporal creada para demostrar que el driver maneja nombres con espacios se dejó en `%TEMP%` por la restricción de no borrar archivos. Está fuera del repositorio.
- La arquitectura de base única versus DBs Core separadas no está alineada entre hipótesis, configuración y consumidores; P1 puede ser path-agnóstico, pero la consolidación futura requiere decisión.
- Los defectos de cierre de conexiones en consumidores y las incompatibilidades de Validator/Dashboard permanecen aun después de P1.
- No se ejecutó PI ni se modificó ningún módulo.

## 10. Veredicto

# READY_FOR_IMPLEMENTATION

La causa raíz principal está identificada y reproducida, el defecto separado de inicialización de esquema también está demostrado, y el contrato mínimo es compatible con los llamadores por instancia actuales. P1 puede implementarse en un único archivo, con pruebas temporales concretas y sin migrar datos ni dependencias. La arquitectura Core/PCM se mantiene separada; la organización entre bases Core se deja intacta y path-agnóstica para esta etapa.

Este veredicto **solo habilita preparar/ejecutar P1 en `CORE/persistence/__init__.py`**. No autoriza P2, P3, P4 ni Fase B.
