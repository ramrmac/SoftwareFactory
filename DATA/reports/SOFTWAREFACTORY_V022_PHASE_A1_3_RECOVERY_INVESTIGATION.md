# Investigacion de recuperacion — SoftwareFactory v0.2.2 Fase A.1.3

Fecha: 2026-12-01
Rama: `feature/v022-phase-a-stabilization`
HEAD esperado y observado: `51cc9eb091b30485c95acce50583fc83e5b792dc`
Solo lectura; no se modificaron archivos ni se limpiaron cachés.

## 1. Resumen ejecutivo

El estado actual es una recuperacion parcial fallida:

- Configuration es funcional y puede cargar, normalizar y serializar temporalmente.
- PCM helpers esta colapsado en una sola linea y no importa.
- Project Manager esta colapsado en una sola linea y no importa.
- Task Manager conserva wrappers y un `assign_agent()` stub.
- La rama no tiene un commit posterior que incorpore las modificaciones locales.
- Los cambios locales destruyen 288 líneas en PCM helpers y Project Manager.

Recomendacion: recuperar PCM helpers y Project Manager desde `51cc9eb`, no desde `712afbd`, y conservar Configuration actual como punto de partida si mantiene su round-trip aislado.

## 2. Estado Git

- Rama: `feature/v022-phase-a-stabilization`.
- HEAD: `51cc9eb091b30485c95acce50583fc83e5b792dc`.
- Commit padre: `712afbdabce0f15a479c58c7d7a29fa585e6b72c`.
- Commit 51cc9eb: Prompt 24.
- Working tree: modificado.

Cambios unstaged:

| Archivo | Estado |
|---|---|
| `CORE/configuration/__init__.py` | Modificado |
| `CORE/configuration/__pycache__/__init__.cpython-311.pyc` | Modificado |
| `CORE/project_manager/__init__.py` | Modificado |
| `PCM/src/pcm/utils/helpers.py` | Modificado |

Untracked:

- `CORE/configuration/__pycache__/__init__.cpython-314.pyc`
- `CORE/task_manager/__pycache__/__init__.cpython-314.pyc`
- `PCM/src/pcm/utils/__pycache__/helpers.cpython-314.pyc`
- Reportes A.1.2 e independiente.

No hay staged changes.

## 3. Hashes actuales

| Archivo | Bytes | Lineas | SHA256 |
|---|---:|---:|---|
| `PCM/src/pcm/utils/helpers.py` | 3745 | 1 | d0b32564b357a8cbe5468ed9541b6fef4228e3b924e9147ca802cdbda6c05611 |
| `CORE/project_manager/__init__.py` | 5250 | 1 | e63283bcbfb074c938103957c4c6fbd40098f5a8aaf6ec1df6f53f81263c2591 |
| `CORE/configuration/__init__.py` | 2178 | 66 | 52429aa3fc578f0185f54cf9b49586a4e49941c8774e844ab7ed2c46b31d1e38 |
| `CORE/task_manager/__init__.py` | 27090 | 726 | 3124a8ca8b5e6fc797448eac06ac4d4e376eb0a5b5946b56ec772935a6ee296b |
| `DATA/config.json` | 158 | 7 | 56cfe64e7f0c0976e8ad0d6dac879f74c390b3ec5fa7e97002e18e20bdaaaecc |

## 4. Recuperacion de PCM helpers

### Estado actual

El archivo tiene una sola linea y no puede compilar.

### Estado en 51cc9eb

El archivo esta completo, multilinea y contiene:

- `EXCLUDE_DIRS`
- `EXCLUDE_FILES`
- `sha256_content`
- `is_binary_path`
- `should_exclude`
- `get_files_to_analyze`

Los patrones temporales estan presentes.

### Estado en 712afbd

El archivo no importa por sintaxis invalida: contenia elementos mal escritos dentro de `EXCLUDE_FILES`.

### Ultima version segura

La ultima version valida encontrada es `51cc9eb`.

### Consumidores

Solo se encontro uso indirecto o directo desde:

- `get_files_to_analyze`
- posibles scripts PCM y `DATA/tests/test_pcm_audit.py`

El scanner PCM independiente tiene su propia implementacion de exclusiones.

### Contrato

`should_exclude()` debe:

- excluir directorios por nombre;
- excluir `.env`;
- excluir binarios conocidos;
- excluir temporales por sufijo;
- ser compatible con Windows y rutas relativas.

### Plan R1

- Referencia: `51cc9eb:PCM/src/pcm/utils/helpers.py`.
- Preservar: su estructura completa y funciones auxiliares.
- Corregir adicionalmente: que `should_exclude()` consulte `EXCLUDE_FILES`, sin modificar el scanner.
- Prueba: archivos temp, temp, bak, swp, swo, .env, main.py y rutas `.git/__pycache__`.

## 5. Recuperacion de Project Manager

### Estado actual

El archivo tiene una sola linea y no compila.

### Estado en 51cc9eb

El archivo esta completo y contiene:

- ProjectManager
- cache
- register_project
- _get_project_info
- _scan_project_for_inventory

### Estado en 712afbd

Contiene el bug preexistente de `excluded_dirs` y el `NameError` previo identificado.

### Ultima version segura

