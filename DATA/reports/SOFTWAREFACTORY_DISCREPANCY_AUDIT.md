# Auditoria independiente de discrepancias — SoftwareFactory v0.2.1

Fecha: 2026-12-01
Repositorio: `I:\PROYECTOS\SoftwareFactory`
Metodo: inspeccion estatica, inspeccion SQLite en modo de lectura y pruebas aisladas/limitadas.

## 1. Resumen ejecutivo

La evidencia disponible no respalda el veredicto operativo de la auditoria v0.2.1.

Hallazgos principales:

1. El Execution Gateway activo solo declara y registra ejecuciones. No existe una llamada real de proceso enlazada al metodo `execute_task()`.
2. El archivo `CORE/execution_gateway/__init__.py.enforced` contiene un enforcer alternativo, pero no es el modulo importado por Python.
3. El Orchestrator fuerza `continue:gpl` aunque haya seleccionado otro agente.
4. El fallback usa nombres ficticios y no consulta el registro real de agentes.
5. El Validator no puede importarse: `ValidationConfiguration.allowed_states` usa `lambda=[...]`, un literal no valido.
6. El codigo posterior al dataclass contiene una logica de hash que no compara `hash_value` con el SHA256 generado.
7. PCM y Core mantienen bases e IDs separados sin traduccion canonica.
8. Operations Security no tiene autenticacion externa ni una comprobacion central aplicada a todas las operaciones.
9. No hay scheduler, cola persistente, lease, bloqueo de workspace, idempotencia ni recuperacion demostrada.
10. Las suites principales no pueden recopilarse por errores de sintaxis o imports incompletos.

Clasificacion global: **v0.2.1 parcialmente declarado; no listo para produccion ni para orquestacion multiagente real**.

## 2. Comparacion entre auditoria v0.2.1 e investigacion actual

| Discrepancia | Informe v0.2.1 | Evidencia actual | Estado |
|---|---|---|---|
| Enforcement de limites | Afirma enforcement real | Solo declaracion en el gateway activo; `.enforced` no integrado | PARCIAL |
| Timeout/cancelacion | Afirma timeout y cancelacion | Solo timeout HTTP declarativo y log de cancelacion | CONFIRMADO como incompleto |
| Orchestrator | Afirma coordinacion funcional | Fuerza `continue:gpl` y no respeta la seleccion | CONFIRMADO |
| Fallback | Afirma fallback funcional | Lista ficticia y no integrada con AgentManager | CONFIRMADO |
| Validator | Afirma evidencia y SHA256 | Modulo no importa; hash no se compara | CONFIRMADO como bloqueo |
| PCM | Afirma restauracion parcial | Base independiente y sin traduccion de IDs con Core | CONFIRMADO |
| Seguridad | Afirma autenticacion server-side | Rol basado solo en `user_id` local; permisos defectuosos | CONFIRMADO como incompleto |
| Paralelismo | Afirma limitacion documentada | No hay scheduler ni ejecucion concurrente funcional | CONFIRMADO |
| Recovery | Afirma recuperacion operativa | No hay reanudacion ni proceso huérfano persistido | CONFIRMADO |
| Pruebas PASSED | Afirma resultados positivos | Suite no compila/colecta y reportes usan inspeccion textual | CONFIRMADO |

## 3. Execution Gateway

### Archivo activo

El archivo importado por Python es `CORE/execution_gateway/__init__.py`.

El archivo `CORE/execution_gateway/__init__.py.enforced` es un artefacto alternativo no importado. No sustituye al modulo activo y no aparece como target en imports ni en entrypoints.

### Flujo real observado

```text
CentralOrchestrator.process_task()
  -> ExecutionGateway.execute_task()
  -> adaptador seleccionado por texto/registro
  -> metodo del adaptador si existe
  -> resultado o excepción
```

No existe un metodo `execute_task()` implementado en los adaptadores de la ruta activa. La busqueda encuentra implementaciones solo en `ExecutionGateway` y en la funcion conveniente; no encuentra una implementacion homonima dentro de `PiOllamaExecutionAdapter`, `ContinueOpenRouterAdapter`, `GitHubCopilotAdapter`, `ClaudeCodeAdapter`, `AntigravityAdapter` o `ChatGptCodexAdapter`.

