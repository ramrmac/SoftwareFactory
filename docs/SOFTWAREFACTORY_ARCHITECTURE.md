# Arquitectura SoftwareFactory v0.1

**Versión**: 0.1.0  
**Última actualización**: 2024-01-XX  
**Estado**: Documentación inicial con errores críticos en persistencia de datos por reportar

---

## 1. Visión General

SoftwareFactory es una **fábrica de software multiagente, centralizada y local-first**. El módulo PCM (Project Context Manager) actúa como el núcleo principal que orquesta la gestión, escaneo y análisis de proyectos de código fuente en un entorno Windows.

### Principios Fundamentales

- **Local-First**: Toda persistencia ocurre localmente en disco, sin dependencia de servicios externos
- **Centralizada**: Un servidor PCM maestro coordina operaciones entre múltiples agentes suborquestradores
- **Multiagente**: Cada proyecto puede tener su propia instancia de agente especializado
- **Windows Native**: Adaptado para entorno Windows con soporte nativo (Path, permissions, exclusiones)

---

## 2. Arquitectura de Alto Nivel

```
┌─────────────────────────────────────────────────────────────────────┐
│                        SoftwareFactory Master                        │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   │  PCM Core      │    │  Project Agent  │    │  Context Gen    │
│   │   v0.1.0       │    │    Agent        │    │    Engine       │
│   ├─────────────────┤    ├─────────────────┤    ├─────────────────┤
│   │                 │    │                  │    │                 │
│   │ PCM()          │───▶│ analyze_project()│───▶│ generate_context│
│   │ register()     │◀───│ changes[]       │◀───│ PROJECT_CONTEXT│
│   │ list_projects()│    │ total_files      │    │ PROJECT_STATUS │
│   └─────────────────┘    └─────────────────┘    └─────────────────┘
│         │                   │                    │                    │
│         ▼                   ▼                    ▼                    ▼
├─────────────────┬─────────────────┬─────────────────┬─────────────────┤
│   PCM Storage   │   Scanner Agent │   Context Gen  │    CLI Interface│
│    Layer        │     Module      │   Engine       │      (cli.py)  │
│  database.py    │   scan.py       │ context.py     │ cli.py         │
│                 │                  │                 │                 │
└─────────────────┴─────────────────┴─────────────────┴─────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                        Local Persistence (DATA)                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   ┌──────────────────────────────────────────────────────────────┐  │
│   │                    I:/PROYECTOS/SoftwareFactory              │  │
│   │      PCM/DATA/projects.db (SQLite principal)                │  │
│   ├──────────────────────────────────────────────────────────────┤  │
│   │   PCM/DATA/PROJECT_CONTEXT.md                               │  │
│   │   PCM/DATA/PROJECT_STATUS.md                                │  │
│   │   PCM/DATA/PROJECT_INVENTORY.json                           │  │
│   └──────────────────────────────────────────────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘

```

### Componentes Principales

| Componente | Módulo | Responsabilidad | Estado v0.1 |
|------------|--------|-----------------|-------------|
| PCM Core | `core/__init__.py` | Orquestador principal, registration de proyectos | ✅ Implementado |
| Storage Layer | `storage/database.py` | Persistencia SQLite con CRUD y análisis incrementales | ⚠️ Errores críticos reportados |
| Scanner Agent | `scanner/scan.py` | Escaneo recursivo, hashing SHA-256, detección de archivos | ✅ Implementado |
| Context Engine | `context/__init__.py` | Generación de documentación de proyectos | ⚠️ Parcialmente implementado |

---

## 3. Flujos de Operación

### 3.1 Flujo: Registro y Análisis de Proyecto

```mermaid
sequenceDiagram
    participant User as Usuario (CLI)
    participant PCM as PCM Core
    participant Scan as Scanner Agent
    participant DB as Storage Layer
    
    User->>PCM: register_project(path, name)
    
    Note right of PCM: Normalizar ruta Windows/Unix
    
    PCM->>DB: get_or_create_project(name, path)
    
    Note right of PCM: Insertar o recuperar proyecto
    
    PCM->>Scan: analyze_project(root_path, incremental=True)
    
    Scan->>Scan: get_files_to_analyze(root_path)
    Scan->>Scan: sha256_content() para cada archivo
    Scan->>Scan: detect_language() basado en extensión
    Scan->>Scan: detect_frameworks() análisis de config files
    
    Note right of Scan: Exclusión automática de binarios, .env, cache
    
    Scan-->>PCM: {total_files, inventory[], changes[]}
    
    PCM->>DB: save_scan_result(total_files, changes)
    PCM->>DB: save_file_scan(project_id, file_hash, path...)
    
    PCM-->>User: project_id (ID único del proyecto)
```

