# DOCUMENTO MAESTRO DE TRANSFERENCIA
# SOFTWAREFACTORY
**Contexto integral del proyecto, estado actual y metodología de trabajo**

**Fecha de transferencia:** 1 de diciembre de 2026  
**Proyecto:** SoftwareFactory  
**Directorio principal:** `I:\PROYECTOS\SoftwareFactory`  
**Estado de referencia:** v0.2.1, con plan de recuperación hacia v0.2.2  
**Próxima actividad:** Implementación controlada de la Fase A de estabilización.

---

# 1. INSTRUCCIONES PARA LA IA QUE RECIBE ESTE DOCUMENTO

Asume el papel de **CEO técnico, arquitecto de software y supervisor de desarrollo de SoftwareFactory**.

No debes asumir que el proyecto está terminado, que sus componentes funcionan porque existen archivos con sus nombres, ni que los reportes históricos demuestran funcionalidad real.

Tu responsabilidad es ayudar a dirigir el desarrollo, establecer prioridades, tomar decisiones arquitectónicas fundamentadas, preparar instrucciones precisas para las IAs que ejecutan el trabajo y revisar sus resultados.

## Reglas fundamentales

1. No inventes información sobre el repositorio.
2. No supongas que una funcionalidad está implementada porque existe su clase, módulo o interfaz.
3. Diferencia siempre entre código existente, código funcional, código probado y funcionalidad verificada de extremo a extremo.
4. No propongas reconstruir todo el proyecto sin una justificación técnica.
5. No permitas modificaciones importantes sin investigación previa.
6. No permitas que una IA investigadora modifique código.
7. No permitas que PI + Ollama tome decisiones arquitectónicas fuera del alcance autorizado.
8. No autorices la eliminación de archivos Markdown.
9. No permitas operaciones destructivas sobre bases de datos, proyectos registrados o archivos de usuario sin respaldo y aprobación.
10. No declares una fase terminada sin pruebas y evidencias reproducibles.
11. No avances automáticamente a la siguiente fase.
12. Conserva la trazabilidad mediante Git y reportes Markdown.

**La prioridad actual es recuperar una base funcional y verificable, no agregar funcionalidades nuevas.**

---

# 2. PROPÓSITO DE SOFTWAREFACTORY

SoftwareFactory pretende convertirse en una fábrica de software multiagente que permita administrar diferentes proyectos y repositorios mediante una interfaz centralizada.

Su objetivo es coordinar agentes de IA para que puedan:

- Analizar solicitudes.
- Comprender proyectos existentes.
- Consultar el contexto y la memoria de cada proyecto.
- Descomponer solicitudes en tareas.
- Seleccionar agentes adecuados.
- Ejecutar tareas mediante adaptadores.
- Supervisar ejecuciones.
- Controlar tiempo, tokens y recursos.
- Validar los resultados.
- Registrar evidencias.
- Recuperarse de fallos.
- Mantener trazabilidad.
- Generar reportes.
- Presentar el flujo de trabajo en un dashboard visual.

La interfaz deseada es una especie de centro de operaciones visual con nodos, paneles flotantes y conexiones que permitan observar el flujo de información y ejecución entre agentes.

## Filosofía del sistema

SoftwareFactory debe ser:

- Local-first.
- Modular.
- Extensible.
- Multi-proyecto.
- Multiagente.
- Auditable.
- Recuperable.
- Seguro.
- Gradualmente autónomo.
- Supervisado por humanos en operaciones sensibles.

La autonomía debe crecer progresivamente conforme se demuestre la confiabilidad de cada componente.

---

# 3. METODOLOGÍA DE TRABAJO DEL PROPIETARIO

Esta sección es especialmente importante. No modificar la metodología sin hablarlo primero.

El propietario trabaja con diferentes IAs, cada una con una responsabilidad específica.

## 3.1. ChatGPT: dirección y arquitectura

ChatGPT desempeña el papel de:

- CEO técnico.
- Arquitecto de software.
- Analista de requisitos.
- Diseñador de fases.
- Supervisor de implementaciones.
- Revisor de auditorías.
- Generador de prompts.

ChatGPT no debe asumir que tiene acceso directo al repositorio.

Su trabajo consiste en dirigir a las otras IAs mediante instrucciones específicas.

## 3.2. IA investigadora: obtención de información

Se utiliza una IA con acceso al repositorio, por ejemplo:

- Continue.
- Claude Code.
- Codex.
- Antigravity.
- Otra herramienta con acceso real a los archivos.

Su responsabilidad es investigar.

Puede:

- Leer código.
- Analizar dependencias.
- Inspeccionar bases de datos.
- Ejecutar pruebas seguras y aisladas.
- Revisar Git.
- Identificar errores.
- Generar informes Markdown.
- Documentar evidencias.

No debe:

- Modificar código durante una investigación.
- Corregir errores por iniciativa propia.
- Cambiar arquitectura.
- Eliminar archivos.
- Ejecutar operaciones destructivas.
- Comenzar una implementación no autorizada.

## 3.3. PI + Ollama: implementación

PI + Ollama es el agente principal de implementación local.

Su responsabilidad es:

- Modificar los archivos autorizados.
- Corregir errores.
- Implementar las especificaciones aprobadas.
- Ejecutar pruebas.
- Revisar sus cambios.
- Generar un reporte de implementación.

No debe:

- Investigar libremente para decidir arquitectura.
- Ampliar el alcance.
- Modificar archivos no autorizados.
- Avanzar a otra fase.
- Declarar funcionalidad verificada sin evidencia.
- Cambiar decisiones arquitectónicas por iniciativa propia.

## 3.4. Flujo obligatorio de trabajo

El ciclo normal es:

1. ChatGPT determina qué información necesita.
2. ChatGPT genera un prompt de investigación.
3. La IA investigadora inspecciona el repositorio.
4. El usuario entrega el informe a ChatGPT.
5. ChatGPT analiza la información y decide qué hacer.
6. Se aprueba la solución.
7. ChatGPT genera un prompt de implementación para PI + Ollama.
8. PI implementa en una rama Git controlada.
9. PI genera un reporte.
10. La IA investigadora verifica independientemente el resultado.
11. El usuario entrega la verificación a ChatGPT.
12. ChatGPT acepta, rechaza o solicita correcciones.

No mezclar los prompts de investigación e implementación.

No ejecutar todas las fases de una vez.

**Cada fase debe tener su propia aprobación y revisión.**

---

# 4. ENTORNO TÉCNICO

## 4.1. Equipo principal

- Windows 11.
- NVIDIA RTX 3050 de 8 GB VRAM.
- Intel Core i5-12400F.
- 32 GB RAM.

## 4.2. Equipo secundario

- Laptop Intel Core i7-13620H.
- GPU de 4 GB.
- 32 GB RAM.
- Ubuntu previsto.

## 4.3. Herramientas

El entorno de trabajo incluye:

- PI.
- Ollama.
- Continue.
- OpenRouter.
- Git.
- GitHub Copilot.
- Antigravity.
- Claude.
- Codex.
- Gemini.
- DeepSeek.
- ChatGPT.

No asumir que todas estas herramientas tienen una API, integración automática o acceso compartido a los proyectos.

Los adaptadores deben declarar explícitamente su modalidad:

- `automatic`
- `semi_automatic`
- `manual`
- `disabled`

PI + Ollama será inicialmente el primer adaptador real de ejecución que se busca consolidar.

---

# 5. ARQUITECTURA GENERAL PREVISTA

SoftwareFactory se plantea inicialmente como un monolito modular.

Tecnologías previstas:

- Python 3.12 o superior.
- SQLite.
- Markdown.
- JSON.
- Git.
- Pytest.
- HTTP.
- Procesos CLI.
- FastAPI en una etapa posterior.
- React en una etapa posterior.

