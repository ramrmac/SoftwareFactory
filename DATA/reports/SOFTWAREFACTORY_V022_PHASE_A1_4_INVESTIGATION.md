# Investigación correctiva A.1.4 — Project Manager y Task Manager

Fecha: 2026-12-01
Rama: `feature/v022-phase-a-stabilization`
HEAD: `51cc9eb091b30485c95acce50583fc83e5b792dc`

## 1. Estado Git

- Working tree modificado.
- Project Manager y PCM helpers están fuera de una recuperación válida.
- Task Manager no está incluido en cambios locales.
- No hay commits posteriores.
- No se modificó SQLite ni se inició persistencia.

## 2. Project Manager

### Implementación actual

ProjectManager tiene:

- constructor con ConnectionPool;
- cache de proyectos;
- `_get_project_info()`;
- `register_project()`;
- `_scan_project_for_inventory()`.

### register_project

Abre una conexion:

```python
conn = self.connection_pool.get_connection()
```

Inserta el proyecto, llama al escaneo y hace commit.

### Contrato histórico

El método `_scan_project_for_inventory()` debe:

- recibir root_path y project_id;
- recorrer el filesystem;
- generar una lista de diccionarios;
- no poseer una conexión propia;
- no cerrar una conexión que no creó.

No hay evidencia histórica de que persista individualmente el inventario dentro de ese método.

### Defecto de conn

El defecto actual es:

```python
finally:
    conn.close()
```

sin declaracion previa.

Causa: el metodo fue transformado sin conservar la relacion con la conexion de `register_project`.

Correccion minima:

- eliminar `conn.close()` del metodo;
- mantener el metodo como productor de inventario;
- hacer que `register_project()` mantenga su conexion y commit;
- no agregar persistencia nueva dentro del escaneo.

Es seguro implementar esta correccion sin tocar el schema.

### Método `_detect_language`

El fixture temporal fallo primero por una referencia adicional:

```text
AttributeError: ProjectManager has no attribute _detect_language
```

Luego, al manejar excepciones, fallo por `conn` no definido.

Esta dependencia debe agregarse a la correccion minima:

- implementar `_detect_language()` si no existe, o
- usar una regla existente compartida.

No crear una nueva arquitectura.

## 3. Exclusiones

Clasificacion:

### Directorios exactos

- `.git`
- `.svn`
- `.hg`
- `__pycache__`
- `node_modules`
- `.idea`
- `.vscode`

### Archivos exactos

- `.env`
- `.DS_Store`
- `Thumbs.db`
- `.gitignore`

### Glob

- `*.log`
- `*.tmp`
- `*.swp`
- `*.pyc`

Recomendacion:

```python
def is_excluded_directory(name):
    return name in DIRECTORIES

def is_excluded_file(name):
    if name in EXACT_FILES:
        return True
    return any(fnmatch.fnmatch(name, pattern) for pattern in FILE_PATTERNS)
```

No convertir glob patterns en nombres de directorios.

No reutilizar necesariamente PCM helpers; Project Manager debe conservar su lista independiente hasta definir una interfaz comun.

## 4. Prueba aislada propuesta

Fixture:

```text
main.py
subfolder/nested.txt
.git/config
__pycache__/module.pyc
.env
debug.log
```

Resultados:

- main.py incluido;
- nested.txt incluido;
- `.git/config` excluido;
- `__pycache__/module.pyc` excluido;
- `.env` excluido;
- `debug.log` excluido;
- sin NameError;
- sin escritura SQLite;
- sin crear conexiones dentro del escaneo.

El metodo puede probarse sin instanciación real usando `object.__new__(ProjectManager)` si se agrega `_detect_language()`.

## 5. Task Manager assign_agent

### Implementacion actual

```python
def assign_agent(task_id: int, agent_id: int) -> bool:
    print(...)
    return True
```

### Consumidores

- una prueba unitaria;
- no se encontraron consumidores funcionales.

### Historial

El método original `037a4c4` intentaba persistir en SQLite. La version actual no contiene esa persistencia.

### Riesgo de cambiar a False

Cambiarlo a False puede:

- romper la prueba historica que espera True;
- no informar por que fallo;
- ocultar la falta de una implementacion persistente.

### Alternativa minima recomendada

No modificar el metodo en A.1.4.

La asignacion no es funcional y debe mantenerse fuera de alcance hasta una fase que implemente persistence.

Si se exige una mejora, usar:

```text
raise NotImplementedError
```

Pero esto rompe consumidores y no forma parte de la recuperacion solicitada.

## 6. Cachés

Antes de A.1.3 ya existian caches cpython-311 y cpython-314 versionados.

Evidencia posterior:

- configuration cpython-311 modificado;
- caches cpython-314 no tracked;
- project_manager cache no tracked;
- task_manager cache no tracked.

No hay evidencia suficiente para atribuir todos los nuevos artefactos a una sola accion.

No eliminarlos ni modificar `.gitignore`.

## 7. Archivos autorizados

A.1.4:

- `CORE/project_manager/__init__.py`
- `CORE/task_manager/__init__.py`, solo si se aprueba cambio de contrato
- prueba aislada fuera del repositorio

Protegidos:

- Configuration
- PCM helpers
- Persistence
- Execution Gateway
- Orchestrator
- Agent Manager
- Circuit Breaker
- Operations Security
- Data y reportes

## 8. Criterios de aceptacion

Project Manager:

- no referencia conn en el escaneo;
- devuelve lista;
- main.py y nested.txt incluidos;
- .git, cache, env y log excluidos;
- no escribe SQLite;
- no lanza AttributeError ni NameError.

Task Manager:

- wrappers siguen funcionando;
- assign_agent queda explicitamente documentado como no persistente;
- no se implementa persistencia en esta fase.

## 9. Recomendacion final

**LISTO PARA IMPLEMENTAR A.1.4** con alcance limitado.

Implementar primero:

1. `_detect_language()` o acceso existente.
2. eliminar `conn.close()` del escaneo.
3. devolver inventario local.
4. separar filtros de directorios y archivos.

No cambiar `assign_agent()` ni archivos protegidos.
