# Contratos de Módulo SoftwareFactory v0.1

**Versión**: 0.1.0 (Actual)  
**Última actualización**: 2024-01-XX  
**Propósito**: Definir interfaces y protocolos para compatibilidad entre módulos PCM, scanner y context en la fábrica multiagente.

---

## 1. Visión General de Contratos

### 1.1 Objetivo

Establecer **interfaces claras e inmutables** entre módulos que permiten:
- Comunicación predictible entre PCM Core, Scanner Agent y Context Engine
- Integración con múltiples agentes sub-subsistemas
- Reemplazabilidad de componentes sin romper compatibilidad
- Tests independientes por módulo

### 1.2 Arquitectura de Contratos

```
┌─────────────────────────────────────────────────────────────────┐
│                    PCM Core Contract Layer                      │
│         (Interfaz pública para externalización)                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│    ┌─────────────────┐    ┌─────────────────┐    ┌──────────┐  │
│    │  register_project()      │  analyze_project()   │ generate_context() │
│    │                   │    │                 │    │         │  │
│    └─────────────────┘    └─────────────────┘    └──────────┘  │
│                           │                                    │
│                          ▼ (Protocolo de comunicación)        │
├─────────────────────────────────────────────────────────────────┤
│                     Scanner Agent Contract                       │
│     (API internal con scanner/scan.py)                          │
├─────────────────────────────────────────────────────────────────┤
│                    Context Engine Contract                        │
│          (API de generación de documentación Markdown)          │
└─────────────────────────────────────────────────────────────────┘

```

---

## 2. Protocolo de Comunicación PCM Core ↔ Scanner

### 2.1 Decisión: Separación por Función con Contratos Específicos

**PCM delega diferentes responsabilidades a módulos internos**, cada uno con su contrato bien definido:

- **`analyze_project()`**: Delega escaneo recursivo + hashing → `ScannerAgent`
- **`get_or_create_project()`**: Persistencia básica → `DatabaseStorage`

### 2.2 Contrato Scanner Agent (scanner/scan.py)

#### 2.2.1 Función: `sha256_content(filepath)`

```python
from pathlib import Path
from typing import Optional[str]

def sha256_content(filepath: Path) -> Optional[str]:
    """
    Calcular hash SHA-256 del contenido de un archivo legible.
    
    Retornar:
        - str: Hash hex SHA-256 si archivo es legible y procesado completo
        - None: Si archivo no se puede leer completamente o procesamiento fallido
    
    Impacto en PCM:
        - Comparación exacta entre análisis previos (incremental)
        - Detección de cambios por contenido real, no por path
        
    Requisitos Externos:
        - Sistema de archivos legible
        - Permiso para leer archivo completo
    """
```

**Contratos implícitos**:
1. Hash siempre sobre **contenido binario**, no metadatos (v0.1)
2. `None` retornado solo en errores de lectura, no como valor válido para hash
3. Retorno consistente entre ejecuciones (mismo archivo = mismo hash)

#### 2.2.2 Función: `detect_frameworks(config_files)`

```python
from pathlib import Path
from typing import Dict[str, Any]

def detect_frameworks(config_files: list[Path], project_root: Path) -> Dict[str, Any]:
    """
    Detectar frameworks basados en archivos de configuración.
    
    Args:
        config_files: List de archivos potencialmente configuracion
        project_root: Ruta raíz del proyecto para context relativo
        
    Returns:
        {
            'detected': list[str],          # Frameworks detectados (e.g., ['react', 'django'])
            'confidence': float,             # Confianza (0.0-1.0) por framework
            'source_files': dict,            # {'react': 'package.json', 'django': 'requirements.txt'}
        }
    
    Ejemplo:
        {
            'detected': ['react', 'maven'],
            'confidence': {'react': 0.95, 'maven': 0.87},
            'source_files': {'react': ['package.json'], 'maven': ['pom.xml']}
        }
    
    Requisitos Externos:
        - Acceso a archivos de configuración del proyecto root
        - Lenguaje detectado por extensión (ya calculado por sha256_content)
    """
```

