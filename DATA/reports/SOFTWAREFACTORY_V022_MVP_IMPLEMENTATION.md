# SoftwareFactory v0.2.2 — MVP implementation

**Veredicto: `MVP_FUNCTIONAL_WITH_LIMITATIONS`**

## 1. Git inicial y final

Inspección inicial: **2026-12-02 18:44:16 -06:00** (`America/Mexico_City`). La rama y HEAD permanecieron iguales:

| | Inicial | Final |
|---|---|---|
| Rama | `feature/v022-phase-a-stabilization` | `feature/v022-phase-a-stabilization` |
| HEAD | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` |

El working tree ya tenía cambios: modificaciones en Persistence, Project Manager, Task Manager y pruebas; bytecode modificado; eliminaciones de `DATA/agents.db` y `DATA/operations_security.db`; `DATA/tasks.db` sin seguimiento; bytecode y varios reportes previos sin seguimiento. No se restauró, sobrescribió ni eliminó ese trabajo. Los cambios aprobados previamente de rutas en Persistence y Project Manager se conservaron. Durante esta ejecución apareció también `DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_CORRECTION_AUDIT.md`; se dejó intacto.

No hubo commits ni cambio de rama. No se abrió ninguna base protegida. Al final `DATA/tasks.db` seguía existiendo; `DATA/agents.db` y `DATA/softwarefactory.db` seguían ausentes. No se creó `DATA/softwarefactory_mvp` durante las pruebas: tanto la demostración como las pruebas usaron directorios temporales.

## 2. Arquitectura encontrada

El repositorio contiene módulos Python separados para Persistence, Project Manager, Task Manager, Agent Manager, adapters, Execution Gateway, Orchestrator, Validator, Dashboard terminal y reporting. Sin embargo, la ruta histórica no era una aplicación integrada: PI + Ollama se declaraba sin ejecutar; el gateway PI no ejecutaba el agente; Orchestrator dependía de una importación inexistente y tenía dependencias a rutas predeterminadas; Project Manager no exponía listado/consulta pública y su inserción tenía SQL inválido; el Dashboard terminal consultaba bases predeterminadas y APIs incompatibles; el CLI existente tenía comandos incompletos.

Para el MVP se compusieron los managers existentes con un flujo local nuevo, inyectable y aislado:

```text
Dashboard HTTP / CLI
  → ProjectManager + TaskManager
  → AgentManager runtime registry
  → Ollama HTTP adapter (127.0.0.1:11434)
  → workspace gateway (sólo README.md bajo raíz autorizada)
  → validator (archivo, contenido, workspace y SHA-256)
  → TaskManager (asignación, resultado, estados e historial)
  → evidence.json
