# SoftwareFactory - Paquete de contexto tecnico

Fecha de inspeccion: 2026-12-01
Repositorio inspeccionado: `I:\PROYECTOS\SoftwareFactory`
Version real observada: v0.2.1, con implementaciones y un archivo experimental v0.3 sin integrar
Metodo: inspeccion no destructiva de archivos, codigo, pruebas, bases de datos SQLite y reportes. No se ejecutaron pruebas ni migraciones.

## 1. Resumen ejecutivo

SoftwareFactory es un sistema Python/SQLite con persistencia local, modulos independientes de gestion de proyectos, agentes, tareas, ejecucion, validacion, seguridad y un dashboard de terminal. Existe implementacion real para varios modelos de datos y operaciones, pero la orquestacion efectiva sigue siendo limitada y parte de la evidencia historica es declarativa o basada en inspeccion de texto.

La version de trabajo mas reciente es v0.2.1 segun el ultimo commit y el reporte de remediacion. No hay una version v0.3 activa como modulo principal: existe un archivo `CORE/execution_gateway/__init__.py.enforced` experimental y varios reportes hablan de v0.3, pero no reemplazan ni estan importados por `CORE/execution_gateway/__init__.py`.

El estado general debe clasificarse como **prototipo avanzado parcialmente operativo**, no como una fabrica multiagente de produccion.

## 2. Estado actual y version real

- Rama Git actual: `Dashboard`.
- Estado Git observado al inicio: limpio.
- Ultimo commit: `1e96e7a` (`v0.2.1`, 2026-12-01).
- Ramas locales observadas: Dashboard, BuildCore-AgentManager, BuildCore-ExectGateway, BuildCore-SoftwareFactoryCore, Orchestator-center, PCMv0.1/ESTABILIZACIONytLIBERACION, PCMv0.2/DESIGNPCM y main.
- Version declarada por codigo: mezcla de v0.1, v0.2 y v0.3.
- Version mas probable del conjunto operativo: v0.2.1.
- Hecho verificable: existen modulos y esquemas SQLite.
- Hecho no comprobado: ejecucion real multiagente, pruebas E2E completas y enforcement activo de limites.

No existe un unico manifiesto de version ni una migracion que identifique inequívocamente el codigo v0.2.1 como release completo.

## 3. Estructura del repositorio

### Directorios principales

| Ruta | Contenido real |
|---|---|
| `CORE/` | Modulos principales, adaptadores y pruebas unitarias |
| `CORE/adapters/` | Adaptadores declarados para PI/Ollama, Continue/OpenRouter, GitHub Copilot, Claude, Antigravity y Codex/ChatGPT |
| `PCM/` | Implementacion independiente de gestion de proyectos y contexto |
| `PCM/src/pcm/` | Context manager, scanner y storage v0.2 |
| `INTERFACES/cli/` | CLI incompleta/parcial |
| `DATA/` | Bases SQLite existentes, esquemas SQL y reportes |
| `DATA/reports/` | Evidencias y auditorias historicas |
| `DATA/tests/` | Pruebas/harnesses historicos |
| `CORE/tests/` | Pruebas pytest del nucleo |
| `docs/` | Arquitectura, contratos, roadmap y decisiones |
| `TestProject/` | Proyecto minimo de prueba |
| `LOGS/` | Directorio de logs en el arbol propuesto, sin codigo principal equivalente observado |

### Bases de datos observadas

| Base de datos | Estado real |
|---|---|
| `DATA/agents.db` | Existe; tabla `agents` y `sqlite_sequence`, 0 filas |
| `DATA/operations_security.db` | Existe; `role_permissions` con 11 filas y `user_roles` con 3 filas |
| `PCM/DATA/projects.db` | Existe; una fila en `projects`, tablas de archivos, analisis y cambios, pero tablas auxiliares en 0 filas |
| `DATA/softwarefactory.db` | No existe |
| `DATA/tasks.db` | No existe |
| `DATA/execution_gateway.db` | No existe |
| `DATA/validator.db` | No existe |
| `DATA/circuit_breaker.db` | No existe |

El archivo `CORE/persistence/__init__.py` contiene definiciones de esquema general, pero no se encontro una base `DATA/softwarefactory.db` creada actualmente.

## 4. Arquitectura implementada

### Modulos y estado