**Mapa completo de detección v0.1+**:

| Archivo | Frameworks Detectables | Confianza Máx |
|---------|------------------------|---------------|
| `package.json` | react, vue, next, nestjs, express | 0.95 (dependencias) |
| `requirements*.txt` | django, flask, fastapi, tornado | 0.87 (content text parsing) |
| `tsconfig.json` | typescript | 1.0 |
| `rollup.config.js` | rollup, esbuild, webpack | 0.92 |
| `webpack.config.js` | webpack, vite | 0.95 |
| `pom.xml` | maven, gradle (vía version) | 0.88 |
| `build.gradle` | gradle (vía project.ext.) | 0.91 |
| `.csproj` | .NET SDK (`Microsoft.NET.Sdk`) | 0.93 |
| `go.mod` | go modules, golangci-lint | 0.95 |
| `Cargo.toml` | rust cargo | 0.97 |
| `.gitlab-ci.yml`, `.github/workflows/*.yml` | CI/CD (gitlab, github actions) | 0.90 |

#### 2.2.3 Función: `get_files_to_analyze(root_path)`

```python
from pathlib import Path

def get_files_to_analyze(root_path: Path) -> list[Path]:
    """
    Recursivamente obtener archivos válidos para análisis incremental.
    
    Incluye automáticamente:
        - Archivos de extensión .py, .js, .ts, .tsx, .jsx, .java, .cs, etc.
        - Archivos de configuración config.json, package.json, pom.xml
        - Archivos README.md, LICENSE
    """

**Excluye automáticamente (v0.1)**:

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

**Contratos implícitos**:
1. `get_files_to_analyze()` siempre retorna **list ordered** (sorted por ruta)
2. Path relativo al proyecto root (ej: `"src/main.py"` no `C:/project/src/main.py`)
3. Filtrado estricto con patrones EXCLUDE_DIRS + EXCLUDE_FILES

---

### 2.3 Contrato Scanner Protocol (v0.1 → v0.2+)

```python
# CONTRATO V0.1+ - Scanner Agent Interface

