# PCM v0.2 - Modelo de Datos Detallado

**Versión:** 0.2  
**Fecha:** 2024-11-30  
**Dependencia:** PCM v0.1 (compatible)  

---

## 1. Visión del Modelo

El modelo de datos v0.2 extiende el esquema v0.1 añadiendo:
- **Persistencia de contextos generados** por tarea
- **Referencias granulares** entre contextos y archivos
- **Capacidades para análisis semántico opcional**
- **Rastreo de proveniencia** (trazabilidad hasta fuente original)

### Diagrama ER Simplificado

```mermaid
erDiagram
    projects ||--o{ contexts : "genera"
    projects ||--o{ project_files : "contiene"
    projects ||--o{ file_changes : "registra"
    contexts ||--o{ context_files : "incluye"
    files ||--o{ context_files : "referenciado en"
    
    projects {
        int id PK
        string name UQ
        string path UQ
        datetime created_at
        datetime updated_at
        bool is_readonly
        bool semantic_enabled "NUEVO"
        int default_context_size "NUEVO"
    }

    contexts {
        int id PK
        int project_id FK
        string task_description
        int priority "1-5"
        string content
        string hash
        datetime created_at
        datetime expires_at "OPCIONAL"
    }

    project_files {
        int id PK
        int project_id FK
        string file_path UQ
        string file_hash
        int file_size
        string language
        bool is_excluded
    }

    context_files {
        int id PK
        int context_id FK
        string file_path
        int fragment_id UQ
        int lines_start
        int lines_end
        float relevance_score "OPCIONAL"
    }

    file_changes {
        int id PK
        int project_id FK
        string file_hash_old
        string file_hash_new
        string file_path
        string action
        datetime scan_started_at
    }
```

---

## 2. Tablas Detalladas

### 2.1 `projects` (Extensión v0.1)

**Descripción:** Información mestra sobre proyectos registrados  
**Compatibilidad:** Compatible con v0.1 (columnas existentes + nuevas)

| Columna | Tipo | Restricciones | Descripción |
|---------|------|---------------|-------------|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador único |
| `name` | TEXT | UNIQUE NOT NULL | Nombre legible del proyecto |
| `path` | TEXT | UNIQUE NOT NULL | Ruta absoluta raíz del proyecto |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Hora de creación |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Último análisis |
| `is_readonly` | INTEGER | DEFAULT 0 | 1=read-only, 0=normal |
| `semantic_enabled` | BOOLEAN | DEFAULT FALSE | Semántica activa por defecto OFF |
| `default_context_size` | INTEGER | DEFAULT 1000 | Límite de tokens por contexto |

**Índices:**
```sql
CREATE INDEX IF NOT EXISTS idx_projects_name ON projects(name);
CREATE INDEX IF NOT EXISTS idx_projects_path ON projects(path);
-- Índices v0.1 existentes se mantienen
```

### 2.2 `contexts` (NUEVA)

**Descripción:** Contextos pregenerados para tareas específicas  
**Propósito:** Indexación de contextos para recuperación rápida por tarea

| Columna | Tipo | Restricciones | Descripción |
|---------|------|---------------|-------------|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador único |
| `project_id` | INTEGER | FK→projects(id), NOT NULL | Proyecto de origen |
| `task_description` | TEXT | NOT NULL | Descripción humana de la tarea |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Hora de generación |
| `priority` | INTEGER | CHECK >= 1 AND <= 5 | Prioridad (1=baja, 5=alta) |
| `content` | TEXT | NOT NULL | Contenido Markdown completo |
| `hash` | BLOB | UNIQUE | SHA-256 del contenido para deduplicar |
| `expires_at` | TIMESTAMP | DEFAULT NULL | Expiración futura (opcional) |
| `token_count` | INTEGER | CHECK >= 0 | Contador de tokens (calculado) |

**Índices:**
```sql
CREATE INDEX IF NOT EXISTS idx_contexts_project_id ON contexts(project_id);
CREATE INDEX IF NOT EXISTS idx_contexts_task_desc ON contexts(task_description);
CREATE INDEX IF NOT EXISTS idx_contexts_hash ON contexts(hash);
```

### 2.3 `project_files` (Extensión v0.1)

**Descripción:** Inventario de archivos en el proyecto  
**Compatibilidad:** Compatible con v0.1 (solo añade columnas, no cambia estructura)

