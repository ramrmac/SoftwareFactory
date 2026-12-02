# Auditoría independiente A.1.9 — Project Manager

**Fecha y hora:** 2026-12-02 00:17:11 -06:00  
**Rama:** `feature/v022-phase-a-stabilization`  
**HEAD:** `fbb1816a3b4a4554fb54e88cb6375300bb2443c2` (`audit`)  
**Archivo auditado:** `CORE/project_manager/__init__.py`  
**Veredicto:** **FAIL**

## 1. Alcance

Auditoría de solo lectura. No se modificó código, configuración, SQLite ni
archivos `.pyc`; no se llamó a `register_project()`. Las verificaciones Python
se ejecutaron con `-B` y `PYTHONDONTWRITEBYTECODE=1`. El método real se probó
con fixture temporal fuera del repositorio y una instancia de
`ProjectManager.__new__(ProjectManager)`.

El único archivo nuevo de esta auditoría es este reporte.

## 2. Estado Git y trazabilidad

Comandos ejecutados:

```text
Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'
git branch --show-current
git rev-parse HEAD
git status --short
git status --porcelain=v1
git diff --cached --name-status
git diff --name-status
git diff HEAD -- CORE/project_manager/__init__.py
git diff --check -- CORE/project_manager/__init__.py
Get-FileHash -Algorithm SHA256 CORE\project_manager\__init__.py
```

### Estado inicial observado

```text
 M CORE/persistence/__pycache__/__init__.cpython-314.pyc
 M CORE/project_manager/__init__.py
 M CORE/project_manager/__pycache__/__init__.cpython-311.pyc
 M CORE/project_manager/__pycache__/__init__.cpython-314.pyc
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_5_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_5_INDEPENDENT_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_6_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_6_INDEPENDENT_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_7_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_8_FINAL_STATE_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_8_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_9_IMPLEMENTATION.md
?? Modelfile-32k
?? Modelfile-66k
?? test_inventory_fixture_a17/
?? tmp/
```

No había cambios staged. Los cambios unstaged iniciales eran los cuatro
archivos modificados indicados por `git status`; el objetivo
`CORE/project_manager/__init__.py` estaba modificado respecto a HEAD.
`git diff --cached --name-status` no produjo salida.

El SHA-256 actual del archivo fue:

```text
4E585C8A619F26755A08D89427F53579CB5AB0F800357FAE313545B059F969C9
```

La comprobación final repitió `git status --short` y confirmó que los estados
de los `.pyc` observados al inicio no cambiaron durante la auditoría. El
reporte solicitado aparece adicionalmente como untracked después de crearse.
No se atribuye el origen de ningún cambio local.

### `.pyc` observados antes y después

| Ruta | Estado inicial | Estado final |
|---|---|---|
| `CORE/persistence/__pycache__/__init__.cpython-314.pyc` | Modificado (`M`) | Modificado (`M`), sin cambio de estado |
| `CORE/project_manager/__pycache__/__init__.cpython-311.pyc` | Modificado (`M`) | Modificado (`M`), sin cambio de estado |
| `CORE/project_manager/__pycache__/__init__.cpython-314.pyc` | Modificado (`M`) | Modificado (`M`), sin cambio de estado |
| `test_inventory_fixture_a17/module.pyc` | Untracked bajo directorio untracked | Untracked, sin cambio de estado |

No se registraron hashes iniciales de esos archivos, por lo que solo se puede
confirmar que su estado Git no cambió; no se afirma igualdad byte por byte.

### Diff exacto del objetivo contra HEAD

Capturado con `git diff --unified=0 HEAD -- CORE/project_manager/__init__.py`:

```diff
diff --git a/CORE/project_manager/__init__.py b/CORE/project_manager/__init__.py
index 8b2eae1..dc056ba 100644
--- a/CORE/project_manager/__init__.py
+++ b/CORE/project_manager/__init__.py
@@ -99 +99 @@ class ProjectManager:
-            self._scan_project_for_inventory(root_path, normalized_path)
+            self._scan_project_for_inventory(root_path, project_id)
@@ -151,3 +151,9 @@ class ProjectManager:
-        try:
-            total_files = 0
-            total_bytes = 0
+        total_files = 0
+        total_bytes = 0
+        
+        for root, dirs, files in os.walk(root_path):
+            # Filtrar directorios excluidos EXACTAMENTE (por nombre)
+            dirs[:] = [d for d in dirs if d not in excluded_dirs_exact]
+            
+            # Filtrar archivos usando función de exclusión
+            files_to_process = [f for f in files if not should_exclude_file(f)]
@@ -155,3 +161,2 @@ class ProjectManager:
-            for root, dirs, files in os.walk(root_path):
-                # Filtrar directorios excluidos EXACTAMENTE (por nombre)
-                dirs[:] = [d for d in dirs if d not in excluded_dirs_exact]
+            for file in files_to_process:
+                full_path = Path(root) / file
@@ -159,2 +164,3 @@ class ProjectManager:
-                # Filtrar archivos usando función de exclusión
-                files_to_process = [f for f in files if not should_exclude_file(f)]
+                # Skip symlinks si existen
+                if full_path.is_symlink():
+                    continue
@@ -162,2 +168,19 @@ class ProjectManager:
-                for file in files_to_process:
-                    full_path = Path(root) / file
+                try:
+                    with open(full_path, 'rb') as f:
+                        size = f.seek(0, 2)
+                        f.seek(0)
+                        content_sample = f.read(min(size, 1024))
+                        
+                        # Hash SHA-256 simple para inventario
+                        import hashlib
+                        file_hash = hashlib.sha256(content_sample).hexdigest()
+                        
+                    inventory.append({
+                        'project_id': project_id,
+                        'file_path': str(full_path.relative_to(root_path)),
+                        'full_path': str(full_path),
+                        'size_bytes': size,
+                        'language': self._detect_language(str(full_path)),
+                        'hash_sha256': file_hash,
+                        'created_at': datetime.now().isoformat(),
+                    })
@@ -165,32 +188,6 @@ class ProjectManager:
-                    # Skip symlinks si existen
-                    if full_path.is_symlink():
-                        continue
-                    
-                    try:
-                        with open(full_path, 'rb') as f:
-                            size = f.seek(0, 2)
-                            f.seek(0)
-                            content_sample = f.read(min(size, 1024))
-                            
-                            # Hash SHA-256 simple para inventario
-                            import hashlib
-                            file_hash = hashlib.sha256(content_sample).hexdigest()
-                            
-                        inventory.append({
-                            'project_id': project_id,
-                            'file_path': str(full_path.relative_to(root_path)),
-                            'full_path': str(full_path),
-                            'size_bytes': size,
-                            'language': self._detect_language(str(full_path)),
-                            'hash_sha256': file_hash,
-                            'created_at': datetime.now().isoformat(),
-                        })
-                            
-                    except (IOError, PermissionError):
-                        pass
-            
-            total_files = len(inventory)
-            
-        finally:
-            # No conn.close() - connection belongs to register_project()
-            pass
+                except (IOError, PermissionError):
+                    pass
+        
+        total_files = len(inventory)
+        
+        return inventory
```

El diff modifica el argumento que recibe el escaneo (`project_id` en lugar de
`normalized_path`), elimina el `try/finally` vacío, deja el recorrido en el
método y añade el retorno al final. No cambia la función local
`should_exclude_file()` ni agrega las exclusiones exactas `.env`,
`Thumbs.db` o `desktop.ini`.

## 3. Inspección del código con líneas reales

La firma y el ciclo de `register_project()`:

```text
23:     def __init__(self, db_path: str = "DATA/softwarefactory.db"):
69:     def register_project(
85:         conn = self.connection_pool.get_connection()
96:             project_id = cursor.lastrowid
99:             self._scan_project_for_inventory(root_path, project_id)
101:             conn.commit()
104:         except Exception as e:
105:             conn.rollback()
107:         finally:
108:             conn.close()
```

El constructor mantiene el valor por defecto `DATA/softwarefactory.db`.
`register_project()` obtiene, confirma, revierte en error y cierra su
conexión. La llamada al escaneo entrega el ID insertado.

Extractos del escaneo:

```text
110:     def _scan_project_for_inventory(self, root_path: Path, project_id: int):
118:         inventory = []
121:         excluded_dirs_exact = {
122:             '.git', '.svn', '.hg', '__pycache__', 'node_modules',
123:             '.idea', '.vscode'
124:         }
126:         def should_exclude_file(filename: str) -> bool:
139:             exclude_files_exact = {'.DS_Store', '.gitignore'}
140:             if filename in exclude_files_exact:
141:                 return True
144:             exclude_patterns_glob = ['*.log', '*.tmp', '*.swp', '*.pyc']
146:                 if fnmatch.fnmatch(filename, pattern):
147:                     return True
149:             return False
154:         for root, dirs, files in os.walk(root_path):
156:             dirs[:] = [d for d in dirs if d not in excluded_dirs_exact]
159:             files_to_process = [f for f in files if not should_exclude_file(f)]
168:                 try:
169:                     with open(full_path, 'rb') as f:
174:                         # Hash SHA-256 simple para inventario
176:                         file_hash = hashlib.sha256(content_sample).hexdigest()
178:                     inventory.append({
179:                         'project_id': project_id,
180:                         'file_path': str(full_path.relative_to(root_path)),
181:                         'full_path': str(full_path),
182:                         'size_bytes': size,
183:                         'language': self._detect_language(str(full_path)),
184:                         'hash_sha256': file_hash,
185:                         'created_at': datetime.now().isoformat(),
186:                     })
188:                 except (IOError, PermissionError):
189:                     pass
191:         total_files = len(inventory)
193:         return inventory
```

