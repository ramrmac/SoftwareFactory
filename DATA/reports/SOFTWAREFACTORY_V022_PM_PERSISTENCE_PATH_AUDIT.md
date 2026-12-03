# Auditoría independiente — Project Manager / Persistence Paths

- **Proyecto:** SoftwareFactory v0.2.2
- **Modalidad:** Solo lectura
- **Inicio:** 2026-12-02 11:33:36 -06:00
- **Fin de verificaciones:** 2026-12-02 11:39 -06:00
- **Entorno:** Windows, Python 3.11.9
- **Veredicto:** `REJECTED`

## 1. Identificación inicial

| Dato | Resultado |
|---|---|
| Rama | `feature/v022-phase-a-stabilization` |
| HEAD | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` |
| Estado inicial | Persistence y su suite sin cambios; Project Manager y `test_project_manager.py` modificados según P1.2; reportes de diagnóstico e implementación no rastreados. |

Estado inicial (`git status --short --untracked-files=all`):

```text
 M CORE/project_manager/__init__.py
 M CORE/tests/test_project_manager.py
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_DIAGNOSIS.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_IMPLEMENTATION.md
```

Los cambios iniciales de Project Manager, pruebas y reportes son los cambios P1.2 bajo auditoría, no modificaciones realizadas por esta auditoría. `CORE/persistence/__init__.py` y `CORE/tests/test_persistence.py` no aparecieron como modificados.

## 2. Hashes verificados

| Archivo | SHA-256 actual | Valor reportado / esperado | Resultado |
|---|---|---|---|
| [project_manager/__init__.py](../../CORE/project_manager/__init__.py) | `f7a3138f53e7e24834dbf4bf017c7f173991a038ed66125272e5a97735f13dfa` | Igual al final P1.2 | PASS |
| [test_project_manager.py](../../CORE/tests/test_project_manager.py) | `27d3bbfb1ab399c36f751fe607ceb9c159023776f44be69e1e69a944de80e83e` | Igual al final P1.2 | PASS |
| [persistence/__init__.py](../../CORE/persistence/__init__.py) | `fb98deef96e15aaff34149f0af05125068affe4e576d0d918ffaab549ae4165d` | `fb98deef96e15aaff34149f0af05125068affe4e576d0d918ffaab549ae4165d` | PASS; sin cambios |
| [test_persistence.py](../../CORE/tests/test_persistence.py) | `ab16a66cef9c671c3f67efabfad8920227d5e5f4edb9ba86a1c88b83cfc5b2dd` | No indicado | Sin cambios |
| [Reporte de diagnóstico](SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_DIAGNOSIS.md) | `ef570481eb607adafd7a544989b66d969f408af8a7088dfde43cc227c2d605d2` | — | Inspeccionado |
| [Reporte de implementación](SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_IMPLEMENTATION.md) | `4c82b5ad2e4b08138dd692de0606ede26d475f06eaafc935012a9a99797725a1` | — | Inspeccionado |

## 3. Inspección del código

En [ProjectManager.__init__](../../CORE/project_manager/__init__.py#L23), el código actual:

```python
self.connection_pool = ConnectionPool(db_path)
self.db_path = self.connection_pool.db_path
```

Confirma que:

1. `db_path` se entrega directamente a `ConnectionPool`.
2. No hay `Path(db_path).resolve()` previo para la base.
3. `self.db_path` toma el valor del pool y sigue siendo `Path`.
4. El valor predeterminado sigue siendo `DATA/softwarefactory.db`.

La resolución distinta de `root_path = Path(path).resolve()` en [register_project](../../CORE/project_manager/__init__.py#L82) permanece intacta; se refiere a la ubicación del proyecto registrado, no a la base de datos.

En [ConnectionPool.__init__](../../CORE/persistence/__init__.py#L31), Persistence conserva el SHA esperado, acepta `str | os.PathLike[str]` y resuelve las rutas relativas desde `Path(__file__).resolve().parents[2]`. No requiere cambios para esta integración.

## 4. Pruebas funcionales independientes A–G

Se creó un directorio único `I:\PROYECTOS\sf_pm_prompt56_al6flsry`, con dos CWD y varias bases SQLite temporales. No se abrió ni modificó ninguna base real del repositorio. La carpeta temporal de esta auditoría se dejó en su sitio por la restricción de no limpiar.

| Caso | Resultado | Comprobación independiente |
|---|---|---|
| A. `str` relativo | PASS | Dos CWD; ambas instancias abrieron el mismo archivo temporal. Se confirmó con `PRAGMA database_list` y lectura del dato escrito por la primera. |
| B. `Path` relativo | PASS | Dos CWD; la ruta física y el dato SQLite fueron compartidos. |
| C. `PathLike[str]` relativo | PASS | Objeto `PathLike` personalizado; dos CWD alcanzaron la misma base y compartieron el dato. |
| D. Persistencia compartida | PASS | `create_schema`, inserción, `commit` y lectura desde la segunda instancia/CWD devolvieron `('shared-row', ...)`. |
| E. Rutas absolutas | PASS | Se abrieron rutas absoluta normal y con espacios; `PRAGMA database_list` apuntó al archivo solicitado. |
| F. Atributo `db_path` | PASS | `pm.db_path` es `Path`, coincide con `pm.connection_pool.db_path` y resuelve al destino esperado. |
| G. Valor predeterminado | PASS | Desde un CWD temporal, el pool apuntó a la raíz del repositorio más `DATA/softwarefactory.db`. No se abrió la base; su existencia fue `False` antes y después. |

La ejecución produjo, entre otros, estos resultados:

```text
A str PASS same physical sqlite target across CWDs
B Path PASS same physical sqlite target across CWDs
C PathLike PASS same physical sqlite target across CWDs
D persistence/commit/read from other CWD PASS: [('shared-row', ...)]
E absolute path PASS (normal y con espacios)
F db_path Path/equal to pool/expected destination PASS
G default target anchored to repo root; default DB not opened; existence unchanged: False
```

## 5. Auditoría de las pruebas nuevas

Se inspeccionó `TestProjectManagerDbPathResolution` en [test_project_manager.py](../../CORE/tests/test_project_manager.py#L76):

- A, B y C usan el `ConnectionPool` real, cambian efectivamente el CWD y comparan los destinos resueltos para `str`, `Path` y `PathLike[str]`.
- D realiza escritura y lectura SQLite reales desde dos instancias y comprueba `commit`.
- E comprueba la conservación de una ruta absoluta con espacios.
- F comprueba el tipo y la igualdad de `pm.db_path` y `connection_pool.db_path`.
- G solo construye el gestor y verifica la ruta predeterminada. No llama `get_connection()` ni abre `DATA/softwarefactory.db`.
- Las pruebas de Persistence permanecen sin cambios y su hash coincide con el registrado al inicio.

**Hallazgo de robustez de temporales — FAIL:** A, B y C llaman `monkeypatch.chdir()` dentro de `TemporaryDirectory` y solo regresan a la raíz del repositorio después de las aserciones. Si una aserción falla —precisamente el caso esperado al detectar una regresión— el control sale del bloque antes del `chdir` de retorno. En Windows, la limpieza automática del `TemporaryDirectory` no puede borrar el directorio que sigue siendo el CWD. La restauración del fixture `monkeypatch` ocurre después del `__exit__` del contexto y llega demasiado tarde para esa limpieza.

La implementación reporta residuos con prefijos `sf_pm_a_*`, `sf_pm_b_*` y `sf_pm_c_*`; la inspección de solo lectura confirmó directorios de esos prefijos en `I:\PROYECTOS`. También se observó el directorio temporal previo `sf_pm_path_diag_ahhs5pba`. No se inspeccionó su contenido ni se eliminó ninguno. La corrección mínima para la higiene de las pruebas sería restaurar el CWD en un `finally` antes de salir del contexto temporal.

En ejecuciones exitosas, el retorno explícito a `PROJECT_ROOT` permite que `TemporaryDirectory` limpie sus propios recursos. El defecto corresponde al camino de fallo de las pruebas, no a la resolución funcional de Persistence.

## 6. Ejecución de suites

Comando Project Manager:

```text
python -B -m pytest CORE/tests/test_project_manager.py -q -p no:cacheprovider
4 failed, 7 passed in 0.16s
```

Las siete pruebas nuevas A–G pasaron. Los cuatro fallos son los ya conocidos:

1. `MagicMock.closed` se usa sin conectar el mock local con el retorno de `ConnectionPool`.
2. `lastrowid` queda como `MagicMock` porque el cursor preparado no está enlazado a la cadena de mocks usada por Project Manager.
3. `ProjectManager` no implementa `list_projects`.
4. `ProjectManager` no implementa `remove_project`.

Son los mismos cuatro casos y causas de la línea base anterior a la corrección de rutas; no hay una regresión nueva atribuible a este cambio. No se corrigieron.

Comando Persistence:

```text
python -B -m pytest CORE/tests/test_persistence.py -q -p no:cacheprovider
16 passed in 0.14s
```

Comando de diff:

```text
git diff --check
exit 0
warning: in the working copy of 'CORE/tests/test_project_manager.py',
LF will be replaced by CRLF the next time Git touches it
```

El warning es de finales de línea; no produjo error.

## 7. Persistence, archivos y riesgos

El SHA-256 de Persistence permanece exactamente en `fb98deef96e15aaff34149f0af05125068affe4e576d0d918ffaab549ae4165d`. `git diff -- CORE/persistence/__init__.py` no mostró diferencias. El comportamiento de rutas absolutas y la resolución determinista por Persistence quedaron verificados con SQLite temporal.

Estado final esperado del worktree: los cambios P1.2 iniciales en Project Manager y sus pruebas, los reportes previos, y este nuevo reporte de auditoría. No se modificaron código, pruebas ni bases del proyecto durante esta auditoría; no se ejecutaron comandos de limpieza ni se borraron temporales preexistentes.

Riesgo pendiente: los tests A–C pueden dejar directorios temporales en Windows si una aserción falla. Esto reduce la limpieza y claridad del resultado de una futura regresión, aunque no afecta el resultado funcional actual, donde las siete pruebas nuevas pasan.

## 8. Veredicto

La implementación de rutas de Project Manager cumple funcionalmente: delega la resolución a Persistence, conserva rutas absolutas y es determinista entre CWD para `str`, `Path` y `PathLike[str]`. Persistence permanece intacta.

**Veredicto: `REJECTED`**, porque no se cumple el criterio obligatorio de manejo correcto de directorios temporales en el camino de fallo de las pruebas nuevas A–C, y existen residuos de esos prefijos fuera del repositorio. Los cuatro fallos antiguos continúan sin regresión.