| Columna | Tipo | Restricciones | Descripción |
|---------|------|---------------|-------------|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador único |
| `project_id` | INTEGER | FK→projects(id), NOT NULL | Proyecto de origen |
| `file_path` | TEXT | UNIQUE | Ruta relativa (ej. "src/main.py") |
| `file_hash` | BLOB | NOT NULL | SHA-256 del archivo actual |
| `file_size` | INTEGER | DEFAULT 0 | Tamaño en bytes |
| `language` | TEXT | DEFAULT 'unknown' | Tipo de lenguaje |
| `is_excluded` | INTEGER | DEFAULT 0 | 1=excluido, 0=incluido |

**Índices:**
```sql
CREATE INDEX IF NOT EXISTS idx_files_project_id ON project_files(project_id);
CREATE INDEX IF NOT EXISTS idx_files_hash ON project_files(file_hash);
-- Índices v0.1 existentes se mantienen
```

### 2.4 `context_files` (NUEVA)

**Descripción:** Mapeo granular entre contextos y fragmentos de archivos  
**Propósito:** Localizar rápidamente qué partes de archivos están en qué contexto

| Columna | Tipo | Restricciones | Descripción |
|---------|------|---------------|-------------|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador único |
| `context_id` | INTEGER | FK→contexts(id), NOT NULL | Contexto que incluye |
| `file_path` | TEXT | | Ruta relativa del archivo original |
| `fragment_id` | INTEGER | UNIQUE | ID único para este fragmento en su contexto |
| `lines_start` | INTEGER | CHECK >= 0 | Línea de inicio (1-based) |
| `lines_end` | INTEGER | CHECK >= lines_start | Línea de fin (inclusive) |
| `relevance_score` | REAL | CHECK >= 0 AND <= 1 | Relevancia (0-1, opcional) |

**Índices:**
```sql
CREATE INDEX IF NOT EXISTS idx_ctx_files_context_id ON context_files(context_id);
CREATE INDEX IF NOT EXISTS idx_ctx_files_file_path ON context_files(file_path);
```

### 2.5 `file_changes` (Extensión v0.1 con mejoras)

**Descripción:** Registro de cambios detectados  
**Compatibilidad:** Schema compatible, pero ahora útil para filtrar cambios relevantes

| Columna | Tipo | Restricciones | Descripción |
|---------|------|---------------|-------------|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador único |
| `project_id` | INTEGER | FK→projects(id), NOT NULL | Proyecto |
| `file_hash_old` | BLOB | Nullable | Hash anterior (null para additions) |
| `file_hash_new` | BLOB | Nullable | Hash nuevo (null para removals) |
| `file_path` | TEXT | | Ruta del archivo |
| `action` | TEXT | CHECK ∈ ('added', 'modified', 'removed') | Tipo de cambio |
| `scan_started_at` | TIMESTAMP | DEFAULT NOW() | Timestamp del escaneo |

**Índices:**
```sql
CREATE INDEX IF NOT EXISTS idx_changes_project_id ON file_changes(project_id);
CREATE INDEX IF NOT EXISTS idx_changes_action ON file_changes(action);
CREATE INDEX IF NOT EXISTS idx_changes_file_path ON file_changes(file_path);
```

### 2.6 `semantic_index` (OPCIONAL)

**Descripción:** Indexación de embedding para búsqueda semántica  
**Requisito:** Solo si `projects.semantic_enabled = TRUE`

| Columna | Tipo | Restricciones | Descripción |
|---------|------|---------------|-------------|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador único |
| `file_hash` | BLOB | UNIQUE | Hash del archivo original |
| `text_embedding` | BLOB | NOT NULL | Vector de dimensión N (ej. 768) |
| `context_id` | INTEGER | FK→contexts(id), NULLABLE | Contexto que incluye (opcional) |

**Índices:**
```sql
CREATE INDEX IF NOT EXISTS idx_sem_index_hash ON semantic_index(file_hash);
-- El index vectorial se maneja externamente
```

---

## 3. Tipos de Datos Auxiliares

### 3.1 Funciones Utilitarias para SQL

#### `extract_keywords(text: TEXT) -> ARRAY[T]`

Extracta palabras clave relevantes del texto de una tarea para análisis semántico.