| Modulo | Estado real | Evidencia principal |
|---|---|---|
| Project Manager | PARCIALMENTE IMPLEMENTADO | Esquema y metodos CRUD en `CORE/project_manager/__init__.py` |
| Agent Manager | IMPLEMENTADO SIN PRUEBAS SUFICIENTES | Registro y consulta en `CORE/agent_manager/__init__.py`; DB sin agentes |
| Task Manager | IMPLEMENTADO SIN PRUEBAS SUFICIENTES | Dependencias, criterios y estados en `CORE/task_manager/__init__.py` |
| Execution Gateway | PARCIALMENTE IMPLEMENTADO | Adaptadores y metodos declarados; no hay evidencia de procesos externos |
| Orchestrator | PARCIALMENTE IMPLEMENTADO | Flujo secuencial/mock en `CORE/orchestrator/__init__.py` |
| Validator | PARCIALMENTE IMPLEMENTADO | Evidencias y SHA256 en `CORE/validator/__init__.py`; no hay DB/evidencias persistentes |
| Circuit Breaker | PARCIALMENTE IMPLEMENTADO | Estados y fallback declarados en `CORE/circuit_breaker/__init__.py` |
| Operations Security | PARCIALMENTE IMPLEMENTADO | Roles y tablas reales; metodos presentan defectos verificables |
| PCM | IMPLEMENTADO SIN PRUEBAS SUFICIENTES | Registro, escaneo y contextos en `PCM/src/pcm/` |
| Dashboard | PARCIALMENTE IMPLEMENTADO | Terminal basado en datos locales en `CORE/dashboard/__init__.py` |
| Reporting | PARCIALMENTE IMPLEMENTADO | Generacion declarada en `CORE/reporting/__init__.py` |
| Persistence | PARCIALMENTE IMPLEMENTADO | Pool defectuoso/incompleto en `CORE/persistence/__init__.py` |
| CLI | PARCIALMENTE IMPLEMENTADO | Entradas incompletas en `INTERFACES/cli/core.py` |
| Events | SOLO DECLARADO | Emisor basico en `CORE/events/__init__.py`; integracion limitada |
| Recovery Manager | PARCIALMENTE IMPLEMENTADO | Metodos de log y integridad, con defectos |

## 5. Estado detallado de cada modulo

### Project Manager

Responsabilidad: registro independiente de proyectos e inventario.

- Archivos: `CORE/project_manager/__init__.py`.
- Clase principal: `ProjectManager`, metodos `register_project()`, `get_project()`, `list_projects()`, `remove_project()` y escaneo.
- Dependencias: `CORE/persistence`, SQLite y sistema de archivos.
- Estado: parcialmente implementado.
- Problema observable: `register_project()` llama a `_scan_project_for_inventory(root_path, normalized_path)`, mientras el metodo usa el segundo argumento como identificador y contiene una definicion confusa de `excluded_dirs` que referencia la propia variable antes de inicializarla (`CORE/project_manager/__init__.py:107-120`).
- Persistencia: no existe `DATA/softwarefactory.db` antes de crearla.
- Pruebas asociadas: `CORE/tests/test_project_manager.py`, seteadas sobre temporales o rutas especificas segun fixtures.

### Agent Manager

- Archivos: `CORE/agent_manager/__init__.py` y `CORE/adapters/*.py`.
- Clase: `AgentManager`; metodos `list_agents()`, `get_agent()`, `register_agent()`.
- Persistencia: `DATA/agents.db`.
- Estado real: esquema y CRUD definido; tabla de agentes con 0 filas.
- Tipos de integracion: automatic, semi_automatic, manual y disabled declarados en reportes/adaptadores.
- Limitaciones: el registro generico usa un ID calculado por hash y no garantiza colisiones ni registro coherente; no hay health check real conectado a proveedores.
- Pruebas: `CORE/tests/test_agent_manager.py`, principalmente estructura y compatibilidad.

### Task Manager

- Archivos: `CORE/task_manager/__init__.py`.
- Datos: tareas, subtareas, dependencias, criterios, historial y validacion.
- Funciones principales: `create_task`, `create_subtask`, `add_dependency`, `_check_dependency_cycle`, `set_criteria`, `can_mark_as_completed`, `record_result`, `change_state`.
- Estado: implementado estructuralmente.
- Completacion: `can_mark_as_completed()` exige resultado, estado de validacion permitido, aprobacion humana y criterios verificados.
- Defecto importante: no hay bloqueo de completacion central probado de extremo a extremo.
- Paralelismo: no existe scheduler ni worker pool en Task Manager.
- Persistencia: usa `DATA/tasks.db` si se invoca, pero ese archivo no existe actualmente.