```

No se añadió FastAPI, React ni dependencia de terceros. El dashboard usa `http.server`; el adaptador Ollama, `urllib` y SQLite usan la biblioteca estándar.

## 3. Componentes recuperados e implementados

- **Task Manager:** valida columnas, defaults, clave primaria/autoincremento y restricciones `CHECK` de `tasks` antes de completar tablas faltantes. Rechaza esquemas incompatibles con `ValueError`, sin alterar filas o DDL existentes. La creación de tarea e historial conserva atomicidad. Se añadió asignación real de agente y escritura transaccional del estado/resultado de ejecución. La prueba compara exactamente las cinco tablas de aplicación, excluyendo objetos internos `sqlite_%`.
- **Project Manager:** se conservó la resolución de rutas delegada a ConnectionPool; se corrigió el SQL de registro (`exclude_patterns` se enlaza como parámetro) y cierre del cursor; se añadieron `list_projects()` y `get_project()` usados por el MVP.
- **Agent Manager:** registra adaptadores en memoria y distingue registrado, configurado, disponible, ocupado y libre. La reserva del agente es atómica; no convierte un registro persistente en disponibilidad real.
- **Adaptador real:** `OllamaHttpAdapter` consulta `/api/tags` y `/api/generate` en loopback. Registra salida, error, código, duración y modelo. No tiene acceso a herramientas, shell ni archivos.
- **Execution Gateway:** `WorkspaceExecutionGateway` exige que el directorio esté bajo su raíz autorizada, rechaza un README preexistente y sólo escribe el archivo fijo `README.md` con el texto devuelto por el agente. El modelo no puede seleccionar rutas ni comandos.
- **Orchestrator:** valida proyecto/tarea, reserva el agente seleccionado, persiste asignación, avanza `pending → assigned → running → completed/failed`, registra el resultado de validación y libera el agente.
- **Validator:** comprueba código de resultado, existencia del archivo, contención del workspace, encabezado solicitado, descripción y SHA-256 recalculado desde los bytes del archivo.
- **Dashboard:** vista web local con alta/listado de proyectos, alta/listado de tareas, selector de agente, ejecución aislada, estado y evidencias. Endpoints: `GET /api/state`, `POST /api/projects`, `POST /api/tasks`, `POST /api/tasks/{id}/run`.
- **CLI MVP:** `serve`, `status` y `demo` en `CORE.mvp`.

## 4. Agentes e integración real

PI **1.7.0** está instalado, pero no tiene configurado el proveedor Ollama: `pi --provider ollama --model qwen3.5:4b ...` respondió `Unknown provider "ollama"`. No se modificaron settings ni credenciales de PI. Por tanto, **PI + Ollama no está conectado**.

Ollama local sí respondió en `127.0.0.1:11434`; `/api/tags` mostró `qwen3.5:4b`, entre otros modelos. Una inferencia directa generó el contenido del README. La integración MVP usa Ollama HTTP, no PI ni un proceso de shell. El gateway escribe la respuesta en el workspace y valida el artefacto. El HTTP timeout está configurado; la cancelación no está soportada por esta llamada síncrona.

## 5. Dashboard y forma de inicio

Desde la raíz del repositorio:

```text
python -B -m CORE.mvp serve --state-dir DATA/softwarefactory_mvp --model qwen3.5:4b
```

Abrir `http://127.0.0.1:8765`. Registra un directorio existente, crea tarea, selecciona el agente disponible y ejecuta. Las bases nuevas de la aplicación quedan en `DATA/softwarefactory_mvp/projects.sqlite3` y `tasks.sqlite3`; el agente escribe bajo `DATA/softwarefactory_mvp/workspaces/`. No se usan `DATA/tasks.db`, `DATA/agents.db` ni `DATA/softwarefactory.db`.

Comandos adicionales:

```text
python -B -m CORE.mvp status --state-dir DATA/softwarefactory_mvp --model qwen3.5:4b
python -B -m CORE.mvp demo --model qwen3.5:4b
python -B -m pytest CORE/tests/test_mvp.py CORE/tests/test_task_manager.py CORE/tests/test_persistence.py -q -p no:cacheprovider
```

El servicio web se enlaza por defecto a loopback. La ejecución nunca escribe en el directorio del proyecto registrado; cada corrida tiene un subdirectorio aislado bajo `workspaces`. En este MVP la generación sólo materializa `README.md`.

## 6. Demostración end-to-end real

Comando ejecutado:

```text
python -B -m CORE.mvp demo --model qwen3.5:4b
```

Resultado: código de salida **0**; el proyecto, las bases y workspace se crearon bajo un `TemporaryDirectory` y se eliminaron al finalizar. Task Manager registró `assigned_agent_id=1`, `has_results=1`, `validation_state=validation_passed` y `state=completed`. El adaptador real `ollama-http / qwen3.5:4b` produjo README; el gateway lo escribió dentro del workspace temporal. Validator aprobó las seis comprobaciones: proceso/llamada satisfactoria, archivo existente, ruta autorizada, título, descripción y hash coincidente.

Contenido observado durante la ejecución:

```markdown
# Demo SoftwareFactory

This repository serves as a demonstration project for the Software Factory framework, showcasing its core capabilities in software development lifecycle management. It provides a streamlined environment to explore automated workflows, template-based delivery, and integrated tooling designed to accelerate software creation and deployment.
```

