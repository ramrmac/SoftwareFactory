# Auditoría independiente A.1.6 — SoftwareFactory v0.2.2

**Fecha y hora de auditoría:** 2026-12-01 19:36:50 -06:00  
**Rama:** `feature/v022-phase-a-stabilization`  
**HEAD:** `fbb1816a3b4a4554fb54e88cb6375300bb2443c2` (`audit`)  
**Archivo principal:** `CORE/project_manager/__init__.py`  
**Veredicto:** **RECHAZADO**

## 1. Alcance y estado Git

Se inspeccionó el estado del repositorio y se ejecutó el método real
`_scan_project_for_inventory()` sobre un fixture temporal fuera del repositorio.
No se ejecutó `register_project()` ni la suite que podría acceder a SQLite.
Los procesos Python usaron `-B` y `PYTHONDONTWRITEBYTECODE=1`. No se modificó
código, cachés ni bases de datos.

### Estado observado al inicio

`git status --short --branch` y `git status --porcelain=v1` mostraron:

```text
## feature/v022-phase-a-stabilization
 M CORE/project_manager/__init__.py
 M CORE/project_manager/__pycache__/__init__.cpython-314.pyc
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_5_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_5_INDEPENDENT_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_6_IMPLEMENTATION.md
?? tmp/
```

No había archivos staged. El objetivo y su caché rastreada estaban
modificados; los tres reportes y `tmp/` estaban sin seguimiento. No se
inspeccionó ni modificó el contenido de `tmp/`; la auditoría no atribuye
procedencia a esos elementos.

Tras generar este reporte, aparecerá además como untracked. No se atribuyen
los cambios locales a una persona o proceso.

### Hashes y diferencias

| Objeto | Valor |
|---|---|
| SHA-256 actual del archivo auditado | `f745d960cfc0ff6f34636bc42a77693b3be5c8609a6b302388ba8fbb948136de` |
| SHA-256 declarado por PI | `f745d960cfc0ff6f34636bc42a77693b3be5c8609a6b302388ba8fbb948136de` |
| Blob del objetivo en HEAD | `8b2eae1050b581f919bdb7af686dbe6b05d21270` |
| Blob del objetivo en commit base `51cc9eb091b30485c95acce50583fc83e5b792dc` | `81751240d5f37b206ad5080fd344c83c0ad87dab` |

El SHA-256 actual **coincide** con el declarado por PI.

`git diff HEAD -- CORE/project_manager/__init__.py` contiene cambios locales en
el constructor, exclusiones, whitespace y retorno del inventario. En
particular, el constructor de HEAD era `__init__(self, db_path=...)`; el
archivo de trabajo ahora declara `__init__(self, db_path: str)`, sin valor por
defecto. El diff contra el commit base incluye además diferencias anteriores
que ya están en el archivo de trabajo; no se deben atribuir todas a A.1.6.

### Estado de paths protegidos

El estado limitado a `CORE/task_manager/`, `CORE/configuration/`,
`PCM/src/pcm/utils/helpers.py`, `CORE/persistence/`,
`CORE/execution_gateway/`, `CORE/orchestrator/`, `CORE/agent_manager/`,
`CORE/circuit_breaker/`, `CORE/operations_security/`, `DATA/config.json`,
`.gitignore` y bases SQLite no mostró modificaciones locales. El estado
completo tampoco lista archivos de bases SQLite.

La caché `CORE/project_manager/__pycache__/__init__.cpython-314.pyc` sí figura
modificada. Como ya aparecía en el estado inicial y no se ejecutó Python sin
`-B`, no se atribuye a esta auditoría. Los reportes Markdown previos y
`tmp/phase_a16_report.md` aparecen untracked, no como modificaciones de
Markdown histórico rastreado. Esta comprobación de Git describe cambios
respecto a HEAD; no prueba por sí sola el origen de cambios ya incluidos en
HEAD.

## 2. Revisión del código real

### Exclusiones y recorrido

La función local `should_exclude_file()` ahora excluye nombres exactos
`.DS_Store`, `.gitignore`, `Thumbs.db`, `desktop.ini` y `.env`; usa
`fnmatch.fnmatch()` con `*.log`, `*.tmp`, `*.swp` y `*.pyc`. El recorrido usa
`os.walk()` y filtra `dirs[:]` antes de descender por `.git`, `.svn`, `.hg`,
`__pycache__`, `node_modules`, `.idea` y `.vscode`.

El método construye registros con las claves `project_id`, `file_path`,
`full_path`, `size_bytes`, `language`, `hash_sha256` y `created_at`, y devuelve
`inventory`. Los resultados del fixture confirman el tipo, claves, tipos de
valores, tamaño, hash y conservación del `project_id`.

### Conexiones y persistencia