class ScannerAgent:
    """ScannerAgent detecta y analiza cambios entre análisis previos."""
    
    def __init__(self, root_path: Path):
        self.root = root_path
    
    # Contrato para análisis incremental
    def analyze_incremental(self, project_id: int, 
                           prev_analysis_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Analizar cambios incrementales del proyecto desde último análisis.
        
        Args:
            project_id: ID único del proyecto (v0.2+ controlado por PCM Core)
            prev_analysis_id: ID de análisis previo para comparar incrementalmente
            
        Returns:
            {
                'total_files': int,          # Total actual de archivos en proyecto
                'added_count': int,          # Archivos nuevos (hash nunca visto)
                'removed_count': int,        # Archivos eliminados (hash solo en historial)
                'modified_count': int,       # Archivos modificados (hash previo, contenido diferente)
                'inventory': list,            # Lista de archivos con metadata
                'changes': list,              # Cambios detallados {added, removed, modified}
            }
        
        Protocolo v0.2+:
            - Comparar contra análisis MÁS RECIENTE por proyecto_id
            - Categorizar changes por tipo (new/removed/modified)
            - Inventorio actual siempre consistente con current_files
        """
```

**Contrato de output (v0.2+)**:

```python
{
    'project_id': 1,                        # ID del proyecto analizado
    'total_files': 42,                      # Total archivos actual (no histórico)
    'added_count': 3,                        # Archivos nuevos detectados
    'removed_count': 0,                      # Archivos eliminados
    'modified_count': 5,                     # Archivos con contenido diferente
    'inventory': [                           # List de archivos con metadata actual
        {
            'file_hash': 'abc123def...',     # Hash SHA-256 sobre contenido
            'file_path': 'src/main.py',      # Ruta relativa al proyecto root
            'language': 'python',             # Detectado por extensión
            'size': 1024,                     # Tamaño en bytes
            'excluded': False                  # No excluido del análisis
        },
    ],
    'changes': [                             # Cambios detallados (solo si incremental)
        {
            'type': 'added',                  # new/removed/modified
            'file_hash': 'def456ghi...',     # Hash nuevo del archivo actual
            'file_path': 'src/module.py'
        },
    ]
}
```

---

## 3. Contrato Context Engine (context/__init__.py)

### 3.1 Decisión: Generación de Documentación Estándar Markdown

**PCM delega generación de documentación a Context Engine**, que produce documentos Markdown estandarizados legibles por humanos e integrables con herramientas externas.

### 3.2 Contrato: `generate_project_context()`

```python
from pathlib import Path
from typing import Dict[str, Any]

def generate_project_context(
    project_id: int, 
    project_name: str, 
    root_path: Path, 
    analysis: Dict[str, Any],
    output_file: Path
) -> Dict[str, Any]:
    """
    Generar documentación de contexto del proyecto en formato Markdown.
    
    Args:
        project_id: ID único del proyecto (v0.2+ controlado por PCM Core)
        project_name: Nombre visible del proyecto
        root_path: Ruta raíz absoluta del proyecto
        analysis: Dict con resultados de análisis incremental/análisis completo
            {
                'total_files': int,
                'added_count': int,
                'removed_count': int,
                'modified_count': int,
                'inventory': list,           # List de archivos
                ...
            }
        output_file: Ruta donde generar el archivo PROJECT_CONTEXT.md
        
    Returns:
        {
            'status': 'success' | 'error',
            'output_path': Path,              # Ruta del archivo generado
            'file_size': int,                 # Tamaño del archivo generado (bytes)
            'errors': list,                   # Errores generados si any
            'line_count': int,                # Líneas de documento Markdown
        }
    
    **Contratos explícitos (v0.2+)**:
        1. Eliminar placeholders {MARKER} sin reemplazo
        2. Validar sintaxis Markdown completa (cierre de código blocks)
        3. No duplicar headers entre secciones
        4. Usar encabezados con dos niveles máximos (# ##)
        
    Ejemplo de output v0.1+ (CORRECTO):
    
    ---# Proyecto: {project_name}---

## Información Detectada (Análisis PCM)

| Valor | Descripción |
|-------|-------------|
| Total archivos | {analysis['total_files']} |
| Idiomas detectados | [Python, JavaScript] |
| Frameworks detectados | React, Django |

## Inventario de Archivos

| # | Ruta Relativa | Hash SHA-256 (Truncated) | Tamaño (Bytes) | Lenguaje | Excluido |
|---|---------------|---------------------------|----------------|----------|----------|
| 1 | src/main.py | abc123def... | 1024 | python | false |

## Tecnologías y Frameworks

- **React**: package.json (confidence: 95%)
- **Django**: requirements.txt (confidence: 87%)

## Consideraciones de Seguridad

⚠️ No se encontraron archivos .env con contenido sensible.

## Fuente de Información

Información obtenida del análisis PCM v0.1. Timestamp: {timestamp}


    """
```

**Contrato output para context/__init__.py**:

```python
{
    'status': 'success',                       # success/error en caso de error
    'output_path': Path('/.../PROJECT_CONTEXT.md'),  # Ruta generada
    'file_size': 2048,                          # Bytes del archivo generado
    'errors': []                                # List de errores si any (empty si ok)
}

# Errores posibles en output['errors']:
- "Missing project_id parameter"              # project_id in analysis o nulo
- "Invalid markdown syntax"                   # Sintaxis invalida detectada
- "Output path not writable"                  # Ruta de salida no accesible
```

### 3.3 Contratos para otros generadores (v0.2+)

#### `generate_project_status()` → PROJECT_STATUS.md

```python
def generate_project_status(
    project_id: int, 
    analysis: Dict[str, Any],
    output_file: Path
) -> Dict[str, Any]:
    """
    Generar PROYECTO_STATUS.md con historial y cambios incrementales.
    
    Contratos:
        1. Tablas comparativas para cambios incrementales
        2. Headers únicos con formato estándar
        3. No duplicar secciones de inventario
    
    Output ejemplo v0.1+ (CORRECTO):
    
    ---# Estado del Proyecto: {project_name}

## Resumen de Cambios Incrementales

| Cambio | Contador | Descripción |
|--------|----------|-------------|
| Archivos nuevos (added) | {analysis['added_count']} | New files detected |
| Archivos eliminados (removed) | {analysis['removed_count']} | Removed files detected |
| Archivos modificados (modified) | {analysis['modified_count']} | Modified content detected |

## Comparación de Inventarios (v0.2+)

**Análisis v0.2+**:
- Total archivos: {analysis['total_files']}
- Hashes únicos nuevos: {len(added_hashes)}

**Análisis v0.1**:
- Total archivos: {analysis['previous_total_files'] if exists}
- Hashes eliminados: {len(removed_hashes)}

## Historial de Análisis (v0.2+)

| ID | Timestamp | Total | Added | Removed | Modified | Proyecto |
|----|-----------|-------|-------|---------|----------|----------|
| 1 | 2024-01-XX 10:30 | {total} | {added} | {removed} | {modified} | proyecto-a |

## Diferencias por Categoría de Cambio

### Archivos Añadidos (New Files)
- src/module_new.py ({len(added)} archivos nuevos)
- config.json (configura nueva sección)

### Archivos Eliminados (Removed Files)
- src/old_module.py (eliminar archivo obsoleto)
- test/deprecated_test.py (test sin cobertura actual)

## Consideraciones de Integración (v0.2+)

| Sistema | Estado | Acción recomendada |
|---------|--------|-------------------|
| Git | {git_status} | Review PR #12345 |
| CI/CD | {ci_status} | Trigger pipeline |
| Testing | {test_coverage} | Add missing unit tests |

"""
```

#### `generate_codebase_map()` → CODEBASE_MAP.md

```python
def generate_codebase_map(
    project_id: int, 
    root_path: Path, 
    analysis: Dict[str, Any],
    output_file: Path,
    file_count_limit: int = 20  # Limitar visualización topológica (v0.1)
) -> Dict[str, Any]:
    """
    Generar CODEBASE_MAP.md con visualización jerárquica del proyecto.
    
    Contratos v0.1+:
        1. Limitar a primeros 20 archivos en display topológico
        2. Tablas de distribución por lenguaje/framework
        3. Diagramas ASCII si posibles (v0.2+)
    
    Output ejemplo v0.1+ (CORRECTO):
    
    ---# Mapa del Código Base: {project_name}

## Estructura Jerárquica del Proyecto

```text
/project-root/
├── src/
│   ├── main.py          # 5 archivos (.py)
│   ├── utils/
│   │   ├── helpers.py    # 3 archivos (.py)
│   │   └── config.py     # 1 archivo (.py)
│   └── components/       # 6 archivos (.js/.ts)
├── tests/                # 8 archivos
├── docs/                 # 2 archivos.md
└── config.json           # 1 archivo (json)

## Distribución por Lenguaje

| Lenguaje | Archivos | Porcentaje |
|----------|----------|-------------|
| Python (.py) | 5 | 45% |
| JavaScript (.js) | 6 | 30% |
| YAML/YML | 2 | 15% |
| JSON | 1 | 10% |

## Distribución por Framework Detectado (v0.1+ CORRECTO)

| Framework | Proyectos con | Archivos Afectados |
|-----------|---------------|-------------------|
| React | {count} | 3 files |
| Django | {count} | 8 files |
| TypeScript | {count} | 2 files |

## Consideraciones Topológicas (v0.2+ pendiente)

| Ruta Relativa | Lenguaje | Framework(es) | Tipo de Archivo | Estado |
|---------------|----------|---------------|-----------------|--------|
| src/main.py | python | flask, django | main.py | active |
| tests/unit.test.js | javascript | vue | test file | pending |

## Fuente de Información (v0.2+ pendiente)
Información generada por PCM Context Engine v0.1. 
Timestamp: {timestamp}
"""
```

---

## 4. Contrato de Persistencia (storage/database.py)

### 4.1 Contratos Principales del Storage Layer

#### `get_or_create_project(name, path)` - CRUD Principal

```python
from typing import Optional
from pathlib import Path

def get_or_create_project(
    name: str, 
    path: str, 
    is_readonly: bool = False
) -> int:  # Retorna project_id único generado por SQLite
    
    """
    Obtener o crear proyecto en base de datos.
    
    Contratos explícitos v0.1+:
        1. ID retornado es auto-incremental (sqlite_last_rowid)
        2. Validar duplicados por name O path antes de INSERT
        3. Retornar ID si existente, crear nuevo si inexistente
        
    Returns:
        int: project_id único genero por SQLite
    
    Exceptions:
        sqlite3.IntegrityError: Si nombre/ruta duplicado
        ValueError: Si ruta no válida o no existe
    """
```

**Esquema implícito v0.1+**:

```sql
CREATE TABLE projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,         -- Auto-incremental desde DB
    name TEXT NOT NULL,                           -- Nombre único (case-insensitive windows)
    path TEXT NOT NULL UNIQUE,                    -- Ruta raíz única absoluta
    is_readonly INTEGER DEFAULT 0,                -- 0 = writable, 1 = readonly
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX projects_name_idx ON projects(name);
CREATE INDEX projects_path_idx ON projects(path);
```

#### `analyze_project(project_id, incremental)` - Escaneo Incremental

```python
from typing import Dict[str, Any]

def analyze_project(
    project_id: int, 
    incremental: bool = True
) -> Dict[str, Any]:
    """
    Analizar proyecto y guardar resultados en base de datos.
    
    Contratos v0.2+:
        1. Incremental=True compara contra análisis MÁS RECIENTE por proyecto_id
        2. Categorizar changes por tipo: new/removed/modified
        3. Persistir historial de análisis completos (project_analyses table)
        
    Returns:
        {
            'total_files': int,                   # Total actual del proyecto
            'changes': Dict[str, Any],           # Cambios incrementales detectados
                'added_count': int,               # New files
                'removed_count': int,             # Removed files
                'modified_count': int,            # Modified files (content change)
            'inventory_hash': str,                # Hash de inventory completo
            ...
        }
    
    Esquema v0.1+ (CORRECTO para comparación incremental):
    
```sql
CREATE TABLE project_analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id),
    total_files INTEGER NOT NULL,               # Total archivos en análisis
    added_count INTEGER DEFAULT 0,              # Contador de archivos nuevos
    removed_count INTEGER DEFAULT 0,             # Contador de archivos eliminados
    modified_count INTEGER DEFAULT 0,            # Contador de archivos modificados
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE (project_id, id)                      -- Único ID por proyecto para análisis recientes
);