El directorio temporal de la ejecución se eliminó después de guardar evidencia resumida. La evidencia incluye resultado del modelo, estado, workspace, checks y hash; no incluye secretos.

- Evidencia: `DATA/reports/SOFTWAREFACTORY_V022_MVP_E2E_EVIDENCE.json`
- SHA-256 del `README.md` creado durante la corrida: `e394de74eed97621cf94087e50454b24c3d72604516fb2a90817699b78631534`
- Duración observada de la inferencia: `1.453` segundos.
- El JSON conserva la fila de Task Manager: `assigned_agent_id=1`, `has_results=1`, `validation_state=validation_passed`, `state=completed`.
- SHA-256 del archivo de evidencia: `ED9D975215B5D20A3B10AFC2F70899703C07C242F4ECF12EC5163877F2EDB0AE`

## 7. Pruebas

Resultados exactos:

| Suite/comando | Resultado |
|---|---|
| `python -B -m pytest CORE/tests/test_mvp.py -q -p no:cacheprovider` | 7 passed |
| `python -B -m pytest CORE/tests/test_task_manager.py -q -p no:cacheprovider` | 23 passed |
| `python -B -m pytest CORE/tests/test_persistence.py -q -p no:cacheprovider` | 16 passed |
| `python -B -m pytest CORE/tests/test_project_manager.py -q -p no:cacheprovider -k 'absolute_path_with_spaces_preserved or db_path_attribute_contract or default_and_explicit_paths_independent_of_cwd'` | 3 passed, 8 deselected |
| `python -B -c "import CORE.persistence, CORE.project_manager, CORE.task_manager, CORE.agent_manager, CORE.execution_gateway, CORE.orchestrator, CORE.validator, CORE.dashboard, CORE.adapters, CORE.mvp; print('all module imports passed')"` | pasó |
| `python -B -m CORE.mvp --help` | pasó |
| `python -B -m CORE.mvp demo --model qwen3.5:4b` | pasó con Ollama real; validación aprobada |

Los tests de `CORE/tests/test_mvp.py` usan un adaptador **simulado** y están nombrados/documentados como tales; no se cuentan como prueba de Ollama real. La corrida real está separada arriba y tiene evidencia propia.

La suite completa de Project Manager **no terminó**. Su prueba histórica crea directorios temporales en `PROJECT_ROOT.parent`, fuera de la raíz escribible; la ejecución quedó bloqueada tras salida parcial `FF.F` y se detuvo. No se atribuyen esos fallos a los cambios del MVP ni se declara aprobada la suite. El contexto del proyecto ya registra cuatro fallos históricos en esa suite. Tampoco se ejecutó la suite histórica de Agent Manager: sus pruebas usan la ruta predeterminada `DATA/agents.db`, eliminada en el working tree inicial, y ejecutarlas recrearía un recurso que debía preservarse.

`git diff --check`: **sin errores**. Git emitió sólo avisos LF/CRLF. No se ejecutó la suite general del proyecto.

## 8. Criterios de aceptación

| ID | Estado | Evidencia/alcance |
|---|---|---|
| MVP-01 | `PASS` | Imports, CLI y servidor HTTP ejercitados por pruebas locales. |
| MVP-02 | `PASS` | Project Manager registra y consulta el proyecto temporal; dashboard POST probado. |
| MVP-03 | `PASS` | Creación, lectura y estados Task Manager probados. |
| MVP-04 | `PASS` | Agent Manager consulta Ollama real y confirma modelo disponible. |
| MVP-05 | `PASS` | Adaptador Ollama HTTP local ejecutó inferencia real. PI no está conectado. |
| MVP-06 | `PASS` | Orchestrator reservó agente y coordinó corrida real. |
| MVP-07 | `PASS` | Gateway rechazó workspace externo en test y usó raíz temporal autorizada en demo. |
| MVP-08 | `PASS` | Respuesta, stderr vacío, código 0 y duración se capturaron. Es transporte HTTP, no subprocess. |
| MVP-09 | `PASS` | Archivo y SHA-256 real aprobaron checks. |
| MVP-10 | `PASS` | Tarea llegó a `completed` con `validation_passed`. |
| MVP-11 | `PASS` | Dashboard HTTP lee servicios reales; endpoints de alta/ejecución se probaron. |
| MVP-12 | `PASS` | Demo real reproducible con Ollama; evidencia JSON generada. |
| MVP-13 | `PASS` | Bases protegidas no se abrieron ni modificaron. |
| MVP-14 | `PASS` | `evidence.json`, Task Manager history y SHA-256 conservan trazabilidad. |

