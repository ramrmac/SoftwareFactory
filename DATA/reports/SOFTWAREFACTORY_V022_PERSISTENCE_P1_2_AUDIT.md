# Auditoría independiente Persistence P1.2

- **Proyecto:** SoftwareFactory v0.2.2
- **Módulo:** `CORE/persistence/__init__.py`
- **Resultado:** `REJECTED`
- **Inicio:** 2026-12-02 10:38 -06:00
- **Fin:** 2026-12-02 10:45 -06:00
- **Entorno probado:** Windows, Python 3.11.9

## 1. Identificación y estado Git

| Dato | Evidencia |
|---|---|
| Rama | `feature/v022-phase-a-stabilization` |
| HEAD auditado | `2b0a05f9faf05aadcdd8242d6a9d989b9789c057` |
| SHA-256 actual de Persistence | `fb98deef96e15aaff34149f0af05125068affe4e576d0d918ffaab549ae4165d` |
| SHA-256 del archivo en HEAD | `a40f16f0f7c3c319c7b483228c8af5e9d02136207b641eca55aebab57a50d011` |
| `git diff --check` | PASS, código de salida 0 |

Estado inicial (`git status --short --untracked-files=all`):

```text
 M CORE/persistence/__init__.py
?? CORE/tests/test_persistence.py
?? DATA/reports/SOFTWAREFACTORY_V022_PERSISTENCE_P1_2_IMPLEMENTATION.md
```

Los dos archivos de pruebas/reporte y la edición de Persistence ya estaban en el worktree al comenzar. No se modificaron durante la auditoría. El único archivo agregado por esta auditoría es el reporte solicitado.

## 2. Investigación de HEAD y SHA-256

La auditoría P1.1 registró HEAD `2dcaecc8f1bf7f8e39f024b2ff5560a8b7057cb3` y SHA-256 `c8666a438645e63d960ec3fe8d42194cfd38efd5fa83e4776e93ddcb33ff501b`. El estado actual no es el mismo:

1. El reflog muestra que HEAD avanzó de `2dcaecc` a `2b0a05f` el **2026-12-02 10:22:51 -06:00**, mediante el commit `asa`.
2. Git registra `ramrmac <ramrmac@outlook.com>` como autor y committer. El reflog y la metadata acreditan el commit en el repositorio, pero no permiten determinar si lo ejecutó una persona o una automatización.
3. La fuente de Persistence en el commit nuevo tiene SHA `a40f16...`, que coincide con el “Initial SHA-256” del reporte P1.2.
4. La fuente actual sin commit tiene SHA `fb98de...`, que coincide con el “Final SHA-256” del reporte P1.2. Por tanto, el archivo cambió otra vez después de HEAD; esa diferencia está en el worktree.
5. El commit `2b0a05f` modificó `CORE/persistence/__init__.py` y también dos archivos bytecode versionados (`CORE/persistence/__pycache__/__init__.cpython-311.pyc` y `__init__.cpython-314.pyc`). El reporte P1.2 identifica correctamente los tres archivos de su worktree, pero no menciona esos cambios del commit previo.

El `git diff` actual de Persistence contra HEAD corresponde a los cambios P1.2: soporte `PathLike` vía `os.fspath`, propagación directa de errores de `get_connection()` y sustitución de `executescript()` por ejecución de sentencias completas dentro de una transacción explícita. No se detectaron otros archivos modificados en el worktree inicial.

Historial relevante:

```text
2b0a05f 2026-12-02 10:22:51 -06:00 ramrmac — asa
2dcaecc 2026-12-02 08:05:27 -06:00 ramrmac — audit 1202
```

El reporte P1.2 dice “no commits created”. Eso es compatible con los cambios P1.2 no comprometidos del worktree, pero no elimina el commit `2b0a05f` que movió HEAD entre auditorías.

## 3. Criterios funcionales

