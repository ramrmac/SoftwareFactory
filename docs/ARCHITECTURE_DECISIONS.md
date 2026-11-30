# Decisiones de Arquitectura SoftwareFactory v0.1

**Versión**: 0.1.0  
**Última actualización**: 2024-01-XX  
**Contexto**: Documentación sobre decisiones técnicas y arquitectónicas tomadas durante la implementación inicial.

---

## 1. Adopción de PCM como Base (Decisión v0.1)

### 1.1 Decisión

**Adoptar PCM (Project Context Manager) versión v0.1.0 como base técnica para los módulos de almacenamiento y escaneo del SoftwareFactory**, respetando su estructura existente pero corrigiendo errores críticos reportados en `PCM_AUDIT_REPORT.md`.

### 1.2 Justificación

| Factor | Consideración |
|--------|---------------|
| **Existencia** | PCM ya implementado, tests básicos (audit report disponible) |
| **Complejidad reducida** | Evitar reinventar ruedas de análisis de proyectos y persistencia |
| **Compatibilidad** | API de registro/análisis compatible con multiagente |
| **Riesgo controlado** | Corregir errores conocido antes de implementar nuevo |

### 1.3 Errores Críticos Identificados y Soluciones Planificadas

```python
# ❌ PROBLEMA v0.1: Foreign Keys no validados en deletes

# Código actual (riesgoso):
def remove_project(project_id):
    conn = get_connection()
    cursor = conn.cursor()
    # No valida dependencias antes de eliminar
    cursor.execute("DELETE FROM projects WHERE id=?", (project_id,))
    
# Solución v0.2+:
def remove_project_corrected(project_id):
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Primero eliminar dependientes (files, analyses)
    cursor.execute("""
        DELETE FROM project_files WHERE project_id=?
        DELETE FROM project_analyses WHERE project_id=?
    """, (project_id,))
    
    # 2. Luego validar que no haya más referencias
    cursor.execute("SELECT COUNT(*) FROM projects JOIN project_files USING(id) WHERE projects.id=?", (project_id,))
    if cursor.fetchone()[0] > 0:
        raise ValueError(f"Proyecto con dependencias no eliminado")
    
    # 3. Finalmente eliminar proyecto principal
    cursor.execute("DELETE FROM projects WHERE id=?", (project_id,))
```

### 1.4 Decisiones de Compatibilidad

| Aspecto | Decisión | Motivo |
|---------|----------|--------|
| ID auto-incremental | Implementar desde SQLite | Evitar generación por la DB que causa inconsistencia |
| Foreign Keys | `PRAGMA foreign_keys = ON` | Validación estricta requerida |
| Hashes SHA-256 | Contenido completo sobre archivos legibles | Detección precisa de cambios |
| Path normalización | Windows + Unix compatible | Soporte multi-plataforma (v0.3+) |

---

## 2. Mapeo de Archivos como Primario (Decisión v0.1)

### 2.1 Decisión

**El mapeo de archivos (`project_files`) es la unidad primaria de persistencia y cambio en lugar de referenciar archivos directamente**, lo que permite:

- **Hash-based Identity**: Identificación única por contenido
- **Análisis incremental eficiente**: Comparación delta mediante hashes
- **Detección precisa de cambios**: New/Removed/Modified categorización fiable

### 2.2 Esquema Decidido vs Alternativas

```sql
-- ✅ DECIDIDO: Hash como PRIMARY KEY (evita duplicados, permite deduplicar)
CREATE TABLE project_files (
    file_hash TEXT PRIMARY KEY,      -- Único hash = único archivo lógico
    file_path TEXT NOT NULL,         -- Ruta relativa al proyecto
    language TEXT,                    -- Detectado por extensión
    size INTEGER,                     -- Tamaño en bytes
    excluded INTEGER DEFAULT 0,       -- Flag de exclusión
    project_id INTEGER,               -- Referencia opcional (proyecto que contiene)
    FOREIGN KEY (project_id) REFERENCES projects(id)
);

-- ❌ NO DECIDIDO: Path como PK para deduplicar archivos idénticos
-- CREATE TABLE project_files (
--     file_hash TEXT PRIMARY KEY,   -- Hash único = path único
-- ...
```