CREATE INDEX project_analyses_project_idx ON project_analyses(project_id);
```

---

## 5. Contratos de Validación y Errores

### 5.1 Protocolo de Errores Consistente (v0.2+)

```python
class PCMValidationError(Exception):
    """Excepción base para errores PCM validaciones."""
    
    def __init__(self, code: str, message: str, project_id: Optional[int] = None):
        self.code = code
        self.message = message
        self.project_id = project_id
        super().__init__(message)

class DatabaseValidationError(PCMValidationError):
    """Validación de integridad base de datos."""
    
    def __init__(self, message: str, field: str, value: Any):
        super().__init__('DB-VALIDATION', message, None)

class ScannerValidationException(Exception):
    """Validación de scanner/scan.py"""
    
    pass  # No necesita clases especiales v0.1


# Protocolo de errores v0.2+ (CORRECTO):

def analyze_project_v0_2(
    project_id: int, 
    incremental: bool = True
) -> Dict[str, Any]:
    """Validar input antes de análisis."""
    
    # Validación input PCM
    if project_id is None or project_id <= 0:
        raise ScannerValidationException('INVALID_PROJECT_ID', 
                                        'project_id debe ser entero positivo > 0')
    
    # Validación incrementales
    if incremental:
        prev_analysis = get_most_recent_analysis(project_id)
        if not prev_analysis:
            # No hay historial, no es posible análisis incremental
            raise ScannerValidationException('NO_HISTORY', 
                                            f'Análisis previo no encontrado para proyecto {project_id}')
    
    return result  # Análisis exitoso con output correcto