### Execution Gateway

- Archivo principal: `CORE/execution_gateway/__init__.py`.
- Archivo experimental: `CORE/execution_gateway/__init__.py.enforced`.
- Adaptadores principales: PI/Ollama, Continue/OpenRouter, GitHub Copilot, Claude, Antigravity y ChatGPT/Codex.
- Operaciones declaradas:
  - PI/Ollama: preparacion y estado, sin terminal.
  - Continue/Claude: conexion, preparacion, dispatch, resultado y cancelacion declarados.
  - GitHub, Antigravity y ChatGPT: preparacion/estado o lectura, sin ejecucion directa declarada.
- Estado real: adaptadores estructurados, sin pruebas externas ejecutadas ni procesos reales confirmados.
- Cancellation: los metodos de adaptador solo registran en memoria o llaman APIs segun implementacion; no hay una terminacion general verificable de procesos.
- Timeout: el gateway principal declara 600 segundos pero no se observa un wrapper subprocess/thread de ejecucion real.
- El archivo `.enforced` contiene modelos de timeout, tokens, concurrencia y cancelacion, pero no es importado por el gateway activo.

### Orchestrator

- Archivo: `CORE/orchestrator/__init__.py`.
- Clase: `CentralOrchestrator`.
- Flujo: verifica proyecto, intenta contexto PCM, selecciona el primer agente de mayor prioridad declarada, fuerza el proveedor `continue:gpl`, recolecta un resultado fijo y lo valida superficialmente.
- Limitaciones:
  - la importacion PCM usa `CORE.context`, modulo que no existe como paquete del CORE;
  - la seleccion considera capacidades pero la ejecucion ignora el agente seleccionado y llama siempre a `continue:gpl`;
  - no consulta tareas reales de forma central;
  - no implementa un scheduler paralelo;
  - el bucle de monitoreo es una simulacion de recoleccion y no supervise una ejecucion real;
  - el resultado solo necesita contener la clave `result`.
- Estado: parcialmente implementado.

### Validator

- Archivo: `CORE/validator/__init__.py`.
- Dataclasses: `Evidence`, `ValidationState`, `ValidationResult`.
- Persistencia: `DATA/validator.db` declarado, pero ausente.
- Evidencias: genera markdown y SHA256 en `DATA/reports/validation_evidence`, carpeta tambien ausente.
- Defecto verificado:
  - `validate()` marca `passed` solo si `content` y `hash_value` son no vacios;
  - no compara `hash_value` contra el hash calculado ni contra el contenido del archivo;
  - fija el estado en `validation_passed` aunque `passed=0`;
  - por tanto puede registrar una validacion fallida con estado aprobado.
- Existen funciones separadas para existencia, compilacion y pruebas, pero no forman un pipeline automatico probado.

### Circuit Breaker y Fallback

- Archivos: `CORE/circuit_breaker/__init__.py`.
- Circuit breaker: persistencia declarada y metodos `record_failure`, `check_recovery`, `can_execute`.
- Fallback: `TaskFallbackManager` usa listas inventadas `agent_b`, `agent_c`, `agent_alt`, no usa el Agent Manager real.
- Problemas:
  - `TaskFallbackManager._circuit_breaker` no se inicializa en el constructor;
  - ejecuta operaciones sobre `DATA/circuit_breaker.db` y `DATA/tasks.db`, bases ausentes;
  - el contexto de rama usa `git checkout -b`, una operacion de trabajo no segura si se invoca realmente;
  - no hay integracion probada con Orchestrator.
- Estado: parcialmente implementado/declarativo.

### Operations Security

- Archivo: `CORE/operations_security/__init__.py`.
- Controles presentes:
  - `AuthenticationManager` con roles y permisos;
  - `AuditManager`;
  - `RecoveryManager`;
  - `HealthMonitor`;
  - matriz SQL con 11 permisos y 3 roles.
