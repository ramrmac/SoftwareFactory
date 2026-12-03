# Diagnóstico Project Manager / Persistence: rutas relativas

- **Proyecto:** SoftwareFactory v0.2.2
- **Modalidad:** Diagnóstico de solo lectura
- **Inicio:** 2026-12-02 10:53 -06:00
- **Fin:** 2026-12-02 10:58 -06:00
- **Entorno:** Windows, Python 3.11.9
- **Estado:** `READY_FOR_IMPLEMENTATION`

## 1. Causa raíz

Project Manager convierte `db_path` a una ruta absoluta basada en el directorio de trabajo actual antes de llamar a Persistence:

```python
self.db_path = Path(db_path).resolve()
self.connection_pool = ConnectionPool(self.db_path)
```

`Path.resolve()` en esta ubicación interpreta las rutas relativas desde `Path.cwd()`. Persistence ya tiene su propia resolución determinista desde la raíz del repositorio. Al recibir una ruta que Project Manager convirtió previamente en absoluta, Persistence la conserva y no puede aplicar su anclaje a la raíz del proyecto. Por tanto, la misma ruta relativa pasada a Project Manager puede seleccionar distintas bases, dependiendo del CWD.

## 2. Archivos y funciones involucradas

- [ProjectManager.__init__](../../CORE/project_manager/__init__.py#L23): recibe `db_path`; en la línea 27 lo resuelve desde CWD y en la línea 28 entrega el resultado a `ConnectionPool`.
- [ConnectionPool.__init__](../../CORE/persistence/__init__.py#L31): recibe `str | os.PathLike[str]`, convierte con `os.fspath`, rechaza `:memory:` y resuelve las rutas relativas bajo `Path(__file__).resolve().parents[2]` (líneas 42–53). Esa raíz corresponde a `I:\PROYECTOS\SoftwareFactory`.
- En Project Manager, la línea 82 (`root_path = Path(path).resolve()`) resuelve la **ruta del proyecto registrado**, no la ruta de la base de datos. No forma parte de esta corrección y no debe cambiarse para resolver este problema.
- [test_persistence.py](../../CORE/tests/test_persistence.py#L16) comprueba la independencia de CWD al usar `ConnectionPool` directamente, pero no cubre el paso intermedio por Project Manager.
- [test_project_manager.py](../../CORE/tests/test_project_manager.py) no contiene pruebas de resolución de rutas.

Consumidores observados: Dashboard construye Project Manager con su ruta predeterminada relativa y Orchestrator le pasa `db_path`. El segundo también queda sujeto a la resolución desde CWD cuando recibe una ruta relativa.

## 3. Comportamiento por tipo de ruta

| Entrada a Project Manager | Comportamiento actual | Si se pasa sin pre-resolver a Persistence |
|---|---|---|
| `str` relativo | `Path(...).resolve()` lo convierte en absoluto desde CWD. El resultado depende del CWD. | Persistence lo ancla a la raíz del repositorio. |
| `Path` relativo | Mismo comportamiento CWD-dependiente. | Persistence acepta `PathLike` y lo ancla a la raíz. |
| `PathLike[str]` relativo | `pathlib.Path` acepta el protocolo `os.PathLike`; se resuelve desde CWD. | Persistence acepta `os.PathLike[str]` mediante `os.fspath`. |
| Ruta absoluta, `str` o `Path` | Se normaliza como absoluta; funciona y se conserva la ubicación. | Persistence conserva la ruta absoluta. |
| `PathLike[str]` absoluto | Funciona por la conversión de `Path` y permanece absoluto. | Persistence acepta la ruta absoluta. |

La firma de Project Manager declara `str`, pero las pruebas reproducibles confirmaron que `Path` y un `PathLike` personalizado también se aceptan en tiempo de ejecución. Persistence ya declara y soporta los tres formatos de texto.

## 4. Evidencia reproducible

Se usaron directorios de trabajo y bases SQLite temporales bajo `I:\PROYECTOS`; no se abrió ni modificó ninguna base del proyecto. Para cada directorio se pasó el mismo valor relativo a Project Manager, se abrió la base por medio de `get_connection()`, se escribió una fila y se consultó `PRAGMA database_list`.

Resultados:

```text
str-relative:
  CWD work-one -> ...\work-one\data\shared.sqlite
  CWD work-two -> ...\work-two\data\shared.sqlite
  mismo destino: False

Path-relative:
  CWD work-one -> ...\work-one\data\path.sqlite
  CWD work-two -> ...\work-two\data\path.sqlite
  mismo destino: False

PathLike-relative:
  CWD work-one -> ...\work-one\data\like.sqlite
  CWD work-two -> ...\work-two\data\like.sqlite
  mismo destino: False

Ruta absoluta con espacios:
  conservada: True
```

La prueba independiente de Persistence creó una base SQLite temporal a la que se accedía mediante una ruta relativa desde la raíz del repositorio. Dos instancias creadas con CWD distintos compartieron el dato escrito por la primera:

```text
Persistence, conexión 1: CREATE TABLE proof; INSERT ('shared'); COMMIT
Persistence, conexión 2: SELECT value FROM proof -> [('shared',)]
```

La representación `Path` conservaba componentes `..`; por eso su igualdad textual con la ruta temporal canonicalizada no era una comparación válida. La lectura del mismo dato desde la segunda conexión confirmó que ambas instancias llegaron al mismo archivo SQLite.

Una ejecución de prueba dejó el directorio temporal `I:\PROYECTOS\sf_pm_path_diag_ahhs5pba` parcialmente presente: el cierre automático de `TemporaryDirectory` falló al terminar el proceso mientras su CWD seguía dentro del directorio. No se ejecutó una limpieza manual, conforme a la restricción de no realizar limpieza. El directorio está fuera del repositorio y no contiene bases reales del proyecto.

## 5. Corrección mínima recomendada

Project Manager debe entregar `db_path` sin resolverlo desde el CWD y mantener su atributo como la ruta canónica que eligió Persistence. Por ejemplo:

```python
self.connection_pool = ConnectionPool(db_path)
self.db_path = self.connection_pool.db_path
```

Esto elimina la conversión prematura, conserva `self.db_path` como `Path` absoluto y deja que Persistence aplique una única política: rutas relativas desde la raíz del repositorio y rutas absolutas desde su destino existente. No hace falta modificar [Persistence](../../CORE/persistence/__init__.py).

La anotación pública de `ProjectManager.__init__` puede ampliarse a `str | os.PathLike[str]` si se quiere declarar explícitamente el soporte que ya funciona en tiempo de ejecución; no es necesaria para corregir la divergencia.

## 6. Compatibilidad que debe preservarse

- `ProjectManager()` debe seguir usando el valor predeterminado `DATA/softwarefactory.db`, ahora anclado a la raíz estable del repositorio cuando se ejecuta desde otro CWD.
- Los argumentos `str`, `Path` y `PathLike[str]` relativos deben seleccionar el mismo archivo sin importar el CWD.
- Las rutas absolutas, incluyendo espacios, deben seguir apuntando al destino indicado.
- `self.db_path` debe seguir exponiendo un `Path`; con la recomendación anterior representaría el destino canónico del pool.
- No cambiar `Path(path).resolve()` en el registro de la ruta del proyecto; ese parámetro tiene otro significado.
- No modificar ni introducir cambios en Persistence para resolver esta integración.

El cambio intencional de rutas relativas desde CWD a raíz del repositorio puede afectar a invocaciones externas que dependían del comportamiento anterior. Debe considerarse al integrar el cambio, sin degradar la garantía de determinismo solicitada.

## 7. Pruebas de aceptación propuestas

1. Parametrizar `db_path` como `str` relativo, `Path` relativo y `PathLike[str]` relativo.
2. Crear dos CWD temporales distintos. Calcular una ruta relativa desde la raíz del repositorio a una base SQLite bajo `tmp_path`; construir Project Manager desde ambos CWD.
3. En ambos casos comprobar `Path(pm.connection_pool.db_path).resolve() == temp_db.resolve()` y confirmar mediante `PRAGMA database_list` que se abrió ese archivo temporal.
4. Escribir una fila desde una instancia y leerla desde la otra; ambas deben compartir la misma base.
5. Repetir con ruta absoluta y absoluta con espacios; comprobar que `db_path` no se redirige.
6. Comprobar que `pm.db_path` continúa siendo un `Path` y coincide con el destino canónico del pool.
7. No crear ni abrir rutas bajo `DATA/` del repositorio durante las pruebas.

Las aserciones 2–4 deben fallar con el comportamiento actual de Project Manager y pasar al delegar la resolución a Persistence.

## 8. SHA-256 e identidad de la inspección

| Archivo inspeccionado | SHA-256 |
|---|---|
| [project_manager/__init__.py](../../CORE/project_manager/__init__.py) | `9d67bc9e06fa8743ff1e0813219c881d55167b18a42de33c4ff7521657d5d34a` |
| [persistence/__init__.py](../../CORE/persistence/__init__.py) | `fb98deef96e15aaff34149f0af05125068affe4e576d0d918ffaab549ae4165d` |
| [test_project_manager.py](../../CORE/tests/test_project_manager.py) | `960285e0ed1c46bef4945b601f9a100afa5f4e8b235e8c625683c59029ec73d7` |
| [test_persistence.py](../../CORE/tests/test_persistence.py) | `ab16a66cef9c671c3f67efabfad8920227d5e5f4edb9ba86a1c88b83cfc5b2dd` |

Rama: `feature/v022-phase-a-stabilization`

HEAD: `4334f9db689ad50b446e0d7a3b5e9dd53799fcac`

Estado inicial del worktree: limpio. No se modificaron código, pruebas, configuración ni bases de datos del repositorio. Solo se crea este reporte solicitado.

## 9. Estado

**`READY_FOR_IMPLEMENTATION`**

La causa y el cambio mínimo están identificados y reproducidos. Esto es un diagnóstico; la corrección no está implementada.
