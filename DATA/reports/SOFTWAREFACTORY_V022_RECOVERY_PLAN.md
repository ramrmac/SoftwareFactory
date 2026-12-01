# Plan maestro de recuperacion y depuracion — SoftwareFactory v0.2.2

Fecha: 2026-12-01
Repositorio: `I:\PROYECTOS\SoftwareFactory`
Base documental: `DATA/reports/SOFTWAREFACTORY_DISCREPANCY_AUDIT.md`

## 1. Resumen ejecutivo

SoftwareFactory v0.2.1 no puede considerarse una plataforma ejecutable end-to-end. La mayor parte del repositorio contiene contratos, modelos de datos y rutas parcialmente implementadas, pero varios archivos no compilan y existen dependencias inexistentes entre modulos.

No hay una ruta reproducible que demuestre:

- ejecucion real por PI + Ollama;
- timeout y cancelacion tecnica;
- validacion SHA256 confiable;
- persistencia completa de tareas y ejecuciones;
- relacion canonica entre PCM y Core;
- autenticacion externa;
- fallback sobre agentes reales;
- recuperacion tras reinicio;
- paralelismo multiagente.

La recuperacion debe seguir un orden incremental. El primer objetivo no es v0.3: es recuperar compilacion, aislamiento de pruebas e interfaces minimas.

## 2. Estado real de SoftwareFactory v0.2.1

Estado observado:

- Rama Git: `SoftwareFactory-v0.2.1`.
- Los archivos clave no forman un conjunto compilable:
  - `CORE/task_manager/__init__.py`;
  - `CORE/validator/__init__.py`;
  - `CORE/dashboard/__init__.py`;
  - `PCM/src/pcm/utils/helpers.py`;
  - `DATA/reports/diagnose_v021.py`.
- `CORE/project_manager/__init__.py` usa `Any` sin importarlo.
- `CORE/orchestrator/__init__.py` importa `get_agents_by_provider`, que no existe.
- `CORE/orchestrator/__init__.py` importa `CORE.context`, que no existe.
- `CORE/dashboard/__init__.py` contiene una f-string invalida y llama a `Pool.get_pool()`, inexistente.
- El gateway activo no controla procesos reales.
- El gateway alternativo `.enforced` no esta conectado.
- El fallback contiene agentes ficticios.
- Las bases reales observadas tienen agentes=0, proyectos PCM=1 y roles/permisos persistidos.
- La suite pytest no puede recopilarse completamente.

Clasificacion global: **PARCIAL / DEFECTUOSO**.

## 3. Decisiones arquitectonicas y contradicciones

### 3.1 Hipotesis aprobadas para planificacion

Las siguientes decisiones se toman como especificacion de recuperacion, pero requieren aprobacion humana antes de implementarlas:

- PCM es la fuente canonica de proyectos.
- Core administra tareas, ejecuciones, resultados y coordinacion.
- Un Project ID global sera unico y estable.
- Core no leerá tablas internas de PCM.
- PI + Ollama sera el primer adaptador real.
- Los adaptadores compartiran un contrato comun.
- No habra task `completed` sin criterios, evidencia, Validator y persistencia.
- Los cambios del repositorio se haran en worktrees o ramas aisladas.
- El paralelismo queda aplazado.

### 3.2 Contradicciones comprobadas

| Contradiccion | Evidencia | Resolucion propuesta |
|---|---|---|
| PCM independiente vs identificadores Core | dos bases y IDs locales | interfaz publica Project ID |
| Execution Gateway alternativo vs activo | `.enforced` no importado | integrar o declarar obsoleto despues de comparar |
| AgentManager real vs fallback ficticio | names agent_b/c/alt | fallback basado en AgentManager |
| Orchestrator selecciona un agente pero ejecuta otro | provider fijo continue:gpl | usar el agente seleccionado |
| Autenticacion server-side vs user_id local | sin identidad externa | agregar sesion/identidad verificada |
| Auditoria completa vs metodos incompletos | variables no definidas y tablas ausentes | reparar operaciones de log |

## 4. Inventario de modulos

### Project Manager

| Campo | Informacion |
|---|---|
| Modulo | Project Manager |
| Archivos | `CORE/project_manager/__init__.py`, `CORE/persistence/__init__.py` |
| Estado | DEFECTUOSO |
| Evidencia | `Any` no importado en lineas de tipo; variable `excluded_dirs` usada antes de inicializarse |
| Dependencias | Persistence y filesystem |
| Errores | no importa, escaneo inconsistente, ID no canonico |
| Reutilizacion | CRUD conceptual y deteccion de lenguaje |
| Modificaciones | reparar tipos, esquema, escaneo y contrato |
| Reemplazo | no; corregir capa |
| Riesgo | CRITICO |
| Pruebas | importacion, registro temporal, escaneo temporal, remocion temporal |