Por tanto, `ExecutionGateway.execute_task()` intenta llamar a `adapter.execute_task(...)`, pero no se demuestra que ese metodo exista en el adaptador seleccionado.

### Timeout

- La clase principal declara `max_execution_timeout_seconds = 600` en `CORE/execution_gateway/__init__.py:1164`.
- Los adaptadores HTTP usan `timeout=30` o `timeout=5` en solicitudes individuales.
- Esos timeout son timeout de red HTTP, no limites generales de ejecucion.
- No existe wrapper de proceso para medir o interrumpir una ejecucion completa.

### Cancelacion

Los metodos `cancel()` de adaptadores agregan una entrada al log interno y devuelven True. No se ha encontrado un `Popen`, `terminate`, `kill`, `Process`, thread cancelable ni identificador de proceso asociado a la ejecucion.

Consecuencia: cancelar cambia estado/log, pero no demuestra terminacion tecnica.

### Limites de tokens

- Las capacidades contienen `max_context_tokens` y `rate_limit_requests_per_minute`, pero son datos declarados.
- No se encontro contabilidad real en el gateway activo.
- El `.enforced` contiene `TokenAccount`, pero no se importa ni se instancia desde el gateway activo.

### Concurrencia

- No existe `ThreadPoolExecutor`, `ProcessPoolExecutor`, cola ni semaforo operativo en el gateway activo.
- `threading` se importa, pero no controla ejecuciones.
- El limite configurable de Orchestrator no se aplica.

### Manejo de errores

Los adaptadores capturan excepciones y devuelven diccionarios. El gateway propaga el valor devuelto. No se observa un mecanismo central que detenga procesos ni conserve una ejecucion fallida persistida.

### Nivel de confianza

ALTO para la conclusion de que los limites activos son declarativos o parciales.

## 4. Orchestrator

### Seleccion

`CentralOrchestrator.process_task()`:

- verifica un `project_id`;
- consulta `ProjectManager`;
- intenta importar `CORE.context`, modulo inexistente;
- llama a `AgentManager.list_agents()`;
- calcula una prioridad en memoria;
- elige el ID con prioridad mas alta.

La seleccion no consulta la interfaz real de capacidades del agente. Usa una clave `capabilities` que AgentManager no entrega en su estructura actual.

### Solicitud

Construye un prompt o paquete solo cuando consigue importar `CORE.context`. Ese import no existe en el arbol actual, por lo que cae en `ImportError`.

### Adaptador utilizado

La decision real esta en `CORE/orchestrator/__init__.py:378-381`:

```python
result = self.execution_gateway.execute_task(
    provider="continue:gpl",
    task_id=task_id,
    instruction=instruction
)
```

Por tanto, el Orchestrator ignora `selected_agent_id` al ejecutar y tambien ignora su provider/modelo.

### Resultado

La recoleccion usa el mismo proveedor fijo y pasa `result="Execution complete"`; luego `_validate_result()` exige solamente que exista la clave `result`. No hay validacion de criterios, archivos, tests, build ni semantica.

Finalmente, si el estado permanece en `executing`, lo cambia a `completed` sin comprobar que la tarea real haya terminado.

### Flujo real

```text
recibir task_id
  -> comprobar proyecto
  -> intento PCM inexistente
  -> listar agentes
  -> seleccionar ID por prioridad local
  -> registrar aprobacion solo si estado planned
  -> ejecutar siempre continue:gpl
  -> recolectar string simulada
  -> verificar clave result
  -> completed
```

Estado: **CONFIRMADO como parcialmente implementado y no funcional de extremo a extremo**.

## 5. Agent Manager y Fallback

### Agent Manager

`AgentManager` entrega agentes desde `DATA/agents.db`.

La tabla real tiene 0 agentes.

Funciones disponibles:

- `list_agents()`
- `get_agent()`
- `register_agent()`
- `register_agent_v0_2()`
- `activate_deactivate_agent_v0_2()`

No existe en el modulo una funcion `get_agents_by_provider()` aunque el Orchestrator intenta importarla.

### Fallback

`TaskFallbackManager.AVAILABLE_AGENTS` contiene exactamente:

- `agent_b`
- `agent_c`
- `agent_alt`

Estos no son agentes registrados en `DATA/agents.db`, sino nombres locales de fallback.

El fallback:

- consulta una tabla `available_agents` local;
- marca permisos en 1;
- elige aleatoriamente;
- intenta actualizar SQLite;
- no conecta con `AgentManager`;
- no verifica capacidades reales;
- no inicia el agente alternativo;
- no verifica estado anterior;
- no conserva una lease;
- no establece un token de idempotencia.

### Circuit Breaker

El circuito posee estados declarados y metodos de conteo. Sin embargo:

- `TaskFallbackManager` no inicializa `_circuit_breaker`;
- varios metodos referencian `_circuit_breaker` sin constructor;
- no hay integracion probada con el Orchestrator;
- no hay ejecucion real que consulte el circuito antes de enviar una tarea.

Por tanto, el circuit breaker no modifica una ruta de ejecucion funcional.

## 6. Validator

### Bloqueo sintactico

`CORE/validator/__init__.py:99` contiene:

```python
default_factory=lambda=[
    ValidationState.VALIDATION_PASSED,
    ...
]
```

`lambda=` sin paréntesis ni expresion valida produce `SyntaxError`.

Consecuencia: el modulo completo no puede importar y las funciones no pueden ejecutarse.

### Calculo de hash

Si el modulo pudiera importar:

- `_generate_evidence_file()` calcula el SHA256 del encabezado completo generado, no necesariamente del archivo final completo ni del contenido original aislado.
- `execute_validation()` ignora `expected_hash` y calcula el hash de `evidence_url`.
- `validate()` decide `passed` con `content and hash_value`, sin comparar ambos valores.
- siempre puede actualizar el estado a `validation_passed` incluso si `passed=0`.

Un hash incorrecto proporcionado junto a contenido no vacio puede seguir produciendo `passed=True` y `state=validation_passed`.

La reproduccion aislada no pudo ejecutarse porque el error sintactico impide importar el modulo. La logica defectuosa queda confirmada por ruta de codigo.

### Modificaciones posteriores

No existe una recalculacion obligatoria ni una comparacion contra el hash registrado al recuperar una evidencia.

### Completado

`TaskManager.can_mark_as_completed()` exige campos de tarea. Pero el Validator no esta integrado como dependencia obligatoria en el Orchestrator. El Orchestrator puede devolver completed sin usar Validator.

Estado: **CONFIRMADO como bloqueado y, ademas, logicamente inseguro si se corrige el bloqueo sintactico sin corregir el flujo de hash**.

## 7. PCM y persistencia

### Fuentes de proyectos

Existen al menos dos fuentes:

- Core: `DATA/softwarefactory.db` declarado por `ProjectManager`, Task Manager y Orchestrator.
- PCM: `PCM/DATA/projects.db`.

Ninguna fue creada actualmente como base Core del proyecto.

La base PCM contiene una fila de proyecto y tablas auxiliares vacias.

### Identificadores

- PCM usa IDs SQLite propios en `projects`.
- Core usa IDs propios de `DATA/softwarefactory.db`.
- No existe una tabla de correlacion.
- No existe un ID global estable en una politica de persistencia comun.
- Las tareas usan `project_id`, pero no hay garantia de que ese numero coincida con el ID PCM.

### Contexto

PCM puede generar y persistir contextos por descripcion de tarea en su storage. Sin embargo:

- el storage redefine `DB_PATH` y cambia entre rutas Windows y Unix;
- `get_task_context()` cierra la conexion antes de usarla en una rama posterior;
- el Orchestrator importa `CORE.context`, que no existe;
- no hay validacion obligatoria de pertenencia al proyecto antes de devolver contexto.

### Reinicio

No existe un proceso que:

- cargue ejecuciones activas;
- relacione task_id, project_id y contexto PCM;
- cambie estados huérfanos;
- reanude un proceso;
- evite continuar con el contexto de otro proyecto.

Riesgo: mezcla de contexto y ejecucion de una tarea con IDs que pueden referirse a proyectos diferentes.

## 8. Seguridad

### Identidad

No existe sesion, token, certificado ni autenticacion externa. La identidad se recibe como entero `user_id` desde el llamador.

Cualquier codigo que conozca un ID presente puede consultar el rol correspondiente.

### Roles

La base contiene tres roles y 11 permisos. Sin embargo:

- `execute_with_auth_check()` llama a `check_permission(user_id)` sin `permission_group`;
- `check_permission()` tiene logica de observador y matriz local;
- los metodos centralizados no estan llamados por el Orchestrator antes de ejecutar;
- no hay autorizacion por proyecto.

### Auditoria

`log_operation_end()` usa `user_id` sin recibir ni definir ese parametro.

El esquema SQL contiene referencias a `tasks(project_id)` y `tasks(id)`, pero no hay garantia de que esas tablas existan en la misma base.

Se encontraron tipos de agente restringidos a `agent_a/b/c`, ajenos al AgentManager real.

### Aislamiento

No existe:

- sandbox;
- trabajo por rama;
- restriction por proyecto;
- validacion de ruta;
- bloqueo de comandos destructivos;
- filtrado obligatorio de instrucciones o archivos.

## 9. Paralelismo

No se encontro:

- scheduler;
- cola persistente;
- worker pool;
- lease;
- semaforo de workspace;
- clave de idempotencia;
- registro persistente de ejecucion activa;
- bloqueo por proyecto;
- control de concurrencia real.

La interfaz declarada tiene un `parallel_execution_limit = 5`, pero no crea ejecuciones paralelas.

No se ha demostrado paralelismo real; el codigo disponible solo permite llamadas asincronas o simuladas en adaptadores, no gestion concurrente central.

## 10. Recuperacion

No existe persistencia suficiente de:

- proceso activo;
- PID o handle;
- estado de reanudacion;
- checkpoint;
- ultimo progreso observado;
- resultado parcial;
- contexto utilizado;
- agente ejecutor.

`RecoveryManager` solo registra intentos y llama a integridad SQLite. No reanuda procesos ni identifica huérfanos.

El metodo `check_sqlite_integrity()` contiene una referencia incorrecta a `con[1]`.

El cambio de rama `git checkout -b` dentro de TaskFallbackManager es una operacion Git no aislada ni probada y no constituye recuperacion robusta.

Estado: **NO IMPLEMENTADO como recuperacion funcional tras reinicio**.

## 11. Pruebas

### Prueba segura ejecutada

Comando:

```powershell
python -m pytest CORE/tests/test_all.py -q
```

Fecha: 2026-12-01
Entorno: Python del entorno de ejecucion, pytest instalado.

Resultado:

- 1 pasada: configuracion por defecto.
- 1 fallida: `AppConfig.from_file()` pasa `name` y `AppConfig` no acepta ese campo.

Error reproducido:

```text
TypeError: AppConfig.__init__() got an unexpected keyword argument 'name'
```

### Collection-only ejecutada

Comandos:

```powershell
python -m pytest CORE/tests/test_all.py CORE/tests/test_project_manager.py --collect-only -q
python -m pytest CORE/tests --collect-only -q
```

Errores:

- `CORE/project_manager/__init__.py:31`: `Any` no esta importado.
- `CORE/dashboard/__init__.py:98`: f-string invalida.
- `CORE/task_manager/__init__.py:25`: lista `VALIDATION_STATES` nunca cerrada.
- `CORE/tests/test_orchestrator.py`: importa `ProjectManager` y falla.

La suite completa no se pudo recopilar.

### Prueba aislada intentada

Se intento importar el Validator y ejecutar una prueba temporal con SQLite y evidencia temporal.

Resultado:

```text
SyntaxError: lambda=[...] no es una expresion valida
```

No fue posible ejecutar el metodo ni escribir archivos reales.

### Pruebas no ejecutadas

No se ejecutaron:

- suites que instancian bases reales;
- suite Agent Manager;
- suite Task Manager;
- pruebas Dashboard;
- pruebas Orchestrator;
- pruebas PCM que escriben proyectos;
- pruebas E2E;
- pruebas contra APIs externas;
- pruebas de subprocess;
- pruebas multiagente.

Estas pruebas no se ejecutaron porque pueden crear o alterar bases reales y proyectos registrados.

## 12. Matriz de defectos

