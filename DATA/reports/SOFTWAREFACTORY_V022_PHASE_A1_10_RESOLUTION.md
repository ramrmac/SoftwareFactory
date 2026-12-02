# Resolución A.1.10 — Project Manager

**Proyecto:** SoftwareFactory v0.2.2  
**Rama:** `feature/v022-phase-a-stabilization`  
**HEAD:** `fbb1816a3b4a4554fb54e88cb6375300bb2443c2` (`audit`)  
**Archivo de código autorizado:** `CORE/project_manager/__init__.py`  
**Reporte:** `DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_10_RESOLUTION.md`  
**Veredicto final:** **RESOLVED**

## 1. Alcance y método

Se preservaron los cambios preexistentes del working tree. La edición de código
se delegó a un agente implementador bajo el rol de PI, con instrucciones
limitadas al archivo autorizado. La investigación y las pruebas posteriores
fueron independientes. No se invocó un proceso externo Ollama en este
entorno.

No se ejecutó `register_project()`, no se accedió a una base SQLite real, no se
modificaron cachés y no se realizaron operaciones Git destructivas. Las
pruebas Python utilizaron `-B` y `PYTHONDONTWRITEBYTECODE=1`; los fixtures
temporales se crearon fuera del repositorio y se eliminaron desde su propia
ruta temporal.

## 2. Estado inicial (Ciclo 0)

Capturado el **2026-12-02 00:21:03 -06:00**:

```text
branch: feature/v022-phase-a-stabilization
HEAD:   fbb1816a3b4a4554fb54e88cb6375300bb2443c2
```

`git status --short`:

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
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_9_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_9_IMPLEMENTATION.md
?? Modelfile-32k
?? Modelfile-66k
?? test_inventory_fixture_a17/
?? tmp/
```

No había archivos staged. El estado unstaged incluía el objetivo y tres `.pyc`
modificados. También había el fixture untracked
`test_inventory_fixture_a17/module.pyc`. Los reportes, `Modelfile-*`,
`test_inventory_fixture_a17/` y `tmp/` ya estaban presentes antes de este
ciclo; no se atribuye su origen a A.1.9 o A.1.10.

SHA-256 inicial de `CORE/project_manager/__init__.py`:

```text
4E585C8A619F26755A08D89427F53579CB5AB0F800357FAE313545B059F969C9
```

`git diff --check -- CORE/project_manager/__init__.py` inicialmente falló con
seis líneas añadidas con trailing whitespace (153, 157, 173, 177, 190 y 192).
El diff inicial ya contenía el retorno `inventory`, la eliminación del
`finally: pass` del escaneo y el paso de `project_id` desde
`register_project()`.

El reporte A.1.9 completo fue leído. Su auditoría confirmó los tres defectos
de exclusión y los seis errores de whitespace reproducidos al iniciar este
ciclo.

## 3. Diagnóstico y ciclo de exclusiones (Ciclo 1)

Se ejecutó el método real sobre una instancia hecha mediante
`ProjectManager.__new__(ProjectManager)`, con SQLite bloqueado. Resultado
inicial:

```text
tipo: list
paths: .env, Thumbs.db, desktop.ini
.DS_Store y .gitignore: excluidos
llamadas SQLite: 0
```

Los tres nombres `.env`, `Thumbs.db` y `desktop.ini` aparecían efectivamente
en el inventario.

Diagnóstico del código antes del cambio:

- `should_exclude_file()` usaba `exclude_files_exact` con `.DS_Store` y
  `.gitignore`, pero no con los tres nombres defectuosos.
- La constante global `EXCLUDE_PATTERNS` sí existe y se usa como parámetro por
  defecto de `register_project()`, pero el escáner no la consulta.
- Las reglas glob del escáner se mantienen separadas (`*.log`, `*.tmp`,
  `*.swp`, `*.pyc`) de los nombres exactos y de los filtros de directorios.

La solución mínima autorizada fue añadir los tres nombres a la comprobación
exacta existente, sin introducir una nueva arquitectura de exclusiones ni
convertir globs en nombres literales.

## 4. Instrucciones al implementador y cambio aplicado (Ciclo 2)

Se instruyó al implementador a:

1. Modificar únicamente `CORE/project_manager/__init__.py`.
2. Añadir `.env`, `Thumbs.db` y `desktop.ini` al conjunto de nombres exactos.
3. Preservar `.DS_Store`, `.gitignore`, patrones glob y filtros de directorios.
4. Preservar constructor, recorrido, registro, conexión, esquema de registros,
   hashing y `return inventory`.
5. Eliminar únicamente trailing whitespace de líneas añadidas.
6. No ejecutar operaciones que escribieran en SQLite ni editar otros archivos.

El cambio de exclusión fue:

```diff
-            exclude_files_exact = {'.DS_Store', '.gitignore'}
+            exclude_files_exact = {'.DS_Store', '.gitignore', '.env', 'Thumbs.db', 'desktop.ini'}
```

El implementador también retiró los espacios finales del código A.1.9 añadido.
El resto del delta del objetivo contra HEAD corresponde a cambios A.1.9 ya
presentes al inicio de este ciclo; se mantuvieron.

## 5. Prueba funcional independiente (Ciclos 3 y 4)

Se ejecutó `_scan_project_for_inventory()` real con `project_id=741`, sin
llamar al constructor ni al registro. `sqlite3.connect` se protegió con un
interceptor que habría fallado si hubiese habido un intento de conexión.
También se escaneó un directorio vacío.

Fixture temporal:

```text
fixture/
├── main.py
├── README.md
├── .env
├── Thumbs.db
├── desktop.ini
├── .DS_Store
├── .gitignore
├── debug.log
├── cache.tmp
├── swap.swp
├── compiled.pyc
├── .git/config
├── __pycache__/internal.py
├── node_modules/package.json
└── nested/
    ├── example.py
    └── notes.txt
