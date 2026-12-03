# SoftwareFactory v0.2.2 — Task Manager P1 correction

**Estado: PARTIAL**

## Identificación y protección del repositorio

Registro inicial: 2026-12-02 18:11:16 -06:00 (America/Mexico_City).

| Dato | Inicial | Final |
|---|---|---|
| Rama | `feature/v022-phase-a-stabilization` | `feature/v022-phase-a-stabilization` |
| HEAD | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` |

El working tree ya tenía cambios antes de esta tarea. Su estado completo inicial y final conservó las modificaciones ajenas, incluidas `CORE/persistence/__init__.py`, `CORE/project_manager/__init__.py`, `CORE/tests/test_project_manager.py`, los bytecode modificados, las eliminaciones de `DATA/agents.db` y `DATA/operations_security.db`, los reportes preexistentes y `DATA/tasks.db` no rastreada. No se ejecutaron operaciones destructivas, no se cambió rama ni se creó commit.

| Archivo autorizado | SHA-256 inicial | SHA-256 final |
|---|---|---|
| `CORE/task_manager/__init__.py` | `BDD709DAF2098F284B0AA8532663144115E9C87DA77B415C0C506509CF296C95` | `33C7D2ACBFFF171C82221707DF124F0583EE839C24D389F256E2A706343B3194` |
| `CORE/tests/test_task_manager.py` | `5A3C65BCD8912C0377FFF41D05A1659C858B9C90101F1B19E2497468746ACAA3` | `4B9767776105E5FE8E6CE5D281EB870B959AE33D6C61798D6BA9FE13B510DD6B` |

Estado inicial y final de bases protegidas: `DATA/tasks.db` existía, `DATA/agents.db` no existía y `DATA/softwarefactory.db` no existía. No se abrió ni consultó ninguna de esas rutas. Las pruebas sólo usaron archivos bajo directorios temporales del sistema.

## Archivos modificados

- `CORE/task_manager/__init__.py`
- `CORE/tests/test_task_manager.py`
- `DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_CORRECTION.md` (este reporte)

## Correcciones implementadas

- La inicialización con `create_db=True` crea las cinco tablas en una transacción `BEGIN IMMEDIATE`; completa esquemas parciales con `CREATE TABLE IF NOT EXISTS`, revierte un error y propaga la excepción. La conexión y el cursor se cierran en `finally`. `create_db=False` no conecta ni crea la base.
- `create_task` valida antes de abrir SQLite y confirma tarea e historial en la misma transacción. Un error SQL se propaga, hace rollback y cierra la conexión y el cursor. `_record_history` reutiliza la conexión de la creación; cuando opera por separado, administra su propia transacción y recursos.
- `_execute_query`, `_execute_with_commit`, `list_all_tasks` y `get_task_by_id` cierran cursores y conexiones. El helper de escritura revierte errores. Los errores de lectura ya no se convierten en valores vacíos. `get_task_by_id` consulta por ID directamente y conserva el formato de seis campos.
- Las pruebas usan `TemporaryDirectory` y cierran conexiones auxiliares con `contextlib.closing`. Los wrappers conservan firmas y retornos; sus pruebas sustituyen la factoría `TaskManager` para forzar una ruta temporal.
- Se reemplazaron afirmaciones sin evidencia por un trigger SQLite real para provocar un fallo de historial y por conexiones instrumentadas para contar aperturas, cierres, commits y rollbacks.

## Evidencia y resultados

La ruta protegida no aparece en el archivo de pruebas. La comprobación estática precedió a la suite Task Manager; el test de ambos wrappers sustituye la clase usada internamente antes de llamar a cualquiera de ellos.

Comando ejecutado para Task Manager:

```text
$static = Select-String -Path CORE/tests/test_task_manager.py -Pattern 'DATA[/\\](tasks|agents|softwarefactory)\.db'; if ($static) { $static; exit 2 }; python -B -m pytest CORE/tests/test_task_manager.py -q -p no:cacheprovider
```

Resultado: **21 passed**. Incluye inicialización de cinco tablas, `create_db=False`, reparación de tabla faltante sin alterar `tasks`, rollback DDL inducido por authorizer, inserción/lectura/lista vacía/ID inexistente, diez entradas inválidas, error SQL de trigger, acceso directo por ID, wrappers aislados y limpieza temporal.

Comando Persistence:

```text
python -B -m pytest CORE/tests/test_persistence.py -q -p no:cacheprovider
```

Resultado: **16 passed**.

Evidencia de ciclo de vida: las pruebas instrumentadas comprobaron igualdad de conexiones abiertas y cerradas después de una escritura correcta, al menos dos commits (inicialización e inserción) y cero rollbacks en éxito. Ante el trigger, comprobaron una conexión abierta y cerrada, un rollback, ningún commit de la operación fallida y cero filas parciales en `tasks`; al quitar el trigger, la escritura posterior tuvo éxito. El test DDL verificó una conexión cerrada tras la excepción, cero tablas parciales y una inicialización posterior exitosa.

Evidencia de aislamiento: la factoría temporal fue llamada dos veces para los wrappers; el resultado de creación conservó exactamente `id` y `title`, y el listado recuperó el registro persistido. La ruta temporal existía durante la prueba. El fixture verificó al finalizar que `TemporaryDirectory` eliminó el directorio y que el directorio de trabajo no cambió.

`git diff --check`: **sin errores**. Git mostró únicamente avisos de conversión LF/CRLF en el working tree.

## Limitaciones pendientes

La revisión detectó otros métodos heredados de subtareas, dependencias, criterios, edición y resultados que abren conexiones. Sus ciclos de vida y contratos no se modificaron en esta corrección limitada a los flujos P1 indicados y a sus helpers. Por ello, no se afirma que todos los métodos del módulo cumplan todavía el requisito global de cierre ante cualquier excepción. No se ejecutó la suite general del proyecto ni una auditoría independiente; no se implementó P2 y el estado no es `APPROVED`.
