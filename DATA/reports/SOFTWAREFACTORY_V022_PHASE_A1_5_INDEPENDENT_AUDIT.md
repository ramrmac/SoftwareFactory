# Auditoría independiente A.1.5 — SoftwareFactory v0.2.2

**Fecha y hora de auditoría:** 2026-12-01 19:07:26 -06:00  
**Rama:** `feature/v022-phase-a-stabilization`  
**HEAD:** `fbb1816a3b4a4554fb54e88cb6375300bb2443c2` (`audit`)  
**Archivo auditado:** `CORE/project_manager/__init__.py`  
**Veredicto:** **RECHAZADO**

## 1. Alcance y método

Se inspeccionó el estado real del repositorio y se ejecutó el método real
`ProjectManager._scan_project_for_inventory()` contra directorios temporales
creados fuera del repositorio. No se ejecutó `register_project()` ni pruebas
que pudieran escribir en SQLite. El constructor se evitó mediante
`ProjectManager.__new__(ProjectManager)`. Python se ejecutó con `-B` y
`PYTHONDONTWRITEBYTECODE=1`.

No se modificó código, bases de datos, cachés ni reportes previos. El único
archivo creado por esta auditoría es este reporte.

## 2. Estado Git y trazabilidad

### Estado observado antes de crear este reporte

`git status --short --branch`:

```text
## feature/v022-phase-a-stabilization
 M CORE/project_manager/__init__.py
 M CORE/project_manager/__pycache__/__init__.cpython-314.pyc
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_5_IMPLEMENTATION.md
```

`git status --porcelain=v1` confirmó el mismo resultado. No hay archivos
staged. Hay dos archivos modificados sin stage y un reporte de implementación
sin seguimiento. Tras guardar este reporte, también aparecerá como un archivo
nuevo sin seguimiento.

La afirmación del reporte PI de que el working tree terminó limpio es
**REFUTADA**. El objetivo está modificado, un `.pyc` rastreado está modificado
y el reporte de implementación es untracked. El estado no demuestra quién
originó el cambio del `.pyc`; no se atribuye a esta auditoría ni se altera.

### Hashes y diffs

| Objeto | SHA / resultado |
|---|---|
| SHA-256 del archivo actual `CORE/project_manager/__init__.py` | `B61059E7096DFEE9D4032A9BBF16359B246F7DC6EE4513CBC46DDDB53A122A06` |
| Blob del objetivo en HEAD | `8b2eae1050b581f919bdb7af686dbe6b05d21270` |
| Blob del objetivo en `51cc9eb091b30485c95acce50583fc83e5b792dc` | `81751240d5f37b206ad5080fd344c83c0ad87dab` |
| SHA-256 del archivo objetivo extraído de ese commit base | `657b66c280129dda0ad5e8fb707a03de2f28574816fa59eb31b38f8855a032a0` |

`git diff HEAD -- CORE/project_manager/__init__.py` muestra seis líneas
añadidas (incluidas líneas en blanco/comentario), sin eliminaciones. El delta
local sobre HEAD agrega la exclusión literal de `.env` y `return inventory`.
No agrega reglas para `Thumbs.db` ni `desktop.ini`.

`git diff 51cc9eb091b30485c95acce50583fc83e5b792dc -- CORE/project_manager/__init__.py`
también incluye diferencias ya presentes en HEAD respecto al commit base,
además del delta local A.1.5. Por ello, el diff del commit base no equivale al
cambio exclusivo de A.1.5.

### Integridad de los paths protegidos

La consulta `git status --short` limitada a
`CORE/task_manager/__init__.py`, `CORE/configuration/__init__.py`,
`PCM/src/pcm/utils/helpers.py`, `CORE/persistence/`,
`CORE/execution_gateway/`, `CORE/orchestrator/`, `CORE/agent_manager/`,
`CORE/circuit_breaker/`, `CORE/operations_security/`, `.gitignore`,
`DATA/config.json` y bases SQLite no mostró modificaciones.

El path de caché `CORE/project_manager/__pycache__/__init__.cpython-314.pyc`
sí aparece modificado. No se observó otro Markdown histórico modificado; el
reporte PI de A.1.5 estaba untracked al inicio de la auditoría. La evidencia
solo permite afirmar el estado observado, no atribuir origen a los cambios
locales.

## 3. Implementación observada

`_scan_project_for_inventory()`:

1. Inicializa `inventory` como lista.
2. Usa `os.walk(root_path)` y filtra `dirs[:]` antes de que `os.walk` descienda.
3. Filtra nombres de archivo con `should_exclude_file()`.
4. Construye registros con las claves `project_id`, `file_path`, `full_path`,
   `size_bytes`, `language`, `hash_sha256` y `created_at`.
5. Devuelve `inventory` al final.
6. Devuelve una lista vacía con un directorio vacío.

El escaneo no contiene creación, cierre ni uso de conexiones SQLite, ni
persistencia de registros. `register_project()` crea/obtiene su conexión,
inserta el proyecto, llama al escaneo, hace `commit()` y cierra la conexión en
su `finally`. El valor devuelto por el escaneo se ignora y el inventario no se
persiste. No se encontró un cierre doble en ese ciclo.