### PCM

| Campo | Informacion |
|---|---|
| Modulo | PCM |
| Archivos | `PCM/src/pcm/core/__init__.py`, `PCM/src/pcm/storage/database.py`, `PCM/src/pcm/context/__init__.py`, `PCM/src/pcm/scanner/scan.py` |
| Estado | PARCIAL |
| Evidencia | base independiente, contexto por tarea y scanner existentes |
| Dependencias | SQLite y filesystem |
| Errores | rutas DB inconsistentes, contexto sin contrato Core, helper con SyntaxError |
| Reutilizacion | scanner y persistencia de contexto |
| Modificaciones | API publica estable y traduccion de Project ID |
| Reemplazo | no; separar interfaz publica de storage |
| Riesgo | ALTO |
| Pruebas | registro temporal, analisis incremental seguro, contexto vinculado |

### Agent Manager

| Campo | Informacion |
|---|---|
| Modulo | Agent Manager |
| Archivos | `CORE/agent_manager/__init__.py`, `CORE/adapters/__init__.py`, `CORE/adapters/*.py` |
| Estado | PARCIAL |
| Evidencia | CRUD definido; `DATA/agents.db` tiene 0 filas |
| Dependencias | SQLite y adaptadores |
| Errores | registro generico y capacidades no normalizadas |
| Reutilizacion | esquema y metodos de consulta |
| Modificaciones | normalizar capabilities, disponibilidad y model/provider |
| Reemplazo | no |
| Riesgo | ALTO |
| Pruebas | registro temporal, activacion, estados, ausencia |

### Task Manager

| Campo | Informacion |
|---|---|
| Modulo | Task Manager |
| Archivos | `CORE/task_manager/__init__.py` |
| Estado | DEFECTUOSO |
| Evidencia | lista `VALIDATION_STATES` sin cierre correcto |
| Dependencias | Persistence, Project Manager, Validator |
| Errores | sintaxis, funciones declaradas por pruebas inexistentes, IDs sin contrato |
| Reutilizacion | estados, dependencias y criterios |
| Modificaciones | reparar modulo y gate de finalizacion |
| Reemplazo | no |
| Riesgo | CRITICO |
| Pruebas | CRUD temporal, dependencias ciclicas, criterios y completado |

### Orchestrator

| Campo | Informacion |
|---|---|
| Modulo | Central Orchestrator |
| Archivos | `CORE/orchestrator/__init__.py` |
| Estado | DEFECTUOSO |
| Evidencia | import inexistente y provider fijo `continue:gpl` |
| Dependencias | Task Manager, Project Manager, Agent Manager, Gateway, Validator |
| Errores | seleccion inconsistente, falso completado |
| Reutilizacion | maquina de estados basica |
| Modificaciones | inyectar contratos y eliminar simulacion |
| Reemplazo | parcial; reimplementar solo flujo principal si persisten bloqueos |
| Riesgo | CRITICO |
| Pruebas | seleccion, provider/modelo, fallo, validator gate |

### Execution Gateway

| Campo | Informacion |
|---|---|
| Modulo | Execution Gateway |
| Archivos | `CORE/execution_gateway/__init__.py`, `CORE/execution_gateway/__init__.py.enforced` |
| Estado | PARCIAL |
| Evidencia | gateway activo sin proceso real; `.enforced` desconectado |
| Dependencias | adaptador, persistencia, proceso/sandbox |
| Errores | no existe interfaz homogenea de ejecucion |
| Reutilizacion | adaptador HTTP existente como referencia |
| Modificaciones | contrato comun, handle, timeout y cancelacion |
| Reemplazo | conservar clase central, integrar un executor probado |
| Riesgo | CRITICO |
| Pruebas | mock subprocess, timeout real, cancellation, uso del proveedor |

### Adaptadores

| Campo | Informacion |
|---|---|
| Modulo | Adaptadores |
| Archivos | `CORE/adapters/*.py`, metodos de adaptadores en gateway |
| Estado | PARCIAL |
| Evidencia | capacidades declarativas, sin ejecucion homogenea |
| Dependencias | proveedor externo o Ollama |
| Errores | metodos no cumplen contrato unico |
| Reutilizacion | PI puede convertirse en primer activo |
| Modificaciones | implementar adapter real y desactivar simulaciones |
| Reemplazo | no reconstruir todos |
| Riesgo | ALTO |

### Validator

