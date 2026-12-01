# Investigacion de correcciones — SoftwareFactory v0.2.2 Fase A.1

Fecha: 2026-12-01
Repositorio: `I:\PROYECTOS\SoftwareFactory`
Rama: `feature/v022-phase-a-stabilization`
Commit auditado: `712afbdabce0f15a479c58c7d7a29fa585e6b72c`
Naturaleza: solo lectura; no se implementaron cambios ni se limpiaron archivos.

## 1. Resumen ejecutivo

Los ocho hallazgos no tienen una unica causa.

Confirmado:

1. Las funciones `create_task_v0_2()` y `list_tasks_v0_2()` existieron originalmente, pero estaban ausentes antes de la Fase A. Su ausencia es preexistente al commit `712afbd`.
2. `assign_agent()` existio en el commit original de Task Manager y sigue existiendo en el padre y en el estado actual.
3. `allowed_states` tenia por defecto tres estados antes de la Fase A. La correccion de Fase A lo cambio a una lista vacia: es una regresion nueva.
4. El bug de `excluded_dirs` existia antes de la Fase A.
5. La inconsistencia `name`/`app_name` existia antes de la Fase A.
6. Los helpers originales contenian sintaxis invalida, y el commit de Fase A elimino varios patrones temporales. El cambio es una correccion parcial con una posible perdida de `*.temp` y `*.swo`.
7. `DATA/config.json` no existia en el padre de `712afbd`; fue creado por ese commit.
8. El commit incorporo `.pyc` nuevos, pero tambien coexistian caches versionados con cpython-314 antes del commit.

El unico cambio semantico claro introducido por Fase A es el Validator. El resto son reparaciones sintacticas parciales y artefactos no autorizados.

## 2. Estado Git

- Rama activa: `feature/v022-phase-a-stabilization`.
- Working tree: limpio fuera del informe actual.
- Commit base inmediato: `712afbd^`.
- Commits relevantes:
  - `037a4c4`: introdujo Task Manager y sus wrappers.
  - `5dc2ba5`: remediacion del Validator.
  - `31cf2b6`: Project Manager.
  - `d10689f`: helpers PCM.
  - `712afbd`: Fase A.

## 3. Task Manager

### Estado actual

Clases:

- `Subtask`
- `Task`
- `TaskManagerOptions`
- `TaskManager`

Metodos existentes:

- `create_task`
- `edit_task`
- `create_subtask`
- `add_dependency`
- `_check_dependency_cycle`
- `update_priority`
- `set_criteria`
- `check_acceptance_criteria_complete`
- `can_mark_as_completed`
- `record_result`
- `_record_history`
- `change_state`
- `list_all_tasks`
- `get_task_by_id`
- `get_subtasks`
- `assign_agent`

### Contrato esperado por las pruebas

Las pruebas importan:

```python
from CORE.task_manager import (
    TaskManager,
    TASK_STATES,
    create_task_v0_2,
    list_tasks_v0_2,
)
```

Firmas observables en el commit original:

```python
def create_task_v0_2(
    project_id: int,
    title: str,
    description: str = None,
    priority: int = 5,
    state: str = "pending",
) -> Optional[Dict[str, Any]]:
```

Retorno observado:

- intenta crear una tarea mediante `TaskManager.create_task`;
- devuelve `{"id": task.id, "title": task.title}` cuando existe;
- devuelve `None` cuando no existe.

```python
def list_tasks_v0_2() -> List[Dict[str, Any]]:
```

Retorna `TaskManager.list_all_tasks()`.

`assign_agent(task_id, agent_id)` espera un `bool`.

### Historico

`037a4c4` definio los wrappers y `assign_agent`.

El commit padre `712afbd^` ya no contiene `create_task_v0_2` ni `list_tasks_v0_2`. Por tanto:

- la ausencia no fue introducida por Fase A;
- se introdujo antes de `712afbd`;
- Fase A no elimino ni modifico esas funciones;
- las pruebas llevan esperando contratos que dejaron de existir en el archivo actual.

### Dependencias reales

Task Manager depende de:

- `CORE.persistence.ConnectionPool`;
- una base `DATA/tasks.db`;
- tablas `tasks`, `subtasks`, `task_dependencies`, `task_criteria`, `task_history`.

No depende funcionalmente de PCM en su implementacion actual.