| Modulo | Funcion | Estado | Evidencia | Riesgo | Correccion propuesta |
|---|---|---|---|---|---|
| Execution Gateway | Ejecucion | PARCIAL | `execute_task()` llama un metodo inexistente en adaptadores | CRITICO | Definir una interfaz unica y un executor real |
| Execution Gateway | Timeout | PARCIAL | Solo HTTP timeout y valor declarado | ALTO | Aplicar timeout al trabajo completo |
| Execution Gateway | Cancelacion | NO VERIFICADO | Solo registro en log | CRITICO | Guardar handles/PIDs y confirmar terminacion |
| Execution Gateway | Tokens | NO IMPLEMENTADO activo | `.enforced` no integrado | CRITICO | Integrar contabilidad verificable |
| Execution Gateway | Concurrencia | NO IMPLEMENTADO | Sin scheduler ni semaforo | ALTO | Implementar lease y limite central |
| Orchestrator | Seleccion | PARCIAL | Selecciona ID pero usa provider fijo | ALTO | Resolver provider/modelo desde agente seleccionado |
| Orchestrator | Ejecucion | NO IMPLEMENTADO | No llama proceso real confirmado | CRITICO | Conectar con gateway probado |
| Orchestrator | Validacion | PARCIAL | Exige solo clave `result` | CRITICO | Validar criterios y evidencia |
| Agent Manager | Registro | PARCIAL | DB real tiene 0 agentes | MEDIO | Implementar registro desde adaptadores probados |
| Fallback | Reasignacion | NO IMPLEMENTADO | Usa agent_b/c/alt ficticios | CRITICO | Consultar AgentManager real |
| Circuit Breaker | Decision | NO IMPLEMENTADO activo | No integrado ni inicializado en fallback | ALTO | Integrar antes de dispatch |
| Validator | Import | NO IMPLEMENTADO | SyntaxError por lambda | CRITICO | Corregir sintaxis y estructura dataclass |
| Validator | SHA256 | PARCIAL | Hash no compara expected_hash/contenido | CRITICO | Hashar archivo/contenido canonico y comparar |
| Task Manager | Estados | PARCIAL | Lista de estados abre pero falla en cierre de lista | ALTO | Reparar modulo y validaciones |
| Task Manager | Completed | NO VERIFICADO | No exige Validator en Orchestrator | CRITICO | Gate obligatorio de completacion |
| PCM | Contexto | PARCIAL | DB independiente y errores de storage | ALTO | Contrato de project/task/context |
| Project Manager | Import | NO IMPLEMENTADO | `Any` no importado | CRITICO | Reparar tipos y esquema |
| Project Manager | Escaneo | PARCIAL | Variable `excluded_dirs` indefinida | ALTO | Reparar algoritmo de exclusion |
| Persistence | Conexiones | PARCIAL | Clase usa `db_path` no definido | ALTO | Implementar pool o conexiones por instancia |
| Dashboard | Import | NO IMPLEMENTADO | F-string invalida | MEDIO | Corregir renderizado |
| Configuracion | from_file | PARCIAL | Campo `name` no aceptado | MEDIO | Validar esquema JSON |
| Seguridad | Identidad | NO IMPLEMENTADO | Solo entero `user_id` | CRITICO | Incorporar identidad autenticada |
| Seguridad | Permisos | PARCIAL | Llamadas faltan argumentos y no cubren operaciones | CRITICO | Gate central por permiso y proyecto |
| Auditoria | Log final | NO IMPLEMENTADO | `user_id` indefinido | ALTO | Corregir firma y esquema |
| Recovery | Reinicio | NO IMPLEMENTADO | Sin reanudacion persistida | CRITICO | Crear ledger, checkpoint y recovery process |
| Paralelismo | Scheduler | NO IMPLEMENTADO | Sin cola ni worker pool | ALTO | Implementar scheduler y leases |

## 13. Dependencias entre correcciones

Orden recomendado para ChatGPT:

1. Reestablecer compilacion e imports de Project Manager, Task Manager, Dashboard y Validator.
2. Definir la fuente canonica de project_id y task_id.
3. Reparar persistencia central o un adaptador unico de SQLite.
4. Implementar interfaces reales del Execution Gateway y sus adaptadores.
5. Aplicar timeout, cancelacion, token accounting y concurrencia.
6. Corregir el Orchestrator para respetar el agente seleccionado.
7. Integrar Validator como gate obligatorio antes de completed.
8. Reemplazar fallback ficticio por AgentManager real.
9. Integrar circuit breaker con decisiones y ejecuciones.
10. Aplicar autenticacion y permisos por operacion/proyecto.
11. Implementar recovery/checkpoints.
12. Añadir scheduler y paralelismo solo despues de las correcciones anteriores.
13. Ejecutar pruebas unitarias, integracion y E2E reproducibles.