| Campo | Informacion |
|---|---|
| Modulo | Validator |
| Archivos | `CORE/validator/__init__.py` |
| Estado | DEFECTUOSO |
| Evidencia | SyntaxError y logica SHA256 sin comparacion |
| Dependencias | Task Manager, Evidence Store, filesystem |
| Errores | estado passed no coincide con hash |
| Reutilizacion | dataclasses conceptuales despues de reparar |
| Modificaciones | sintaxis, hash canonico, estados y gate |
| Reemplazo | parcial si persisten errores |
| Riesgo | CRITICO |
| Pruebas | hash correcto, hash incorrecto, cambios posteriores |

### Circuit Breaker y fallback

| Campo | Informacion |
|---|---|
| Modulos | Circuit Breaker, Task Fallback |
| Archivos | `CORE/circuit_breaker/__init__.py` |
| Estado | PARCIAL |
| Evidencia | nombres ficticios, constructor incompleto |
| Dependencias | AgentManager, Execution Gateway, TaskManager |
| Errores | no reintenta ejecucion real ni mantiene lease |
| Reutilizacion | estados basicos |
| Modificaciones | integrar tras tener agente real |
| Reemplazo | no necesario antes de fase C |
| Riesgo | ALTO |

### Persistence

| Campo | Informacion |
|---|---|
| Modulo | Persistence |
| Archivos | `CORE/persistence/__init__.py` |
| Estado | DEFECTUOSO |
| Evidencia | `get_connection()` usa variable `db_path` inexistente |
| Dependencias | SQLite |
| Errores | no es pool real |
| Reutilizacion | esquema general |
| Modificaciones | API por instancia o reemplazo de conexiones |
| Reemplazo | si se implementa repository layer |
| Riesgo | CRITICO |

### Operations Security

| Campo | Informacion |
|---|---|
| Modulo | Operations Security |
| Archivos | `CORE/operations_security/__init__.py`, `DATA/schema_operations_security.sql` |
| Estado | PARCIAL |
| Evidencia | roles/permisos reales; identidad solo numerica |
| Dependencias | autenticacion, auditoria, proyecto |
| Errores | argumentos faltantes y ausencia de gate central |
| Reutilizacion | tablas y matriz conceptual |
| Modificaciones | identidad, permisos por proyecto, log robusto |
| Reemplazo | no |
| Riesgo | CRITICO |

### Audit, logs y reporting

| Campo | Informacion |
|---|---|
| Modulos | Events, Audit Manager, Reporting |
| Archivos | `CORE/events/__init__.py`, `CORE/operations_security/__init__.py`, `CORE/reporting/__init__.py` |
| Estado | PARCIAL |
| Evidencia | logs JSON y metodos declarados |
| Dependencias | persistencia y Execution ID |
| Errores | formatos separados y metodos incompletos |
| Reutilizacion | eventos como entrada de observabilidad |
| Modificaciones | evento canonico persistente |
| Riesgo | ALTO |

### Recovery y Health

| Campo | Informacion |
|---|---|
| Modulos | Recovery Manager, Health Monitor |
| Archivos | `CORE/operations_security/__init__.py` |
| Estado | NO IMPLEMENTADO funcionalmente |
| Evidencia | no carga ejecuciones ni procesos |
| Dependencias | ledger de ejecucion |
| Modificaciones | crear recovery solo despues de persistencia |
| Riesgo | CRITICO |

### Dashboard

| Campo | Informacion |
|---|---|
| Modulo | Dashboard |
| Archivos | `CORE/dashboard/__init__.py` |
| Estado | DEFECTUOSO |
| Evidencia | f-string invalida y `get_pool()` inexistente |
| Dependencias | Task Manager, Agent Manager, Persistence |
| Reutilizacion | vista terminal conceptual |
| Riesgo | MEDIO |

### CLI

| Campo | Informacion |
|---|---|
| Modulo | CLI |
| Archivos | `INTERFACES/cli/core.py` |
| Estado | PARCIAL |
| Evidencia | argumentos incompletos y metodos declarados |
| Dependencias | Project Manager y Reporting |
| Reutilizacion | COMANDOS basicos |
| Riesgo | MEDIO |

### Configuracion

| Campo | Informacion |
|---|---|
| Modulo | Configuration |
| Archivos | `CORE/configuration/__init__.py` |
| Estado | PARCIAL |
| Evidencia | `to_json()` genera `name`; `from_file()` espera `app_name` |
| Reutilizacion | dataclass base |
| Modificaciones | contrato unico JSON |
| Riesgo | MEDIO |

### Pruebas

