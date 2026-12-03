# Informe de Implementación — Project Manager / Persistence Paths

- **Proyecto:** SoftwareFactory v0.2.2
- **Fase:** Recuperación de integración Persistence P1.2
- **Tarea:** PROMPT 55 — CORRECCIÓN PROJECT MANAGER / PERSISTENCE PATHS
- **Fecha inicio:** 2026-12-02 11:00:50
- **Fecha fin:** 2026-12-02 ~11:20
- **Entorno:** Windows, Python 3.11.9
- **Rama:** `feature/v022-phase-a-stabilization`
- **HEAD:** `4334f9db689ad50b446e0d7a3b5e9dd53799fcac`

## 1. Identificación inicial y final de Git

- **Inicial:** Rama `feature/v022-phase-a-stabilization`, HEAD `4334f9db689ad50b446e0d7a3b5e9dd53799fcac`. Worktree solo con el reporte de diagnóstico untracked:
  `?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_DIAGNOSIS.md`
- **Final:** Mismo HEAD `4334f9db689ad50b446e0d7a3b5e9dd53799fcac`. Estado final del worktree (ver §8).

## 2. SHA-256 de los archivos modificados

| Archivo | SHA-256 inicial | SHA-256 final |
|---|---|---|
| `CORE/project_manager/__init__.py` | `9d67bc9e06fa8743ff1e0813219c881d55167b18a42de33c4ff7521657d5d34a` | `f7a3138f53e7e24834dbf4bf017c7f173991a038ed66125272e5a97735f13dfa` |
| `CORE/tests/test_project_manager.py` | `960285e0ed1c46bef4945b601f9a100afa5f4e8b235e8c625683c59029ec73d7` | `27d3bbfb1ab399c36f751fe607ceb9c159023776f44be69e1e69a944de80e83e` |

## 3. Cambios realizados

**Código (`CORE/project_manager/__init__.py`) — cambio mínimo autorizado:**

Se eliminó la resolución prematura de CWD:

```python
# Antes (causa raíz del diagnóstico)
self.db_path = Path(db_path).resolve()
self.connection_pool = ConnectionPool(self.db_path)

# Después (delegación a ConnectionPool)
self.connection_pool = ConnectionPool(db_path)
self.db_path = self.connection_pool.db_path
```

**Pruebas (`CORE/tests/test_project_manager.py`) — se añadió la clase `TestProjectManagerDbPathResolution`:**

- Prueba A: `test_relative_str_resolves_same_file_across_cwds` — str relativo, dos CWDs temporales, mismo archivo destino.
- Prueba B: `test_relative_path_resolves_same_file_across_cwds` — `Path` relativo, dos CWDs temporales, mismo archivo destino.
- Prueba C: `test_relative_pathlike_resolves_same_file_across_cwds` — `PathLike[str]` relativo, dos CWDs temporales, mismo archivo destino.
- Prueba D: `test_shared_persistence_between_instances` — escritura con primera instancia + commit, lectura con segunda instancia, misma base.
- Prueba E: `test_absolute_path_with_spaces_preserved` — ruta absoluta con espacios en directorio y nombre conservada.
- Prueba F: `test_db_path_attribute_contract` — `pm.db_path` es `Path`, coincide con `pm.connection_pool.db_path`, destino esperado.
- Prueba G: `test_default_and_explicit_paths_independent_of_cwd` — default `DATA/softwarefactory.db` y ruta explícita desde CWD alternativo.

## 4. Fragmentos relevantes del código

```python
# CORE/project_manager/__init__.py (tras corrección)
def __init__(self, db_path: str = "DATA/softwarefactory.db"):
    """Inicializar gestor de proyectos."""
    from CORE.persistence import ConnectionPool
    
    self.connection_pool = ConnectionPool(db_path)
    self.db_path = self.connection_pool.db_path
```

## 5. Pruebas nuevas y resultados

- **PM suite completo:** `python -B -m pytest CORE/tests/test_project_manager.py -q -p no:cacheprovider`
  - **Resultado final:** `4 failed, 7 passed`
  - **7 passed:** las 7 pruebas nuevas de `TestProjectManagerDbPathResolution` (A–G).
  - **4 failed:** los 4 fallos preexistentes de la suite PM (mocks de `MagicMock.closed`, `lastrowid` como MagicMock, y métodos `list_projects`/`remove_project` inexistentes). **Sin cambios respecto a la línea base** (baseline: `4 failed` antes de la corrección). No son causados por esta corrección ni están dentro del alcance.
- **Verificación de fallo con comportamiento anterior:** con la reversión temporal a `self.db_path = Path(db_path).resolve()`, las pruebas nuevas **A, B, C y G fallaron** (dependencia de CWD confirmada); con la corrección restaurada **toda la clase nueva pasa**.

## 6. Resultado de las pruebas Persistence

`python -B -m pytest CORE/tests/test_persistence.py -q -p no:cacheprovider`

- **Resultado: `16 passed`** (sin cambios respecto a la línea base).

## 7. Resultado de `git diff --check`

- **Resultado: exit 0 (sin errores)**. Git emitió únicamente un warning informativo de LF→CRLF en el archivo de tests; no bloqueó el check.

## 8. Estado final de Git

- HEAD: `4334f9db689ad50b446e0d7a3b5e9dd53799fcac`
- Rama: `feature/v022-phase-a-stabilization`
- Sin commits creados. Sin cambios de rama. Sin reset/checkout/limpieza ejecutados.
- Estado final del worktree (ver §9).

## 9. Incidencias y limitaciones

- **Incidencia (tests):** `os.path.relpath` entre unidades distintas de Windows ('C:' para `tmp_path` de pytest vs 'I:' para el repo) no es viable; las pruebas relativas usan un directorio temporal bajo la raíz padre del repo (`I:\PROYECTOS`) en el mismo drive.
- **Incidencia (cleanup):** persistencia residual de directorios temporales `I:\PROYECTOS\sf_pm_a_*`, `sf_pm_b_*`, `sf_pm_c_*` tras las ejecuciones de prueba (fuera del repositorio). No se ejecutó limpieza manual conforme a restricción.
- **Incidencia preexistente:** el reporte de diagnóstico registra que una ejecución anterior dejó `I:\PROYECTOS\sf_pm_path_diag_ahhs5pba` parcialmente presente; no se tocó.

## 10. Estado

- **Estado global: `IMPLEMENTED`**

Criterios de finalización cumplidos:

1. Project Manager delega la resolución de rutas a Persistence. ✅
2. Las pruebas nuevas demuestran independencia del CWD. ✅
3. Las rutas absolutas siguen funcionando. ✅
4. Las 16 pruebas de Persistence continúan pasando. ✅
5. No se modificaron archivos fuera del alcance. ✅ (solo `CORE/project_manager/__init__.py` y `CORE/tests/test_project_manager.py`; reporte nuevo en `DATA/reports/`)
6. No se crearon commits. ✅

No se declaró aprobación independiente.