**Lógica:**
- Tokenizar entrada
- Filtrar stopwords comunes
- Priorizar terminología técnica detectable
- Retornar top-K tokens únicos

```sql
-- Pseudo-SQL conceptual (lógica en Python)
SELECT regexp_split_to_table(text, '\s+') as tokens
FROM tasks t
WHERE t.text IS NOT NULL;
```

#### `generate_embedding(query: TEXT) -> BLOB`

Genera embedding numérico de una query para búsqueda semántica.

**Implementación típica:**
- Modello local (llama-cpp-python) o API externa
- Entrada text → vector float32
- Almacenado en texto binario BLOB

```sql
INSERT INTO semantic_index (file_hash, text_embedding, context_id)
VALUES (:hash, :embedding, :context_id);
```

#### `count_tokens(text: TEXT) -> INTEGER`

Calcula conteo aproximado de tokens para limitaciones de contexto.

**Lógica aproximada:**
- Regla empírica: 1 token ≈ 4 caracteres (Python/JS)
- Correcciones por patrones conocidos
- Devolución con ±5% error aceptable

```sql
SELECT LENGTH(text) / 4 as estimated_tokens
FROM contexts;
```

---

## 4. Relaciones entre Tablas

### 4.1 Relaciones Primarias

```mermaid
erDiagram
    projects ||--o{ project_files : "incluye"
    projects ||--o{ contexts : "genera contextos para"
    projects ||--o{ file_changes : "registra cambios de"
    
    contexts ||--o{ context_files : "incluye fragmentos de"
    
    semantic_index ||--o| contexts : "puede referenciar"
    semantic_index ||--o| project_files : "representa archivo de"

    % Relaciones cruzadas
    projects ||==| 0..1 file_changes : % Cambios por proyecto |
    contexts ||==| 0..1 context_files : % Fragmentos por contexto |
```

### 4.2 Cascading Rules Recomendados

| Tabla FK | On Delete | On Update | Comentario |
|----------|-----------|-----------|------------|
| `contexts.project_id` | CASCADE | RESTRICT | Eliminar contexto con proyecto |
| `project_files.project_id` | CASCADE | RESTRICT | Archivos al borrar proyecto |
| `context_files.context_id` | CASCADE | RESTRICT | Fragmentos si se borra contexto |
| `semantic_index.file_hash` | NO ACTION | RESTRICT | Semántica opt-out |

---

## 5. Modelo Relacional Extendido (Python)

### 5.1 Project Entity

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
import uuid

@dataclass
class Project:
    """Entidad Proyecto v0.2"""
    
    id: int
    name: str
    path: str
    created_at: datetime
    updated_at: datetime
    is_readonly: bool = False
    semantic_enabled: bool = False  # NUEVO
    default_context_size: int = 1000  # NUEVO
    
    # Relaciones inversas (lazy loading)
    project_files: Optional[List['File']] = None
    contexts: Optional[List['TaskContext']] = None
    file_changes: Optional[List['ChangeLog']] = None
    
    def __post_init__(self):
        """Post-processing para normalización"""
        self._ensure_path_is_absolute()
```

### 5.2 TaskContext Entity

```python
@dataclass
class TaskContext:
    """Entidad Contexto por Tarea v0.2 (NUEVO)"""
    
    id: int
    project_id: int
    task_description: str
    created_at: datetime
    priority: int = 1  # 1-5
    
    content: str        # Contenido Markdown renderizado
    hash: str           # SHA-256 para deduplicar
    expires_at: Optional[datetime] = None  # NUEVO
    token_count: int = 0  # NUEVO (calculado)
    
    # Relaciones
    context_files: List['FileReference'] = field(default_factory=list)
    
    def __post_init__(self):
        self._validate_content()
        
    def _validate_content(self):
        """Validar que content es texto válido con límites"""
        if len(self.content) > 1_000_000:  # 1MB máximo
            raise ValueError("Contexto demasiado grande")
        
    @property
    def relevant_files_count(self) -> int:
        """Contar archivos relevantes en este contexto"""
        return sum(1 for f in self.context_files 
                   if hasattr(f, 'relevance_score') and f.relevance_score > 0.5)