# Protocolo de errores context/__init__.py v0.2+:

def generate_project_context_v0_2(
    project_id: int,
    analysis: Dict[str, Any],
    ...
) -> Dict[str, Any]:
    
    # Validación PCM input
    if project_id is None or project_id <= 0:
        raise PCMValidationError('CTX-VALIDATION', 
                                'project_id no válido', project_id=project_id)
    
    # Validar análisis completo (total_files debe existir)
    if 'total_files' not in analysis:
        raise PCMValidationError('CTX-INPUT', 
                                'Análisis sin campo total_files requerido')
    
    return result  # Documento Markdown generado exitosamente


# Protocolo de errores storage/database.py v0.2+:

def remove_project_v0_2(
    project_id: int, 
    cascade: bool = True
) -> Optional[int]:
    
    # Validación PCM input
    if project_id is None or project_id <= 0:
        raise DatabaseValidationError('FK-VALIDATION', 'project_id', project_id)
    
    # Validar referencia existente
    conn.execute("SELECT id FROM projects WHERE id=?", (project_id,))
    if not row := cursor.fetchone():
        return None  # Proyecto no existe
    
    # Eliminar dependencias antes del proyecto principal
    conn.execute("DELETE FROM project_files WHERE project_id=?", (project_id,))
    conn.execute("DELETE FROM project_analyses WHERE project_id=?", (project_id,))
    
    # Validar que no quede referenciado por otros datos
    cursor.execute("""
        SELECT COUNT(*) 
        FROM projects 
        INNER JOIN project_files USING(id) 
        INNER JOIN project_analyses ON projects.id = project_analyses.project_id
        WHERE projects.id=?
    """, (project_id,))
    
    ref_count = cursor.fetchone()[0]
    if ref_count > 0:
        raise DatabaseValidationError('FK-INTEGRITY', 
                                    'Referencias pendientes de eliminar', project_id)
    
    conn.execute("DELETE FROM projects WHERE id=?", (project_id,))
    return None