**Justificación**: Un hash puede aparecer en múltiples proyectos o ser re-escrito. La persistencia debe guardar el historial de hashes, no los paths directos.

### 2.3 Reglas de Persistencia de Archivos

| Condición | Acción de Persistencia |
|-----------|------------------------|
| Hash nunca antes visto | Insertar nuevo registro + agregar `added` counter |
| Hash previo para proyecto existente | Actualizar registro, incrementar `modified` counter |
| Hash previo fuera del proyecto | Agregar a `removed` counter en análisis incremental |
| Hash duplicado (mismo archivo dos veces) | Insertar solo un registro (deduplicar por hash) |

---

## 3. Análisis Incremental vs Análisis Completo (Decisión v0.1)

### 3.1 Decisión

**Soportar ambos modos: análisis incremental (cambios desde último escaneo) y análisis completo (estado actual del proyecto)**, con opción predeterminada a incremental cuando se conoce un `project_id` existente.

### 3.2 Protocolo de Análisis Incremental

```python
# Protocolo definido:
def analyze_project(project_id: int, incremental: bool = True) -> Dict[str, Any]:
    
    # Paso 1: Obtener inventario actual del proyecto
    current_files = get_current_file_inventory(project_id)
    current_hashes = {f['file_hash'] for f in current_files}
    
    # Paso 2: Comparar con historial más reciente (solo si incremental)
    if incremental and project_id in self.project_history:
        prev_analysis = get_most_recent_analysis(project_id)
        prev_hashes = {f['file_hash'] for f in prev_analysis['files']}
        
        # Categorización delta (DECISIONAL)
        added_count = len(current_hashes - prev_hashes)
        removed_count = len(prev_hashes - current_hashes)
        
        modified_files = list(current_hashes & prev_hashes)  # Hashes comunes = modificados
        
        return {
            'current_total': len(current_hashes),
            'added': added_count,
            'removed': removed_count,
            'modified': len(modified_files),  # Cambios de contenido en hashes existentes
            ...
        }
    else:
        return {
            'current_total': len(current_hashes),
            'changes': None,  # No hay comparaciones si no es incremental
            ...
        }
```

### 3.3 Problemas Detectados y Decisiones

| Problema | Impacto | Decisión Correcta |
|----------|---------|-------------------|
| Comparar contra hash incorrecto de análisis previo | Falsos positivos/negativos | Siempre comparar contra análisis MÁS RECIENTE por proyecto |
| No detectar cambios modificados (solo new/removed) | Cambios de contenido ignorados | Categorizar como "modified" los hashes existentes que coinciden |
| Historial no persistido entre ejecuciones | Análisis incremental rotado | Guardar historial completo de análisis (`project_analyses` table) |

---

## 4. Separación Core vs Source (Decisión v0.1)

### 4.1 Decisión

**Mantener separación lógica entre archivos core y source**, respetando la estructura:

```
PCM/
├── core/              # Orquestador principal, lógica de negocios
│   └── __init__.py    # PCM clase principal
├── src/pcm/core/     # Módulo interno PCM con análisis escáner, contexto
│   ├── scanner/       # Escáner de proyectos
│   ├── storage/       # Persistencia SQLite
│   └── context/       # Generación de documentación
└── storage/database.py  # Capa externa (opcional para externalización)
```

### 4.2 Justificación

| Motivo | Impacto |
|--------|---------|
| **Código compartido**: Scanner y contexto necesitan lógica común | Evitar duplicación |
| **Mantenibilidad**: Separar concerns pero compartir utilidad | Facilita tests e evolución |
| **Externalización**: Capa `storage/database.py` separable de `src/pcm/storage/` | Compatible con externalización futura |

### 4.3 Duplicación Intencional vs Errores Potenciales

```python
# ✅ ACEPTABLE: Funciones idénticas en core/__init__.py y src/pcm/storage/database.py
def register_project(path, name):
    # Versión en PCM Core (API pública)
    ...
    
# ⚠️ CUIDADO: Duplicación sin sincronización causa inconsistencias
# Si se modifica en uno pero no en el otro → bugs silenciosos

# DECISION: Sincronizar o extraer a shared utility
```

