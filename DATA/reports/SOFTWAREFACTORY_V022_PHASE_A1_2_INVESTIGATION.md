# Investigacion correctiva — SoftwareFactory v0.2.2 Fase A.1.2

Fecha: 2026-12-01
Rama: `feature/v022-phase-a-stabilization`
HEAD: `51cc9eb091b30485c95acce50583fc83e5b792dc`
Commit base: `712afbdabce0f15a479c58c7d7a29fa585e6b72c`

## 1. Resumen ejecutivo

Los defectos pendientes tienen una mezcla de causas claras:

1. Configuration introdujo un paréntesis sin cerrar en Fase A.1.
2. PCM helpers restaura los patrones como cadenas, pero `should_exclude()` no los utiliza.
3. Project Manager eliminó el error de inicialización circular pero dejó una variable `conn` inexistente en el `finally`.
4. `assign_agent()` fue un stub desde el commit original `037a4c4`; no se convirtió en asignación persistente por Fase A.1.
5. `DATA/config.json` cambio de `name` a `app_name` en el commit `51cc9eb`.
6. `git diff --check` conserva espacios finales en dos archivos de codigo y un Markdown protegido.

Clasificacion global: las correcciones necesarias son pequeñas, pero deben mantenerse separadas y no deben ampliar el alcance hacia persistencia, Gateway, security o Fase B.

## 2. Estado Git

- HEAD actual: `51cc9eb091b30485c95acce50583fc83e5b792dc`.
- Commit `51cc9eb`: `prompt 24`.
- Commit base: `712afbd`: `prompt 21`.
- El HEAD es posterior al commit base por una implementacion de correcciones.
- Working tree antes del informe: limpio, salvo el propio reporte de auditoria previo.
- No se ejecuto ninguna operacion de escritura sobre codigo o persistencia durante esta investigacion.

## 3. Evidencia de C1 — Configuration

Archivo: `CORE/configuration/__init__.py`

### Ubicacion exacta

El error esta en `from_file()`:

```python
return cls(
    app_name=name_value,
    version=data.get(...),
    log_level=data.get(...),
    database_path=data.get(...),
    enable_caching=data.get(...)
```

La llamada no termina con `)`.

### Evidencia de sintaxis

AST reproduce:

```text
SyntaxError: '(' was never closed
CORE/configuration/__init__.py:41
```

### Diferencia contra el commit base

Antes de Fase A.1:

```python
return cls(**data)
```

La correccion de A.1 sustituyo esa linea por una normalizacion que no termino el `return cls(...)`.

Tambien cambio `to_json()` de `name` a `app_name`.

### Otro sintaxis despues del primero

No se puede ejecutar AST hasta cerrar el primero. Una inspeccion directa no muestra otro paréntesis abierto en el fragmento, pero solo AST completo puede confirmarlo despues de la correccion.

### Normalizacion

La propuesta actual es razonable:

- preferir `app_name`;
- aceptar `name` como legacy;
- lanzar KeyError si ninguna existe;
- conservar version, log_level, database_path y enable_caching.

El metodo usa `cls.app_name` y `cls.log_level` como valores predeterminados al leer JSON. Es preferible utilizar `cls.database_path` y `cls.enable_caching` para consistencia. Esta parte no está cerrada y debe verificarse.

### Clasificacion

- `INTRODUCIDO POR FASE A.1`: sintaxis sin cerrar.
- `PREEXISTENTE`: inconsistencia original name/app_name.
- `C1`: correccion minima con cierre de paréntesis y normalizacion.

## 4. Evidencia de C2 — PCM helpers

Archivo: `PCM/src/pcm/utils/helpers.py`

### Estado actual

`EXCLUDE_FILES` contiene:

- `*.tmp`
- `*.temp`
- `*.bak`
- `*.swp`
- `*.swo`

No contiene brace glob.

Sin embargo, `should_exclude()` no verifica `EXCLUDE_FILES`.

### Implementacion actual

`should_exclude()`:

- convierte la ruta relativa;
- compara partes contra `EXCLUDE_DIRS`;
- intenta leer `.gitignore`;
- detecta binarios por suffix;
- excluye `.env`;
- no consulta `EXCLUDE_FILES`.

Consecuencia:

- los sufijos temporales no se excluyen;
- un `debug.log` no se excluye;
- `main.py` tampoco se excluye;
- no existe mecanismo glob completo.

### Consumidor

`get_files_to_analyze()` llama a `should_exclude()`.

### Relacion con el scanner

`PCM/src/pcm/scanner/scan.py` tiene su propia copia de exclusiones y filtro. Helpers y scanner pueden divergir.