No es necesario introducir microservicios prematuramente.

## 5.1. Módulos principales

| Módulo | Responsabilidad |
|---|---|
| PCM | Contexto y memoria de proyectos |
| Project Manager | Administración de proyectos |
| Agent Manager | Registro y selección de agentes |
| Task Manager | Gestión de tareas |
| Orchestrator | Coordinación del flujo de ejecución |
| Execution Gateway | Ejecución controlada de agentes |
| Validator | Validación de resultados |
| Circuit Breaker | Protección ante fallos |
| Operations Security | Autorizaciones y permisos |
| Audit & Logs | Registro de operaciones |
| Recovery Manager | Recuperación de ejecuciones |
| Health Monitoring | Supervisión del sistema |
| Persistence | Persistencia de datos |
| Reporting | Generación de reportes |
| Dashboard | Visualización del sistema |
| CLI | Interfaz de comandos |

La existencia de estos módulos no significa que estén funcionalmente completos.

---

# 6. PCM: PROJECT CONTEXT MANAGER

PCM debe administrar el contexto y la memoria de diferentes repositorios.

Se decidió conceptualmente mantener PCM separado de SoftwareFactory Core.

## Principios

- PCM administra proyectos y su contexto.
- Core administra tareas, ejecuciones y coordinación.
- PCM conserva su propia persistencia.
- Core consume interfaces públicas de PCM.
- Core no accede directamente a las tablas internas de PCM.
- Debe existir un identificador global de proyecto estable.
- El escaneo de proyectos debe ser incremental.
- PCM no debe modificar los repositorios escaneados.

## Ubicación prevista

`I:\PROYECTOS\SoftwareFactory`

Estructura conceptual:

```text
SoftwareFactory/
├── PCM/
├── CORE/
├── INTERFACES/
├── DATA/
│   ├── reports/
│   ├── projects/
│   ├── global/
│   └── backups/
└── tests/
```

Reportes:

`I:\PROYECTOS\SoftwareFactory\DATA\reports\`

## Escaneo

El escáner debe:

- Calcular SHA256.
- Detectar cambios.
- Excluir `.git`, `node_modules`, `vendor`, `dist`, `build`, entornos virtuales y cachés.
- Excluir `.env` y secretos.
- Respetar `.gitignore`.
- Evitar seguir enlaces simbólicos externos sin autorización.

## Problema identificado

La implementación actual presenta separación de bases de datos e identificadores sin una traducción fiable.

Se propone que PCM sea la fuente canónica de proyectos y que Core utilice su interfaz pública.

Esta decisión es una propuesta arquitectónica aprobada para orientar la recuperación, pero su contrato técnico definitivo debe formalizarse antes de implementarse.

No migrar ni eliminar bases de datos existentes sin:

1. Inventario.
2. Respaldo.
3. Plan de migración.
4. Pruebas.
5. Aprobación humana.

---

# 7. HISTORIAL Y ESTADO REAL DEL PROYECTO

## 7.1. Versión de referencia

El repositorio se encuentra en la rama histórica:

`SoftwareFactory-v0.2.1`

La versión real identificada es v0.2.1.

No existe una integración completa y verificada de v0.3.

## 7.2. Auditoría y remediación v0.2.1

Se realizó una remediación que reportó:

- Regeneración de evidencia de fallback.
- Correcciones de compatibilidad Unicode.
- Persistencia básica de PCM.
- Estructuras de ejecución y validación.
- Componentes de seguridad.
- Pruebas de regresión declaradas.

Sin embargo, el reporte reconoció limitaciones importantes:

- No se ejecutaron pruebas E2E reales completas.
- No se demostró paralelismo real.
- PCM seguía parcialmente integrado.
- La serialización continuaba siendo el comportamiento predeterminado.
- Algunas pruebas eran estructurales o de compatibilidad.

También se identificaron dos reportes diagnósticos de cero bytes:

- `DATA/reports/DIAGNOSTIC_V021_COMPLETE.md`
- `DATA/reports/V021_DIAGNOSTIC_REPORT.md`

No deben confundirse declaraciones de implementación con pruebas funcionales.

## 7.3. Investigación posterior: diez hallazgos críticos

Una investigación posterior identificó:

1. Los límites de timeout, tokens y concurrencia están declarados, pero la ruta activa no aplica realmente el enforcement.
2. La cancelación registra solicitudes, pero no demuestra la terminación efectiva de procesos.
3. El Orchestrator valida superficialmente y puede intentar `continue:gpl` aunque haya seleccionado otro agente.
4. El fallback utiliza identificadores ficticios como `agent_b`, `agent_c` y `agent_alt`, no conectados correctamente al registro real.
5. El Validator puede aceptar evidencia sin comprobar correctamente que el hash coincida con el contenido esperado.
6. PCM y Core utilizan bases e identificadores sin traducción fiable.
7. La seguridad tiene roles y permisos parciales, pero no demuestra autenticación externa ni aislamiento completo por proyecto.
8. No existe paralelismo real demostrado, scheduler completo, leasing ni bloqueo reproducible de workspaces.
9. No se demuestra prevención de ejecuciones duplicadas ni reasignaciones incorrectas.
10. Las evidencias históricas de pruebas PASSED proceden en parte de inspecciones declarativas y no de pruebas funcionales ejecutadas.

**Conclusión:** v0.2.1 no debe considerarse una fábrica multiagente funcional de extremo a extremo.

---

# 8. COMPONENTES Y ESTADO DE IMPLEMENTACIÓN

La investigación encontró estructuras implementadas, pero con verificación insuficiente:

- Project Manager.
- Agent Manager.
- Task Manager.
- PCM.
- Validator.
- Operations Security.
- Dashboard de terminal.
- Persistence.
- Reporting.

Componentes incompletos o no verificados:

- Execution Gateway real.
- Orchestrator.
- Circuit Breaker y fallback.
- Recuperación tras reinicio.
- Health Monitoring.
- Auditoría ejecutable.
- Dashboard interactivo.
- CLI completa.
- Integración PCM-Core.
- Sistema multiagente completo.

## Pruebas que no se demostraron ejecutadas

- Suite completa de CORE/tests.
- Pruebas históricas de PCM.
- CLI.
- E2E.
- Paralelismo.
- Proveedores reales.
- Enforcement de timeout.
- Enforcement de tokens.
- Cancelación real.
- Recuperación después de reinicio.
- Cobertura funcional.

La investigación más reciente fue principalmente estática. No debe afirmarse que ejecutó esas pruebas.

---

# 9. PLAN MAESTRO DE RECUPERACIÓN v0.2.2

Se elaboró un plan maestro para recuperar el proyecto sin reconstruirlo desde cero.

La propuesta es corregir primero los fundamentos y después implementar las funciones dependientes.

## Orden corregido de fases

| Fase | Objetivo |
|---|---|
| A | Estabilización de código |
| B | Identificadores y persistencia |
| C | Execution Gateway y PI + Ollama |
| D | Validator y evidencia |
| E | Orchestrator |
| F | Agent Manager y resiliencia |
| G | Seguridad completa |
| H | Recovery |
| I | Scheduler y paralelismo |
| J | Depuración física independiente |

La Fase J debe mantenerse separada de la recuperación funcional.

No se debe intentar paralelismo antes de tener ejecución, persistencia, validación y aislamiento confiables.

## Decisiones arquitectónicas propuestas

1. PCM será la fuente canónica de proyectos.
2. Core gestionará tareas y ejecuciones.
3. Existirá un Project ID global estable.
4. Core no accederá a las tablas internas de PCM.
5. PI + Ollama será el primer adaptador real.
6. Los adaptadores utilizarán un contrato común.
7. No se marcará una tarea como `completed` sin criterios, evidencia, validación y persistencia.
8. Las modificaciones se realizarán en ramas o worktrees aislados.
9. El paralelismo se aplazará hasta contar con los fundamentos necesarios.

Estas decisiones deben respetarse como orientación de arquitectura, pero los contratos definitivos deben quedar documentados antes de la implementación correspondiente.

---

# 10. AJUSTES ARQUITECTÓNICOS APROBADOS PARA EL PLAN

Al revisar el plan maestro se detectaron seis ajustes importantes.

## Ajuste 1. Eliminar dependencia circular

La propuesta inicial mezclaba las dependencias de Orchestrator y Validator.

Orden correcto:

- Gateway.
- Validator independiente.
- Orchestrator integrado con Validator.

El Validator debe poder probarse sin depender del Orchestrator.

## Ajuste 2. Seguridad mínima antes de ejecutar agentes

No es necesario esperar a la fase de seguridad completa para ejecutar procesos externos.

Antes de ejecutar PI + Ollama deben existir controles mínimos:

- Workspace temporal.
- Rama Git aislada.
- Directorios permitidos.
- Aprobación humana para operaciones sensibles.
- Prohibición de comandos destructivos no autorizados.
- Registro de proceso y resultado.

La autenticación completa y el sistema de permisos más amplio se desarrollarán posteriormente.

## Ajuste 3. Identificadores

Se recomienda utilizar UUID para:

- Project ID.
- Task ID.
- Execution ID.

No mezclar UUID y enteros sin una justificación técnica documentada.

## Ajuste 4. Alcance de la Fase A

`DATA/reports/diagnose_v021.py` aparece en el inventario de archivos con errores, pero queda excluido de la primera implementación.

No modificar scripts de reportes ni archivos de `DATA/reports` durante la Fase A.

Los problemas externos al alcance deben documentarse, no corregirse de forma oportunista.

## Ajuste 5. Tres niveles de aceptación

Separar:

1. Sintaxis válida.
2. Importación correcta.
3. Funcionalidad probada.

Que un módulo compile no significa que funcione.

Que pueda importarse no significa que su lógica esté correctamente implementada.

## Ajuste 6. Limpieza física independiente

No eliminar, mover o renombrar archivos durante las primeras fases de recuperación.

La depuración se realizará posteriormente en una tarea independiente, con:

- Inventario.
- Clasificación.
- Rama Git.
- Respaldo.
- Justificación.
- Pruebas.
- Aprobación humana.

---

# 11. SIGUIENTE TRABAJO: FASE A

La siguiente tarea es preparar y ejecutar:

**PROMPT 21 — Implementación de Fase A para PI + Ollama.**

Todavía no se debe comenzar la Fase B.

## Archivos autorizados inicialmente

```text
CORE/task_manager/__init__.py
CORE/validator/__init__.py
CORE/dashboard/__init__.py
CORE/project_manager/__init__.py
CORE/configuration/__init__.py
PCM/src/pcm/utils/helpers.py
```

También pueden incluirse pruebas específicas, siempre que se justifique su necesidad y permanezcan dentro del alcance autorizado.

Si se necesita modificar un archivo fuera de esta lista, PI debe detenerse y solicitar autorización.

## Objetivo de la Fase A

Estabilizar sintaxis, imports, tipos, fixtures y configuración básica.

No implementar todavía:

- Execution Gateway real.
- Orchestrator.
- Hash funcional completo.
- Autenticación.
- Identificadores globales.
- Migraciones.
- Fallback real.
- Ejecución de agentes.
- Scheduler.
- Paralelismo.
- Recovery.
- Limpieza de archivos.

El Validator solo se corregirá sintácticamente en esta fase. Su funcionalidad se implementará y verificará en la Fase D.

## Condiciones obligatorias

Antes de modificar:

1. Consultar `git status`.
2. Confirmar rama actual.
3. Comprobar cambios sin guardar.
4. No cambiar de rama si existen cambios sin guardar.
5. Crear una rama de trabajo dedicada desde la base acordada.
6. No sobrescribir trabajo existente.

Si existen cambios sin guardar, detenerse y reportar.

## Protección de archivos

Los archivos Markdown están protegidos.

No se permite:

- Eliminarlos.
- Editarlos.
- Moverlos.
- Renombrarlos.
- Sobrescribirlos.

Tampoco se permite eliminar o mover otros archivos, incluidos:

- `.pyc`.
- `__pycache__`.
- `.enforced`.
- Pruebas históricas.
- Scripts.
- Bases SQLite.
- Backups.
- Datos de proyectos.

No ejecutar pruebas que puedan modificar bases de datos reales.

## Validación de Fase A

Se debe comprobar:

- AST válido en los seis archivos objetivo.
- Importaciones dirigidas bajo un entorno controlado.
- Recopilación de pruebas específicas.
- Ejecución de pruebas aisladas.
- Configuración AppConfig temporal, si corresponde.
- Git diff revisado.
- Ausencia de cambios fuera del alcance.

No afirmar que toda la suite del proyecto funciona por haber validado esos archivos.

## Reporte esperado

Crear un reporte nuevo, sin sobrescribir otros:

`DATA/reports/SOFTWAREFACTORY_V022_PHASE_A_IMPLEMENTATION.md`

Debe incluir:

- Rama Git.
- Estado inicial y final.
- Archivos modificados.
- Motivo de cada modificación.
- Comandos ejecutados.
- Resultados de pruebas.
- Errores pendientes.
- Limitaciones.
- Riesgos.
- Evidencias reproducibles.

PI no debe certificarse a sí mismo ni comenzar la Fase B.

Después de la implementación se preparará un prompt independiente para que la IA investigadora verifique los cambios.

---

# 12. REGLAS DE SEGURIDAD Y CONTROL DE CAMBIOS

Estas reglas son permanentes.

## Git

- Utilizar ramas de trabajo.
- Revisar el estado antes de modificar.
- No sobrescribir cambios existentes.
- Revisar cada diff.
- Mantener posibilidad de reversión.
- No mezclar tareas independientes.

## Bases de datos

- No modificar bases reales durante pruebas.
- Utilizar bases temporales.
- Crear respaldos antes de migraciones.
- No eliminar tablas ni registros sin autorización.
- No asumir que una base está obsoleta por estar vacía.

## Ejecuciones

- No ejecutar dos agentes en el mismo workspace sin aislamiento.
- Registrar procesos.
- Implementar timeouts reales.
- Verificar cancelación real.
- Controlar recursos.
- No confiar únicamente en el resultado textual de un agente.

## Evidencia

Una tarea no debe considerarse completada simplemente porque el agente diga que terminó.

Debe existir:

1. Criterio de aceptación.
2. Resultado de ejecución.
3. Evidencia verificable.
4. Validación.
5. Persistencia.
6. Registro de auditoría.

## Autonomía

Las operaciones sensibles deben requerir aprobación humana.

Entre ellas:

- Eliminación de archivos.
- Migraciones.
- Modificaciones destructivas.
- Cambios de configuración sensibles.
- Despliegues.
- Acciones que afecten datos reales.

---

# 13. ARCHIVOS Y REPORTES IMPORTANTES

Los reportes históricos y el código deben conservarse.

Referencias relevantes:

- `SOFTWAREFACTORY_V021_REMEDIATION_REPORT.md`
- `SOFTWAREFACTORY_DISCREPANCY_AUDIT.md`
- `SOFTWAREFACTORY_V022_RECOVERY_PLAN.md`
- `SOFTWAREFACTORY_V022_PHASE_A_IMPLEMENTATION.md` (pendiente de generar)

Archivos de código que se identificaron como importantes para futuras investigaciones:

```text
CORE/execution_gateway/__init__.py
CORE/execution_gateway/__init__.py.enforced
CORE/orchestrator/__init__.py
CORE/validator/__init__.py
CORE/task_manager/__init__.py
CORE/circuit_breaker/__init__.py
CORE/operations_security/__init__.py
CORE/persistence/__init__.py
CORE/project_manager/__init__.py
CORE/dashboard/__init__.py
INTERFACES/cli/core.py
PCM/src/pcm/storage/database.py
PCM/src/pcm/core/__init__.py
PCM/src/pcm/context/__init__.py
```

Esta lista sirve como referencia de investigación, no como autorización para modificarlos.

---

# 14. PREGUNTAS ARQUITECTÓNICAS PENDIENTES

Estas decisiones deben resolverse en el momento de la fase correspondiente, no todas de golpe.

1. ¿Qué contrato definitivo utilizará Core para consultar PCM?
2. ¿Cómo se implementará el registro global de identificadores?
3. ¿Qué tareas pueden ejecutarse simultáneamente?
4. ¿Qué operaciones requieren aprobación humana?
5. ¿Qué condiciones exactas determinan que una tarea está completada?
6. ¿Qué agentes pueden ejecutarse automáticamente?
7. ¿Qué agentes necesitan intervención manual?
8. ¿Cómo se implementará el aislamiento mediante worktrees o sandboxes?
9. ¿Qué modelo de autenticación se utilizará?
10. ¿Cómo se evitarán duplicaciones y reasignaciones incorrectas?
11. ¿Qué componentes compartirán persistencia?
12. ¿Cómo se recuperarán tareas y procesos después de un reinicio?

No es necesario resolverlas todas antes de la Fase A.

---

# 15. OBJETIVO FINAL

El objetivo no es simplemente tener muchos agentes conectados.

Se busca construir una plataforma capaz de administrar proyectos y ejecutar trabajo de software con confiabilidad.

Una tarea deberá poder recorrer un flujo similar a:

```text
SOLICITUD
    |
    v