**Regla**: Cualquier duplicación de lógica debe estar documentada como "intentional" y con version matching explícito.

---

## 5. Ruta de Datos (Decisión v0.1)

### 5.1 Decisión

**Persistencia en `I:/PROYECTOS/SoftwareFactory/PCM/DATA/projects.db`**, ruta absoluta Windows obligatoria para consistencia entre agentes y despliegues.

### 5.2 Justificación

| Motivo | Impacto |
|--------|---------|
| **Windows native**: Soporte completo de rutas de sistema | Funcionalidad nativa en target principal |
| **Acceso universal**: Ruta absoluta disponible para todos los agentes | Comunicación multi-agente fiable |
| **Evitar errores relativos**: Rutas relativas rotadas si cambia CWD | Determinismo garantizado |
| **Separación clara PCM vs SoftwareFactory**: PCM/DATA como zona de datos compartida | Datos PCM accesibles desde Factory sin duplicar |

### 5.3 Consideraciones para Multi-Plataforma (v0.2+)

```python
# Decisión para mantener Windows mientras se extiende v0.1:
DATA_ROOT = "I:/PROYECTOS/SoftwareFactory/PCM/DATA"

# Para v0.2+ considerar:
# DATA_ROOT = os.environ.get("SOFTWAREFACTORY_DATA") or Path.home() / "softwarefactory" / "data"
```

---

## 6. Documentación Generada por PCM (Decisión v0.1)

### 6.1 Decisión

**Generar documentos Markdown estandarizados (`PROJECT_CONTEXT.md`, `PROJECT_STATUS.md`, `CODEBASE_MAP.md`) en lugar de formatos propietarios**, facilitando lectura por humanos e integración con herramientas externas.

### 6.2 Estructura Estándar Documentada

| Documento | Contenido Obligatorio | Formato Markdown |
|-----------|----------------------|------------------|
| PROJECT_CONTEXT.md | Inventario, idiomas, frameworks | Tablas, listas enriquecidas |
| PROJECT_STATUS.md | Cambios incrementales, historial | Comparaciones tabulares |
| CODEBASE_MAP.md | Mapa topológico de directorios | Visualización jerárquica + tabla distribución |

### 6.3 Errores Detectados y Decisiones Correctivas

```markdown
# ❌ ERROR v0.1: Placeholders `{MARKER}` sin contenido real

## Problema:
Los documentos usan marcadores `{MARKER}` para indicar dónde iría información detectada, 
pero no se reemplaza con datos reales ni se genera dinámicamente el contenido completo.

## Decisión Correctiva v0.2+:
- Eliminar placeholders `{MARKER}` sin valor
- Generar TODO el contenido basado en `analysis` argumentado
- Usar sintaxis Markdown consistente en todos los generadores

# ❌ ERROR v0.1: Sintaxis Markdown inconsistente

## Problema:
```python
content += f"| {i} | `{full_path}` | `{file_hash[:16]}...` | {size} | {language} | {excluded} |\n"  # ✅ OK
content += f"""# Estado del Proyecto: {project_name}  # ❌ FALTA DE DÓBLASES

```python
content += f"""# Contexto del Proyecto: {project_name}  # ❌ CITA MAL CERRADA

## Decisión Correctiva v0.2+:
- Validar sintaxis Markdown con herramientas como `prettier` o `markmap`
- Implementar template engine (jinja2, string.Template) para generador consistente
```

---

## 7. Multi-Agente y Orquestación (Decisión v0.1)

### 7.1 Decisión

**PCM actúa como orquestador central** con capacidad de:
- Registrar múltiples proyectos independientes
- Analizar cambios incrementales entre proyectos diferentes
- Generar contexto por proyecto independientemente

```python
# Patrón de uso recomendado (v0.1+):
from pcm.core import PCM

pcm = PCM()  # Singleton o instancia única por sesión