- Defectos observados:
  - `execute_with_auth_check()` llama a `check_permission(user_id)` sin el argumento obligatorio `permission_group`;
  - `AuditManager.log_operation_end()` usa `user_id` sin argumento ni variable definida;
  - `RecoveryManager.check_sqlite_integrity()` usa `con[1]` en lugar de acceder correctamente al cursor/resultado;
  - el health monitor usa datos estaticos `agent_a/b/c` y `_is_agent_connected()` devuelve conectado por defecto o desconectado ante excepcion;
  - no hay autenticacion de identidad externa ni secretos de sesion.
- Estado: controles basicos persistentes, con fallos ejecutables sin comprobacion.

### PCM

- Archivo principal: `PCM/src/pcm/core/__init__.py`.
- Storage: `PCM/src/pcm/storage/database.py`.
- Scanner: `PCM/src/pcm/scanner/scan.py`.
- Contexto por tarea: `PCM/src/pcm/context/__init__.py`.
- Funciones reales:
  - registro de proyectos por ruta;
  - listado y consulta por ID;
  - escaneo de archivos y lenguajes;
  - persistencia en `PCM/DATA/projects.db`;
  - contextos por tarea con hash y referencias.
- Problemas:
  - el storage redefine `DB_PATH` dos veces, quedando en una ruta Unix-like `/i/PROYECTOS/...` luego de la primera ruta Windows;
  - los metodos de contexto contienen consultas y estructuras SQL potencialmente inconsistentes;
  - no hay integracion estable con `CORE.context`;
  - no se comprobaron dependencias, aislamiento ni invalidacion automatica al cambiar de proyecto.

### Dashboard

- Archivo: `CORE/dashboard/__init__.py`.
- Interfaz: terminal.
- Obtiene proyectos, agentes, tareas y intentos de leer logs reales.
- Problemas:
  - varias rutas sustituyen `DATA/` por `I:/PROYECTOS/`, produciendo rutas que no coinciden con la estructura actual;
  - llama a `TaskManager.list_tasks(filter_projects=[None])`, pero el metodo real expuesto es `list_all_tasks()`;
  - el codigo de ejecucion de log usa tablas y pool de forma inconsistente;
  - no tiene comandos interactivos ni control de permisos funcional.
- Estado: representacion parcial de datos reales, sin dashboard en tiempo real verificable.

### Persistence

- Archivo: `CORE/persistence/__init__.py`.
- `ConnectionPool.get_connection()` es un metodo de clase que referencia `db_path` no definido y no utiliza el `db_path` de la instancia.
- Se define conexion fresca mediante sqlite3 cuando no falla, pero el comportamiento no es pool real.
- Estado: util para muchas escrituras simples, no verificable como pool robusto.

### CLI

- Archivo: `INTERFACES/cli/core.py`.
- Comandos declarados: init, projects, scan, inventory, report, help.
- Deficiencias:
  - variables como `project_path`, `project_id`, `inventory` no estan vinculadas a argumentos en varios comandos;
  - `project_manager.register_project()` recibe argumentos incompatibles;
  - no hay parser argparse/click central completo;
  - no se encontro un entry point documentado estable.

## 6. PCM y gestion de contexto

Estado: parcialmente implementado y aislado del nucleo.

Datos recuperables:
- rutas y nombres de proyectos registrados;
- analisis basico de archivos;
- hashes y lenguajes;
- contextos por tarea si las tablas estan inicializadas;
- referencias a archivos si se completa el esquema.

Datos no confirmables:
- recuperacion completa de memoria semantica;
- dependencias entre contextos;
- invalidacion al cambiar proyecto;
- recuperacion de tareas pendientes tras reinicio;
- coherencia entre el ID PCM y el project_id del Core.

La base PCM es independiente: `PCM/DATA/projects.db`. Core usa principalmente `DATA/softwarefactory.db`, `DATA/tasks.db` y otros DB declarados. No se encontro una capa de adaptacion que traduzca IDs PCM/Core ni una interfaz compartida real.

## 7. Agentes y proveedores

| Proveedor | Integracion declarada | Ejecucion real comprobada |
|---|---|---|
| PI + Ollama | Adapter local/preparacion | NO |
| Continue + OpenRouter | Automatico/terminal declarado | NO |
| GitHub Copilot | Manual, sin terminal directo | NO |
| Claude Code | Automatico/terminal declarado | NO |
| Antigravity | Experimental/manual | NO |
| ChatGPT/Codex | Manual/sin terminal directo | NO |