El `finally: pass` del escaneo no ejecuta ninguna acción y es redundante; no
es una fuga ni un cierre necesario. El parámetro llamado `project_id` recibe
`normalized_path` desde `register_project()`; el escaneo conserva exactamente
el valor recibido en cada registro. Esto es un detalle preexistente del
llamador, no una modificación de A.1.5.

**Conexiones en fixture:** cero llamadas a `sqlite3.connect` durante los dos
escaneos probados. No se utilizó una base real.

## 4. Prueba funcional reproducida

Se creó un fixture temporal fuera del repositorio. Incluyó los archivos
solicitados, `nested/example.py`, los siete directorios excluidos requeridos
(`.git`, `.svn`, `.hg`, `__pycache__`, `node_modules`, `.idea`, `.vscode`) y
copias en `nested/` de los archivos exactos/glob para evaluar ambos niveles.
El método real se invocó con un objeto creado mediante `__new__`, sin
constructor ni conexión.

Comando del harness:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
@'
# Script Python: crea el fixture temporal, escribe los archivos, instancia
# ProjectManager.__new__(ProjectManager), ejecuta
# _scan_project_for_inventory(root, 741), ejecuta también el escaneo de un
# directorio vacío y serializa tipo/paths/registros/resultados a JSON.
'@ | python -B -
```

El harness usó archivos de contenido conocido; comprobó lista, conjunto de
claves, tipos, conservación de `project_id`, tamaño y SHA-256 del contenido
muestreado (los archivos eran menores de 1024 bytes).

### Salida real de paths

```text
Thumbs.db
desktop.ini
main.py
nested.txt
nested/Thumbs.db
nested/desktop.ini
nested/example.py
```

Resultado: lista de 7 elementos. `main.py`, `nested.txt` y
`nested/example.py` sí aparecen. El recorrido recursivo funciona en esta
reproducción.

| Archivo/caso | Resultado observado | Criterio |
|---|---:|---|
| `main.py` | Incluido | PASS |
| `nested.txt` | Incluido | PASS |
| `nested/example.py` | Incluido | PASS |
| `debug.log`, también `nested/debug.log` | Excluidos | PASS |
| `temporary.tmp`, también `nested/temporary.tmp` | Excluidos | PASS |
| `temporary.swp`, también `nested/temporary.swp` | Excluidos | PASS |
| `module.pyc`, también `nested/module.pyc` | Excluidos | PASS |
| `.env`, también `nested/.env` | Excluidos | PASS |
| `.DS_Store`, también `nested/.DS_Store` | Excluidos | PASS |
| `.gitignore`, también `nested/.gitignore` | Excluidos | PASS |
| `Thumbs.db`, también `nested/Thumbs.db` | Incluidos | **FAIL** |
| `desktop.ini`, también `nested/desktop.ini` | Incluidos | **FAIL** |
| Contenido de los siete directorios excluidos | Excluido | PASS |
| `.git/config` | Excluido | PASS |
| `__pycache__/cached.pyc` | Excluido | PASS |
| Directorio vacío | Devuelve `[]` | PASS |

Todos los siete registros observados tenían exactamente las claves indicadas
por la implementación, tipos compatibles con los valores usados, `project_id`
igual a `741`, tamaños correctos y hash SHA-256 coincidente con el contenido
muestreado. No hubo `NameError` ni `AttributeError`.

El código enumera `Thumbs.db` y `desktop.ini` en `EXCLUDE_PATTERNS`, pero la
función de escaneo no consume esa constante. Ninguno aparece en
`exclude_files_exact` ni en las reglas glob, por lo que ambos pasan al
inventario. Su exclusión declarada por el reporte PI no se reproduce.

## 5. Exclusiones y detección de lenguaje

### Exclusiones

| Categoría | Casos requeridos | Resultado real |
|---|---|---|
| Directorios | `.git`, `.svn`, `.hg`, `__pycache__`, `node_modules`, `.idea`, `.vscode` | PASS: filtrados de `dirs` antes de descender |
| Archivos exactos | `.env`, `.DS_Store`, `.gitignore` | PASS en raíz y subdirectorio |
| Archivos exactos | `Thumbs.db`, `desktop.ini` | **FAIL** en raíz y subdirectorio |
| Globs | `*.log`, `*.tmp`, `*.swp`, `*.pyc` | PASS en raíz y subdirectorio |

Los patrones glob se aplican a nombres de archivo y no se convierten en
nombres literales de directorio. La exclusión de directorios se realiza por
separado con comparación exacta.

### `_detect_language()`

Se llamó al método real con rutas inexistentes, por lo que la prueba no
dependió de lectura o ejecución de archivos. El código obtiene únicamente
`Path.suffix` y consulta un mapa; no abre ni ejecuta los archivos.

| Extensión | Esperado | Observado | Resultado |
|---|---|---|---|
| `.py` | `python` | `python` | PASS |
| `.js` | `javascript` | `javascript` | PASS |
| `.ts` | `typescript` | `typescript` | PASS |
| `.php` | `php` | `php` | PASS |
| `.md` | `markdown` | `markdown` | PASS |
| `.xyz` | `unknown` | `unknown` | PASS |

## 6. Contradicciones del reporte PI

| Declaración | Clasificación | Evidencia |
|---|---|---|
| Fecha del reporte: `2025-09-24` | **CONFIRMADA como fecha declarada; incorrecta como fecha de esta auditoría** | La fecha/hora del sistema observada para la auditoría es 2026-12-01 19:07:26 -06:00. No se puede verificar cuándo se redactó el reporte PI. |
| Working tree limpio al terminar | **REFUTADA** | `git status` muestra el objetivo y `.pyc` modificados, y el reporte PI untracked. |
| Se añadió `return inventory` | **CONFIRMADA** | Está en el archivo actual y el fixture recibe una lista. |
| Se añadieron exclusiones `.env` y `desktop.ini` | **PARCIAL / CONTRADICHA** | `.env` está excluido; `desktop.ini` se incluye en el inventario. |
| `Thumbs.db` y `desktop.ini` excluidos | **REFUTADA** | Fixture real incluyó ambos en raíz y subdirectorio. |
| `nested/example.py` no aparece por limitación del entorno | **REFUTADA para la reproducción actual; origen de la observación PI NO VERIFICABLE** | El método real recorrió el subdirectorio y añadió el archivo; no hay evidencia reproducible para atribuir el resultado PI al entorno. |
| Se probó el método real y el inventario funciona | **NO VERIFICABLE respecto a la ejecución histórica PI; PARCIALMENTE CONFIRMADA por esta auditoría** | El reporte PI documenta contradicciones y no aporta salida confiable; esta auditoría sí reproduce retorno y recorrido, pero falla dos exclusiones obligatorias. |
| Solo se modificó Project Manager | **REFUTADA** | El estado Git incluye además un `.pyc` modificado y un reporte de implementación untracked. |
| SHA-256 final no disponible en el reporte PI | **CONFIRMADA** | El reporte muestra un marcador sin hash; esta auditoría calculó el SHA-256 del archivo actual indicado arriba. |

## 7. Integridad, pruebas y límites

| Verificación | Resultado |
|---|---|
| AST con `ast.parse` sobre el archivo actual | PASS |
| Importación dirigida de `ProjectManager` | PASS |
| Fixture real, recorrido recursivo y lista retornada | PASS |
| Fixture vacío | PASS |
| Estructura, claves, tipos, tamaños, hash de muestra e ID recibido | PASS |
| Conexión SQLite desde el escaneo | PASS: ninguna |
| Detección de lenguaje | PASS |
| Directorios y globs requeridos | PASS |
| Exclusiones `Thumbs.db` y `desktop.ini` | **FAIL** |
| `git diff --check` | **FAIL**: trailing whitespace en las líneas añadidas 146 y 201 del objetivo |
| Suite de pruebas del repositorio | NOT RUN |
| Operaciones SQLite y `register_project()` | NOT RUN para evitar escrituras en bases; su ciclo se revisó estáticamente |

El archivo de pruebas localizado en `CORE/tests/test_project_manager.py`
comprueba el valor de retorno de `register_project()` y contiene pruebas
relacionadas con base de datos. No se ejecutó porque esta auditoría no debe
arriesgar escrituras. No se creó ninguna prueba en el repositorio.

Comandos de inspección ejecutados (además del harness):

```text
Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'
git branch --show-current
git rev-parse HEAD
git status --short --branch
git status --porcelain=v1
git diff HEAD -- CORE/project_manager/__init__.py
git diff 51cc9eb091b30485c95acce50583fc83e5b792dc -- CORE/project_manager/__init__.py
git diff --check
git rev-parse 51cc9eb091b30485c95acce50583fc83e5b792dc:CORE/project_manager/__init__.py
git rev-parse HEAD:CORE/project_manager/__init__.py
```

Limitación: el estado observado permite distinguir los cambios locales
presentes, pero no identificar qué persona o proceso los generó ni cuándo se
modificó el `.pyc`.

## 8. Criterios de aceptación y veredicto

| Criterio | Estado |
|---|---|
| El escaneo devuelve lista y lista vacía para directorio vacío | PASS |
| Inventario incluye archivos elegibles en subdirectorios | PASS |
| Los registros preservan estructura, tipos, tamaño, hash y valor recibido | PASS |
| No hay conexiones ni persistencia dentro del escaneo | PASS |
| Todos los directorios requeridos se excluyen | PASS |
| Todos los archivos exactos requeridos se excluyen | **FAIL** |
| Todos los patrones glob requeridos se excluyen | PASS |
| AST e importación dirigida correctos | PASS |
| Working tree limpio como afirma el reporte PI | **FAIL** |
| No hay whitespace introducido detectado por `git diff --check` | **FAIL** |

**Veredicto: RECHAZADO.**

El retorno del inventario y el recorrido recursivo funcionan en la prueba
reproducida. Sin embargo, el fixture real incluye `Thumbs.db` y `desktop.ini`,
que son exclusiones obligatorias; el estado Git también contradice la
declaración de árbol limpio. No se recomienda aceptar A.1.5 ni avanzar a Fase B
con esta evidencia.