# Cada proyecto tiene ID único independiente
pid1 = pcm.register_project("/proyecto/a", "proyecto-a")
pid2 = pcm.register_project("/proyecto/b", "proyecto-b")

# Analizar cada proyecto por separado (cambios incrementales independientes)
analysis_a = pcm.analyze_project(pid1, incremental=True)
analysis_b = pcm.analyze_project(pid2, incremental=True)

# Generar contexto independiente para cada uno
context_a = pcm.generate_context(pid1, ... , "I:/.../docs/context-a")
context_b = pcm.generate_context(pid2, ... , "I:/.../docs/context-b")
```

### 7.2 Comunicación entre Agentes Sub-PCM (v0.2+)

```mermaid
graph LR
    A[PCM Master] -->|register_project| B[Sub-Agent Scanner]
    B -->|analyz_result| B
    B -->|changes[]| C[Context Gen Engine]
    C -->|PROJECT_CONTEXT.md| D[File System / Storage]
    
    E[Sub-Agent Scanner] -->|analyze_project| A
    F[Sub-Agent Context Gen] -->|generate_context| A
```

**Decisión**: PCM master coordina, sub-agentes pueden ser instances de PCM independientes o módulos especializados delegados.

---

## 8. Validación e Integridad (Decisión v0.1)

### 8.1 Decisión

**Validar integridad de referencias antes de eliminar registros**, especialmente para proyectos con archivos dependientes.

### 8.2 Patrones de Validación Implementados vs Planificados

| Operación | Patrón Actual | Patrón Planificado |
|-----------|---------------|--------------------|
| `register_project()` | Validar ruta existe y es válida | Validar exclusión de rutas duplicadas + normalizar path |
| `list_projects()` | SELECT con ORDER BY | Agregar indexes para búsquedas eficientes |
| `remove_project(id)` | ❌ No valida dependencias | ✅ Validar y eliminar dependencias en orden inverso |
| `analyze_project()` | Hashes correctos sobre archivos legibles | Comparación delta contra historial previo |

### 8.3 Errores Críticos Reportados y Decisiones

```python
# ❌ PROBLEMA v0.1: Eliminación de proyecto no valida dependencias

def remove_project_vulnerable(project_id):
    # NO elimina files ni analyses primero
    conn.execute("DELETE FROM projects WHERE id=?", (project_id,))
    
# ✅ SOLUCIÓN v0.2+ con cascada controlada

def remove_project_corrected(project_id):
    conn = get_connection()
    cursor = conn.cursor()
    
    # Validar referencia existente
    cursor.execute("SELECT id FROM projects WHERE id=?", (project_id,))
    if not row := cursor.fetchone():
        raise ValueError(f"Proyecto {project_id} no existe")
    
    # Eliminar dependencias en orden inverso al esquema
    dependencies_order = ['project_files', 'project_analyses']
    for table in reversed(dependencies_order):
        cursor.execute(f"DELETE FROM {table} WHERE project_id=?", (project_id,))
    
    # Validar que no quede referenciado por otros datos
    cursor.execute("""
        SELECT COUNT(*) FROM projects 
        INNER JOIN project_files USING(id) 
        INNER JOIN project_analyses ON projects.id = project_analyses.project_id
        WHERE projects.id=?
    """, (project_id,))
    
    if cursor.fetchone()[0] > 0:
        raise ValueError(f"Proyecto {project_id} aún tiene referencias activas")
    
    # Finalmente eliminar el proyecto principal
    cursor.execute("DELETE FROM projects WHERE id=?", (project_id,))
```

---

## 9. Hash SHA-256 sobre Contenido vs Metadata (Decisión v0.1)

### 9.1 Decisión

**Calcular hash SHA-256 sobre el CONTEIDO BINARIO de archivos legibles**, NO solo metadatos. Esto permite:

- Detección precisa de cambios en contenido
- Comparación delta basada en contenido real
- Seguridad básica (cambios no predecibles sin acceso)

### 9.2 Función Implementada

```python
def sha256_content(filepath: Path) -> str:
    """Calcular SHA-256 del contenido de un archivo."""
    try:
        with open(filepath, 'rb') as f:
            content = f.read()
        return hashlib.sha256(content).hexdigest()
    except (IOError, PermissionError):
        # Retornar hash especial indicando problema con lectura completa
        return "_PERMISSION_ERROR_"  # ⚠️ No se usa actualmente