No existe `finally: pass` en `_scan_project_for_inventory()`. El único
`finally` de `register_project()` relevante al ciclo de conexión es la línea
107–108. El retorno en línea 193 está a nivel del método: fuera de la función
local, del `for` y del `except`. Para una ruta normal, el método termina el
`os.walk`, calcula `total_files` y llega al retorno. Errores `IOError` o
`PermissionError` durante un archivo se omiten mediante el `except`; otros
errores se propagan, no se convierten en una lista de éxito.

El escaneo no accede a `connection_pool`, no invoca `get_connection()`,
`commit()`, `rollback()` ni `close()`, y no persiste registros.

## 4. Prueba funcional aislada

Se creó un directorio con `tempfile.mkdtemp()` fuera del repositorio, y se
invocó `_scan_project_for_inventory()` directamente en
`ProjectManager.__new__(ProjectManager)`, con `project_id=741`. No se llamó al
constructor ni a `register_project()`.

Fixture:

```text
fixture/
├── main.py
├── README.md
├── debug.log
├── cache.tmp
├── swap.swp
├── compiled.pyc
├── .env
├── .DS_Store
├── Thumbs.db
├── desktop.ini
├── .gitignore
├── .git/config
├── __pycache__/internal.py
├── node_modules/package.json
└── nested/
    ├── example.py
    └── notes.txt
```

El fixture se eliminó al terminar el script, exclusivamente desde su ruta
temporal fuera del repositorio. SQLite fue protegido durante la ejecución:
`sqlite3.connect` se reemplazó temporalmente por una función que registraría y
fallaría ante cualquier intento de conexión. El contador quedó en cero.

### Resultado real del inventario

```text
.env
README.md
Thumbs.db
desktop.ini
main.py
nested/example.py
nested/notes.txt
```

Resultado de tipo: `list`. El directorio vacío produjo `[]`. No se produjo
traceback.

### Resultados individuales

| Elemento | Resultado esperado | Observado | Estado |
|---|---|---|---|
| `main.py` | Incluir | Incluido | PASS |
| `README.md` | Incluir | Incluido | PASS |
| `nested/example.py` | Incluir | Incluido | PASS |
| `nested/notes.txt` | Incluir | Incluido | PASS |
| `debug.log` | Excluir | Excluido | PASS |
| `cache.tmp` | Excluir | Excluido | PASS |
| `swap.swp` | Excluir | Excluido | PASS |
| `compiled.pyc` | Excluir | Excluido | PASS |
| `.DS_Store` | Excluir | Excluido | PASS |
| `.gitignore` | Excluir | Excluido | PASS |
| `.git/config` | Excluir | Excluido | PASS |
| `__pycache__/internal.py` | Excluir | Excluido | PASS |
| `node_modules/package.json` | Excluir | Excluido | PASS |
| `.env` | Excluir | **Incluido** | **FAIL** |
| `Thumbs.db` | Excluir | **Incluido** | **FAIL** |
| `desktop.ini` | Excluir | **Incluido** | **FAIL** |
| Directorio vacío | `[]` | `[]` | PASS |

La prueba real muestra que las reglas glob y los filtros de directorio listados
funcionan. Las tres exclusiones exactas fallidas no aparecen en
`should_exclude_file()` (la documentación de la función las menciona, pero la
implementación solo comprueba `.DS_Store` y `.gitignore` como nombres exactos).
La constante global `EXCLUDE_PATTERNS` no es consultada por esa función.

### Estructura y contenido de registros

Cada uno de los siete registros del resultado, incluidos los tres que no
debieron aparecer, pasó estas comprobaciones:

| Comprobación | Resultado |
|---|---|
| Claves exactas: `project_id`, `file_path`, `full_path`, `size_bytes`, `language`, `hash_sha256`, `created_at` | PASS |
| Tipos de valores compatibles con los campos | PASS |
| `project_id == 741` | PASS |
| `size_bytes` igual al tamaño real | PASS |
| `hash_sha256` igual al SHA-256 independiente del contenido muestreado | PASS |
| No hubo llamadas a `sqlite3.connect` | PASS: cero |