El codigo actual no usa helpers como unica fuente para el scanner.

### Origen

- preexistente: `should_exclude()` no consultaba `EXCLUDE_FILES`;
- introducido por Fase A: el helper original tenia sintaxis invalida;
- introducido por Fase A.1: se recuperaron patrones, pero no el uso del mecanismo.

### Correccion minima propuesta

En `should_exclude()`:

1. conservar exclusions de directorios por nombres;
2. comprobar el nombre del archivo contra patrones concretos;
3. comprobar el suffix para patrones `*.ext`;
4. mantener `.env`, binarios y `.gitignore`;
5. reutilizar una funcion auxiliar para suffixes si evita duplicacion.

No modificar el scanner en esta tarea.

## 5. Evidencia de C3 — Project Manager

Archivo: `CORE/project_manager/__init__.py`

### Metodo completo

El metodo construye una lista local `inventory`, recorre `os.walk`, filtra directorios y archivos, calcula el hash y agrega un dict.

No hay una conexion local creada dentro del metodo.

El metodo termina con:

```python
finally:
    conn.close()
```

`conn` no se inicializa.

### Relacion con persistencia

El método parece haber esperado una conexion:

- `register_project()` crea `conn` y pasa solo `root_path` y `project_id`;
- `_scan_project_for_inventory()` no recibe `conn`;
- no hay confirmacion de insercion del inventario;
- los datos solo quedan en una lista local.

Correccion minima:

- eliminar `conn.close()` si no hay persistencia en el metodo;
- o aceptar una conexion como parametro y inicializarla desde el llamador;
- preferiblemente mantener la primera alternativa en A.1.2 por ser menor.

No se debe modificar persistencia global.

### Exclusiones

La inicializacion circular fue eliminada:

```python
excluded_dirs = set(EXCLUDE_PATTERNS)
```

Pero el filtro actual:

```python
excluded_dirs_list = [d + '/' for d in excluded_dirs]
dirs[:] = [d for d in dirs if not any(...)]
```

no es un filtro glob robusto.

Debe compararse:

- `.git` por nombre de directorio;
- `__pycache__` por nombre de directorio;
- `.env` por nombre de archivo;
- `debug.log` por suffix `.log`;
- archivos normales por inclusion.

Es adecuado conservar `EXCLUDE_PATTERNS` como nombres y patrones, pero separar directorios, archivos completos y glob.

### Origen

- preexistente: variable `excluded_dirs` autoconsultada;
- preexistente: `conn.close()` sin inicializacion;
- introducido por Fase A.1: lista de exclusiones alterada, pero no persiste el inventario.

## 6. Evidencia de C4 — Task Manager

### Estado actual

`assign_agent()`:

```python
print(...)
return True
```

No:

- obtiene una conexion;
- actualiza `assigned_agent_id`;
- verifica el agente;
- registra historial;
- valida disponibilidad;
- registra asignacion persistente.

### Historico

En `037a4c4`, `assign_agent()` ya contenia logica de persistencia parcial.

En `712afbd^`, tambien existia una implementacion que actualizaba SQLite.

En la implementacion actual, se sustituyo por el stub.

Clasificacion:

- `INTRODUCIDO POR FASE A.1`: reemplazo por stub.
- `NO IMPLEMENTADO`: asignacion persistente del stub actual.

### Otros campos

La tabla `tasks` ya contiene `assigned_agent_id`.

`TaskManager.create_task()` y `list_all_tasks()` existen.

Los wrappers restaurados delegan coherentemente.

### Decision para A.1.2

No implementar asignacion persistente completa en esta fase.

Basta con:

- documentar `assign_agent()` como fuera del alcance;
- no usarlo para afirmar que la asignacion funciona;
- conservar temporalmente el stub solo si no hay alternativa aprobada.

Sin embargo, si el auditor exige que A.1 no añada un stub falso, la correccion recomendada es restaurar el metodo historico o marcarlo como NO IMPLEMENTADO. No se debe hacer la persistencia completa.

## 7. C5 — DATA/config.json

### Contenido historico

En `712afbd`:

```json
{
  "name": "SoftwareFactory"
}
```

En `51cc9eb`:

```json
{
  "app_name": "SoftwareFactory"
}
```

### Commit exacto

El cambio fue introducido por `51cc9eb`, Prompt 24.

No hubo cambios adicionales de estructura.

### Consumidores

No se encontro una referencia directa al nombre `DATA/config.json` en el codigo.

El Dashboard usa `DATA/configuration.json`, no `DATA/config.json`.