### 3.2 Flujo: Detección de Cambios Incremental

```mermaid
graph TD
    A[Análisis v0] --> B{Proyecto modificado?}
    B -->|Sí| C[Calculado Hash Actual]
    B -->|No| D[Reportar Sin Cambios]
    C --> E{Comparación de Hashes}
    E -->|Diferente| F[Categorizar: New/Removed/Modified]
    F --> G[Actualizar file_changes en DB]
    G --> D
```

---

## 4. Persistencia (Storage Layer)

### 4.1 Esquema de Base de Datos SQLite

#### Tabla `projects`

| Columna | Tipo | Descripción |
|---------|------|-------------|
| id | INTEGER PRIMARY KEY AUTOINCREMENT | Identificador único (v0.1: No se genera automáticamente) |
| name | TEXT NOT NULL | Nombre del proyecto |
| path | TEXT NOT NULL | Ruta raíz absoluta (Windows path normalizado) |
| is_readonly | INTEGER DEFAULT 0 | Flag de modo solo lectura |
| created_at | TIMESTAMP | Fecha y hora de creación |
| updated_at | TIMESTAMP | Fecha y hora de última actualización |

#### Tabla `project_files`

| Columna | Tipo | Descripción |
|---------|------|-------------|
| file_hash | TEXT PRIMARY KEY | Hash SHA-256 del contenido (v0.1: No se implementado correctamente) |
| file_path | TEXT NOT NULL | Ruta relativa al proyecto |
| language | TEXT | Lenguaje de programación detectado |
| size | INTEGER | Tamaño en bytes |
| excluded | INTEGER DEFAULT 0 | Flag de exclusión del análisis |
| project_id | INTEGER | Referencia a proyectos (v0.1: Foreign Keys no validados) |

#### Tabla `project_analyses`

| Columna | Tipo | Descripción |
|---------|------|-------------|
| id | INTEGER PRIMARY KEY AUTOINCREMENT | Identificador de análisis |
| project_id | INTEGER NOT NULL | Referencia al proyecto analizado |
| total_files | INTEGER | Total de archivos en el análisis |
| created_at | TIMESTAMP | Fecha y hora del análisis |

#### Tabla `file_changes`

| Columna | Tipo | Descripción |
|---------|------|-------------|
| id | INTEGER PRIMARY KEY AUTOINCREMENT | Identificador único de cambio |
| project_id | INTEGER NOT NULL | Referencia al proyecto con cambios |
| added | INTEGER | Contador de archivos añadidos |
| removed | INTEGER | Contador de archivos eliminados |
| modified | INTEGER DEFAULT 0 | Contador de archivos modificados (v0.1: No implementado) |
| current_total | INTEGER | Total actual de archivos en el proyecto |

### 4.2 Patrones de Persistencia Implementados

```python
# Patrón: Repository con CRUD completo (excepto cambios incrementales)
def get_or_create_project(name, path):  # ✅ Implementado
    conn = get_connection()
    try:
        # SELECT o INSERT según disponibilidad
        result = cursor.execute(
            "SELECT id FROM projects WHERE name=? OR path=?", (name, path))
        
        if row := cursor.fetchone():
            return row[0]  # Recuperar existente
        
        cursor.execute(
            "INSERT INTO projects (name, path) VALUES (?, ?)", (name, path))
        
        return cursor.lastrowid  # Retornar ID del nuevo
    except sqlite3.IntegrityError:
        raise ValueError("Ruta duplicada")

def list_projects():  # ✅ Implementado
    conn = get_connection()
    cursor.execute("SELECT id FROM projects ORDER BY created_at")
    return [row[0] for row in cursor.fetchall()]

def remove_project(id):  # ⚠️ Errores reportados en delete foreign keys
    # Eliminar dependencias antes del proyecto principal
    conn = get_connection()
    # ... (implementación incompleta)
```

### 4.3 Errores Críticos Identificados (v0.1)

| Error | Impacto | Prioridad |
|-------|---------|-----------|
| Foreign Keys no validados durante deletes | Orfanado de registros | **CRÍTICO** |
| ID generado por la DB pero no consistente en código | Referencias rotas | **ALTA** |
| Comparación incorrecta de hashes para cambios incrementales | Falsos positivos/negativos | **ALTA** |
| Manejo inconsistente de transacciones SQLite | Pérdida de datos en errores | **MEDIA** |

---

## 5. Scanner Agent (Module: `scanner/scan.py`)

### 5.1 Funcionalidades Implementadas