```

### 5.3 FileReference Entity

```python
@dataclass
class FileReference:
    """Entidad Referencia Archivo-Contexto v0.2 (NUEVO)"""
    
    id: int
    context_id: int
    file_path: str       # Ruta relativa al proyecto
    fragment_id: int     # Unique per context-file pair
    lines_start: int     # 1-based line number
    lines_end: int       # Inclusive, 1-based
    
    relevance_score: Optional[float] = None  # NUEVO (0-1 opcional)
    
    # Datos calculados dinámicamente
    file_content: str = ""  # Lazy-loaded
    hash: str = ""         # Lazy-loaded from project_files
    
    def __post_init__(self):
        self._validate_ranges()
        
    def _validate_ranges(self):
        """Validar rangos de líneas"""
        if self.lines_start < 1 or self.lines_end < self.lines_start:
            raise ValueError(f"Invalid line range: {self.lines_start}-{self.lines_end}")
```

### 5.4 ChangeLog Entity

```python
@dataclass
class ChangeLog:
    """Entidad Registro de Cambios v0.2 (extensión)"""
    
    id: int
    project_id: int
    file_path: str
    action: str          # 'added', 'modified', 'removed'
    
    file_hash_old: Optional[str] = None  # Hash anterior
    file_hash_new: Optional[str] = None   # Hash nuevo
    
    scan_started_at: datetime
    
    # Análisis por relevancia (opcional)
    relevant_for_task: bool = False       # NUEVO
    task_keywords: List[str] = field(default_factory=list)  # NUEVO

@dataclass
class RelevantChangeFilter:
    """Filtros para cambios relevantes"""
    
    project_id: int
    task_description: str
    action: Optional[str] = None         # Filtrar acción específica
    max_ago_hours: int = 24              # Solo últimos N horas
```

---

## 6. Especificación de SQL (Script Completo)

### 6.1 Schema Migration Script v0.1 → v0.2

```sql
-- ============================================================================
-- PCM v0.2 Migration Script
-- Migrar desde schema v0.1 a v0.2 con extensiones de modelo de datos
-- ============================================================================

-- Step 1: Asegurar compatibilidad básica
BEGIN;

-- Verificar tablas existentes (v0.1)
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    path TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_readonly INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS project_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    file_path TEXT NOT NULL UNIQUE,
    file_hash TEXT NOT NULL,
    file_size INTEGER DEFAULT 0,
    language TEXT DEFAULT 'unknown',
    is_excluded INTEGER DEFAULT 0,
    FOREIGN KEY (project_id) REFERENCES projects(id)
);

CREATE TABLE IF NOT EXISTS file_changes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    file_hash_old TEXT,
    file_hash_new TEXT,
    file_path TEXT NOT NULL,
    action TEXT NOT NULL,  -- 'added', 'modified', 'removed'
    scan_started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id)
);

-- Step 2: Añadir extensiones a proyectos existentes
ALTER TABLE projects ADD COLUMN semantic_enabled INTEGER DEFAULT 0;
ALTER TABLE projects ADD COLUMN default_context_size INTEGER DEFAULT 1000;

-- Crear índices si no existen (para v0.2 optimización)
CREATE INDEX IF NOT EXISTS idx_projects_name ON projects(name);
CREATE INDEX IF NOT EXISTS idx_projects_path ON projects(path);
CREATE INDEX IF NOT EXISTS idx_files_project_id ON project_files(project_id);

-- Step 3: Crear tablas nuevas (v0.2 core features)
CREATE TABLE contexts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    task_description TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    priority INTEGER DEFAULT 1 CHECK(priority >= 1 AND priority <= 5),
    content TEXT NOT NULL,
    hash BLOB UNIQUE,
    expires_at TIMESTAMP DEFAULT NULL,
    token_count INTEGER DEFAULT 0 CHECK(token_count >= 0),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE context_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    context_id INTEGER NOT NULL,
    file_path TEXT NOT NULL,
    fragment_id INTEGER UNIQUE,
    lines_start INTEGER CHECK(lines_start >= 0),
    lines_end INTEGER CHECK(lines_end >= lines_start),
    relevance_score REAL CHECK(relevance_score >= 0 AND relevance_score <= 1),
    FOREIGN KEY (context_id) REFERENCES contexts(id) ON DELETE CASCADE
);

CREATE INDEX idx_contexts_project_id ON contexts(project_id);
CREATE INDEX idx_contexts_task_desc ON contexts(task_description);
CREATE INDEX idx_ctx_files_context_id ON context_files(context_id);
CREATE INDEX idx_ctx_files_file_path ON context_files(file_path);