Es probable que sea un artefacto generado por pruebas o por una serializacion local.

### Riesgo

Restaurar `name` puede:

- preservar compatibilidad legacy;
- desalinearse con la clave canonica actual;
- provocar que herramientas futuras no identifiquen `app_name`.

Conservar `app_name` puede:

- eliminar compatibilidad con configuraciones antiguas;
- dejar el archivo actualizado sin consumidor conocido.

### Decision recomendada

No modificar ni eliminar hasta aprobacion expresa.

La accion futura debe elegirse entre:

- conservar como migration target y aceptar ambas claves;
- restaurar `name` con retrocompatibilidad;
- marcar como artefacto no activo.

No mezclar esta decision con la correccion sintactica.

## 8. C6 — Espacios finales

ARCHIVO: `CORE/configuration/__init__.py`

Lineas con whitespace:

- 40
- 55

Archivo: `CORE/project_manager/__init__.py`

Lineas:

- 149
- 152
- 154

Archivo: `DATA/reports/SOFTWAREFACTORY_V022_PHASE_A1_IMPLEMENTATION.md`

Contiene espacios finales Markdown.

Por estar protegido, el reporte no debe editarse.

CRLF/LF:

- el diff tambien advierte la conversion LF→CRLF en Configuration;
- no representa un cambio funcional por sí mismo.

Correccion permitida:

- eliminar trailing whitespace solo en las dos fuentes de codigo autorizadas;
- no modificar el Markdown.

## 9. Plan correctivo

### C1 — Configuration

Archivos:

- `CORE/configuration/__init__.py`

Correccion:

- cerrar `return cls(...)`;
- conservar compatibilidad app_name/name;
- preservar defaults;
- escribir solo app_name.

Pruebas:

- AST;
- import;
- archivos temporales;
- precedence;
- round-trip;
- unknown keys.

### C2 — PCM helpers

Archivos:

- `PCM/src/pcm/utils/helpers.py`

Correccion:

- crear un check de `EXCLUDE_FILES`;
- usar suffix/pattern match;
- conservar EXCLUDE_DIRS y `.env`;
- no modificar scanner.

Pruebas:

- main.py false;
- tmp/temp/bak/swp/swo true;
- directorios .git/__pycache__ true.

### C3 — Project Manager

Archivo:

- `CORE/project_manager/__init__.py`

Correccion:

- eliminar o definir correctamente la variable `conn`;
- separar filtros de directorios y archivos;
- no tocar persistencia real;
- comprobar el fixture temporal.

Pruebas:

- fixture fuera del repositorio;
- main.py y nested.txt incluidos;
- git, cache, env y log excluidos.

### C4 — Task Manager

Archivo:

- `CORE/task_manager/__init__.py`

Accion:

- conservar wrappers;
- decidir no ampliar asignacion persistente;
- restaurar o documentar el stub fuera del alcance.

No modificar `DATA/tasks.db`.

### C5 — DATA/config.json

Accion:

- requerir aprobacion humana;
- no eliminar ni modificar durante A.1.2.

### C6 — Espacios finales

Archivos:

- Configuration;
- ProjectManager.

No editar el reporte Markdown.

## 10. Archivos autorizados para la siguiente implementacion

Si se aprueba:

- `CORE/configuration/__init__.py`
- `PCM/src/pcm/utils/helpers.py`
- `CORE/project_manager/__init__.py`
- `CORE/task_manager/__init__.py`, solo para decidir documentar/restaurar el stub

Requieren aprobacion:

- `DATA/config.json`
- `.gitignore`
- eliminación de cachés
- modificación de reportes históricos

## 11. Riesgos

| Riesgo | Severidad | Evidencia |
|---|---|---|
| Import Configuration bloqueado | CRITICA | SyntaxError |
| Helpers no excluyen temporales | ALTA | Prueba directa |
| Project Manager no escanea | CRITICA | NameError conn |
| assign_agent falso | ALTA | Stub actual |
| DATA/config.json modificado fuera de alcance | ALTA | Diff Git |
| Editar reportes protegidos | ALTA | Markdown nuevo/historico |

## 12. Criterios de aceptación

C1:

- AST PASS;
- round-trip temporal PASS.

C2:

- sufijos excluidos;
- main.py no excluido.

C3:

- fixture completo sin excepciones;
- inventario real reproducido.

C4:

- wrappers funcionales;
- stub documentado o restaurado; sin persistencia ampliada.

C5:

- decisión humana registrada antes de cambiar.

C6:

- no existen espacios finales en los dos archivos de codigo;
- reporte no se modifica.