Todos los archivos del fixture eran menores de 1024 bytes. La comparación
independiente usó SHA-256 del contenido completo, que coincide aquí con la
muestra de hasta 1024 bytes que calcula el método.

## 5. Constructor, sintaxis e importación

Inspección de firma con:

```powershell
python -B -c "import inspect; from CORE.project_manager import ProjectManager; s=inspect.signature(ProjectManager); print(s); print(s.parameters['db_path'].default)"
```

Resultado:

```text
(db_path: str = 'DATA/softwarefactory.db')
default= DATA/softwarefactory.db
```

La compatibilidad de `ProjectManager()` se confirma por la firma sin
instanciar el objeto; no se abrió pool ni base de datos.

Comprobaciones ejecutadas:

```text
python -B -c "import ast,pathlib; ast.parse(pathlib.Path(...).read_text(...)); print('AST OK')"
  AST OK

python -B -c "from CORE.project_manager import ProjectManager; print(...)"
  IMPORT OK: ProjectManager
```

No se ejecutó `py_compile`, que puede escribir bytecode. AST e importación son
validaciones de sintaxis/carga y no se consideran prueba de funcionalidad;
la funcionalidad se evaluó por separado con el fixture real.

## 6. Whitespace y comparación del reporte PI

`git diff --check -- CORE/project_manager/__init__.py` devolvió exit code 2 y
reportó espacios finales en las líneas añadidas:

```text
CORE/project_manager/__init__.py:153: trailing whitespace.
CORE/project_manager/__init__.py:157: trailing whitespace.
CORE/project_manager/__init__.py:173: trailing whitespace.
CORE/project_manager/__init__.py:177: trailing whitespace.
CORE/project_manager/__init__.py:190: trailing whitespace.
CORE/project_manager/__init__.py:192: trailing whitespace.
```

No se corrigieron durante la auditoría.

El reporte A.1.9 afirma que se eliminó el `finally: pass` y se añadió
`return inventory`; ambos puntos se confirman en el código actual. Sin
embargo, el reporte PI reconoce que no ejecutó la prueba funcional aislada y
que no verificó el método real, por lo que su afirmación de recuperación
funcional no estaba reproducida allí. La prueba independiente sí confirmó
retorno, recorrido y estructura, pero detectó que `.env`, `Thumbs.db` y
`desktop.ini` entran en el inventario.

El reporte PI declara que solo se modificó el archivo principal. El estado
observado incluye archivos `.pyc` modificados y múltiples elementos
untracked; no se puede atribuir su procedencia ni establecer que se hayan
creado durante A.1.9. El objetivo principal sí tiene un diff local, mostrado
arriba.

## 7. Comandos principales ejecutados

```text
git branch --show-current
git rev-parse HEAD
git status --short
git status --porcelain=v1
git diff --cached --name-status
git diff --name-status
git diff HEAD -- CORE/project_manager/__init__.py
git diff --unified=0 HEAD -- CORE/project_manager/__init__.py
git diff --check -- CORE/project_manager/__init__.py
Get-FileHash -Algorithm SHA256 CORE\project_manager\__init__.py
python -B -c "<ast.parse del módulo>"
python -B -c "<importación dirigida de ProjectManager>"
python -B -c "<inspección de firma con inspect.signature>"
PYTHONDONTWRITEBYTECODE=1 python -B - "<fixture temporal y ejecución del método real>"
```

Estado final: las rutas `.pyc` conservan los estados Git iniciales; el
objetivo y sus cambios no fueron alterados por la auditoría. El reporte de
auditoría es la única ruta nueva creada por esta tarea.

## 8. Veredicto

| Criterio requerido para PASS | Resultado |
|---|---|
| Método real devuelve lista | PASS |
| Retorno ubicado a nivel del método y alcanzable en recorrido normal | PASS |
| Recursividad y archivos permitidos en subdirectorios | PASS |
| Registro, tipos, ID, tamaño y hash correctos | PASS |
| Independencia de SQLite demostrada con instancia sin constructor | PASS |
| Constructor con valor por defecto y llamada compatible por firma | PASS |
| Sin `finally: pass` en el escaneo | PASS |
| Exclusiones de archivos y directorios del fixture | **FAIL**: `.env`, `Thumbs.db`, `desktop.ini` incluidos |
| `git diff --check` | **FAIL**: seis líneas añadidas con trailing whitespace |

**Veredicto final: FAIL.** Aunque A.1.9 restaura el retorno y la ejecución
recursiva real funciona sin SQLite, las exclusiones fallidas impiden cumplir
el criterio funcional obligatorio. No se recomienda avanzar a Fase B.