| Campo | Informacion |
|---|---|
| Modulo | Pruebas |
| Archivos | `CORE/tests/*.py`, `DATA/tests/*.py`, scripts historicos |
| Estado | DEFECTUOSO |
| Evidencia | no se recopila toda la suite |
| Dependencias | modulos reparados y fixtures |
| Riesgo | CRITICO |

## 5. Dependencias

La cadena critica es:

```text
compilacion e imports
  -> persistencia/IDs
  -> ejecucion real PI/Ollama
  -> registro de Execution ID
  -> Validator/evidencia
  -> gate Task completed
  -> Orchestrator real
  -> fallback/circuit breaker
  -> seguridad
  -> recovery
  -> scheduler y paralelismo
```

PCM debe preceder a las referencias canonicas de proyecto. La persistencia debe preceder a Orchestrator y Gateway. El Gateway debe preceder al Orchestrator real. El Validator debe preceder al gate de completed. La seguridad debe preceder a cualquier ejecucion fuera de fixtures.

## 6. Plan de recuperacion por fases

### Fase A — Estabilizacion del codigo

Objetivo:

- Recuperar imports y sintaxis.
- Permitir una ejecucion basica y reproducible de pytest.

Problemas resueltos:

- 5 archivos con errores AST:
  - dashboard;
  - task_manager;
  - validator;
  - helper PCM;
  - script diagnostico.
- import de `Any`;
- incompatibilidad de AppConfig.

Archivos principales:

- `CORE/task_manager/__init__.py`
- `CORE/validator/__init__.py`
- `CORE/dashboard/__init__.py`
- `CORE/project_manager/__init__.py`
- `CORE/configuration/__init__.py`
- `PCM/src/pcm/utils/helpers.py`
- `DATA/reports/diagnose_v021.py` solo si se decide conservar como ejecutable; no editar Markdown.

Dependencias: ninguna.

Orden:

1. Reparar errores de sintaxis.
2. Reparar imports y tipos.
3. Crear fixtures temporales.
4. Ejecutar AST parse.
5. Ejecutar pruebas unitarias aisladas.

Resultado esperado:

- todos los modulos relevantes compilan;
- pytest puede recopilar el conjunto base;
- no se crean bases o proyectos reales.

Pruebas unitarias:

- AST de todos los Python;
- import de modulos;
- AppConfig round trip;
- sintaxis de dashboard;
- sintaxis de helper PCM.

Pruebas de integracion:

- import conjunto Core;
- inicializacion en directorio temporal;
- registro temporal de un proyecto.

Criterios de aceptación:

- 0 SyntaxError;
- 0 imports inexistentes en entrypoints principales;
- suite base ejecuta sin tocar datos reales.

Riesgos:

- corregir sintaxis sin verificar semantica;
- activar metodos inseguros al reparar imports.

Condicion para avanzar:

- suite aislada verde o fallos conocidos fuera del alcance.

Complejidad: MEDIA.

### Fase B — Identificadores y persistencia

Objetivo:

- establecer Project ID global, Task ID y Execution ID;
- reemplazar accesos ad hoc por repositorios claros;
- conectar Core con PCM mediante API publica.

Problemas resueltos:

- IDs locales incompatibles;
- DB no creadas o mal referenciadas;
- persistencia defectuosa.

Archivos principales:

- PCM core/storage/context;
- Project Manager;
- Task Manager;
- Persistence;
- configuration.

Dependencias: Fase A.

Orden:

1. definir Project ID canonico;
2. definir API PCM publica;
3. implementar persistencia temporal;
4. persistir tareas;
5. persistir ejecuciones;
6. migrar referencias actuales sin eliminar datos historicos.

Resultado:

- un proyecto tiene una sola identidad global;
- Core puede consultar su ruta y contexto sin SQL interno PCM;
- una tarea pertenece a un solo proyecto;
- una ejecucion tiene Execution ID persistido.

Pruebas unitarias:

- registro de proyecto;
- duplicado;
- ruta invalida;
- Task ID;
- Execution ID;
- persistencia reinicio.

Pruebas de integracion:

- PCM project -> Core task -> Execution ledger;
- cambio de proyecto no mezcla contexto.

Criterios:

- traduccion bidirecional comprobable;
- reinicio conserva identificadores;
- no se usa el ID local como ID global.

Riesgo:

- migracion de datos existentes;
- perdida de contexto.

Complejidad: ALTA.

### Fase C — Execution Gateway y PI + Ollama

Objetivo:

- ejecutar una tarea real minima con PI + Ollama;
- registrar proceso, timeout, resultado y cancelacion.

Archivos principales:

- `CORE/execution_gateway/__init__.py`;
- `CORE/adapters/pi_adapter.py`;
- Persistence.