### Correccion minima propuesta

Agregar de nuevo:

```python
create_task_v0_2(...)
list_tasks_v0_2()
```

`assign_agent()` ya existe y no necesita ser recreado. Debe conservar su firma y comportamiento actual.

No modificar persistencia global ni integrar UUID/PCM-Core.

## 4. Validator

### Implementacion anterior

Antes de Fase A:

```python
allowed_states: List[ValidationState] = field(
    default_factory=lambda=[
        ValidationState.VALIDATION_PASSED,
        ValidationState.NEEDS_HUMAN_REVIEW,
        ValidationState.VALIDATION_FAILED,
    ]
)
```

No se permitian por defecto `PENDING_VALIDATION` ni `VALIDATION_RUNNING` como estados en ese campo. El contrato original indica tres estados terminales o de decision.

### Implementacion actual

```python
allowed_states: List[ValidationState] = field(
    default_factory=list
)
```

Esto elimina el comportamiento original sin una necesidad sintactica que lo justifique.

### Consumidores

No se encontro una referencia funcional a `allowed_states` fuera de la propia dataclass. Puede no estar consumido actualmente, pero sigue siendo parte del contrato publico de `ValidationConfiguration`.

La correccion minima es sintacticamente valida y conserva el contrato:

```python
allowed_states: List[ValidationState] = field(
    default_factory=lambda: [
        ValidationState.VALIDATION_PASSED,
        ValidationState.NEEDS_HUMAN_REVIEW,
        ValidationState.VALIDATION_FAILED,
    ]
)
```

Esto no implementa SHA256, validacion semantica ni gate de completado.

## 5. Project Manager

### Defecto confirmado

En `_scan_project_for_inventory()`:

```python
excluded_dirs = set(EXCLUDE_PATTERNS) + {
    f"{dir}/" for dir in excluded_dirs
}
```

`excluded_dirs` se usa en la comprension antes de haber sido asignado.

Los valores originales de `EXCLUDE_PATTERNS` incluyen:

- `.git`
- `.svn`
- `.hg`
- `.DS_Store`
- `Thumbs.db`
- `desktop.ini`
- `*.log`
- `*.tmp`
- `*.swp`
- `.pyc`
- `__pycache__`
- `.env`
- `.idea`
- `.vscode`

### Origen

El metodo ya contenia este bug en el padre de Fase A.

### Comportamiento esperado

- excluir directorios y archivos segun patrones;
- recorrer un directorio temporal;
- calcular inventario;
- no ejecutar sobre proyectos registrados.

### Correccion minima propuesta

Eliminar la autoconsulta de `excluded_dirs` y construir dos conjuntos separados:

```python
excluded_dirs = set(EXCLUDE_PATTERNS)
```