Los modelos y contextos estan definidos como datos de adaptadores y constantes. `DATA/agents.db` no contiene agentes registrados.

La seleccion en Orchestrator toma todos los agentes devueltos, elige uno por una prioridad basada en terminal, pero luego ignora su provider y usa `continue:gpl`.

## 8. Task Manager y paralelismo

Existe persistencia de tareas, subtareas y dependencias, pero no hay DB activa ni ejecucion paralela implementada.

- Estados de tarea: pending, planned, ready_for_assignment, assigned, executing, review, completed, failed, blocked, cancelled.
- Dependencias: tabla y deteccion basica de ciclos.
- Prioridad: 1-10.
- Asignacion: campo `assigned_agent_id`, sin scheduler.
- Paralelismo: solo declaraciones de limite 5, sin worker pool ni lock de workspace.
- Recuperacion: campos y tablas declarados, no recuperacion probada.
- Duplicados: no se encontro una clave de idempotencia ni una tabla de ejecucion activa consultada por Orchestrator.

## 9. Execution Gateway

El gateway activo:
- registra adaptadores;
- comprueba habilitacion y operaciones soportadas;
- registra cancelaciones y conexiones;
- declara timeout 600 segundos;
- no inicia procesos locales ni contiene un timeout alrededor de `execute_task`.

El archivo `.enforced` contiene:
- timeout;
- token accounting;
- concurrencia;
- backoff;
- cancelacion con join/terminate;
- persistencia declarada.

Pero es un archivo alternativo. No es importado por `CORE/execution_gateway/__init__.py`, contiene referencias a APIs y metodos no confirmados y no existe una base `DATA/execution_gateway.db`.

Por tanto, los limites reales activos son inferiores a los declarados.

## 10. Orchestrator y Fallback

El flujo observable es:
1. verifica `project_id`;
2. busca proyecto;
3. intenta contexto PCM;
4. lista agentes;
5. selecciona uno por terminal/capacidad;
6. solicita aprobacion solo si el estado esta configurado;
7. ejecuta siempre `continue:gpl`;
8. recolecta un resultado literal;
9. valida solo que exista `result`;
10. marca el estado como completed.

No hay:
- preparacion real de paquetes PCM;
- reintento real asociado al resultado;
- reasignacion al agente seleccionado;
- fallback integrado;
- cancelacion tecnica;
- prevencion de ejecuciones duplicadas;
- recuperacion despues de reiniciar.

## 11. Validator

Puede registrar validaciones, evidencias y estados. Puede calcular SHA256 de strings o encabezados, y puede prohibir completacion segun campos de Task Manager.

No puede demostrar que:
- un test paso;
- un build compilo;
- un archivo coincida con su hash esperado;
- un resultado tenga validez semantica;
- los criterios de aceptacion se hayan verificado fuera de una escritura manual.

Un agente puede registrar `has_results=1` y luego el sistema puede aceptar el resultado si otro mecanismo escribe los estados correctos, pero no existe un pipeline obligatorio que pruebe que el contenido sea valido.

## 12. Seguridad y auditoria

Controles parcialmente presentes:
- roles ADMIN, OPERATOR y OBSERVER;
- matriz de 11 permisos;
- logs de operaciones y recuperacion;
- exclusion documental de secretos.

Limitaciones:
- no hay autenticacion de usuario real;
- no hay sesion o credencial;
- el usuario se representa por `user_id`;
- no hay aislamiento de proyectos por permisos;
- no hay validacion de entrada central para instrucciones de agentes;
- no hay sandbox de workspace;
- no hay cifrado;
- los metodos de Auditoria tienen variables/llamadas incompletas.

## 13. Dashboard

El dashboard es una interfaz terminal que refresca estructuras locales.

Informacion mostrada:
- proyectos;
- agentes;
- tareas;
- logs recientes.

No se comprobó que los logs y tareas se actualicen desde bases activas; hay llamadas a tablas o metodos inconsistentes. No hay permisos ni acciones interactivas completas.

## 14. Pruebas y resultados

### Definidas

- 62 casos/funciones pytest dentro de `CORE/tests/`:
  - Agent Manager: 11;
  - All: 3;
  - Dashboard: 11;
  - Orchestrator: 12;
  - Project Manager: 7;
  - Task Manager: 18.