| Función | Descripción | Estado |
|---------|-------------|--------|
| `sha256_content()` | Hash SHA-256 del contenido de archivo | ✅ Implementado |
| `is_binary_path()` | Detección de archivos binarios | ✅ Implementado |
| `should_exclude()` | Lógica de exclusión por nombre/path | ✅ Implementado |
| `get_files_to_analyze()` | Recursión para obtener archivos válidos | ✅ Implementado |
| `detect_language()` | Mapeo extensión → lenguaje | ✅ Implementado |
| `detect_frameworks()` | Análisis de archivos de configuración | ⚠️ Parcialmente implementado |

### 5.2 Configuración de Exclusión

```python
EXCLUDE_DIRS = {
    '__pycache__', '.git', '.svn', '.hg', 'node_modules',
    'venv', 'env', '.venv', 'requirements*.txt', '*.pyc',
    '.tox', 'build', 'dist', 'target', 'bin', 'obj',
    '.idea', '.vscode', '__init__.py',
}

EXCLUDE_FILES = {
    '*.pyc', '*.pyo', '*.class', '*.so', '*.dll',
    '*.exe', '*.bat', '*.cmd', '/etc/*', 'Thumbs.db',
    '.DS_Store', 'desktop.ini', '.gitignore', '.env',
    '*.log', '*.tmp', '*.temp', '*.bak', '*.swp'
}

EXCLUDE_ROOT_DIRS = {'venv', 'node_modules', '__pycache__', '.git', '.svn', '.hg'}
```

### 5.3 Detección de Frameworks por Archivo de Configuración

| Archivo | Framework Detectado |
|---------|-------------------|
| `package.json` | react, vue, next, nestjs, express (vía dependencies) |
| `requirements*.txt` | django, flask, fastapi, tornado (vía contenido texto) |
| `tsconfig.json` | typescript |
| `rollup.config.js`, `webpack.config.js` | build-tool |
| `pom.xml` | maven |
| `build.gradle` | gradle |
| `.csproj` | .NET SDK (vía `Microsoft.NET.Sdk`) |
| `go.mod` | go modules |
| `Cargo.toml` | rust cargo |

---

## 6. Context Engine (`context/__init__.py`)

### 6.1 Funciones de Generación de Documentación

| Función | Salida | Estado |
|---------|--------|--------|
| `generate_context()` | Mapeo completo de contexto | ⚠️ Parcialmente implementado |
| `generate_project_context()` | PROJECT_CONTEXT.md | ⚠️ Errores en formato Markdown |
| `generate_project_status()` | PROJECT_STATUS.md | ⚠️ Errores de sintaxis Markdown |
| `generate_codebase_map()` | CODEBASE_MAP.md | ⚠️ Limitado a primeros 20 archivos |

### 6.2 Estructura Documentada (v0.1)

```markdown
# Contexto del Proyecto: {nombre}

## 1. Información Detectada (Análisis PCM)
- Total de archivos analizados
- Idioma detectado
- Frameworks detectados

## 2. Inventario de Archivos
(Tabela con limitación a 20 primeros archivos)

## 3. Tecnologías y Frameworks

## 4. Consideraciones de Seguridad

## 5. Fuente de Información
```

---

## 7. Interface CLI (`cli.py`)

### 7.1 Comandos Implementados

| Comando | Descripción | Estado |
|---------|-------------|--------|
| `register <path> [name]` | Registrar proyecto en PCM | ✅ Implementado |
| `list` | Listar todos los proyectos registrados | ⚠️ Parcialmente implementado |
| `get {id}` | Obtener detalles de proyecto por ID | ⚠️ Errores en parsing |
| `remove {id}` | Eliminar proyecto por ID | ⚠️ Errores en validaciones |
| `analyze {id}` | Analizar proyecto y reportar cambios | ✅ Implementado parcialmente |

### 7.2 Interacción con PCM Core

```python
PCM_INSTANCE = None  # Singleton global (v0.1)

def main():
    """Entrada de punto de CLI"""
    pass  # Implementación pendiente

# Uso programático recomendado:
from pcm.core import PCM

pcm = PCM()
project_id = pcm.register_project("/ruta/al/proyecto", "nombre_proyecto")
print(f"Proyecto registrado con ID: {project_id}")

projects = pcm.list_projects()
for pid in projects:
    p = pcm.get_project(pid)
    analysis = pcm.analyze_project(pid, incremental=True)
```

---

## 8. Seguridad y Privacidad

### 8.1 Protecciones Implementadas

- **No ejecución de código**: PCM solo realiza análisis estático
- **Exclusión automática de `.env`**: Contenido sensible no se lee ni analiza
- **Exclusión de binarios**: Ejecución, compilación comúnmente excluidas
- **Hashes sobre contenido**: SHA-256 completo permite detección precisa de cambios