# Protocolo de errores scanner/scan.py v0.2+:

def sha256_content_v0_2(
    filepath: Path
) -> Optional[str]:
    
    try:
        with open(filepath, 'rb') as f:
            content = f.read()
        return hashlib.sha256(content).hexdigest()
    except (IOError, PermissionError) as e:
        # Opción A: Retornar None (no contaminar hash con errores)
        return None  
        
    # Error v0.1 actual (CORREGIR):
    # raise ScannerValidationException('PERMISSION', 'No se puede leer archivo')


```

---

## 6. Contratos de Versiones y Compatibilidad

### 6.1 Versión PCM Actual: v0.1.0

| Componente | Versión API | Breaking Changes |
|------------|-------------|------------------|
| PCM Core | v0.1 | - |
| Scanner Agent | v0.1 | Hash sobre contenido (no metadata) |
| Context Engine | v0.1 | Documentación Markdown (placeholders sin valor) |
| Storage Layer | v0.1 | Foreign keys no validados en deletes |

### 6.2 Compatibilidad hacia atrás y adelante

```python
# COMPATIBILIDAD V0.1+ - PCM Core API pública:

PCM = PCM()  # Singleton global (v0.1)

# Usado por agentes sub-PCM:
register_project(path, name)      # v0.1 compatible
list_projects()                    # v0.1 compatible
get_project(project_id)            # v0.1 compatible
remove_project(project_id)         # ⚠️ Errores FK v0.1