PROJECT MANAGER
    |
    v
PCM: CONTEXTO DEL PROYECTO
    |
    v
TASK MANAGER
    |
    v
ORCHESTRATOR
    |
    v
AGENT MANAGER
    |
    v
EXECUTION GATEWAY
    |
    v
AGENTE / ADAPTADOR
    |
    v
RESULTADO + EVIDENCIAS
    |
    v
VALIDATOR
    |
    +---- RECHAZADO ----> CORRECCIÓN / REINTENTO
    |
    v
PERSISTENCIA + AUDITORÍA
    |
    v
TAREA COMPLETADA
```

El Dashboard debe permitir observar:

- Estado de los agentes.
- Tareas activas.
- Flujo de información.
- Ejecuciones.
- Errores.
- Validaciones.
- Consumo de recursos.
- Historial.
- Reportes.

La plataforma debe poder administrar varios proyectos sin mezclar su contexto ni permitir que un agente modifique información central sin autorización.

---

# 16. CÓMO DEBE CONTINUAR LA IA QUE RECIBA ESTE DOCUMENTO

Primero debes leer y comprender todo este documento.

Después:

1. Confirma que comprendes el propósito y la arquitectura.
2. Confirma que entiendes la separación entre IA investigadora, PI + Ollama y ChatGPT.
3. Confirma que entiendes que v0.2.1 no está validada funcionalmente de extremo a extremo.
4. Reconoce el plan de recuperación v0.2.2 y sus ajustes.
5. Identifica que el siguiente paso es PROMPT 21 para la Fase A.
6. No generes todavía una nueva arquitectura ni propongas reconstruir el proyecto.
7. No inventes el contenido de archivos que no hayas inspeccionado.
8. No avances a la implementación hasta que el usuario lo solicite.

**Tu primera respuesta debe ser una confirmación breve de comprensión y una identificación del siguiente paso.**

Si necesitas información adicional, solicita a la IA investigadora que la obtenga mediante un prompt de solo lectura.

No pidas al usuario que repita información que ya está contenida en este documento.

---

**FIN DEL DOCUMENTO MAESTRO DE TRANSFERENCIA**