```

### Resultado real completo

```text
README.md
main.py
nested/example.py
nested/notes.txt
```

| Criterio | Resultado | Estado |
|---|---|---|
| Retorno del método | `list` | PASS |
| `main.py`, `README.md` incluidos | Sí | PASS |
| `nested/example.py`, `nested/notes.txt` incluidos | Sí | PASS |
| `.env`, `Thumbs.db`, `desktop.ini` excluidos | Sí | PASS |
| `.DS_Store`, `.gitignore` excluidos | Sí | PASS |
| `*.log`, `*.tmp`, `*.swp`, `*.pyc` excluidos | Sí | PASS |
| `.git`, `__pycache__`, `node_modules` excluidos recursivamente | Sí | PASS |
| Directorio vacío | `[]` | PASS |
| Llamadas a SQLite durante ambos escaneos | 0 | PASS |
| Traceback | Ninguno | PASS |

Para cada uno de los cuatro registros se verificó:

- Exactamente las siete claves `project_id`, `file_path`, `full_path`,
  `size_bytes`, `language`, `hash_sha256` y `created_at`.
- Tipos correctos para cada valor.
- `project_id == 741`.
- Tamaño de archivo real.
- SHA-256 independiente del contenido, igual al hash que produce el método.

Los archivos de fixture eran menores de 1024 bytes, por lo que el hash
independiente del contenido completo coincide con el hash del contenido
muestreado por la implementación.

### Reproducción

Comando del harness:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
@'
# Script Python: crea los archivos del fixture con tempfile.mkdtemp(),
# instancia ProjectManager.__new__(ProjectManager), intercepta
# sqlite3.connect, invoca el método sobre el fixture y sobre un directorio
# vacío, comprueba los resultados, emite JSON y elimina únicamente su
# propio directorio temporal.
'@ | python -B -
```

## 6. Regresión y compatibilidad

Comprobaciones posteriores a la implementación:

```text
python -B -c "<ast.parse de CORE/project_manager/__init__.py>"
  AST OK

python -B -c "from CORE.project_manager import ProjectManager"
  IMPORT OK

inspect.signature(ProjectManager)
  (db_path: str = 'DATA/softwarefactory.db')

git diff --check -- CORE/project_manager/__init__.py
  Sin salida; exit code 0
```