- Pruebas/harnesses historicos:
  - `DATA/tests/test_pcm_audit.py`;
  - `DATA/tests/test_all_cli_commands.py`;
  - `DATA/reports/test_e2e_audit.py`;
  - `test_api_sdk.py`;
  - `verify_operations.py`.

No se ejecutaron pruebas en esta inspeccion conforme a las reglas obligatorias.

### Cobertura

No existe reporte confiable de cobertura. Los reportes que mencionan porcentajes no tienen artefactos de pytest/coverage asociados.

### Resultados historicos

- PCM reportado 13/14 o 93% en reportes historicos.
- Los scripts PCM incluyen operaciones de escritura, eliminacion y simulacion; no se verificaron sus resultados actuales.
- Las auditorias recientes usan principalmente busqueda de cadenas de texto en archivos, no ejecucion funcional.
- Los reportes que dicen PASSED no constituyen una ejecucion reproducible independiente.

## 15. Git y estado de cambios

- Rama actual: `Dashboard`.
- Working tree al inicio: limpio.
- Ultimo commit: `1e96e7a`.
- Este paquete genera un unico archivo nuevo en `DATA/reports/` y no modifica codigo o configuracion.
- No se realizaron checkout, reset, stash, merge, commit ni cambios sobre datos.

## 16. Auditorias y reportes

| Documento | Existencia | Observacion |
|---|---:|---|
| `SOFTWAREFACTORY_FINAL_AUDIT.md` | Existe | Auditoria antigua, contiene afirmaciones y un E2E no aprobado |
| `SOFTWAREFACTORY_V02_AUDIT.md` | Existe | Audita componentes por coincidencia de patrones |
| `REMEDIATION_PLAN_v0.2.md` | Existe | Plan, no evidencia ejecutada |
| `REMEDIATION_DEPENDENCIES.md` | Existe | Dependencias propuestas |
| `REMEDIATION_TEST_MATRIX.md` | Existe | Casos de prueba y snippets, no resultados ejecutados |
| `LIMIT_ENFORCEMENT_REPORT.md` | Existe | Atribuye v0.3 a archivo alternativo no integrado |
| `VALIDATOR_REMEDIATION_REPORT.md` | Existe | Documenta evidencia, no prueba el pipeline |
| `FALLBACK_RECOVERY_REPORT.md` | Existe | Describe fallback declarativo |
| `OPERATIONS_SECURITY_REPORT.md` | Existe | 4380 bytes, resume roles y permisos |
| `FALLBACK_RECOVERY_EVIDENCE.md` | Existe | 3458 bytes; evidencia mayormente declarativa |
| `SOFTWAREFACTORY_V021_REMEDIATION_REPORT.md` | Existe | Resume restricciones, mantiene varias pendientes |
| `V021_DIAGNOSTIC_REPORT.md` | Existe | Diagnostico posterior |
| `AUDIT_COMPLETE_REPORT.md` | Existe | Consolidacion historica basada en patrones |
| `EXECUTION_GATEWAY_REPORT.md` | Existe | Diseno por adaptador |
| `DASHBOARD_REPORT.md` | Existe | Pruebas declaradas |
| `AGENT_MANAGER_REPORT.md` | Existe | Resumen declarativo |
| `TASK_MANAGER_REPORT.md` | Existe | Resumen declarativo |
| `PCM_AUDIT_REPORT_COMPLETE.md` | Existe | Incluye scripts y resultados historicos |
| `PCM_V02_IMPLEMENTATION_REPORT.md` | Existe | Plan/documentacion PCM |

Los reportes tienen fechas inconsistentes o incompletas. Algunos usan `2024-01-XX`, otros `2025-01-01` y algunos 2026-12-01. El respaldo ejecutivo es principalmente codigo o reportes; no hay evidencia ejecutada independiente suficiente.

## 17. Riesgos y restricciones