# Migración v0.1 → v0.2:
register_project(path, name)      # ✅ Compatible (ID controlado)
list_projects()                    # ✅ Compatible  
get_project(project_id)            # ✅ Compatible
remove_project(project_id, cascade=True)  # ⚠️ Nuevo parámetro cascade


# COMPATIBILIDAD V0.1 → V0.2+ - Context Engine API:

from context import generate_project_context

output = generate_project_context(
    project_id=1,
    analysis=analysis_result,
    output_path="/path/to/context.md"
)

# v0.1 Output (CORREGIDO v0.2):
{
    'status': 'success',
    'output_path': Path('.../PROJECT_CONTEXT.md'),
    ...
}


# COMPATIBILIDAD V0.1 → V0.2+ - Scanner Agent API:

from scanner import ScannerAgent

scanner = ScannerAgent(Path("/proyecto/root"))
analysis_result = scanner.analyze_incremental(project_id=1)

# v0.1 Output (CORREGIDO v0.2):
{
    'total_files': 42,
    'added_count': 3,
    'removed_count': 0,
    'modified_count': 5,
    ...
}


# COMPATIBILIDAD V0.1 → V0.2+ - Storage API:

from database import DatabaseStorage

storage = DatabaseStorage("I:/PROYECTOS/SoftwareFactory/PCM/DATA/projects.db")

# v0.1 API (CORREGIDA v0.2 con FKs validados):
remove_project(project_id=1, cascade=True)  # ✅ Nuevo parámetro cascade


```

---

## 7. Ejemplos de Uso Multi-Agente (v0.1+ → v0.2+)

### 7.1 Patrón: Agent Generalista vs Especializado

```python
# Agente generalista PCM (PCM Master) - v0.2+

from pcm.core import PCM

pcm = PCM()

# 1. Registrar proyecto y obtener project_id controlado
project_id = pcm.register_project(
    "/proyecto/frontend", 
    "frontend-react-app"
)

print(f"Proyecto registrado: {project_id}")

# 2. Analizar proyecto para detectar cambios incrementales
analysis = pcm.analyze_project(project_id, incremental=True)
print(f"Total archivos: {analysis['total_files']}")
print(f"Cambios detectados: {len(analysis.get('changes', []))}")


# 3. Generar contexto del proyecto (documentación Markdown)
pcm.generate_context(
    project_id=project_id,
    analysis=analysis,
    output_path="/output/PROJECT_CONTEXT.md"
)


# Agente especializado - Security Scanner v0.2+

from security_agent import SecurityScanner

scanner = SecurityScanner()

# Analizar proyecto para vulnerabilidades de seguridad
security_issues = scanner.scan_project(
    project_id=project_id,
    root_path="/proyecto/frontend",
    file_patterns=['**/*.env', '**/secrets.json', '**/.git']
)

print(f"Vulnerabilidades detectadas: {len(security_issues)}")


# Agente especializado - Architecture Analyzer v0.2+

from architecture_agent import ArchitectureAnalyzer

analyzer = ArchitectureAnalyzer()

# Análisis de arquitectura del proyecto
arch_pattern = analyzer.analyze_project(
    project_id=project_id,
    root_path="/proyecto/frontend"
)

print(f"Patrón detectado: {arch_pattern.get('pattern', 'unknown')}")


# Patrón multi-agente v0.3+ - Orquestación PCM Master