| Criterio | Resultado | Evidencia |
|---|---|---|
| Raíz de repositorio calculada como `Path(__file__).resolve().parents[2]` | PASS | La expresión resolvió a `I:\PROYECTOS\SoftwareFactory`, raíz real del repositorio. |
| Rutas absolutas conservadas; espacios y `str`/`Path`/`PathLike` | PASS | Suite P1.2 y pruebas temporales. |
| Rutas relativas de Persistence ancladas a la raíz, sin depender del CWD | PASS | La suite compara el mismo destino antes y después de cambiar CWD. |
| `:memory:` rechazado antes de construir la ruta | PASS | Código y pruebas para `str` y `Path(':memory:')`. |
| No crear directorios padre ni `.db_placeholder` | PASS | Pruebas temporales con directorio ausente y comprobación del placeholder. |
| Errores SQLite se propagan | PASS | Error controlado de inicialización propagó `OperationalError`; error de directorio ausente se propaga. |
| `get_connection()` entrega conexiones usables e independientes | PASS | Dos conexiones distintas; CRUD y lectura cruzada tras commit. |
| Commit y rollback | PASS | Inserción confirmada visible desde la otra conexión; inserción revertida no visible. |
| Inicialización de base nueva/vacía y preservación de tablas/datos previos | PASS | Tablas requeridas creadas; tabla y datos personalizados conservados. |
| Conservación de esquema y métricas originales | PASS | Columnas existentes y valores no triviales se mantienen tras reinicializar; no se añadieron columnas. |
| Ausencia de filas sintéticas/orphan creadas por la inicialización | PASS en escenarios probados | La prueba confirma tablas vacías tras crear esquema y no aparecen filas adicionales al reinicializar métricas. |
| Atomicidad, rollback, cierre y propagación del error original | PASS | Inyección SQL tras DDL; no quedan tabla/índice parcial, la excepción se propaga y la conexión original queda cerrada. |
| SQL completo con comentarios, saltos de línea y `;` dentro de literales | PASS | Prueba independiente temporal; se crearon tablas e índices y se preservaron valores con `;` y cadenas multilínea. |
| Compatibilidad de llamadas directas de consumidores | PASS | Los consumidores inspeccionados usan `ConnectionPool(path).get_connection()` y reciben una conexión SQLite raw; no se encontró llamada de clase incompatible. |
| Resolución determinista de rutas en Project Manager | **FAIL** | Project Manager aplica `Path(db_path).resolve()` desde CWD antes de llamar al pool. Con dos CWD, `"DATA/test.db"` produjo dos rutas absolutas distintas. |

### Persistencia y transacciones

Las 16 pruebas automatizadas de Persistence pasaron. También se probó manualmente el parser SQL con:

- Comentarios de línea y de bloque que contienen punto y coma.
- Comentarios al final de sentencias.
- Literales con punto y coma.
- Literales multilínea y `CHECK`.
- Error SQL después de crear objetos parciales.

En la prueba de fallo, el resultado fue `sqlite3.OperationalError`; una referencia instrumentada a la conexión produjo `ProgrammingError: Cannot operate on a closed database` después del método, y `sqlite_master` no contenía la tabla parcial.

La prueba automatizada `test_connection_closes_after_initialization_error` por sí sola no comprueba directamente que la conexión original esté cerrada: abre otra conexión y verifica el estado del esquema. La instrumentación independiente anterior sí confirmó el cierre.

## 4. Pruebas automatizadas

Comando requerido:

```text
python -B -m pytest CORE/tests/test_persistence.py -q -p no:cacheprovider
16 passed in 0.14s
```

La suite usa `tmp_path` y bases temporales. Cubre rutas, memoria, directorios ausentes, conexiones y transacciones, esquema nuevo/vacío, conservación de datos/métricas, filas sintéticas, atomicidad y propagación de errores.

Comando de formato:

```text
git diff --check
salida vacía; código de salida 0
```

Las pruebas funcionales adicionales de esta auditoría usaron directorios temporales bajo `I:\PROYECTOS`; se eliminaron al finalizar. No se abrió ni modificó ninguna base de datos real del proyecto.

