# Auditoría independiente de limpieza de temporales en pruebas PM

**Proyecto:** SoftwareFactory v0.2.2  
**Tarea:** Verificación del PROMPT 57  
**Fecha/hora local:** 2026-12-02 12:10:08 -06:00  
**Veredicto:** `APPROVED`

## 1. Identificación Git

| Dato | Inicial | Final |
|---|---|---|
| Rama | `feature/v022-phase-a-stabilization` | `feature/v022-phase-a-stabilization` |
| HEAD | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` |

El estado inicial registrado ya incluía modificaciones preexistentes en `CORE/project_manager/__init__.py` y `CORE/tests/test_project_manager.py`, y reportes sin seguimiento de las fases anteriores. No se trataron esos cambios como producidos por esta auditoría.

Estado final observado antes de crear este reporte:

```text
 M CORE/project_manager/__init__.py
 M CORE/tests/test_project_manager.py
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_DIAGNOSIS.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_IMPLEMENTATION.md
```

La única adición de esta auditoría es este reporte. No se modificaron los archivos de código o prueba.

## 2. SHA-256

| Archivo | SHA-256 inicial | SHA-256 final | Resultado |
|---|---|---|---|
| `CORE/tests/test_project_manager.py` | `e64727af2d22b833b1adfec042474916b679f7c7e3da46a285e94f960565a11d` (valor reportado y comprobado al inicio) | `e64727af2d22b833b1adfec042474916b679f7c7e3da46a285e94f960565a11d` | Coincide con lo reportado |
| `CORE/project_manager/__init__.py` | `f7a3138f53e7e24834dbf4bf017c7f173991a038ed66125272e5a97735f13dfa` | `f7a3138f53e7e24834dbf4bf017c7f173991a038ed66125272e5a97735f13dfa` | Sin cambios durante la auditoría |
| `CORE/persistence/__init__.py` | `fb98deef96e15aaff34149f0af05125068affe4e576d0d918ffaab549ae4165d` | `fb98deef96e15aaff34149f0af05125068affe4e576d0d918ffaab549ae4165d` | Sin cambios durante la auditoría |
| `CORE/tests/test_persistence.py` | `ab16a66cef9c671c3f67efabfad8920227d5e5f4edb9ba86a1c88b83cfc5b2dd` | `ab16a66cef9c671c3f67efabfad8920227d5e5f4edb9ba86a1c88b83cfc5b2dd` | Sin cambios durante la auditoría |

## 3. Inspección estática del cambio

Se inspeccionó el diff de `CORE/tests/test_project_manager.py` y el código de las pruebas A, B y C (`test_relative_str_resolves_same_file_across_cwds`, `test_relative_path_resolves_same_file_across_cwds` y `test_relative_pathlike_resolves_same_file_across_cwds`).

- En cada prueba se guarda `original_cwd = os.getcwd()` antes del cambio de directorio.
- La creación y uso de los dos CWD temporales, la construcción de los gestores y las aserciones están dentro del `try`.
- El `finally` ejecuta `monkeypatch.chdir(original_cwd)`.
- El bloque `try/finally` está dentro de `with TemporaryDirectory(...)`; por tanto, el CWD se restaura antes de que `TemporaryDirectory.__exit__` intente borrar su directorio.
- La restauración también se ejecuta ante una excepción durante la construcción o las aserciones.
- Las comprobaciones funcionales de igualdad del destino y de `pm_one.db_path == pm_two.db_path` siguen presentes.
- No se observó en estas pruebas una eliminación o debilitamiento de dichas aserciones atribuible al cambio de limpieza.
- No se detectaron errores de sintaxis o indentación; las pruebas se importaron y ejecutaron.

El diff contiene cambios preexistentes de integración de rutas además del bloque de limpieza auditado; no se atribuyen a PROMPT 57.

## 4. Resultados de pruebas

Se ejecutaron los comandos requeridos con `python -B` y `-p no:cacheprovider`.

| Ejecución | Resultado observado |
|---|---|
| A–C: `python -B -m pytest CORE/tests/test_project_manager.py -q -p no:cacheprovider -k "test_relative_str_resolves_same_file_across_cwds or test_relative_path_resolves_same_file_across_cwds or test_relative_pathlike_resolves_same_file_across_cwds"` | `3 passed, 8 deselected` |
| Grupo: `python -B -m pytest CORE/tests/test_project_manager.py -q -p no:cacheprovider -k "TestProjectManagerDbPathResolution"` | `7 passed, 4 deselected in 0.10s` |
| Suite PM: `python -B -m pytest CORE/tests/test_project_manager.py -q -p no:cacheprovider` | `4 failed, 7 passed in 0.16s` |
| Suite Persistence: `python -B -m pytest CORE/tests/test_persistence.py -q -p no:cacheprovider` | `16 passed in 0.14s` |

### Fallos PM y comparación con la línea base

Los cuatro fallos de la suite completa son los mismos defectos preexistentes observados en la auditoría PROMPT 56; ninguno corresponde a las pruebas nuevas de rutas ni a la limpieza:

1. `TestProjectManager::test_init_creates_db_schema` — `AssertionError` en `CORE/tests/test_project_manager.py:26`: `mock_conn.closed` es un `MagicMock`, no `False`.
2. `TestProjectManager::test_register_project_returns_id` — `AssertionError` en `CORE/tests/test_project_manager.py:41`: se devuelve el `MagicMock` de `lastrowid`, no `42`.
3. `TestProjectManager::test_list_projects_returns_empty` — `AttributeError` en `CORE/tests/test_project_manager.py:49`: `ProjectManager` no tiene `list_projects`.
4. `TestProjectManager::test_remove_project_returns_bool` — `AttributeError` en `CORE/tests/test_project_manager.py:61`: `ProjectManager` no tiene `remove_project`.

No se corrigieron ni alteraron estos casos.

## 5. Higiene temporal y CWD

### Ejecuciones exitosas

Se compararon los nombres de los directorios con prefijos `sf_pm_a_*`, `sf_pm_b_*` y `sf_pm_c_*` observados después de las ejecuciones con los nombres preexistentes registrados: `sf_pm_a__jq6ws82`, `sf_pm_b_mdi_re_5` y `sf_pm_c_2yeihrag`. No apareció ningún nombre nuevo. No se inspeccionó ni eliminó el contenido de los directorios preexistentes.

La ubicación del proceso de auditoría después de las pruebas permaneció en `I:\PROYECTOS\SoftwareFactory`.

### Excepción controlada

Se ejecutó un script independiente usando un directorio temporal nuevo bajo `I:\PROYECTOS` (fuera del repositorio), con cambio de CWD y una excepción controlada dentro de `try/finally`. Resultado:

```text
ORIGINAL_EXCEPTION_PROPAGATED: True
CWD_RESTORED_BEFORE_CONTEXT_EXIT: True
TEMP_DIRECTORY_AUTOMATICALLY_REMOVED: True
CWD_AFTER_SCRIPT: I:\PROYECTOS\SoftwareFactory
```

La comprobación confirma que se propaga la misma excepción, se restaura el CWD antes de salir del contexto temporal y la limpieza automática elimina el directorio nuevo.

## 6. Integridad final

- Rama y HEAD permanecieron iguales a los iniciales.
- Los cuatro hashes de archivos auditados permanecieron sin cambios durante la auditoría.
- `git diff --check` terminó con código `0`.
- Git emitió el aviso habitual de conversión LF→CRLF para `CORE/tests/test_project_manager.py`; no reportó errores de whitespace.
- No se observaron modificaciones de archivos atribuibles a esta auditoría, aparte de la creación de este reporte.

## 7. Incidencias, limitaciones y veredicto

La suite completa de Project Manager continúa mostrando cuatro fallos de línea base no relacionados con la corrección auditada. Los tres casos A–C pasan, pasan las siete pruebas de resolución de rutas, Persistence conserva sus 16 pruebas aprobadas y no aparecieron residuos temporales nuevos.

**Veredicto: `APPROVED`.** La corrección PROMPT 57 restaura el CWD dentro de `finally` antes de que termine el contexto `TemporaryDirectory`; las pruebas funcionales y la reproducción con excepción verifican el comportamiento, y no se detectaron regresiones nuevas ni alteraciones fuera del alcance.