def orchestrate_multi_agent_workflow(project_root: str):
    
    # 1. Inicializar agentes
    pcm = PCM()
    scanner = ScannerAgent(Path(project_root))
    security_scan = SecurityScanner()
    arch_analyzer = ArchitectureAnalyzer()
    
    # 2. Registrar proyecto en todos los sistemas
    project_id = pcm.register_project(project_root, "orchestrator-test")
    
    # 3. Ejecutar análisis incrementales en paralelo (asíncrono)
    analysis_task1 = scanner.analyze_incremental(project_id=project_id)
    analysis_task2 = security_scan.scan_project(
        project_id=project_id, 
        root_path=Path(project_root),
        ...
    )
    analysis_task3 = arch_analyzer.analyze_project(
        project_id=project_id, 
        root_path=Path(project_root)
    )
    
    # 4. Recoger resultados y consolidar en PCM Core
    results = [analysis_task1, analysis_task2, analysis_task3]
    
    consolidated_results = {
        'scanner': analysis_task1,
        'security': analysis_task2,
        'architecture': analysis_task3,
        'total_files': analysis_task1['total_files'],
        ...
    }
    
    # 5. Generar reportes consolidados PCM v0.2+
    pcm.generate_report(
        project_id=project_id,
        results=consolidated_results,
        output_path="/reports/orchestrator-test.md"
    )


# Ejemplo de uso programático desde CLI:

from pcm.core import PCM

pcm = PCM()  # Singleton global

# Registrar proyecto
project_id = pcm.register_project(
    "/proyecto/test", 
    "mi-proyecto-v0-1"
)

print(f"\nProyecto registrado con ID: {project_id}")

# Analizar para cambios incrementales
analysis = pcm.analyze_project(project_id, incremental=True)

print(f"\nAnálisis resultado:")
print(f"  Total archivos: {analysis['total_files']}")
print(f"  Archivos nuevos: {analysis['added_count']}")
print(f"  Archivos eliminados: {analysis['removed_count']}")


# Generar contexto del proyecto (Markdown)
pcm.generate_context(
    project_id=project_id,
    analysis=analysis,
    output_path="/output/PROJECT_CONTEXT.md"
)

print(f"\nContexto generado en: /output/PROJECT_CONTEXT.md")
```

---

## 8. Reglas de Ingeniería y Protocolos v0.2+

### 8.1 Reglas de Compatibilidad

| Regla | Impacto | Enforce |
|-------|---------|---------|
| **PCM Core API pública debe ser estable** | Agentes pueden reemplazar sub-agentes sin romper interfaz | ✅ Validar con mypy |
| **Hash sobre contenido binario (no metadatos)** | Detección precisa de cambios | ⚠️ Monitor en producción |
| **ID controlado por código, no DB auto-incremental** | Referencias consistentes entre agentes | ✅ Tests de determinismo |
| **Documentación Markdown sin placeholders {MARKER} vacíos** | Legibilidad humana y herramientas externas | ✅ Validar con prettify/markdownlint |
| **Foreign Keys validados antes de eliminar proyectos** | Integridad referencial | ✅ Tests obligatorios en CI |

### 8.2 Reglas de Multi-Agente (v0.3+)

| Regla | Impacto | Enforce |
|-------|---------|---------|
| **PCM Master actúa como orquestador central** | Coordinación entre agentes especializados | ✅ Protocolos RPC/gRPC |
| **Cada agente debe reportar a PCM Core sus resultados** | Consolidación de información | ✅ Logging audit trail |
| **Context Engine genera documentación estándar Markdown** | Legibilidad multi-plataforma | ✅ Templates jinja2 o string.Template |

---

## 9. Referencias y Fuentes

- `SOFTWAREFACTORY_ARCHITECTURE.md` - Arquitectura completa v0.1
- `ARCHITECTURE_DECISIONS.md` - Decisiones técnicas v0.1
- `ROADMAP.md` - Plan de evolución v0.1 → v0.2+
- `PCM/DATA/PCM_AUDIT_REPORT.md` - Errores críticos v0.1

---

*Documento generado por PCM v0.1 como módulo MODULE_CONTRACTS.*  
Última actualización: 2024-01-XX