```

### 9.3 Errores Detectados y Decisiones

```python
# ❌ ERROR v0.1: _PERMISSION_ERROR_ retornado como valor válido
# Esto corrompe la integridad de comparaciones de hash

# ✅ DECISIÓN v0.2+: Opción A: Saltar archivo
# Opción B: Retornar error explícito sin contaminar base de datos

def sha256_content_corrected(filepath: Path) -> Optional[str]:
    """Calcular SHA-256 del contenido con handling de errores."""
    try:
        with open(filepath, 'rb') as f:
            content = f.read()
        return hashlib.sha256(content).hexdigest()
    except (IOError, PermissionError):
        # Opción A: Saltar archivo en análisis incremental
        return None  # El llamador decide si omitir o marcar como error
        
# Usado por analizador para detectar archivos problemáticos
```

---

## 10. Consideraciones de Rendimiento y Escalabilidad (Decisión v0.1)

### 10.1 Decisión

**Analizar proyectos recursivamente con `rglob()`**, pero limitar a archivos válidos (excluyendo binarios, cache, scripts externos). Esto permite analizar proyectos grandes sin timeout.

### 10.2 Optimizaciones Consideradas

| Técnica | Estado v0.1 | Decision |
|---------|-------------|----------|
| `Path.rglob()` recursivo | ✅ Implementado | Recursión necesaria para estructura compleja |
| Hash único por archivo lógico | ✅ Implementado (por contenido) | Evita duplicados en base de datos |
| Limitación a 20 archivos en display | ⚠️ Limitado en context.py | Mejorar para proyectos muy grandes (v0.2+) |

### 10.3 Errores de Rendimiento Detectados

```python
# ⚠️ PROBLEMA v0.1: Análisis sin límite para proyectos muy grandes
def analyze_project(root_path: Path) -> Dict[str, Any]:
    files_to_analyze = get_files_to_analyze(root_path)  # Sin límite explícito
    
    inventory = []
    for filepath in sorted(files_to_analyze):  # Todo recursivo
        # ... procesamiento por archivo
```

**Impacto**: Proyectos con miles/millones de archivos saturan la memoria y el disco.

**Decisión v0.2+**: Implementar paginación o límites de profundidad para análisis incremental, priorizando archivos críticos (fuente, tests, config).

---

## 11. Conclusiones Arquitectónicas

### 11.1 Decisiones Definidas como Facto

1. **PCM es base técnica** para almacenamiento y escaneo de proyectos
2. **SQLite con ruta absoluta Windows** obligatorio para persistencia centralizada
3. **Hash SHA-256 sobre contenido** primario para detección de cambios
4. **Separación Core vs Source** manteniendo sincronización de lógica
5. **Documentación Markdown estándar** para multiplataforma y legibilidad

### 11.2 Errores a Corregir antes de v0.2

| Prioridad | Error | Decisión Correctiva |
|-----------|-------|--------------------|
| CRÍTICA | Foreign Keys no validados en delete | Validar dependencias en orden inverso |
| ALTA | Comparación incorrecta de hashes incrementales | Comparar contra análisis más reciente por proyecto |
| ALTA | ID generado inconsistentemente por DB | Usar auto-incremental controlado desde código |
| MEDIA | Sintaxis Markdown inconsistente | Validar/template engine para generación consistente |
| MEDIA | _PERMISSION_ERROR_ contaminando hashes | Omitir archivos no legibles o reportar error explícito |

---

## 12. Referencias Internas

- `PCM/DATA/PCM_AUDIT_REPORT.md` - Errores críticos identificados v0.1
- `SOFTWAREFACTORY_ARCHITECTURE.md` - Arquitectura completa v0.1
- `ROADMAP.md` (pendiente) - Plan de migración v0.1 → v0.2+

---

*Documentación generada por PCM v0.1 como módulo ARCHITECTURE_DECISIONS.*  
Última actualización: 2024-01-XX