El escaneo no crea ni cierra conexiones SQLite y no persiste el inventario.
`register_project()` obtiene una conexión, inserta el proyecto, llama al
escaneo, confirma la transacción y cierra la conexión en su `finally`. El
resultado del escaneo no se usa ni se persiste.

El bloque `finally: pass` permanece en `_scan_project_for_inventory()`. No
ejecuta ninguna acción y es innecesario. No se observó un cierre doble en
`register_project()`.

### Regresión de compatibilidad fuera del alcance declarado

El constructor perdió el valor por defecto de `db_path`. La firma observada
mediante `inspect.signature()` es `(db_path: str) -> None`, sin valor por
defecto. Sin embargo, `CORE/dashboard/__init__.py` contiene
`self.project_manager = ProjectManager()` en `DashboardUI.__init__`. Ese uso
ahora produce `TypeError` al inicializar Dashboard. El constructor original
en HEAD aceptaba esa llamada mediante su valor por defecto.

Este cambio del constructor no aparece entre las correcciones descritas por
el reporte PI A.1.6. Es una incompatibilidad funcional en el estado actual,
independientemente de que el escaneo pase el fixture.

## 3. Fixture funcional obligatorio

Se creó un fixture temporal externo con los archivos del requerimiento:

```text
fixture/
├── main.py
├── nested.txt
├── Thumbs.db
├── desktop.ini
├── .env
├── .DS_Store
├── .gitignore
├── debug.log
├── temporary.tmp
├── temporary.swp
├── module.pyc
├── .git/config
├── __pycache__/cached.pyc
└── nested/
    ├── example.py
    ├── Thumbs.db
    └── desktop.ini
```

Se invocó el método real con `ProjectManager.__new__(ProjectManager)` para
evitar el constructor y no abrir SQLite. `sqlite3.connect` estuvo protegido
por un contador que habría fallado si el escaneo intentaba conectarse. El
`project_id` enviado fue `916`.

### Salida completa de rutas del inventario

```text
main.py
nested.txt
nested/example.py
```

Resultado: `inventory` es una lista de tres registros. Los tres archivos
elegibles aparecen; ninguno de los elementos que debían excluirse aparece.
El directorio vacío devuelve `[]`.

| Archivo/caso | Resultado | Estado |
|---|---|---|
| `main.py` | Incluido | PASS |
| `nested.txt` | Incluido | PASS |
| `nested/example.py` | Incluido | PASS |
| `Thumbs.db` y `nested/Thumbs.db` | Excluidos | PASS |
| `desktop.ini` y `nested/desktop.ini` | Excluidos | PASS |
| `.env`, `.DS_Store`, `.gitignore` | Excluidos | PASS |
| `debug.log`, `temporary.tmp`, `temporary.swp`, `module.pyc` | Excluidos | PASS |
| `.git/config`, `__pycache__/cached.pyc` | Excluidos | PASS |
| Escaneo de directorio vacío | `[]` | PASS |

Para cada registro se comprobó:

| Comprobación | Resultado |
|---|---|
| Claves exactas del contrato listado arriba | PASS |
| Tipos de `project_id`, rutas, tamaño, lenguaje, hash y fecha | PASS |
| Conservación de `project_id=916` | PASS |
| `size_bytes` igual al tamaño real | PASS |
| `hash_sha256` igual a SHA-256 del contenido muestreado | PASS |
| Recorrido recursivo | PASS |
| Llamadas a `sqlite3.connect` | 0 |

Los archivos de prueba eran menores de 1024 bytes; el hash comprobado coincide
con el algoritmo del método, que calcula SHA-256 del contenido muestreado.