| Riesgo | Modulo | Severidad | Evidencia | Consecuencia | Accion recomendada |
|---|---|---|---|---|---|
| Falso positivo de finalizacion | Orchestrator/Validator/Task Manager | CRITICA | `_validate_result` solo exige `result`; `validate()` acepta contenido+hash sin compararlo | Marcar completed sin verificar criterio | Integrar pipeline real y bloquear estado completed |
| Limites declarados no aplicados | Execution Gateway | CRITICA | Gateway activo no usa `.enforced` ni procesos con timeout | Sobrecarga o ejecuciones ilimitadas | Activar un enforcer probado como unica ruta |
| Proceso no cancelable | Execution Gateway | ALTA | cancellation solo registra/loguea en adaptadores | Trabajo continua tras cancelacion | Implementar identificadores de proceso y terminacion verificable |
| Contextos mezclados | PCM/Orchestrator | ALTA | imports `CORE.context` inexistentes y IDs independientes | tareas reciben contexto incorrecto | definir contrato unico project/task/context |
| Agentes simultaneos sobre workspace | Orchestrator/Task Manager | ALTA | no hay scheduler, locks ni aislamiento real | colisiones y cambios perdidos | implementar leases, aislamiento y workspace por tarea |
| Fallback usa agentes ficticios | Circuit Breaker | ALTA | `AVAILABLE_AGENTS = agent_b/c/alt` | reasignaciones no ejecutables | integrar AgentManager y capacidades reales |
| Reasignacion duplicada | Orchestrator/Fallback | ALTA | sin idempotencia ni ejecucion activa persistida | dos ejecuciones por misma tarea | ledger de ejecucion y claves idempotentes |
| Perdida de tareas tras reinicio | Task/Orchestrator | ALTA | DB declaradas no existen en estado actual | tareas no recuperables | persistir ejecuciones y crear proceso de recovery |
| Acceso no autorizado | Operations Security | ALTA | metodos auth tienen defectos y no hay identidad real | operaciones sensibles sin control | completar autenticacion y gates centrales |
| Auditoria incompleta | Operations Security | ALTA | metodos con variables indefinidas y tablas parcialmente no creadas | registros truncados o inexistentes | corregir schema y flujos de log |
| DB/Core inconsistente | Persistence/PCM | ALTA | bases multiples sin traduccion de ID | conflictos y reportes inconsistentes | inventario de persistencia y contrato de IDs |
| Dashboard presenta datos falsos o obsoletos | Dashboard | MEDIA | metodos y rutas inconsistentes | decisiones operativas incorrectas | conectores reales y health de datos |
| CLI no operativo | Interfaces | MEDIA | variables no vinculadas y argumentos incorrectos | operaciones manuales fallidas | restaurar parser y validacion |
| Unicode heredado | Scripts/reportes | MEDIA | restos de scripts y texto | fallos de reproducibilidad | normalizar UTF-8 y evitar salida con formato dependiente |

## 18. Capacidades faltantes

- integracion real con proveedores;
- scheduler paralelo;
- aislamiento de workspace;
- lease/idempotencia;
- cancellation real;
- timeout y token enforcement activo;
- validacion semantica y compilacion automatizada;
- aprobacion humana persistida;
- recuperacion de tareas;
- health checks conectados;
- autenticacion externa;
- matriz de permisos aplicada en todos los entrypoints;
- dashboard interactivo;
- CLI completa;
- cobertura reproducible;
- migraciones versionadas.

## 19. Recomendaciones de evolucion

### v0.2.1: cierre de restricciones

Correcciones necesarias:
1. definir y ejecutar el pipeline de validacion y completacion;
2. integrar una sola implementacion de timeout/cancelacion;
3. reparar PCM/Core y el registro de project/task IDs;
4. reparar Operations Security;
5. ejecutar y registrar pruebas unitarias reales;
6. eliminar o marcar claramente el codigo alternativo `.enforced`.

### v0.3: orquestacion robusta

Mejoras:
- persistencia central de ejecuciones;
- estados retomables;
- scheduler secuencial con concurrencia limitada;
- idempotencia;
- circuit breaker integrado;
- fallback sobre AgentManager real;
- cancellation mediante proceso/worktree;
- validacion por evidencia reproducible.

### v0.4: integracion de agentes

Nuevas funciones:
- adaptadores automaticos solo para agentes compatibles;
- discovery y health real;
- capacidades/versiones de modelo;
- rate limits;
- cotizacion de consumo;
- aislamiento por workspace.

### v0.5: dashboard y operacion multiagente

Nuevas funciones:
- dashboard basado en eventos persistentes;
- acciones restringidas por permisos;
- vista de tareas, leases y ejecuciones;
- aprobacion humana;
- colas y reintentos observables.

### v1.0: produccion