## 9. Archivos principales y hashes

SHA-256 final:

| Archivo | SHA-256 |
|---|---|
| `CORE/task_manager/__init__.py` | `4B0DA04B3C0213C0006019B0EA6EC4D2AC2E1FF02E50537CE68BD2707F01901E` |
| `CORE/tests/test_task_manager.py` | `3462D3D2721F008021DD89E89CF9FBB1CE2616A0C6F58D15C5692C5B6D34634D` |
| `CORE/project_manager/__init__.py` | `EC68BB7B7F1AE3416A1C9C0B8036A068C458AEE0B645100B0CBCA833FD12948A` |
| `CORE/agent_manager/__init__.py` | `3B332CC6E87F7B56B08222BE3020A1AEBD4E614FEECEAB2EB27885D72C516025` |
| `CORE/orchestrator/__init__.py` | `189FAB8E0D287125A609B148AA85BB099F1C00AE82C8548F4E1E96EC005A5746` |
| `CORE/orchestrator/mvp.py` | `D1E64F31BAE75CA8D4E6A7A23577DF4A9E3F23C1B38123E83F6EBA5EAFA519F5` |
| `CORE/execution_gateway/mvp.py` | `B7800A43718935CD748A88ED4B8D568A4C4D95C48907A3EDA20CBBB12CC69A8C` |
| `CORE/adapters/ollama_http.py` | `953DBA8C38DC35B37BF62C92D4EA7EFBA3DE64A6C7084590E5B27C05BE6E9FD5` |
| `CORE/validator/mvp.py` | `C835497CF7DAB709C11EAAFA3539BE6A82F22A2984B92A790304190C921E7E20` |
| `CORE/mvp.py` | `09787ED567CADDA2DD305BA27EC735F7A81FC7F43E3615D3BCC81AE9281B4315` |
| `CORE/tests/test_mvp.py` | `6951CC158A8FD82C85933241378F91A06BA8E2766CA97D4F4A3EDA9AAC26C259` |
| `DATA/reports/SOFTWAREFACTORY_V022_MVP_E2E_EVIDENCE.json` | `ED9D975215B5D20A3B10AFC2F70899703C07C242F4ECF12EC5163877F2EDB0AE` |

## 10. Limitaciones y riesgos pendientes

- PI 1.7 no reconoce `ollama` como proveedor en esta instalación; se necesita configurar un PI provider/extension antes de afirmar PI + Ollama.
- El agente MVP genera contenido por HTTP y el gateway materializa un único `README.md`; no ejecuta código arbitrario ni edita el proyecto registrado.
- La llamada HTTP síncrona tiene timeout, pero no cancelación en curso.
- Sólo hay un modelo local disponible para esta ruta; el dashboard permite seleccionarlo, pero no hay fallback automático.
- La suite completa Project Manager continúa con los cuatro fallos históricos conocidos y tiene pruebas que escriben temporales fuera del workspace. La suite Agent Manager predeterminada no se ejecutó para no recrear `DATA/agents.db`.
- Los módulos históricos Orchestrator, Gateway y Dashboard conservan APIs antiguas. El MVP usa el nuevo punto de composición `CORE.mvp` y submódulos MVP; el CLI histórico no fue reescrito.

La implementación queda en `MVP_FUNCTIONAL_WITH_LIMITATIONS`; esto no implica aprobación global de Fase A.