### Comando utilizado

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
@'
# Harness Python: crea los archivos anteriores dentro de tempfile.mkdtemp(),
# crea ProjectManager.__new__(ProjectManager), ejecuta
# _scan_project_for_inventory(root, 916) y el mismo método sobre un directorio
# vacío; compara paths presentes/ausentes, claves, tipos, tamaños e hashes.
# Protege sqlite3.connect, imprime resultados JSON y elimina únicamente su
# propio fixture temporal en finally.
'@ | python -B -
```

## 4. Detección de lenguaje

Se llamó al método real con rutas inexistentes; no se leyeron ni ejecutaron
archivos. El código consulta `Path.suffix` y un mapa de extensiones.

| Extensión | Esperado | Observado | Estado |
|---|---|---|---|
| `.py` | `python` | `python` | PASS |
| `.js` | `javascript` | `javascript` | PASS |
| `.ts` | `typescript` | `typescript` | PASS |
| `.php` | `php` | `php` | PASS |
| `.md` | `markdown` | `markdown` | PASS |
| `.xyz` | `unknown` | `unknown` | PASS |

## 5. AST, whitespace e importación

| Comprobación | Resultado |
|---|---|
| AST con `ast.parse` | PASS |
| Importación dirigida de `ProjectManager` | PASS |
| `git diff --check` | **FAIL** |
| Diferencia de whitespace señalada por Git | Nueva línea con espacios finales en `CORE/project_manager/__init__.py:25` |

El reporte PI dice que quitó espacios finales en líneas 146 y 201. En el
archivo actual no hay errores de whitespace en las líneas añadidas que
corresponden a esas correcciones; sin embargo, `git diff --check` detecta un
espacio final en la línea 25, añadida en el nuevo bloque del constructor.

La inspección de la fuente completa también encontró otros espacios finales
en líneas que ya tenían whitespace en HEAD, con desplazamientos por el bloque
añadido. No se modificaron. La evidencia distingue el whitespace nuevo
reportado por `git diff --check` del whitespace preexistente compartido con
HEAD.

## 6. Contradicciones del reporte PI

| Afirmación | Clasificación | Evidencia |
|---|---|---|
| Fecha PI `December 1, 2025` | **REFUTADA como fecha actual de auditoría** | Fecha/hora observada: 2026-12-01 19:36:50 -06:00. No se puede verificar la fecha real de redacción del reporte PI. |
| SHA-256 declarado | **CONFIRMADA** | Hash actual coincide exactamente, sin distinción de mayúsculas/minúsculas. |
| Se excluyen `Thumbs.db` y `desktop.ini` | **CONFIRMADA** | Fixture real los excluyó tanto en raíz como en `nested/`. |
| Se conserva `.env` | **CONFIRMADA** | Fixture real lo excluyó. |
| Se devuelve lista y se recorre recursivamente | **CONFIRMADA** | Lista real de tres entradas; incluye `nested/example.py`. |
| Se eliminaron espacios finales de líneas 146 y 201 | **PARCIAL** | Esas correcciones están en el delta, pero `git diff --check` falla por espacio final nuevo en línea 25. |
| El working tree y módulos protegidos están limpios | **REFUTADA si se refiere al árbol completo; PARCIAL para paths protegidos** | El árbol tiene cambios en Project Manager y `.pyc`, reportes y `tmp/` untracked; los paths protegidos consultados no muestran cambios locales. |
| HEAD `51cc9eb` | **REFUTADA** | HEAD observado es `fbb1816a3b4a4554fb54e88cb6375300bb2443c2`. |
| Cambios limitados a exclusiones, retorno y whitespace | **REFUTADA / INCOMPLETA** | El delta también reemplaza el constructor con una firma sin valor por defecto; rompe el uso `ProjectManager()` de Dashboard. |
| Se completaron las correcciones A.1.5 | **CONFIRMADA funcionalmente** | El método actual devuelve lista y excluye `.env`; el fixture confirma ambos comportamientos. |

## 7. Comandos de inspección ejecutados

```text
Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'
git branch --show-current
git rev-parse HEAD
git status --short --branch
git status --porcelain=v1
git diff -- CORE/project_manager/__init__.py
git diff 51cc9eb091b30485c95acce50583fc83e5b792dc -- CORE/project_manager/__init__.py
git diff --check
git rev-parse 51cc9eb091b30485c95acce50583fc83e5b792dc:CORE/project_manager/__init__.py
git rev-parse HEAD:CORE/project_manager/__init__.py
Get-FileHash -Algorithm SHA256 CORE\project_manager\__init__.py
```

No se ejecutaron pruebas que creen o modifiquen bases SQLite ni la suite
completa del repositorio.

## 8. Criterios y veredicto

| Criterio | Estado |
|---|---|
| Exclusiones exactas, incluidos `Thumbs.db` y `desktop.ini` | PASS |
| Exclusión `.env` | PASS |
| Globs y filtros de directorio | PASS |
| Retorno de lista, directorio vacío y recorrido recursivo | PASS |
| Claves, tipos, tamaños, hash e `project_id` | PASS |
| Sin conexiones SQLite ni persistencia en el escaneo | PASS |
| Ciclo de conexión de `register_project()` | PASS por inspección estática |
| Sin `finally: pass` innecesario | **FAIL** |
| Compatibilidad del constructor público con Dashboard | **FAIL** |
| AST e importación dirigida | PASS |
| `git diff --check` | **FAIL** |
| Hash actual igual al reportado por PI | PASS |
| Working tree limpio | **FAIL** |

**Veredicto: RECHAZADO.**

Las correcciones funcionales del inventario pasan el fixture requerido,
incluidas las exclusiones y la recursividad. No obstante, persiste
`finally: pass`, el delta introduce whitespace señalado por Git y, más
importante, elimina el argumento predeterminado del constructor que utiliza
Dashboard. No se aprueba A.1.6 ni se recomienda avanzar a Fase B.