Si se requieren sufijos `/` y `\`, deben construirse a partir de nombres conocidos, no de la variable que se esta asignando.

No ampliar a PCM-Core ni a UUID.

## 6. Configuration

### Contrato actual

`AppConfig` contiene:

- `app_name`
- `version`
- `log_level`
- `database_path`
- `enable_caching`

Valores predeterminados:

- `app_name="SoftwareFactory"`
- `version="0.1.0"`
- `log_level="INFO"`
- `database_path=SOFTWAREFACTORY_DB_PATH o DATA/softwarefactory.db`
- `enable_caching=True`

### Discrepancia

`from_file()` construye `cls(**data)`. Por tanto espera `app_name`.

`to_json()` escribe `name`.

Una prueba existente usa JSON con `name` y espera que `app_name` reciba ese valor.

La inconsistencia existe antes de Fase A.

### DATA/config.json

Contenido actual:

```json
{
  "name": "SoftwareFactory",
  "version": "0.1.0",
  "log_level": "INFO",
  "database_path": "DATA/softwarefactory.db",
  "enable_caching": true
}
```

No se encontro una referencia al archivo por nombre en el codigo.

Origen:

- no existia en el padre de `712afbd`;
- fue creado por `712afbd`;
- coincide con el formato generado por `to_json()`.

Puede tratarse de:

- artefacto generado por una prueba;
- o configuracion creada por una ejecucion local accidental.

No contiene secretos identificables ni rutas externas sensibles, pero no hay una referencia funcional que confirme que sea necesaria.

Clave canonica recomendada:

- `app_name`, por ser el nombre real del atributo Python.

Para compatibilidad temporal:

- aceptar tanto `app_name` como `name`;
- escribir `app_name`;
- documentar `name` como clave legacy.

No eliminar ni modificar el archivo hasta decidir su destino.

### Prueba aislada recomendada

Usar `tmp_path`:

1. crear JSON temporal con `app_name`;
2. cargar mediante `from_file`;
3. serializar en otro archivo temporal;
4. recargar;
5. comparar todos los atributos;
6. comprobar compatibilidad opcional con `name`.

No usar `DATA/config.json`.

## 7. PCM helpers

| Patron | Funcion | Original | Actual | Recomendacion |
|---|---|---:|---:|---|
| `*.pyc` | Bytecode Python | Si | Si | Conservar |
| `*.pyo` | Bytecode optimizado | Si | Si | Conservar |
| `*.class` | Bytecode Java | Si | Si | Conservar |
| `*.so` | Binario compartido | Si | Si | Conservar |
| `*.dll` | Biblioteca Windows | Si | Si | Conservar |
| `*.exe` | Ejecutable | Si | Si | Conservar |
| `/etc/*` | Ruta sistema | Si | Si | Conservar |
| `Thumbs.db` | Cache Windows | Si | Si | Conservar |
| `.DS_Store` | Metadata macOS | Si | Si | Conservar |
| `desktop.ini` | Metadata Windows | Si | Si | Conservar |
| `.gitignore` | Configuracion Git | Si | Si | Conservar |
| `.env` | Secretos | Si | Si | Conservar |
| `*.log` | Logs | Si | Si | Conservar |
| `*.tmp` | Temporal | Si | Si | Conservar |
| `*.temp` | Temporal alternativo | Si | No | Restaurar si el mecanismo lo usa |
| `*.bak` | Backup temporal | Si | Si | Conservar |
| `*.swp` | Swap de editor | Si | Si | Conservar |
| `*.swo` | Swap de Vim | Si | No | Restaurar |

### Validez del patron propuesto por PI

`*.{.tmp, .bak, .swp}` no es un glob valido en esta implementacion.

El mecanismo usa comparaciones basicas de nombre y sufijo dentro de `should_exclude()`, no una expansion brace glob. Los patrones deben quedar como cadenas separadas.

La correccion segura es:

```python
'*.tmp',
'*.temp',
'*.bak',
'*.swp',
'*.swo',
```

Los scanner actual usa practicamente el mismo conjunto, pero conserva `*.temp` y no `*.swo`.

## 8. Archivos fuera del alcance

### DATA/config.json

- estado: nuevo;
- origen: commit `712afbd`;
- codigo consumidor conocido: ninguno directo;
- decision: conservar temporalmente hasta una correccion A.1 aprobada y decidir si se reemplaza por una clave canonica.

### `.pyc` y `__pycache__`

Antes de Fase A ya existian caches cpython-314 versionados:

- `CORE/__pycache__/`;
- `CORE/agent_manager/__pycache__/`;
- `CORE/circuit_breaker/__pycache__/`;
- `CORE/operations_security/__pycache__/`;
- `CORE/persistence/__pycache__/`.

Fase A añadió caches cpython-311 y pytest:

- adaptadores;
- dashboard;
- AgentManager;
- ExecutionGateway;
- Persistence;
- ProjectManager;
- TaskManager;
- Validator;
- PCM helpers;
- pruebas.

No son evidencia funcional y no deben conservarse como fuentes.

## 9. Estado de `.gitignore`

El `.gitignore` actual tiene 0 bytes.

No existian reglas que excluyeran `.pyc` ni `__pycache__`.

Se recomienda una correccion posterior:

```gitignore
__pycache__/
*.py[cod]
.pytest_cache/
```

Esto forma parte de artefactos no autorizados y debe implementarse separadamente.

## 10. Pruebas existentes

### Ejecutadas

- AST de los seis archivos autorizados: PASS.
- Importaciones individuales de los seis modulos: PASS.
- Recoleccion de Configuration + ProjectManager + Dashboard: 17 casos encontrados antes de dos errores.
- Recoleccion del conjunto final: Task Manager/Orchestrator fallan.

### Bloqueados

- Task Manager: import `create_task_v0_2`.
- Orchestrator: import `get_agents_by_provider`.
- Project Manager: `excluded_dirs` solo puede verificarse con ejecucion temporal.
- Dashboard: dependencias reales de persistencia.
- Validator: hash y semantica fuera de alcance.
- PCM helpers: no se ejecuto el scanner sobre proyecto real.

### Inseguros

- Configuracion real.
- Task Manager real.
- ProjectManager real.
- pruebas PCM que crean o eliminan proyectos.
- pruebas CLI.
- pruebas E2E.

## 11. Correcciones propuestas

### Tarea A1 — Task Manager

Archivos:

- `CORE/task_manager/__init__.py`
- solo pruebas relacionadas si se requieren

Cambios:

- restaurar wrappers `create_task_v0_2` y `list_tasks_v0_2`;
- conservar `assign_agent`;
- no cambiar persistencia global.

### Tarea A2 — Validator

Archivo:

- `CORE/validator/__init__.py`

Cambios:

- restaurar `allowed_states` con la lista original mediante `lambda`;
- no cambiar otras validaciones.

### Tarea A3 — Project Manager

Archivo:

- `CORE/project_manager/__init__.py`

Cambios:

- inicializar `excluded_dirs` antes de usarlo;
- mantener el resto del escaneo.

### Tarea A4 — Configuration

Archivo:

- `CORE/configuration/__init__.py`

Cambios:

- aceptar `app_name` y `name`;
- serializar una clave canonica;
- mantener compatibilidad legacy.

### Tarea A5 — PCM helpers

Archivo:

- `PCM/src/pcm/utils/helpers.py`

Cambios:

- restaurar `*.temp`;
- restaurar `*.swo`;
- separar todos los patrones.

No modificar el scanner.

### Tarea B — Artefactos no autorizados

Archivos candidatos:

- `DATA/config.json`;
- cachés `__pycache__`;
- archivos `.pyc`.

Esta tarea requiere aprobacion expresa. No mezcla limpieza con correccion funcional.

## 12. Dependencias y orden

Orden recomendado:

1. Configuration.
2. PCM helpers.
3. Task Manager wrappers.
4. Validator allowed states.
5. Project Manager escaneo.
6. Ejecutar AST, imports y pruebas aisladas.
7. Aprobar limpieza.
8. Actualizar `.gitignore`.
9. Limpiar caches y decidir `DATA/config.json`.

No comenzar Fase B.

## 13. Riesgos

| Riesgo | Severidad | Evidencia |
|---|---|---|
| Retornar una tarea sin persistencia real | ALTA | `DATA/tasks.db` no existe |
| Dejar un allowed_states vacio | ALTA | codigo actual |
| Escanear con variable indefinida | CRITICA | comportamiento preexistente |
| Duplicar claves JSON | ALTA | `name` vs `app_name` |
| Modificar patrones PCM sin prueba | MEDIA | diferencia con scanner |
| Eliminar caches versionados con datos historicos | BAJA/MEDIA | caches previamente versionados |
| Perder DATA/config.json sin aprobacion | MEDIA | creacion reciente sin consumidor confirmado |

## 14. Criterios de aceptación

### Task Manager

- ambos wrappers importan;
- mantienen las firmas originales;
- pruebas aisladas alcanzan la clase real.

### Validator

- `ValidationConfiguration().allowed_states` devuelve los tres estados originales;
- no se implementa validacion semantica.

### Project Manager

- el escaneo temporal no falla;
- excluye directorios esperados.

### Configuration

- round-trip temporal con `app_name`;
- lectura legacy de `name`;
- serializacion canonica consistente.

### PCM helpers

- existen `*.temp` y `*.swo`;
- no se usa sintaxis brace invalida.

### Artefactos

- limpieza separada;
- aprobacion humana;
- `.gitignore` correcto;
- no eliminar datos persistentes.

## 15. Comandos recomendados

```powershell
python -B -m pytest --collect-only -p no:cacheprovider CORE/tests/test_task_manager.py
python -B -m pytest --collect-only -p no:cacheprovider CORE/tests/test_configuration.py
python -B -c "from CORE.validator import ValidationConfiguration; print([x.value for x in ValidationConfiguration(1).allowed_states])"
python -B -c "import ast, pathlib; ..."
```

Para PCM helpers:

```powershell
python -B -c "from PCM.src.pcm.utils.helpers import EXCLUDE_FILES; print(EXCLUDE_FILES)"
```
