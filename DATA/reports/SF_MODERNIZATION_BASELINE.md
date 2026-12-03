# SoftwareFactory modernization baseline — Phase 0

**Fecha:** 2026-12-02 (America/Mexico_City)  
**Alcance:** inspección de solo lectura, salvo la ejecución de una prueba aislada y la creación de este reporte. No se modificó funcionalidad ni se abrió ninguna base en modo escritura.

## Estado Git inicial y final de Fase 0

- Rama: `feature/v022-phase-a-stabilization`
- HEAD: `bbad41b0553960ff3e053e972b3637091eb6f0d8`
- Estado inicial: dos archivos SQLite sin seguimiento: `DATA/softwarefactory_mvp/projects.sqlite3`, `DATA/softwarefactory_mvp/tasks.sqlite3`.
- Estado al cerrar la fase: igual al inicial. Sin archivos modificados, eliminados ni commits.
- Estos SQLite son archivos existentes del usuario y quedan preservados. Los directorios `DATA/softwarefactory_mvp/` no fueron limpiados.

## Documentos y arquitectura encontrados

- `architect.md`: no encontrado.
- `docs/SOFTWAREFACTORY_ARCHITECTURE.md`: arquitectura histórica v0.1, centrada en PCM, desactualizada respecto de Core actual y del MVP. No especifica React, Express, MySQL ni Docker.
- Contratos y decisiones adicionales: `docs/MODULE_CONTRACTS.md`, `docs/ARCHITECTURE_DECISIONS.md`.
- Contexto actual y reportes: `DATA/SOFTWAREFACTORY_MASTER_CONTEXT.md` y 70 archivos preexistentes en `DATA/reports/`.
- `DATA/reports/SOFTWAREFACTORY_V022_MVP_IMPLEMENTATION.md` describe el MVP implementado con Python, SQLite, Ollama HTTP y dashboard HTTP. Se toma como antecedente, no como estado Git autoritativo: contiene una rama/HEAD distintos a los observados en esta auditoría.

## Módulos y contratos observados

- Composición MVP: `CORE/mvp.py`, `CORE/orchestrator/mvp.py`, `CORE/execution_gateway/mvp.py`, `CORE/validator/mvp.py` y `CORE/adapters/ollama_http.py`.
- Managers reutilizables existentes: `CORE/project_manager/`, `CORE/task_manager/`, `CORE/agent_manager/`.
- Persistencia SQLite: `CORE/persistence/`; managers con rutas SQLite propias.
- Otros módulos existentes: `CORE/events/`, `CORE/operations_security/`, `CORE/circuit_breaker/`, dashboard histórico `CORE/dashboard/`, reporting y adaptadores para Ollama, PI, Codex, Claude Code, Antigravity, Continue y Copilot.
- Dashboard MVP actual: HTTP estándar integrado en `CORE/mvp.py`; endpoints visibles en el código: `GET /api/state`, `POST /api/projects`, `POST /api/tasks`, `POST /api/tasks/{id}/run`. No hay aplicación `apps/web` o `apps/api` en el inventario leído.
- Las pruebas de MVP verifican flujo mediante adaptadores simulados; existe evidencia anterior de ejecución Ollama real, pero no se repitió durante esta fase.

## Bases de datos SQLite existentes

Inventario recursivo de extensiones `.db`, `.sqlite`, `.sqlite3` (lectura de catálogo SQLite):

| Archivo | Objetos/tablas identificados | Observación |
|---|---|---|
| `CORE/persistence/test.db` | catálogo sin tablas | base de prueba, existente |
| `DATA/softwarefactory_mvp/projects.sqlite3` | projects, files, analysis, changes, metrics | persistencia de proyectos/inventario MVP, sin seguimiento Git |
| `DATA/softwarefactory_mvp/tasks.sqlite3` | tasks, subtasks, task_dependencies, task_criteria, task_history | persistencia de tareas MVP, sin seguimiento Git |
| `DATA/test_cwd/db_test.db` | projects, files, analysis, changes, metrics | fixture/prueba existente |
| `DATA/tasks.db` | tasks, subtasks, task_dependencies, task_criteria, task_history | base de tareas existente; no se modificó |
| `PCM/DATA/projects.db` | projects, project_analyses, project_scans, project_files, file_changes | propiedad aparente PCM; separada del Core |
| `test_inventory_fixture_a17/Thumbs.db` | catálogo sin tablas | archivo presente con extensión inventariada |
| `tmp/test_pm_a17.db` | catálogo sin tablas | base temporal preexistente |
| `tmp/test_pm_a17_final.db` | catálogo sin tablas | base temporal preexistente |
| `test.db` | catálogo sin tablas | base existente |
| `test_db.db` | projects, files, analysis, changes, metrics | base de prueba/propietario no determinado |

La clasificación de propietario es preliminar por ubicación y nombres; no se migró, renombró ni eliminó ninguna base. Las bases fueron consultadas en modo normal de lectura para listar sus objetos, sin escrituras.

## Reportes preexistentes

Había 70 archivos en `DATA/reports/` antes de crear este baseline. El nombre `SF_MODERNIZATION_BASELINE.md` no existía; este archivo se creó como evidencia de Fase 0, sin reemplazar reportes existentes.

## Herramientas disponibles

| Herramienta | Versión/resultado |
|---|---|
| Python | 3.11.9 |
| Node.js | v24.16.0 |
| npm (`npm.cmd`) | 11.13.0; `npm.ps1` bloqueado por Execution Policy local |
| Docker | 29.9.3; muestra advertencia de acceso denegado al leer `C:\Users\DrRodMac\.docker\config.json` |
| Docker Compose | v5.7.1; comando de versión disponible, operaciones de daemon no verificadas |

## Verificación segura ejecutada

Comando: `python -B -m pytest CORE/tests/test_mvp.py -q -p no:cacheprovider`  
Resultado observado: **7 passed in 1.30s**. Las pruebas usan adaptadores simulados y directorios temporales; no son prueba de inferencia Ollama real. No se ejecutó la suite completa porque aún debe determinarse qué pruebas históricas escriben sobre bases/rutas compartidas.

## Hallazgos y riesgos para siguientes fases

1. La arquitectura vigente debe formalizarse alrededor de la composición real de `CORE.mvp` y preservar las rutas SQLite actuales como modo de compatibilidad/rollback.
2. La separación PCM/Core es visible en rutas y esquemas; cualquier persistencia MySQL futura debe respetar esa propiedad y no acceder a tablas PCM.
3. No se encontró infraestructura React/Express/Docker Compose durante el inventario inicial. Antes de crearla, inspeccionar dependencias y contratos Python con mayor detalle.
4. El acceso al contexto Docker del usuario está restringido en esta sesión; aún no se ha probado el daemon, Compose up, GPU, WSL2 ni Ollama desde contenedores.
5. Las bases sin seguimiento pueden ser datos de usuario. Se mantendrán intactas; la migración futura debe usar copias explícitas y validar conteos/relaciones.
6. La prueba de Fase 0 respalda el MVP Python/SQLite, no los criterios de la arquitectura objetivo.

**Estado de Fase 0:** auditoría inicial completada. La modernización global no está aprobada ni implementada. Siguiente paso propuesto: diseño no destructivo de Fase 1, con contratos y copias de prueba antes de cualquier migración o conexión MySQL.