`51cc9eb` contiene la version más reciente y más completa, pero incorpora una correccion incompleta de exclusiones.

Conservar:

- estructura de clases;
- metodos publicos;
- persistencia existente;
- filtro separado de directorios y patrones.

Corregir:

- eliminar dependencia no inicializada en la clase;
- devolver o persistir inventario segun un contrato definido;
- no usar `project_id` derivado del tamaño del inventario;
- no abrir conexiones innecesarias dentro del escaneo.

### Plan R2

- Referencia base: `51cc9eb:CORE/project_manager/__init__.py`.
- Alcance: correccion minima de `_scan_project_for_inventory`.
- Mantener `register_project()` sin migracion.
- Prueba temporal: main.py y nested.txt incluidos; git, cache, env y log excluidos.
- No escribir SQLite real.

## 6. Configuration

### Estado actual

Configuration compila y tiene 66 líneas.

Comportamiento temporal comprobado:

- app_name carga;
- name carga como legacy;
- app_name prevalece;
- JSON vacío lanza KeyError;
- round-trip conserva todos los atributos;
- serialización escribe app_name.

### Version de referencia

Conservar el código actual si se confirma que from_file/to_json son consistentes, pero revisar claves desconocidas.

Riesgo:

- `cls(**data)` puede recibir claves extra y lanzar TypeError;
- un diccionario combinado con ambas claves debe normalizarse sin dejar name.

### Plan R3

- conservar compatibilidad app_name/name;
- usar app_name como canonica;
- eliminar name antes de cls(**data);
- ignorar o rechazar claves desconocidas segun contrato aprobado;
- pruebas temporales y no reales.

## 7. Task Manager

### Estado actual

Compila y contiene:

- create_task_v0_2;
- list_tasks_v0_2;
- assign_agent stub.

### Contrato seguro

Para `assign_agent()` mientras no exista persistencia:

- no devolver True como asignacion;
- preferiblemente `NotImplementedError` o estado documental;
- no modificar SQLite.

La decision exacta requiere aprobacion humana.

## 8. Cachés

Cachés modificadas o nuevas:

- configuration cpython-311 modificada;
- configuration cpython-314 no tracked;
- task_manager cpython-314 no tracked;
- helpers cpython-314 no tracked;
- varios caches historicos cpython-314 versionados.

Separa cache historica versionada de cache generada por pruebas posteriores.

Tratamiento:

- no eliminar ahora;
- no asumir que las caches forman parte del codigo;
- limpieza independiente y aprobada despues de recuperar el codigo.

## 9. Validacion global

Resultados:

- Configuration: AST PASS.
- Task Manager: AST PASS.
- PCM helpers: AST FAIL.
- Project Manager: AST FAIL.
- Round-trip Configuration: PASS temporal.
- Recoleccion pytest: bloqueada por los dos archivos invalidos.
- git diff --check: no detecta trailing whitespace activo adicional.

No se ejecutaron E2E ni persistencia real.

## 10. Archivos protegidos

Sin cambios comprobados en esta investigación:

- DATA/config.json
- bases SQLite
- `.gitignore`
- reportes Markdown existentes
- Gateway
- Orchestrator
- Agent Manager
- Circuit Breaker
- Operations Security
- Persistence

Los reportes nuevos no deben sobrescribirse.

## 11. Plan R1–R6

### R1 — PCM helpers

- Referencia: commit 51cc9eb.
- Recuperar el archivo completo.
- Añadir consulta real de EXCLUDE_FILES.
- Mantener separacion entre directorio, binario y sufijo.

### R2 — Project Manager

- Referencia: commit 51cc9eb.
- Recuperar el metodo completo.
- Corregir solo persistencia local y exclusiones necesarias.
- Mantener register_project.

### R3 — Configuration

- Referencia: código actual funcional.
- Conservar normalizacion app_name/name.
- Validar claves extras.

### R4 — Task Manager

- Conservar wrappers.
- Mantener assign_agent fuera de persistencia hasta aprobacion.
- Documentar o cambiar su contrato sin falso True.

### R5 — Cachés

- no eliminar;
- inventariar por Python version;
- limpieza posterior con aprobacion.

### R6 — Git

- no usar checkout/reset/restore;
- preparar una implementacion mediante edicion controlada de archivos;
- primero recuperar helpers y ProjectManager;
- luego reparar Configuration si sigue siendo necesario;
- dejar TaskManager sin persistencia ampliada.

## 12. Bloqueos y limitaciones

- Project Manager no puede importar.
- PCM helpers no puede importar.
- No se puede ejecutar el fixture Project Manager completo.
- No se verificaron bases SQLite reales.
- No se ejecutaron pruebas externas.
- No hay commit posterior que incluya una recuperacion completa.

## 13. Recomendacion final

La recuperacion segura comienza con:

1. Restaurar manualmente el contenido completo de PCM helpers desde `51cc9eb`.
2. Restaurar manualmente el contenido completo de Project Manager desde `51cc9eb`.
3. Conservar Configuration actual y corregir su contrato si se aprueba.
4. No restaurar TaskManager para persistencia ampliada.
5. No tocar DATA/config.json ni cachés.
6. Ejecutar AST e imports antes de aprobar.