Dependencias: fases A y B.

Orden:

1. contrato comun;
2. implementacion Ollama;
3. process handle;
4. timeout;
5. cancellation;
6. registro de consumo;
7. resultado verificable.

Resultado:

- una ejecucion crea Execution ID antes de iniciar;
- timeout termina o confirma terminacion;
- cancelacion termina o reporta estado no cancelable;
- el resultado tiene hash/contenido/ruta.

Pruebas unitarias:

- provider no disponible;
- timeout;
- cancelacion;
- resultado parcial;
- ejecucion fallida.

Pruebas de integracion:

- Ollama local en fixture;
- tarea temporal;
- workspace temporal.

Criterio:

- una ejecucion real repetible, trazable y limitada.

Riesgo:

- proceso real fuera de sandbox;
- API Ollama inaccesible;
- consumo indefinido.

Complejidad: ALTA.

### Fase D — Orchestrator

Objetivo:

- seleccionar un agente real;
- respetar provider/modelo;
- persistir el flujo.

Archivos:

- `CORE/orchestrator/__init__.py`;
- AgentManager;
- TaskManager;
- Gateway.

Dependencias: B y C.

Orden:

1. eliminar imports inexistentes;
2. obtener agent descriptor completo;
3. enviar al Gateway;
4. persistir estados;
5. gestionar fallos;
6. prohibir completed sin Validator.

Resultado:

- el agente seleccionado coincide con el ejecutado;
- no hay simulacion aceptada como success.

Pruebas:

- seleccion provider/modelo;
- agente inexistente;
- gateway falla;
- timeout;
- respuesta sin evidencia;
- completado valido.

Complejidad: ALTA.

### Fase E — Validator y finalizacion

Objetivo:

- demostrar evidencia y completado verificable.

Archivos:

- `CORE/validator/__init__.py`;
- TaskManager;
- Orchestrator;
- evidence store.

Dependencias: B y D.

Orden:

1. reparar sintaxis;
2. definir canonico de hash;
3. almacenar evidencia;
4. recalcular hash;
5. comparar expected hash;
6. integrar criterios;
7. gate completed.

Resultado:

- hash correcto pasa;
- hash incorrecto falla;
- archivo modificado falla;
- completed exige persistencia.

Pruebas:

- archivo correcto;
- archivo modificado;
- hash incorrecto;
- criterio pendiente;
- aprobacion humana pendiente.

Complejidad: ALTA.

### Fase F — Agent Manager y resiliencia

Objetivo:

- sustituir fallback ficticio por registro real.

Archivos:

- AgentManager;
- Circuit Breaker;
- fallback.

Dependencias: C y D.

Resultado:

- fallback solo entre agentes registrados y disponibles;
- circuit breaker afecta la siguiente ejecucion;
- no hay duplicacion.

Complejidad: ALTA.

### Fase G — Seguridad

Objetivo:

- identidad y permisos minimos centralizados.

Archivos:

- Operations Security;
- schema SQL;
- Orchestrator;
- Gateway;
- TaskManager.

Dependencias: D y E.

Resultado:

- operaciones requieren identidad;
- permisos consideran proyecto y accion;
- aprobaciones quedan persistidas;
- auditoria registra los campos reales.

Complejidad: ALTA.

### Fase H — Recuperacion

Objetivo:

- reanudar o marcar una ejecucion despues de reinicio.

Archivos:

- nuevo ledger o persistencia existente;
- RecoveryManager;
- Orchestrator;
- Gateway.

Dependencias: B, C y D.

Resultado:

- ejecuciones huérfanas son detectables;
- no se duplica una ejecucion activa;
- reanudacion o fallo es persistido.

Complejidad: ALTA.

### Fase I — Escalabilidad futura

Objetivo:

- preparar ejecucion concurrente solo despues de todo lo anterior.

Archivos futuros:

- scheduler;
- cola;
- leases;
- workspace manager.

Complejidad: ALTA.

Solo debe iniciar despues de cerrar C-H.

## 7. Contratos tecnicos

### 7.1 Project ID

```text
ProjectId: UUID o entero global persistido por PCM

register_project(path, name) -> ProjectDescriptor
get_project(project_id) -> ProjectDescriptor | None
resolve_project(path) -> ProjectId
```

Core no accede a tablas PCM.

### 7.2 Task ID

```text
TaskId: entero global persistente

create_task(project_id, title, description, criteria) -> Task
change_state(task_id, state, actor, evidence_id) -> StateTransition
can_complete(task_id) -> CompletionDecision
```

### 7.3 Execution ID

