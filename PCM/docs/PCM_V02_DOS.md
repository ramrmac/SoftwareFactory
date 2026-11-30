# PCM v0.2 - Diseño de Sistemas y Arquitectura

**Versión:** 0.2  
**Fecha:** 2024-11-30  
**Estado:** Borrador  

---

## 1. Visión General

PCM v0.2 evolucionará PCM v0.1 desde una herramienta centrada en registro e inventario hacia un **sistema de recuperación de contexto inteligente**. El objetivo es entregar al agente la información relevante para una tarea concreta, reduciendo significativamente el costo computacional y evitando exponer todo el contenido del proyecto.

### 1.1 Problema Resuelto v0.1 → v0.2

| Aspecto | v0.1 | v0.2 |
|---------|------|------|
| Acceso a contexto | Todo o casi todo el proyecto | Contextos seleccionados por tarea |
| Búsqueda | Manual (por nombre de archivo) | Multicriterio (nombre, contenido, documentación) |
| Dependencias externas | Ninguna (búsqueda textual simple) | Opcional (semántica mediante modelos) |
| Formato salida | Markdown plano | Paquete modular con referencias |

---

## 2. Principios de Diseño

### 2.1 Aislamiento de Proyectos Manteñible
- ✅ Cada proyecto sigue su propio contexto aislado en memoria
- ✅ Los contextos se exportan por proyecto, no globales
- ✅ Referencias permanentes entre resultados y archivos originales

### 2.2 Eficiencia sobre Complejidad
- ✅ Búsqueda textual sin modelos externos (por defecto)
- Semántica opcional con advertencia de costo
- Índice incremental optimizado para búsquedas frecuentes

### 2.3 Compatibilidad Ascendente
- ✅ Toda funcionalidad v0.1 mantiene compatibilidad total
- API extendida pero no modificada
- Base de datos v0.1 compatible con extensiones v0.2

### 2.4 Privacidad por Diseño
- ❌ Sin almacenamiento de secretos en repositorios
- 🔒 Verificación antes de indexación
- 📝 Registro transparente sin registro explícito

---

## 3. Arquitectura Técnica

### 3.1 Capas del Sistema

```
┌─────────────────────────────────────────────────────────────┐
│                    LAYER: INTERFAZ DE USUARIO               │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │                   CLI v0.2 (extensión)                 │ │
│  │   - pcm search <tarea>                                  │ │
│  │   - pcm get-context <tarea>                             │ │
│  │   - pcm export <formato>                                │ │
│  └─────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────┤
│                    LAYER: MOTOR DE RECUPERACIÓN             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐│
│  │ Buscador    │  │ Contextualizador │   │ Exportador     ││
│  │ Textual     │  │ Semántico (OPC.) │   │ Multi-formato ││
│  └─────────────┘  └─────────────┘  └─────────────────────┘│
├─────────────────────────────────────────────────────────────┤
│                    LAYER: GESTIÓN DE CONTEXTOS              │
│  ┌─────────────────────────────────────────────────────────┐│
│  │   Context Manager: mapeo tarea → fragmentos relevantes ││
│  └─────────────────────────────────────────────────────────┘│
├─────────────────────────────────────────────────────────────┤
│                    LAYER: ALMACÉN DE CONOCIMIENTO           │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐│
│  │ SQLite      │  │ Vector DB (OPC.) │   │ Cache Local    ││
│  │ (v0.1+     │  │ (similarity) │   │ (búsqueda rápida) ││
│  │ + ext.)     │  │              │   │                    ││
│  └─────────────┘  └─────────────┘  └─────────────────────┘│
├─────────────────────────────────────────────────────────────┤
│                    LAYER: ESCÁNER DE PROYECTOS              │
│  ┌─────────────────────────────────────────────────────────┐│
│  │ Scanner v0.1 (compatibilidad total)                     ││
│  └─────────────────────────────────────────────────────────┘│
├─────────────────────────────────────────────────────────────┤
│                    LAYER: FUENTES DE DATOS                  │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────────┐│
│  │ Repositorios │  │ Documentación│   │ Historial de     ││
│  │              │  │ (MD, JSON)   │   │ Cambios           ││
│  └──────────────┘  └──────────────┘  └───────────────────┘│
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Estructura de Directorios (v0.2)

```
PCM/
├── core/                          # Lógica central extendida
│   ├── __init__.py               # PCM class + Context Manager
│   └── contextualize.py          # NUEVO: Generación de contextos por tarea
├── storage/                       # Base de datos extendida
│   ├── database.py                # Tablas v0.1 + extensiones
│   └── contexts.db                # NUEVO: Contextos generados
├── scanner/                       # Scanner v0.1 (compatibilidad)
│   └── scan.py                    # Analizador de cambios
└── cli/                           # CLI extendida
    ├── cli.py                     # Extender con comandos v0.2
    └── contexts/                  # NUEVO: Gestión de contextos