Funciones necesarias:
- autenticacion y autorizacion completas;
- secretos fuera del repositorio;
- backups y restauracion probada;
- audit immutable;
- sandbox/containment;
- despliegue y telemetria;
- recovery automatico;
- matrices de compatibilidad.

## 20. Preguntas que requieren decision arquitectonica

1. ¿PCM sera el origen canonico de proyectos o existira una base unificada Core/PCM?
2. ¿Se permitira ejecucion concurrente sobre el mismo workspace?
3. ¿Que tareas requieren aprobacion humana obligatoria?
4. ¿El Orchestrator seleccionara una sola ruta o permitira planes multiagente reales?
5. ¿Que proveedor puede ejecutar procesos locales, cual solo puede devolver texto y cual requiere intervencion humana?
6. ¿Que significa completed: tests, compilacion, evidencia, aprobacion o combinacion?
7. ¿Se permite modificar git en lugar de usar worktrees aislados?
8. ¿Que modelo de autenticacion reemplazara los roles por `user_id`?
9. ¿La persistencia sera SQLite local unificado, SQLite por modulo o una base externa?
10. ¿Que estrategia se usara para reanudar ejecuciones interrumpidas?

# Resumen para el arquitecto externo

## ESTADO GENERAL

¿En que estado real se encuentra SoftwareFactory?

Prototipo avanzado y parcialmente probado de v0.2.1. Tiene esquemas, modulos y reportes, pero no hay una cadena completa demostrada desde solicitud hasta ejecucion real y validacion semantica.

## QUE FUNCIONA

Con evidencia suficiente por definicion/archivo, no por ejecucion:
- schemas SQLite basicos;
- CRUD parcial de tareas y proyectos;
- registro estructural de agentes;
- contextos y escaneo PCM basico;
- estados de validacion y criterios de tarea;
- dashboard terminal que intenta leer datos reales;
- roles y permisos persistidos.

## QUE NO FUNCIONA

- cadena completa Orchestrator -> agente real -> validacion;
- enforcement activo de limites;
- cancelacion tecnica;
- fallback real;
- recuperacion completa;
- autenticacion robusta;
- aislamiento/concurrencia;
- CLI y dashboard completos.

## QUE NO ESTA COMPROBADO

- tests pytest completos;
- ejecucion real de proveedores;
- pruebas E2E;
- parallelismo multiagente;
- cobertura;
- restauracion PCM completa;
- integridad de reportes historicos;
- compatibilidad real entre todos los modulos.

## QUE DEBE CORREGIRSE PRIMERO

1. bloquear completacion sin evidencia verificable;
2. implementar timeout/cancelacion/proceso activo;
3. reparar y unificar persistencia e IDs;
4. integrar fallback con agentes reales;
5. reparar seguridad y auditoria;
6. ejecutar una suite reproducible;
7. cerrar el pipeline PCM/Core.

## QUE DEBE CONSERVARSE

- persistencia independiente SQLite existente;
- definicion de estados de tarea y validacion;
- separacion conceptual de modulos;
- adaptadores definidos;
- reglas de aceptacion y criterios;
- reportes como artefactos historicos;
- dashboard terminal como base visual.

No conviene reconstruir estos componentes desde cero; conviene completar y normalizar sus contratos.

## QUE DEBE DESARROLLARSE DESPUES

Despues de cerrar v0.2.1:
- orquestacion secuencial persistente;
- fallback y circuit breaker reales;
- integracion gradual de proveedores;
- paralelismo limitado;
- dashboard operativo;
- seguridad central.

## DECISIONES QUE NECESITAN APROBACION

- modelo unico de identidad de proyecto;
- politica de aprobacion humana;
- permisos por proyecto;
- limite de concurrencia;
- proveedor ejecutable por defecto;
- politica de aislamiento y git;
- criterio canonico de completion;
- estrategia de recuperacion.

## NIVEL DE CONFIANZA DEL INFORME

- Respaldado por codigo: estructura, clases, metodos, contratos, bases y defectos visibles.
- Respaldado por inspeccion de datos: tabla actual de agentes, roles y proyectos.
- Respaldado por reportes historicos: estados generales, pruebas informadas y planes.
- No respaldado: ejecucion real de pruebas, cobertura, integracion multiagente, timeout real, fallback real y E2E.
- No pudo verificarse: resultados de ejecuciones externas y estado de agentes remotos.
