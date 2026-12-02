# Auditoría de estado final A.1.8 — Project Manager

**Fecha y hora observadas:** 2026-12-01 23:28:36 -06:00  
**Rama:** `feature/v022-phase-a-stabilization`  
**HEAD:** `fbb1816a3b4a4554fb54e88cb6375300bb2443c2` (`audit`)  
**Archivo:** `CORE/project_manager/__init__.py`  
**Veredicto:** **FAIL**

## Alcance

Auditoría de solo lectura. No se modificó código ni se ejecutó una operación
SQLite. Las comprobaciones de sintaxis e importación usaron `python -B` y
`PYTHONDONTWRITEBYTECODE=1`, para no generar bytecode.

## Estado Git

Comandos ejecutados:

```text
git branch --show-current
git rev-parse HEAD
git status --short
git diff HEAD -- CORE/project_manager/__init__.py
```

Resultados:

```text
branch: feature/v022-phase-a-stabilization
HEAD:   fbb1816a3b4a4554fb54e88cb6375300bb2443c2
```

`git status --short`:

```text
 M CORE/persistence/__pycache__/__init__.cpython-314.pyc
 M CORE/project_manager/__pycache__/__init__.cpython-311.pyc
 M CORE/project_manager/__pycache__/__init__.cpython-314.pyc
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_5_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_5_INDEPENDENT_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_6_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_6_INDEPENDENT_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_7_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_8_IMPLEMENTATION.md
?? Modelfile-32k
?? Modelfile-66k
?? test_inventory_fixture_a17/
?? tmp/
```

El objetivo `CORE/project_manager/__init__.py` no aparece como modificado.
`git diff HEAD -- CORE/project_manager/__init__.py` no produjo diferencias:
el estado de trabajo del objetivo coincide con HEAD. No se atribuye el origen
de los otros archivos modificados o untracked a una persona o proceso.
Después de crear este reporte, su ruta también aparecerá como archivo nuevo
sin seguimiento.

## SHA-256

Comando:

```powershell
Get-FileHash -Algorithm SHA256 CORE\project_manager\__init__.py
```

Resultado real:

```text
4F8C6021BE963DA7DD8D4A69B8465BC79BEA7AB56173A7EB00E002F01BB2B6E6
```

Este valor no coincide con el hash ficticio presentado en el reporte A.1.8
(`e8f7c9b8...d8e9f0`), ni puede validarse como un SHA real a partir del
reporte. El SHA corto reportado en A.1.6 tampoco corresponde al archivo
actual.

## Escaneo de inventario y conexiones

### `_scan_project_for_inventory()`

Inspección del código actual y su AST:

- Contiene un bloque `finally`.
- El `finally` contiene únicamente `pass` y un comentario; no libera recursos
  ni ejecuta otra acción.
- No tiene `return inventory`.
- Los únicos `return` del método son los `return True` / `return False` de la
  función local `should_exclude_file()`.
- En una finalización normal del recorrido, Python retorna implícitamente
  `None`, no la lista calculada.

El `finally: pass` puede eliminarse sin cambiar el flujo: no tiene efecto
observable, mientras que se conserva intacto el `try` y su `except
(IOError, PermissionError)`. Su presencia no crea un cierre de conexión ni
protege una operación de limpieza.

### `register_project()`

Inspección estática del método:

1. Obtiene la conexión con `self.connection_pool.get_connection()`.
2. Ejecuta el `INSERT` del proyecto.
3. Llama a `_scan_project_for_inventory(root_path, normalized_path)` e ignora
   su retorno.
4. Ejecuta `conn.commit()` después del escaneo.
5. Si se produce una excepción, ejecuta `conn.rollback()` y la propaga.
6. Cierra la conexión con `conn.close()` en el `finally` de
   `register_project()`.

No se ejecutó `register_project()` y no se tocó una base SQLite. El escaneo
actual no contiene llamadas de conexión ni persistencia del inventario.

## Constructor y compatibilidad

Comprobaciones ejecutadas:

```powershell
python -B -c "import inspect; from CORE.project_manager import ProjectManager; print(inspect.signature(ProjectManager)); print(inspect.signature(ProjectManager).parameters['db_path'].default)"
```

Resultado:

```text
(db_path: str = 'DATA/softwarefactory.db')
default= DATA/softwarefactory.db
```

La firma permite `ProjectManager()` por valor predeterminado, en concordancia
con la llamada sin argumentos encontrada en Dashboard. No se instanció el
objeto, porque su constructor crea un `ConnectionPool` y esta auditoría evita
operaciones que puedan acceder a SQLite.

## Validaciones

Comandos y resultados:

```text
git diff --check -- CORE/project_manager/__init__.py
  Sin salida; exit code 0.

python -B -c "import ast,pathlib; ast.parse(pathlib.Path(...).read_text(...))"
  AST OK

python -B -c "from CORE.project_manager import ProjectManager; print(...)"
  IMPORT OK: ProjectManager
```

La comprobación `git diff --check` aplica al diff del objetivo contra HEAD.
Como dicho diff está vacío, el resultado no demuestra que todas las líneas
del archivo carezcan de espacios finales; solo indica que no hay errores de
whitespace en cambios locales del objetivo respecto a HEAD.

## Comparación con reportes anteriores

| Reporte | Afirmación relevante | Resultado comprobado |
|---|---|---|
| A.1.6 | El escaneo devuelve `inventory` | Refutada por el código actual: no existe `return inventory`. |
| A.1.6 | HASH `f745d960...` | No corresponde al SHA-256 actual. |
| A.1.7 | Constructor conserva `db_path` por defecto | Confirmada en el código actual. |
| A.1.7 | El bloque `finally: pass` fue eliminado | Contradicha por el reporte mismo y por el código: sigue presente. |
| A.1.7 | `git diff --check` pasó | La condición actual de diff vacío da exit code 0; no acredita el estado de entonces. |
| A.1.7 | SHA posterior | El reporte contiene `<hash>`, no un valor verificable. |
| A.1.8 | Se eliminó el bloque `finally` | Refutada: el código actual conserva `finally: pass`. |
| A.1.8 | El escaneo devuelve lista | Refutada: falta `return inventory`. |
| A.1.8 | No hubo cambios del objetivo contra HEAD | Confirmada actualmente por el diff vacío, no prueba que una corrección A.1.8 se aplicara. |
| A.1.8 | SHA “real” | Refutada: el valor declarado es un marcador con secuencia ficticia y no coincide con el SHA real calculado. |
| A.1.8 | Commit HEAD `fbb1816...` | Confirmada: coincide con HEAD observado. |

El reporte A.1.8 se contradice internamente: anuncia que eliminó `finally`,
pero después declara que el bloque sigue presente; describe un fragmento con
`return inventory`, mientras la fuente actual no contiene ese retorno; y
presenta como hash real una secuencia no verificada que no coincide con el
hash calculado.

## Estado final

| Criterio | Resultado |
|---|---|
| Rama y HEAD registrados | PASS |
| Diff del objetivo contra HEAD registrado | PASS: sin diferencias |
| Firma del constructor y default comprobados | PASS |
| `register_project()` ciclo de conexión revisado | PASS |
| AST e importación dirigida | PASS |
| `git diff --check` del objetivo | PASS, diff vacío |
| `finally: pass` eliminado del escaneo | **FAIL** |
| Escaneo retorna `inventory` | **FAIL** |
| SHA reportado por A.1.8 coincide con SHA real | **FAIL** |

**Veredicto: FAIL.** No declarar A.1.8 aprobada: el código sigue teniendo
`finally: pass` y el escaneo no retorna la lista `inventory`. No se recomienda
Fase B.