```text
ExecutionId: UUID

start_execution(task_id, agent_id, project_id, context_hash) -> ExecutionRecord
finish_execution(execution_id, outcome) -> ExecutionRecord
cancel_execution(execution_id) -> CancellationResult
```

### 7.4 Persistence

Debe exponer:

```text
get_connection(database_name)
with_transaction(database_name)
integrity_check(database_name)
```

La implementacion actual no debe reutilizarse sin corregir `db_path`.

### 7.5 AgentExecutionAdapter

```text
prepare(task, context) -> PreparedExecution
execute(prepared) -> ExecutionHandle
status(execution_id) -> ExecutionStatus
collect(execution_id) -> ExecutionResult
cancel(execution_id) -> CancellationResult
capabilities() -> AgentCapabilities
health() -> HealthStatus
```

### 7.6 Execution Gateway

```text
dispatch(agent_id, task, context, limits) -> ExecutionHandle
wait(handle, timeout) -> ExecutionResult
cancel(handle) -> bool
get_status(handle) -> ExecutionStatus
```

### 7.7 Orchestrator

```text
process_task(task_id) -> OrchestrationResult
select_agent(task, capabilities) -> AgentDescriptor
prepare_context(task_id, project_id) -> ContextPackage
validate_completion(task_id, evidence) -> ValidationDecision
```

### 7.8 Resultado de ejecucion

```text
ExecutionResult {
    execution_id,
    success,
    status,
    content,
    artifacts,
    stderr,
    exit_code,
    started_at,
    finished_at,
    token_usage,
    timeout_observed,
    result_hash
}
```

### 7.9 Evidencia

```text
Evidence {
    evidence_id,
    task_id,
    execution_id,
    kind,
    content_hash,
    artifact_path,
    created_at,
    human_validated
}
```

### 7.10 Validator

```text
validate_evidence(evidence_id, expected_hash) -> EvidenceValidation
validate_acceptance_criteria(task_id) -> CriteriaValidation
can_complete(task_id) -> CompletionDecision
```

### 7.11 Estados de tareas

Estados canonicos recomendados:

- pending
- planned
- ready
- assigned
- executing
- validating
- needs_human_review
- completed
- failed
- cancelled
- blocked

### 7.12 Autorizacion

```text
authorize(identity, project_id, operation) -> AuthorizationDecision
```

### 7.13 Aprobacion humana

```text
request_approval(task_id, operation, reason) -> ApprovalRequest
approve(request_id, approver_identity) -> ApprovalDecision
```

### 7.14 Registro de ejecuciones

Debe persistir agente, modelo, proyecto, tarea, tiempos, estado, resultado, reintentos y errores.

### 7.15 Recuperacion

```text
scan_orphan_executions() -> ExecutionRecord[]
recover_execution(execution_id) -> RecoveryResult
mark_orphan_failed(execution_id, reason) -> bool
```

### Contratos reutilizables

Pueden conservarse conceptualmente:

- dataclasses de ExecutionStatus/ExecutionResult;
- tablas tasks/subtasks/dependencies;
- valid states;
- role_permissions.

Contratos que deben corregirse:

- Persistence;
- AgentExecutionAdapter;
- result hash;
- Project ID;
- Orchestrator;
- authorization.

## 8. Estrategia de pruebas

### Seguras y aisladas

- AST parse;
- imports;
- dataclasses;
- routing de estados;
- hash;
- funciones puras;
- fixtures temporales.

### Requieren base temporal

- Task Manager;
- AgentManager;
- Validator;
- Execution ledger;
- Operations Security;
- PCM storage.

### Requieren repositorio temporal

- scanner;
- worktree;
- validacion Git;
- evidencia de archivos.

### Requieren procesos externos

- Ollama;
- proceso timeout;
- cancellation;
- proceso huérfano.

### Requieren APIs o credenciales

- OpenRouter;
- GitHub Copilot;
- Claude;
- Codex;
- Antigravity.

No deben ejecutarse hasta que existan acuerdos y credenciales controladas.

### No deben ejecutarse todavia

- suite completa sobre bases reales;
- scripts E2E historicos;
- pruebas que hagan `git checkout`;
- test fallback que modifique ramas;
- pruebas PCM que creen o eliminen proyectos reales.

### Pruebas minimas por fase

Fase A:

- AST;
- imports;
- AppConfig.

Fase B:

- project/task/execution IDs;
- persistencia temporal;
- reinicio de proceso.

Fase C:

- Ollama real en fixture;
- timeout;
- cancellation.

Fase D:

- agente seleccionado;
- estado persistido;
- no completion invalido.

Fase E:

- hash correcto/incorrecto;
- AC;
- evidencia.

