# Informe de Implementación — Limpieza de Temporales en Pruebas PM (Prompt 57)

- **Proyecto:** SoftwareFactory v0.2.2
- **Tarea:** PROMPT 57 — CORRECCIÓN DE LIMPIEZA DE TEMPORALES EN PRUEBAS PM
- **Fase previa:** Recuperación de integración Persistence P1.2 (PROMPT 55) — veredicto de auditoría: `REJECTED`
- **Rol:** PI + Ollama
- **Modalidad:** Corrección limitada de pruebas

## 1. Identificación inicial y final de Git

- **Inicial:** Rama `feature/v022-phase-a-stabilization`, HEAD `4334f9db689ad50b446e0d7a3b5e9dd53799fcac`. Status:
  ```text
   M CORE/project_manager/__init__.py
   M CORE/tests/test_project_manager.py
  ?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_AUDIT.md
  ?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_DIAGNOSIS.md
  ?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_IMPLEMENTATION.md
  ```
- **Final:** Mismo HEAD `4334f9db689ad50b446e0d7a3b5e9dd53799fcac`. Sin commits, sin cambio de rama.

## 2. SHA-256 inicial y final del archivo autorizado

| Archivo | SHA-256 inicial (inicio P57) | SHA-256 final (fin P57) |
|---|---|---|
| `CORE/tests/test_project_manager.py` | `27d3bbfb1ab399c36f751fe607ceb9c159023776f44be69e1e69a944de80e83e` | `e64727af2d22b833b1adfec042474916b679f7c7e3da46a285e94f960565a11d` |

Archivo de producción **no modificado** en esta tarea: `CORE/project_manager/__init__.py` permanece en
`f7a3138f53e7e24834dbf4bf017c7f173991a038ed66125272e5a97735f13dfa`.

## 3. Cambios realizados

Únicamente en `CORE/tests/test_project_manager.py`, en las pruebas A, B y C de `TestProjectManagerDbPathResolution`:

- Se añadió `original_cwd = os.getcwd()` al inicio de cada prueba.
- Se movió el bloque de `chdir`, aserciones y construcción de instancias dentro de `try:`.
- Se añadió `finally: monkeypatch.chdir(original_cwd)` para restaurar el CWD antes de salir del contexto `with tempfile.TemporaryDirectory(...)`.

```python
original_cwd = os.getcwd()
with tempfile.TemporaryDirectory(prefix="sf_pm_a_", dir=str(PROJECT_ROOT.parent)) as tmp_dir:
    ...
    try:
        monkeypatch.chdir(temp_root / "work-one")
        pm_one = ProjectManager(relative)
        ...
        assert ...
    finally:
        monkeypatch.chdir(original_cwd)
```

No se alteraron las aserciones funcionales ni la lógica de resolución de rutas.

## 4. Pruebas ejecutadas y resultados

### 4.1 Ejecución de las pruebas A, B y C

```text
python -B -m pytest CORE/tests/test_project_manager.py -q -p no:cacheprovider -k "test_relative_str_resolves_same_file_across_cwds or test_relative_path_resolves_same_file_across_cwds or test_relative_pathlike_resolves_same_file_across_cwds"
→ 3 passed, 8 deselected
```

### 4.2 Ejecución de las siete pruebas de `TestProjectManagerDbPathResolution`

```text
python -B -m pytest CORE/tests/test_project_manager.py -q -p no:cacheprovider -k "TestProjectManagerDbPathResolution"
→ 7 passed, 4 deselected
```

### 4.3 Suite completa PM y suite Persistence

- PM: `python -B -m pytest CORE/tests/test_project_manager.py -q -p no:cacheprovider` → **`4 failed, 7 passed`**
  - Los 4 fallos son los preexistentes (sin regresión por esta corrección).
  - Los 7 pasados incluyen las 7 pruebas nuevas A–G.
- Persistence: `python -B -m pytest CORE/tests/test_persistence.py -q -p no:cacheprovider` → **`16 passed`**.

### 4.4 Evidencia de restauración de CWD ante excepción

Se simuló aisladamente (sin modificar archivos del repo) un fallo dentro del bloque de trabajo bajo `TemporaryDirectory`:

- `finally` restauró el CWD antes de que el contexto saliera.
- El `TemporaryDirectory` se eliminó correctamente durante la propagación de la excepción simulada (no hubo error de cleanup).

### 4.5 Evidencia de eliminación de temporales en ejecuciones exitosas

- Tras las ejecuciones exitosas de las pruebas A, B y C (tras la corrección), no aparecen nuevos directorios residuales con los prefijos `sf_pm_a_*`, `sf_pm_b_*`, `sf_pm_c_*` en `I:\PROYECTOS`.
- Los residuos listados correspondían a ejecuciones anteriores a esta corrección.

## 5. Restricciones respetadas

- No se modificó `CORE/project_manager/__init__.py`.
- No se modificó `CORE/persistence/__init__.py`.
- No se modificó ninguna otra prueba.
- No se borraron los temporales residuales preexistentes (`sf_pm_a_*`, `sf_pm_b_*`, `sf_pm_c_*`, `sf_pm_path_diag_ahhs5pba`, `sf_pm_prompt56_*`); no se realizó limpieza.
- No se corrigieron los cuatro fallos preexistentes de PM.
- No se crearon commits ni se cambió de rama.

## 6. Incidencias y limitaciones

- Previo a esta corrección, el retorno de CWD dependía de la restauración tardía del fixture `monkeypatch` (después del `__exit__` del contexto `TemporaryDirectory`), lo que en Windows podía impedir la limpieza del temporal al fallar una aserción.
- Los temporales residuales detectados en la auditoría PROMPT 56 permanecen en `I:\PROYECTOS` y **no fueron eliminados** por esta tarea, conforme a la restricción.

## 7. Estado

- **Estado: `IMPLEMENTED`**

No se declaró aprobación independiente.