-- Tabla opcional para semántica (se crea si se habilita)
CREATE TABLE semantic_index (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_hash TEXT UNIQUE NOT NULL,
    text_embedding BLOB NOT NULL,
    context_id INTEGER DEFAULT NULL,
    FOREIGN KEY (context_id) REFERENCES contexts(id) ON DELETE SET NULL
);

-- Índices para semántica
CREATE INDEX idx_sem_index_file_hash ON semantic_index(file_hash);

COMMIT;
```

### 6.2 Queries Extendidas v0.1 → v0.2

#### Query: Buscar contexto relevante por tarea

```sql
SELECT 
    c.id,
    p.name AS project_name,
    c.task_description,
    c.content,
    COUNT(cf.id) AS files_included,
    SUM(COALESCE(cf.relevance_score, 0)) / NULLIF(MAX(1, COUNT(cf.id)), 0) AS avg_relevance
FROM contexts c
JOIN projects p ON c.project_id = p.id
LEFT JOIN context_files cf ON c.id = cf.context_id
WHERE 
    c.created_at >= datetime('now', '-30 days')  -- Contextos recientes
    AND (
        c.task_description LIKE '%<palabra_busqueda>%'  -- Búsqueda simple
        OR EXISTS (SELECT 1 FROM semantic_index s WHERE ... )  -- Semántica opcional
    )
GROUP BY c.id, p.name
ORDER BY created_at DESC
LIMIT 10;
```

#### Query: Cambios relevantes para una tarea

```sql
WITH task_keywords AS (
    SELECT regexp_split_to_array('<task_desc>', ' ') as keywords
),
relevant_changes AS (
    SELECT fc.*, 
           EXTRACT(EPOCH FROM (datetime('now') - fc.scan_started_at)) / 3600 AS hours_ago,
           CASE
               WHEN ANY(
                   array_to_string(fc.file_hash_old::text || '|' || fc.file_path || '|' || fc.file_hash_new, '') 
                   LIKE ANY(SELECT keyword || '%', keywords)
               ) THEN TRUE ELSE FALSE
           END AS is_relevant
    FROM file_changes fc
    JOIN task_keywords tk ON 1=1  -- Lógica de matching
)
SELECT * FROM relevant_changes WHERE is_relevant = TRUE;
```

---

## 7. Validaciones y Restricciones

### 7.1 Restricciones de Integridad Referencial

| Tabla | Columna FK | Referencia | On Delete | On Update |
|-------|-----------|------------|-----------|-----------|
| contexts | project_id | projects(id) | CASCADE | RESTRICT |
| project_files | project_id | projects(id) | CASCADE | RESTRICT |
| file_changes | project_id | projects(id) | CASCADE | RESTRICT |
| context_files | context_id | contexts(id) | CASCADE | RESTRICT |
| semantic_index | context_id | contexts(id) | SET NULL | RESTRICT |
| semantic_index | file_hash | (no FK, hash único) | NO ACTION | NO ACTION |

### 7.2 Validaciones de Negocio (CHECK constraints)

```sql
-- Prioridad contexts 1-5
CREATE TABLE contexts (...);
ALTER TABLE contexts ADD CONSTRAINT chk_contexts_priority 
    CHECK (priority >= 1 AND priority <= 5);

-- Límites de tamaño contexto
ALTER TABLE contexts ADD COLUMN content_check TEXT;
CREATE TRIGGER trg_contexts_size 
BEFORE INSERT ON contexts
FOR EACH ROW
WHEN LENGTH(NEW.content) > 1000000 -- ~1MB limit
BEGIN
    SELECT RAISE(ABORT, 'Context content too large (max 1MB)');
END;

-- Rango líneas context_files
CREATE TRIGGER trg_ctx_files_lines 
BEFORE INSERT ON context_files
FOR EACH ROW
WHEN NEW.lines_end < NEW.lines_start
BEGIN
    SELECT RAISE(ABORT, 'Invalid line range: start must be <= end');
END;