Fases F-H:

- fallback real;
- permisos;
- recovery.

## 9. Primera fase de implementacion

### Objetivo

Recuperar compilacion e imports basicos sin implementar v0.3 ni ejecucion multiagente.

### Archivos que podrá modificar PI + Ollama

Solo despues de aprobacion humana:

- `CORE/task_manager/__init__.py`
- `CORE/validator/__init__.py`
- `CORE/dashboard/__init__.py`
- `CORE/project_manager/__init__.py`
- `CORE/configuration/__init__.py`
- `PCM/src/pcm/utils/helpers.py`
- archivos de pruebas especificamente ligados a estos modulos

No se recomienda incluir el script de diagnostico Markdown en la primera fase.

### Archivos que no debe tocar

- Markdown bajo `DATA/reports/`;
- bases SQLite;
- archivos PCM registrados;
- adaptadores;
- Orchestrator;
- Execution Gateway;
- Operations Security;
- Circuit Breaker;
- `.gitignore`;
- archivos Git;
- datos de usuario.

### Cambios permitidos

- cerrar listas y estructuras;
- reparar imports;
- corregir f-strings;
- alinear AppConfig;
- reparar tipos;
- separar fixture temporal;
- eliminar referencias de codigo que impiden importar.

### Cambios prohibidos

- migraciones;
- nuevas funciones de ejecucion;
- modificar el fallback;
- modificar seguridad;
- integrar el gateway `.enforced`;
- ejecutar servicios externos;
- eliminar archivos;
- mover archivos;
- modificar reportes.

### Pruebas

- parsear todos los archivos Python;
- `pytest --collect-only` sobre tests aislados;
- AppConfig temporal;
- imports de modulos reparados;
- suite limitada sin bases reales.

### Criterios de aceptacion

- todos los modulos objetivo compilan;
- no se usa una base real;
- no se crea ni elimina proyecto real;
- pytest puede recopilar la suite objetivo;
- los cambios son reversibles;
- se documenta cada correccion.

### Evidencias necesarias

- diff exacto;
- salida AST;
- comando pytest exacto;
- numero de pruebas recopiladas;
- confirmacion de que no hay cambios en SQLite reales;
- reporte final de la fase.

## 10. Criterios de cierre v0.2.2

### Funcionalidad obligatoria

- Python compila;
- pytest aislado se recopila y pasa;
- Project/Task/Execution IDs persistidos;
- PCM-Core usa interfaz publica;
- PI + Ollama ejecuta una tarea real temporal;
- timeout real;
- cancellation real confirmada;
- evidencia hashida;
- Validator aprobado;
- Task completed bloqueado sin evidencia;
- permisos basicos centralizados;
- recovery detecta un proceso huérfano;
- no se generan falsos completados.

### Funcionalidad parcial aceptable

- otros proveedores declarados pero no ejecutables;
- dashboard limitado;
- CLI limitada;
- fallback limitado a los agentes reales probados;
- no paralelismo.

### Funcionalidad aplazada

- scheduler;
- cola concurrente;
- lease distribuido;
- multiagente paralelo;
- autenticacion OAuth;
- dashboard web;
- replicacion.

### Funcionalidad prohibida

- no activar paralelismo sin ledger y leases;
- no activar fallback ficticio;
- no declarar completed sin Validator;
- no usar el `.enforced` sin integracion probada;
- no ejecutar agentes fuera de workspace temporal.

## 11. Riesgos y decisiones pendientes

| Riesgo | Evidencia | Impacto | Recomendacion | Decision |
|---|---|---|---|---|
| perdida de contexto | IDs separados | CRITICO | canonical Project ID | humana |
| revision de datos existentes | bases historicas | ALTO | migracion en rama con backup | humana |
| ejecucion fuera de workspace | gateway sin sandbox | CRITICO | worktree temporal | humana |
| autorizacion debil | user_id numerico | CRITICO | identidad autenticada | humana |
| Validator falso positivo | hash no comparado | CRITICO | bloquear completion | tecnica |
| gateway alternativo confuso | .enforced desconectado | ALTO | conservar temporalmente y documentar | humana |
| eliminacion accidental | Markdown protegido | ALTO | prohibir movimientos/eliminaciones | ya definido |
| regresion de modulos | muchas fallas | ALTO | rama y suite aislada | humana |

## 12. Auditoria y plan de depuracion de archivos

### Clasificacion de Markdown

Todos los archivos `.md` se clasifican como **DOCUMENTACIÓN PROTEGIDA**. No se deben mover, editar ni eliminar.

Esto incluye README, reportes, planes, auditorias y cualquier documento temporal.