## 5. Compatibilidad con consumidores y Project Manager

Se inspeccionaron Project Manager, Task Manager, Execution Gateway, Circuit Breaker y adaptadores. La firma de `ConnectionPool` conserva el uso con `str` y acepta `PathLike`; el método de instancia `get_connection()` sigue entregando una conexión raw, como esperan los consumidores.

Hay una excepción de comportamiento: `ProjectManager.__init__()` ejecuta `Path(db_path).resolve()` antes de construir `ConnectionPool`. Se reprodujo con el pool sustituido por un mock, sin abrir bases de datos. El mismo argumento relativo se convirtió en:

```text
CWD del repositorio: I:\PROYECTOS\SoftwareFactory\DATA\test.db
CWD temporal:        I:\PROYECTOS\sf_pm_path_...\other-cwd\DATA\test.db
```

Así, Project Manager evita la resolución estable a raíz de repositorio que implementa Persistence. La corrección mínima sería pasar la ruta relativa original al pool o resolverla explícitamente contra la raíz estable antes de instanciarlo. No se modificó Project Manager.

### Resultado de `test_project_manager.py`

Comando requerido:

```text
python -B -m pytest CORE/tests/test_project_manager.py -q -p no:cacheprovider
4 failed in 0.11s
```

Fallos observados:

1. `test_init_creates_db_schema`: comprueba un `MagicMock` local que nunca se conecta al mock devuelto por `ConnectionPool`; el `MagicMock.closed` resulta truthy.
2. `test_register_project_returns_id`: el mock de conexión/cursor no se configura como retorno de `ConnectionPool().get_connection().cursor()`, por lo que `lastrowid` es otro `MagicMock`, no `42`.
3. `test_list_projects_returns_empty`: `ProjectManager` no tiene `list_projects`.
4. `test_remove_project_returns_bool`: `ProjectManager` no tiene `remove_project`.

Los cuatro fallos son preexistentes y no son regresiones de Persistence: las pruebas sustituyen `CORE.persistence.ConnectionPool`, de modo que no ejecutan el módulo auditado; además, ni el commit posterior a P1.1 ni el worktree P1.2 modifican Project Manager o sus pruebas. La dependencia con CWD descrita arriba sí es un problema de integración separado, reproducido directamente.

## 6. Comandos e historial consultados

```text
Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'
git branch --show-current
git rev-parse HEAD
git status --short --untracked-files=all
Get-FileHash -Algorithm SHA256 CORE\persistence\__init__.py
git show HEAD:CORE/persistence/__init__.py
git --no-pager log --all --decorate -10 --date=iso-strict
git --no-pager reflog -12 --date=iso-strict
git --no-pager show --stat --summary 2b0a05f9faf05aadcdd8242d6a9d989b9789c057
git --no-pager diff 2dcaecc8f1bf7f8e39f024b2ff5560a8b7057cb3 2b0a05f9faf05aadcdd8242d6a9d989b9789c057 -- CORE/persistence/__init__.py
python -B -m pytest CORE/tests/test_persistence.py -q -p no:cacheprovider
python -B -m pytest CORE/tests/test_project_manager.py -q -p no:cacheprovider
git diff --check
```

No se ejecutaron migraciones, no se cambió de rama, no se realizaron commits y no se modificaron código ni pruebas.

## 7. Hallazgos y veredicto

Persistence P1.2 corrige los defectos P1.1 probados: rutas relativas del módulo, `:memory:`, creación de directorios y placeholder, preservación de datos, errores y atomicidad. Sin embargo, la integración de Project Manager continúa convirtiendo rutas relativas a rutas dependientes del CWD antes de invocar el pool. Eso hace que el comportamiento de rutas del consumidor no cumpla el objetivo de determinismo entre directorios de trabajo.

**Veredicto obligatorio: `REJECTED`** por el fallo reproducible de resolución de rutas en Project Manager. No se implementó ninguna corrección.