```

### 3.3 Tablas Extendidas (SQLite)

#### Tabla `projects` (v0.1 + columnas)
| Columna | Tipo | Descripción |
|---------|------|-------------|
| id | INTEGER | PK |
| name | TEXT | Nombre único |
| path | TEXT | Ruta raíz |
| created_at | TIMESTAMP | Creación |
| updated_at | TIMESTAMP | Último análisis |
| is_readonly | INTEGER | Readonly flag |
| **semantic_enabled** | BOOLEAN | Semántica activa |
| **default_context_size** | INTEGER | Tamaño por defecto (tokens) |

#### Tabla `contexts` (NUEVA)
| Columna | Tipo | Descripción |
|---------|------|-------------|
| id | INTEGER | PK |
| project_id | INTEGER | FK → projects |
| task_description | TEXT | Descripción de la tarea |
| context_content | TEXT | Contenido Markdown |
| hash | TEXT | Hash SHA-256 del contexto |
| created_at | TIMESTAMP | Generación |
| expires_at | TIMESTAMP | Expiración opcional |

#### Tabla `context_files` (NUEVO)
| Columna | Tipo | Descripción |
|---------|------|-------------|
| id | INTEGER | PK |
| context_id | INTEGER | FK → contexts |
| file_path | TEXT | Ruta relativa al proyecto |
| fragment_id | INTEGER | Fragmento único por tarea |
| lines_start | INTEGER | Línea de inicio |
| lines_end | INTEGER | Línea de fin |
| relevance_score | REAL | Puntuación de relevancia |

#### Tabla `semantic_index` (OPCIONAL - semántica)
| Columna | Tipo | Descripción |
|---------|------|-------------|
| id | INTEGER | PK |
| file_hash | TEXT | Hash del archivo |
| text_embedding | BLOB | Vector de dimensión N |
| context_id | INTEGER | FK → contexts (opcional) |

---

## 4. Modelos de Datos Clave

### 4.1 Proyecto Extendido

```python
class Project:
    id: int
    name: str
    path: str
    created_at: datetime
    updated_at: datetime
    is_readonly: bool
    semantic_enabled: bool = False  # NUEVO
    default_context_size: int = 1000  # NUEVO (tokens)
```

### 4.2 Contexto por Tarea

```python
class TaskContext:
    id: int
    project_id: int
    task_description: str
    priority: int = 1  # 1-5
    content: str        # Markdown renderizado
    metadata: dict      # {file_count, token_count, time_elapsed}
```

### 4.3 Referencia a Archivo Original

```python
class FileReference:
    file_path: str           # Ruta relativa al proyecto
    hash: str                 # SHA-256 del archivo actual
    lines_start: int          # Línea de inicio del fragmento
    lines_end: int            # Línea de fin
    relevance_score: float    # 0.0-1.0 (si aplica)
```

---

## 5. Algoritmos Propuestos

### 5.1 Contextualización por Tarea

**Entrada:** Descripción de tarea  
**Salida:** Paquete de contexto Markdown con referencias

**Paso 1: Análisis Semántico Opcional**
- Extracción de palabras clave de la tarea
- Búsqueda en índice semántico (si activo)
- Priorización por relevancia

**Paso 2: Recolección Estructural**
- Identificar archivos relevantes por categoría:
  - Código principal (`*.py`, `*.js`, `*.ts`)
  - Configuración (`*.yaml`, `*.yml`, `*.json`, `*.ini`)
  - Documentación (`*.md`, `README.md`, `*.txt`)
  - Pruebas y CI/CD
- Consultar historial de cambios recientes

**Paso 3: Extracción de Fragmentos**
- Para cada archivo relevante:
  - Identificar funciones/clases relacionadas con palabras clave
  - Extraer bloques de código + docstrings
  - Mantener contexto suficiente (±5 líneas)
- Si semántica desactivada: buscar patrones de texto

**Paso 4: Filtrado por Límites**
- Aplicar `default_context_size`
- Priorizar archivos centrales sobre periféricos
- Eliminar duplicados y fragmentos pequeños

**Paso 5: Enriquecimiento**
- Agregar encabezado con resumen ejecutivo
- Incluir metadatos: fecha, tamaño, proyectos
- Referenciar commits/revisiones relevantes (si disponible)

### 5.2 Búsqueda Semántica (Opcional)

```python
async def search_semantic(project_id: int, query: str, 
                          limit: int = 10) -> List[TaskContext]:
    """Búsqueda basada en similaridad de embedding"""
    
    # 1. Generar embedding de la consulta
    query_embedding = await generate_embedding(query)
    
    # 2. Consultar vector index (opcional)
    results = vector_db.similarity_search(
        project_id=project_id,
        embedding=query_embedding,
        k=limit
    )
    
    # 3. Enrich con análisis textual para contexto completo
    for result in results:
        context = await build_full_context(result, project_id)
    
    return results