### Matriz de limpieza

| Archivo | Categoria | Funcion | Referencias | Riesgo | Accion propuesta |
|---|---|---|---|---|---|
| `CORE/execution_gateway/__init__.py.enforced` | ALTERNATIVO | enforcer v0.3 aislado | no conectado | ALTO | CONSERVAR Y DOCUMENTAR hasta evaluar integracion |
| `CORE/__pycache__/` | TEMPORAL | cache | Python runtime | MEDIO | CANDIDATO A ELIMINACION tras aprobacion |
| `PCM/*/__pycache__/` | TEMPORAL | cache | Python runtime | MEDIO | CANDIDATO A ELIMINACION |
| `CORE/*/__pycache__/` | TEMPORAL | cache | Python runtime | MEDIO | CANDIDATO A ELIMINACION |
| `PCM/src/pcm/utils/helpers.py` | DEFECTUOSO/ACTIVO posible | utilidades de exclusion | imports no confirmados | ALTO | REVISAR POSTERIORMENTE |
| `DATA/reports/diagnose_v021.py` | TEMPORAL/DIAGNOSTICO | genera diagnostico | reportes historicos | MEDIO | CONSERVAR hasta sustituir por suite |
| `DATA/reports/test_e2e_audit.py` | OBSOLETO/PRUEBA | auditoria por texto | no pytest confiable | ALTO | REVISAR POSTERIORMENTE |
| `DATA/tests/test_pcm_audit.py` | PRUEBA/POTENCIALMENTE ESCRITURA | auditoria PCM | no suite principal | ALTO | REQUIERE REPOSITORIO TEMPORAL |
| `DATA/tests/test_all_cli_commands.py` | PRUEBA/CLI | crea/elimina proyecto temporal | no base real | ALTO | REQUIERE SANDBOX |
| `CORE/tests/test_*` | ACTIVO | pytest | pytest | CRITICO | CONSERVAR; reparar y aislar |
| `DATA/agents.db` | PERSISTENTE | agentes | AgentManager | ALTO | CONSERVAR; no alterar sin migracion |
| `DATA/operations_security.db` | PERSISTENTE | roles/auditoria | security | ALTO | CONSERVAR; no modificar |
| `PCM/DATA/projects.db` | PERSISTENTE | PCM | PCM | ALTO | CONSERVAR; no migrar automaticamente |
| `BACKUPS/` | DESCONOCIDO/PERSISTENTE | copias | no confirmado | ALTO | CONSERVAR hasta inventario humano |
| `PCM/BACKUPS/` | DESCONOCIDO/PERSISTENTE | copias | no confirmado | ALTO | CONSERVAR hasta inventario humano |
| `LOGS/` | TEMPORAL/PERSISTENTE | logs | EventEmitter | MEDIO | CONSERVAR hasta definir retention |
| `TestProject/` | ESENCIAL DE PRUEBA | fixture historico | auditorias/test | MEDIO | CONSERVAR |
| `test_api_sdk.py` | DUPLICADO/DEMO | SDK demo | `core` inexistente | MEDIO | REVISAR POSTERIORMENTE |
| `verify_operations.py` | DIAGNOSTICO | verificacion | dependencias reales | MEDIO | CONSERVAR hasta reemplazar por pruebas |
| `.pyc` rastreados | TEMPORAL/PERSISTENTE no fuente | bytecode | runtime | BAJO | CANDIDATO A ELIMINACION |
| `PCM/DATA/projects/proyecto-*` | PERSISTENTE/PRUEBA | datos PCM | scanner/PCM | ALTO | CONSERVAR hasta aprobar sandbox |

### Orden seguro de limpieza

1. Mantener todos los archivos y datos existentes.
2. Recuperar el nucleo y crear suite temporal.
3. Ejecutar regresion completa.
4. Inventariar referencias e informacion persistente.
5. Crear rama dedicada.
6. Mover solo artefactos temporales generados por la depuracion a un archivo externo aprobado.
7. Solicitar aprobacion humana para eliminacion o movimiento.
8. Crear respaldo o confirmacion reversible.
9. Re-ejecutar regresion.

Ninguna limpieza debe mezclarse con las fases funcionales.

## 13. Dependencias y recomendaciones finales

No conviene reconstruir los modulos desde cero. Conviene reparar y normalizar:

- compilacion;
- persistence;
- Project IDs;
- adapter contract;
- real execution;
- evidence;
- completion gate;
- security;
- recovery.

El `.enforced` debe conservarse hasta decidir si su logica se integra o se reemplaza. No debe eliminarse ni usarse como ruta activa sin pruebas.