-- Relevancia 0-1
ALTER TABLE context_files ADD CONSTRAINT chk_contexts_relevance
CHECK (relevance_score >= 0 AND relevance_score <= 1);
```

### 7.3 Constraints para Seguridad (Opcional)

```sql
-- Evitar almacenar secrets en content
CREATE TRIGGER trg_contexts_no_secrets 
BEFORE INSERT ON contexts
FOR EACH ROW
WHEN NEW.content LIKE '%<secret_pattern>%' -- Ejemplo simple
BEGIN
    SELECT RAISE(ABORT, 'Sensitive data detected in context');
END;
```

---

## 8. Modelos de Datos No-Relacionales (Opcionales)

### 8.1 Vector Index (FAISS / Chroma Local)

Si se habilita semántica:

```python
# Configuración FAISS para embeddings
from faiss import FAISS, GpuIndexFlatL2
import numpy as np

class PCMVectorStore:
    """Gestión de index vectorial para búsquedas semánticas"""
    
    def __init__(self, dim: int = 768):
        self.index = FAISS.IndexFlatL2(dim)  # CPU-based L2
    
    def add_embeddings(self, embeddings: List[np.ndarray]) -> None:
        """Añadir vectores al index"""
        for emb in embeddings:
            # Normalizar vectors (cosine similarity compatible)
            emb_normalized = self._normalize(emb)
            self.index.add([emb_normalized])
    
    def search(self, query_embedding: np.ndarray, k: int = 10) -> List[int]:
        """Buscar K más similares"""
        dists, ids = self.index.search(query_embedding, k)
        return [int(idx[0]) for idx in ids]
```

### 8.2 Token Counter (Tiktoken)

Precisión superior a regla empírica simple:

```python
import tiktoken

class PreciseTokenCounter:
    """Conteo preciso de tokens usando tiktoken"""
    
    def __init__(self, model: str = 'cl100k_base'):
        self.tokenizer = tiktoken.get_encoding(model)
    
    def count_tokens(self, text: str) -> int:
        """Contar tokens en texto (incluye saltos de línea)"""
        tokens = self.tokenizer.encode(text)
        return len(tokens)
```

---

## 9. Comparación v0.1 → v0.2: Cambios Esenciales

| Aspecto | v0.1 | v0.2 | Impacto |
|---------|------|------|---------|
| **Proyectos** | Basic info | +semántica, contexto_size | Configuración extendida |
| **Archivos** | Inventario estático | +context_files granular | Referencias precisas |
| **Contextos** | No existen | Tabla nueva: task→content | Persistencia por tarea |
| **Cambios** | Histórico completo | +filtros relevantes | Análisis contextual |
| **Semántica** | Desactivada | Opcional (vector index) | Nuevas capacidades |
| **API** | CRUD básico | +queries complejos, filters | Funcionalidad extendida |

---

## 10. Ejemplos de Uso en Práctica

### 10.1 Insertar Contexto por Tarea

```python
# Python API - Insertar nuevo contexto
from core.contextualize import build_task_context

async def create_task_context(
    project_id: int, 
    task_desc: str, 
    priority: int = 1
) -> TaskContext:
    """Crear o obtener contexto por tarea"""
    
    # 1. Buscar existente (deduplicar por descripción hash)
    existing = await TaskContext.find_by_project(project_id, task_desc)
    if existing:
        return existing
    
    # 2. Generar contenido (buscar archivos + cambios relevantes)
    context_content = await build_task_context(
        project_id, 
        task_desc, 
        priority=priority
    )
    
    # 3. Guardar en DB
    new_context = TaskContext(
        id=uuid.uuid4().hex[:16],
        project_id=project_id,
        task_description=task_desc,
        content=context_content,
        priority=priority,
        hash=hashlib.sha256(context_content.encode()).hexdigest()
    )
    
    await new_context.save()
    return new_context
```

### 10.2 Consulta Contextos Relevantes

```python
# Consultar contextos para una tarea específica
from core.contextualize import search_task_contexts

async def get_relevant_context(project_id: int, task_desc: str):
    """Buscar contexto relevante por descripción de tarea"""
    
    query = TaskContext.query(
        projects__id=project_id,
        description__icontains=task_desc,
        created_at__gte=datetime.now() - timedelta(days=30)
    )
    
    results = await query.all()
    return results  # List[TaskContext]
```

---

*Documento finalizado por Arquitecto de Datos v0.2*  
*Mantenerse alineado con PCM_V02_DOS.md para consistencia*