```

### 5.3 Detección de Cambios Relevantes

**Algoritmo:** Hash-based delta analysis extendido

```python
def detect_relevant_changes(project_id: int, task: str) -> List[Dict]:
    """Detectar cambios relevantes para una tarea específica"""
    
    keywords = extract_keywords(task)  # ["función", "configuración", "api"]
    
    changes = []
    
    for change in get_project_history(project_id):
        file_path, action, old_hash, new_hash = change
        
        # Filtrar por relevancia textual (simple matching)
        content_sample = get_file_content(file_path, lines=50)
        if is_relevant_to_task(content_sample, keywords):
            changes.append({
                'file': file_path,
                'action': action,
                'type': 'relevant_change'
            })
    
    return changes
```

---

## 6. API Extendida (CLI v0.2)

### Comandos Nuevos

```bash
# Buscar por tarea y obtener contexto relevante
pcm search <tarea> --project <id|name> \
                 --size tokens <N> \
                 --semantic [on|off] \
                 --output <file.md>

# Obtener contexto específico para agente
pcm get-context <tarea> --project <id> \
                --agente <nombre> \
                --history |  # Incluir cambios recientes
            
# Exportar múltiples contextos como paquete
pcm export \
    --tasks "tarea1, tarea2" \
    --format json|markdown \
    --output packages/

# Ver historial de cambios relevantes
pcm changes <project> --keyword "<palabra>" \
            --since <fecha>
```

### Parámetros Adicionales v0.2

| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `--semantic` | bool | Activar búsqueda semántica (requiere modelo) |
| `--size` | int | Límite de tokens/fragmentos (v0.1: `--limit`) |
| `--history` | flag | Incluir cambios recientes |
| `--agente` | str | Nombre del agente receptor |
| `--exclude` | list | Patrones a excluir en búsqueda |

---

## 7. Formato de Salida de Contexto

### 7.1 Estructura Markdown (v0.2)

```markdown
# Paquete de Contexto: <Tarea>
**Proyecto:** <nombre>  
**Generado:** <timestamp>  
**Límite:** N tokens

## Resumen Ejecutivo
Breve descripción del contenido relevante para la tarea.

---

## Archivo 1: path/al/archivo.py
### Relevancia: 0.95
**Tamaño:** KB  
**Cambio reciente:** Sí/No - descripción

```python
# ... fragmento relevante (líneas) ...
# Referencia: commit_hash, fecha
```

---

## Archivo 2: path/config.yaml
### Relevancia: 0.82
...