No se instanció `ProjectManager()` porque su constructor crea el
`ConnectionPool`; la firma confirma que la llamada sin argumentos mantiene el
valor por defecto, sin abrir base de datos. No se ejecutó `register_project()`.

Regresiones funcionales previamente aceptadas y revalidadas:

| Comportamiento | Estado |
|---|---|
| Retorna `inventory` a nivel de método, después del recorrido | PASS |
| Recursividad y archivos elegibles anidados | PASS |
| Directorio vacío retorna lista vacía | PASS |
| Registros, tipos, ID, tamaño y hash | PASS |
| Escaneo no necesita SQLite | PASS |
| Constructor compatible por valor predeterminado | PASS |
| Sin `finally: pass` en el escaneo | PASS |
| Espacios finales del diff actual | PASS |

## 7. Diff final y SHA-256

El SHA-256 final real de `CORE/project_manager/__init__.py` es:

```text
9D67BC9E06FA8743FF1E0813219C881D55167B18A42DE33C4FF7521657D5D34A
```

Diff final del archivo contra HEAD, obtenido mediante
`git diff --unified=0 HEAD -- CORE/project_manager/__init__.py`:

```diff
@@ -99 +99 @@ class ProjectManager:
-            self._scan_project_for_inventory(root_path, normalized_path)
+            self._scan_project_for_inventory(root_path, project_id)
@@ -139 +139 @@ class ProjectManager:
-            exclude_files_exact = {'.DS_Store', '.gitignore'}
+            exclude_files_exact = {'.DS_Store', '.gitignore', '.env', 'Thumbs.db', 'desktop.ini'}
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
@@ -162,6 +168,19 @@ class ProjectManager:
-                for file in files_to_process:
-                    full_path = Path(root) / file
-                    
-                    # Skip symlinks si existen
-                    if full_path.is_symlink():
-                        continue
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
@@ -169,28 +188,6 @@ class ProjectManager:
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

El archivo de trabajo y sus cambios A.1.9 se preservaron. El cambio nuevo
A.1.10 es la ampliación del conjunto de nombres exactos; las demás
diferencias ya estaban presentes al inicio. Se eliminaron trailing spaces de
las líneas añadidas en ese diff.

## 8. Estado final y protecciones

En el estado final no hubo archivos staged. El único cambio de código de este
ciclo es `CORE/project_manager/__init__.py`; este reporte es el único archivo
nuevo autorizado. No se detectaron nuevas modificaciones a otros archivos.

Estados de cachés comparados contra el inicio:

| Ruta | Inicial | Final |
|---|---|---|
| `CORE/persistence/__pycache__/__init__.cpython-314.pyc` | `M` | `M` |
| `CORE/project_manager/__pycache__/__init__.cpython-311.pyc` | `M` | `M` |
| `CORE/project_manager/__pycache__/__init__.cpython-314.pyc` | `M` | `M` |
| `test_inventory_fixture_a17/module.pyc` | Untracked preexistente | Untracked |

No se tocaron bases SQLite, `.gitignore`, `DATA/config.json`, otros módulos,
configuraciones, pruebas existentes ni reportes previos.

## 9. Veredicto final

| Criterio de aceptación | Estado |
|---|---|
| `.env`, `Thumbs.db`, `desktop.ini` excluidos | PASS |
| `.DS_Store` y `.gitignore` siguen excluidos | PASS |
| Globs y directorios protegidos siguen excluidos | PASS |
| Archivos permitidos y subdirectorios se inventarían | PASS |
| Retorno real es lista; directorio vacío retorna `[]` | PASS |
| Siete claves, tipos, ID, tamaños y SHA-256 | PASS |
| No hay dependencia de SQLite en el escaneo | PASS |
| Constructor compatible | PASS |
| AST e importación | PASS |
| `git diff --check` | PASS |
| Solo se editó el archivo de código autorizado | PASS |

**RESOLVED.** Los defectos de exclusión y whitespace fueron corregidos y
verificados independientemente. No se inició Fase B.