### 8.2 Protecciones No Implementadas (v0.1)

| Protección | Estado |
|------------|--------|
| Detección de credenciales en texto plano | ❓ No implementado |
| Análisis de dependencias transivas | ❌ No implementado |
| Validación de integridad post-escaneo | ❌ No implementado |

---

## 9. Consideraciones Técnicas (v0.1)

### 9.1 Características Implementadas

- **Persistencia SQLite**: Local-first, sin dependencies externas
- **Hashes SHA-256**: Detección precisa de cambios incrementales
- **Análisis recursivo**: Soporte para estructuras de directorios complejas
- **Detección de lenguaje por extensión**: 30+ lenguajes soportados

### 9.2 Limitaciones Conocidas

| Limtation | Impacto | Solución Planificada (v0.2) |
|-----------|---------|-----------------------------|
| ID generado inconsistente | Referencias rotas | Usar `OIDS` auto-incremental desde DB |
| Foreign Keys no validados en deletes | Orfanado de registros | Validación estricta con `PRAGMA foreign_keys` |
| Comparación de hashes incorrecta | Falsos positivos/negativos | Implementar comparación delta correcta |
| Formato Markdown inconsistente | Documentación mal formada | Normalización de sintaxis Markdown |
| Análisis incremental incompleto | Cambios no detectados | Refactorizar lógica de comparacion |

---

## 10. Ruta para v0.2+ (Próximas Mejoras)

### 10.1 Prioridades Críticas (v0.2)

1. **Persistencia Correcta**
   - Implementar validación estricta de Foreign Keys
   - Corregir lógica de eliminación con cascada
   - Asegurar transacciones SQLite acotadas

2. **Análisis Incremental Reliable**
   - Refactorizar `detect_file_changes()` para comparar correctamente hashes
   - Soportar múltiples historiales comparables
   - Implementar categorización por tipo de cambio (new/removed/modified)

3. **Documentación Consistente**
   - Normalizar sintaxis Markdown en todos los generadores
   - Eliminar placeholders `{MARKER}` sin contenido
   - Mejorar visualización topológica del código base

### 10.2 Meta-visiones para v0.3+

- Multi-agente con especialización por tipo de proyecto
- Persistencia multi-tier (SQLite local + replicación opcional)
- APIs REST/gRPC para integración multiplataforma

---

## 11. Reglas de Ingeniería y Protocolos PCM

### 11.1 Protocolo de Registro

```python
# Requerimiento estricto: ruta debe ser absoluta y existir
def register_project(path: str, name: Optional[str] = None) -> int:
    """Retorna project_id único (auto-incremental desde DB)."""
    
    # 1. Normalizar ruta (Windows/Unix)
    root_path = Path(path).resolve()
    
    if not root_path.exists():
        raise ValueError(f"Puta no existe: {path}")
    
    # 2. Obtener ID auto-incremental de DB
    project_id = get_or_create_project(name, str(root_path))
    
    # 3. Guardar mapeo local para referencia rápida
    self.project_id_map[project_name] = project_id
    
    return project_id
```

### 11.2 Protocolo de Análisis Incremental

```python
# Requerimiento: comparar correctamente hashes entre analisises previos
def analyze_project(project_id: int, incremental: bool = True) -> Dict[str, Any]:
    
    # 1. Obtener inventario actual
    current_inventory = get_file_inventory(project_id)
    current_hashes = {f['file_hash'] for f in current_inventory['inventory']}
    
    # 2. Si incremental=True, obtener historial
    if incremental and project_id in self.project_id_map:
        prev_inventories = list_project_analyses(project_id)
        # Comparar contra el MÁS RECIENTE para detectar cambios incrementales
        most_recent = max(prev_inventories, key=lambda x: x['created_at'])
        
        prev_hashes = {f['file_hash'] for f in most_recent['files']}
        
        # 3. Categorizar cambios
        added = current_hashes - prev_hashes
        removed = prev_hashes - current_hashes
        
        return {
            'current_total': len(current_hashes),
            'added': len(added),
            'removed': len(removed),
            'modified': 0,  # No implementado completamente
            ...
        }
```

---

## 12. Referencias y Fuentes

- `PCM/DATA/PCM_AUDIT_REPORT.md` - Reporte de estado v0.1 con errores críticos
- `core/__init__.py` - Orquestador principal (v0.1)
- `storage/database.py` - Persistencia SQLite (v0.1)
- `scanner/scan.py` - Agent escáner (v0.1)
- `context/__init__.py` - Motor de generación de documentos (v0.1)

---

*Documentación generada automáticamente por PCM v0.1. Última actualización: 2024-01-XX*