## Referencias Externas
- [Historial de cambios](ruta/a/comandos/changes.md)
- [Documentación completa](ruta/a/docs/)
```

### 7.2 Formato JSON (v0.2)

```json
{
  "metadata": {
    "task": "tarea_descriptiva",
    "project_id": 1,
    "generated_at": "2024-11-30T12:00:00Z",
    "token_count": 500,
    "files_included": 3
  },
  "summary": "<resumen_executivo>",
  "references": [
    {
      "type": "file",
      "path": "config.yaml",
      "hash": "sha256_hash...",
      "lines": {"start": 10, "end": 45},
      "relevance": 0.82,
      "change_history": [...]
    },
    {
      "type": "document",
      "path": "README.md",
      "section": "# API Reference"
    }
  ]
}
```

---

## 8. Criterios de Aceptación

### 8.1 Funcionalidad Básica (Requerido)

| # | Requisito | Estado v0.2 |
|---|-----------|-------------|
| 1 | Búsqueda por nombre de archivo | ✅ Compatible (v0.1) |
| 2 | Búsqueda por contenido | ✅ + fragmentación inteligente |
| 3 | Recuperación de documentación | ✅ Auto-detección |
| 4 | Identificación de componentes relacionados | ✅ NEW |
| 5 | Contexto específico por tarea | ✅ NUEVO |
| 6 | Historial de cambios relevantes | ✅ Nueva lógica |
| 7 | Exportación de paquetes Markdown | ✅ NUEVO (con estructura) |
| 8 | Límites configurables de contexto | ✅ + tokens vs líneas |
| 9 | Referencias a archivos originales | ✅ Hash + path + límites |
|10 | Registro de contexto entregado | ✅ Nueva tabla contexts |

### 8.2 No Funcionalidades

| # | Requisito | Criterio |
|---|-----------|----------|
| 1 | Compatibilidad v0.1 | Todas las APIs v0.1 existentes |
| 2 | Privacidad | Sin secretos almacenados |
| 3 | Dependencias | Búsqueda textual sin deps |
| 4 | Indexación duplicada | Deduplicación por hash |

### 8.3 Criterios de Rendimiento

| Métrica | Objetivo v0.1 | Objetivo v0.2 |
|---------|---------------|----------------|
| Escaneo completo | < 5 min (proyectos med.) | < 5 min |
| Búsqueda semántica | - | ~30s+ (depende del modelo) |
| Generación contexto pequeño | ~5-10 seg | ~5-15 seg |
| Memoria por proyecto | Aislada total | Aislada + index temporal |

---

## 9. Gestión de Riesgos

### 9.1 Riesgos Críticos

| Riesgo | Impacto | Mitigación |
|--------|---------|------------|
| Modelo externo falla sin internet | Semántica inaccesible | Semántica opcional con fallback a textual |
| Búsqueda semántica demasiado lenta | Costo operativo alto | Por defecto desactivada; advertencia clara |
| Contextos incompletos | Tareas no resueltas | Métricas de calidad (cobertura, gaps) |

### 9.2 Riesgos de Seguridad

| Riesgo | Mitigación |
|--------|------------|
| Leak de secretos en fragmentos | Scaneo pre-extracción para detectarte patrones sensibles |
| Acceso no autorizado a proyectos | Verificación de IDs de proyecto; logs auditables |

### 9.3 Riesgos de Compatibilidad

| Riesgo | Mitigación |
|--------|------------|
| Migración de datos v0.1 → v0.2 | Scripts de migración con rollback-ready |
| Cambio de comportamiento | Documentación clara de diferencias; modo compatib. opt-in |

---

## 10. Plan de Migración

### Fase 1: Extensión Incremental (Semanas 1-2)
- Ajustes mínimos en `core/__init__.py`
- Añadir tabla `contexts` a SQLite existente
- Implementar `ContextManager` como servicio interno

### Fase 2: Motor de Recuperación (Semanas 3-4)
- `contextualize.py`: algoritmos principales
- Extensiones a CLI (`cli.py`)
- Tests de integración

### Fase 3: Optimización Semántica (Opcional, Semana 5+)
- Evaluación de modelos de embedding
- Implementar vector index (opcionalmente FAISS/chroma local)
- Benchmarking rendimiento vs coste

---

## 11. Dependencias Proyectadas

| Librería | Versión | Propósito |
|----------|---------|-----------|
| `llama-cpp-python` | >=0.2 | Embeddings si se usa semántica |
| `tiktoken` | >=0.6 | Token counting preciso |
| `json5` | any | Parsing JSON flexible |

> **Nota:** Semántica opcional, por defecto NO activada para mantener compatibilidad y reducir dependencia.

---

## 12. Anexos

### A. Comparación v0.1 vs v0.2

| Capacidad | v0.1 | v0.2 |
|-----------|------|------|
| Registro proyectos | ✅ | ✅ |
| Escaneo incremental | ✅ | ✅ |
| Exportación contextos | Parcial (Markdown simple) | Completo (paquetes estructurados) |
| Búsqueda texto | Manual | + fragmentada por contenido |
| Búsqueda semántica | ❌ | ✅ Opcional |
| Contexto tarea | No | Sí |
| Historial cambios | Sí (general) | Sí (filtrado relevante) |
| API externa | Básica | Extendida con parámetros |

### B. Ejemplo de Uso Real

**Escenario:** Agente debe entender cómo modificar el pipeline de CI para añadir pruebas unitarias.

**Comando v0.2:**
```bash
pcm get-context \
  --task "añadir pruebas unitarias al pipeline de CI" \
  --project "my-project-01" \
  --history \
  --output context_ci_tests.md
```

**Resultado:** Paquete Markdown con:
- Referencias a scripts de CI (`*.yml`, `Jenkinsfile`)
- Ejemplos recientes de pruebas añadidas
- Documentación del framework de tests
- Histórico de cambios en pipeline (últimos 5)

---

*Documento finalizado por Arquitecto de Sistemas v0.2*  
*Para revisión antes de implementación técnica*