No hay dependencia que exija reconstruir desde cero los modulos existentes.

## 14. Recomendaciones arquitectonicas

- conservar el diseno modular existente;
- unificar persistencia e identificadores;
- introducir una interfaz formal `AgentExecutionAdapter.execute_task()`;
- no permitir completion desde Orchestrator sin Validator;
- no usar el `.enforced` hasta integrarlo y eliminar rutas alternativas;
- convertir el fallback en seleccion sobre datos reales;
- usar worktrees o directorios aislados para cambios;
- almacenar ejecucion, progreso, lease y resultado en una base persistente;
- separar validacion de evidencia, validacion semantica y aprobacion humana;
- impedir operaciones sin sesion autenticada.

## 15. Preguntas que requieren decision humana

1. ¿PCM o Core sera la fuente canonica de proyectos?
2. ¿Como se relacionaran los IDs PCM y Core?
3. ¿Que accion bloquea definitivamente `completed`?
4. ¿La aprobacion humana sera obligatoria para todas las tareas o solo para operaciones sensibles?
5. ¿Que proveedores tienen ejecucion local realmente autorizada?
6. ¿Se permiten cambios simultaneos en un mismo workspace?
7. ¿Se usaran worktrees, contenedores o directorios temporales?
8. ¿Que mecanismo de autenticacion reemplazara al `user_id` entero?
9. ¿Los permisos seran globales o por proyecto?
10. ¿Que recuperacion se considera suficiente para reanudar tras reinicio?

# Matriz final obligatoria

| Modulo | Funcion | Estado | Evidencia | Riesgo | Correccion propuesta |
|---|---|---|---|---|---|
| Execution Gateway | Ejecucion | PARCIAL | `adapter.execute_task()` no existe en los adaptadores auditados | CRITICO | Contrato de ejecucion y proceso real |
| Execution Gateway | Timeout | PARCIAL | 600 s declarado; HTTP 5/30 s aislados | ALTO | Timeout de ciclo completo |
| Execution Gateway | Cancelacion | CONFIRMADO incompleto | `cancel()` solo registra log | CRITICO | Handle/PID y confirmacion |
| Orchestrator | Agente seleccionado | CONFIRMADO | provider fijo `continue:gpl` | ALTO | Usar provider/modelo seleccionado |
| Orchestrator | Completado | CONFIRMADO falso positivo | `result` como unica validacion | CRITICO | Gate Validator/AC |
| Agent Manager | Agentes reales | PARCIAL | 0 agentes en DB | ALTO | Registro y discovery reales |
| Fallback | Agentes alternativos | CONFIRMADO ficticio | agent_b/c/alt | CRITICO | Integracion con registro real |
| Circuit Breaker | Decision activa | PARCIAL | Inicializacion no integrada | ALTO | Integracion central |
| Validator | Compilacion | CONFIRMADO bloqueado | SyntaxError | CRITICO | Reparar dataclass |
| Validator | Evidencia | CONFIRMADO incompleto | No compara hash esperado | CRITICO | Comparacion criptografica real |
| Task Manager | Modulo | PARCIAL | VALIDATION_STATES incompleto | ALTO | Reparar sintaxis y pruebas |
| PCM | Canonico | PARCIAL | `PCM/DATA/projects.db` separada | ALTO | Unificar IDs |
| Persistence | Conexion | CONFIRMADO defectuoso | db_path indefinido en metodo de clase | ALTO | Reescribir pool/conexiones |
| Seguridad | Autenticacion | NO IMPLEMENTADO externo | Solo user_id | CRITICO | Sesion/tokens verificados |
| Seguridad | Permisos | PARCIAL | errores de argumentos y no gates | CRITICO | Aplicar en nucleus |
| Recovery | Reinicio | NO IMPLEMENTADO | Sin ejecucion persistida ni reanudacion | CRITICO | Ledger/checkpoints |
| Paralelismo | Scheduler | NO IMPLEMENTADO | Sin cola/lease/lock | CRITICO | Diseno completo posterior |
| Pruebas | Suite | CONFIRMADO fallida | Fallos de coleccion e importacion | CRITICO | Reparar antes de E2E |
