# PCM v0.2 - Plan de Pruebas y Criterios de Aceptación

**Versión:** 0.2  
**Fecha:** 2024-11-30  
**Referencia:** PCM_V02_DOS.md, PCM_V02_DATA_MODEL.md  

---

## 1. Introducción

Este plan define los criterios de aceptación y casos de prueba para validación de funcionalidades v0.2 de PCM. Se divide por categorías según las funcionalidades propuestas, manteniendo compatibilidad total con v0.1.

### Objetivos del Plan de Pruebas

- ✅ Validar compatibilidad ascendente con v0.1
- ✅ Verificar todas las nuevas funcionalidades v0.2
- ✅ Asegurar requisitos no funcionales (rendimiento, privacidad)
- ✅ Documentar casos de borde y condiciones de error

---

## 2. Categorías de Pruebas

### 2.1 Compatibilidad Ascendente (v0.1 → v0.2)

| # | Caso de Prueba | Descripción | Criterio de Aceptación |
|---|----------------|-------------|------------------------|
| **T-01** | `PCM.register_project()` existe en v0.2 | Verificar que API v0.1 sigue funcionando | - Método disponible<br>- Comportamiento idéntico a v0.1<br>- Misma estructura de retorno |
| **T-02** | `PCM.list_projects()` devuelve resultados | Lista de proyectos persiste funcional | - Devuelve lista completa<br>- Campos id, name, path preservados<br>- Orden cronológico mantenido |
| **T-03** | `PCM.get_project(id)` funciona | Obtener proyecto por ID v0.1 compatible | - Retorna diccionario completo<br>- No altera estructura de datos<br>- FKs válidos |
| **T-04** | `PCM.analyze_project()` detecta cambios | Escaneo incremental compatible | - Detecta additions/removed/modified<br>- Hashes calculados igual que v0.1<br>- Cambios almacenados en file_changes |

### 2.2 Funcionalidad Nueva v0.2

#### Búsqueda y Recuperación

| # | Caso de Prueba | Descripción | Criterio de Aceptación |
|---|----------------|-------------|------------------------|
| **T-05** | `pcm search <tarea>` ejecuta búsqueda por nombre archivo | Buscar archivos mediante descripción textual | - Resultados relacionados encontrados<br>- Sin semántica por defecto (fallback)<br>- Tiempo < 30s para repositorios medianos |
| **T-06** | `pcm get-context <tarea>` genera contexto específico | Contextualización por tarea descrita | - Contexto Markdown estructurado generado<br>- Archivos relevantes identificados<br>- Referencias a fragmentos originales visibles |

#### Funciones de Recuperación v0.2

| # | Caso de Prueba | Descripción | Criterio de Aceptación |
|---|----------------|-------------|------------------------|
| **T-07** | `pcm get-context <tarea>` incluye documentación | Documentos seleccionados automáticamente | - README/docstrings encontrados<br>- Relevancia ponderada (si semántica ON)<br>- Contexto no truncado arbitrariamente |

#### Componentes Relacionados

| # | Caso de Prueba | Descripción | Criterio de Aceptación |
|---|----------------|-------------|------------------------|
| **T-08** | `pcm get-context <tarea>` identifica dependencias | Componentes interconectados localizados | - Funciones públicas incluidas<br>- Clases importadas detectadas<br>- Relaciones estructura mapeadas |

#### Historial de Cambios

| # | Caso de Prueba | Descripción | Criterio de Aceptación |
|---|----------------|-------------|------------------------|
| **T-09** | `pcm changes <proyecto>` muestra cambios relevantes | Filtrado de cambios relevante a tarea | - Solo cambios con keywords detectados<br>- Histórico reciente priorizado<br>- Cambios excluidos (git, logs) omitidos |

#### Exportación y Limites

| # | Caso de Prueba | Descripción | Criterio de Aceptación |
|---|----------------|-------------|------------------------|
| **T-10** | `pcm export` genera paquetes Markdown | Formato de salida estructurado v0.2 | - Headers metadatos presentes<br>- Fragmentos delimitados claramente<br>- Referencias hash/path visibles |
| **T-11** | `--size tokens N` limita contexto por tokens | Conteo preciso de tokens aplicado | - Total tokens <= límite especificado<br>- Token counter <5% error<br>- Truncamiento semántico sensible |

#### Registro y Audit

| # | Caso de Prueba | Descripción | Criterio de Aceptación |
|---|----------------|-------------|------------------------|
| **T-12** | `contexts` tabla persiste contextos generados | Persistencia contexts v0.2 funcional | - Contextos insertados en `contexts` table<br>- Hash SHA-256 calculado correctamente<br>- Expiración opcional soportada |

---

### 2.3 No Funcionales y Restricciones

| # | Caso de Prueba | Descripción | Criterio de Aceptación |
|---|----------------|-------------|------------------------|
| **T-13** | Sin secretos almacenados en repositorios | Verificación de seguridad de datos sensibles | - Scaneo pre-extracción detecta secrets<br>- Si detectado, contexto no se genera<br>- Logs auditables sin leaks |
| **T-14** | Indexación duplicada evitada | Deduplicación por hash funcional | - Contextos con misma task_description únicos<br>- Hash idéntico implica contenido idéntico<br>- Deduplicación automática |
| **T-15** | Búsqueda textual funciona sin modelos externos | Independencia de LLM requerida | - Búsqueda básica sin semántica OK<br>- Timeout < 60s (sin network)<br>- Depencencias mínimas verificadas |
| **T-16** | Compatibilidad v0.1 total | Regresión cero en v0.1 | - CLI commands v0.1 siguen funcionando<br>- Base de datos existente compatible<br>- Rollback sin pérdida de datos |

---

## 3. Plan de Pruebas por Fase

### 3.1 Fase Alpha (Funcionalidad Core)

**Duración:** Semanas 2-3  
**Objetivo:** Validar funcionalidades mínimas v0.2 sin semántica  

#### Tabla de Acumulación de Pasos

| Semana | Módulos | Criterio de Promoción |
|--------|---------|----------------------|
| S2 | `ContextManager` core<br>`contexts` table creation<br>Basic search | - 80% tests pasan<br>- CI Green<br>- Benchmark < 30s query |
| S3 | TaskContext generation<br>FileReference mapping<br>Metadata export | - T-10, T-12 aprobados<br>- Edge cases validados<br>- Docs generadas correctamente |

#### Test Suite Alpha (Mínimo 40 casos)

```bash
# Test estructura y compatibilidad v0.1
pytest test/v01_compatibility.py --compat-mode

# Test ContextManager core
pytest test/test_context_manager.py -v \
    -k "test_generate_task_context or test_build_reference" \
    --semantic-disabled

# Test persistence (contexts table)
pytest test/test_persistence.py \
    -k "test_insert_context or test_query_contexts" \
```

**Pasos mínimos para promotion:**
- [x] Todas los tests T-01~T-12 pasan (core functionality)
- [ ] Performance benchmark < 30s
- [ ] Zero failures in integration suite

---

### 3.2 Fase Beta (Completo v0.2 sin Semántica)

**Duración:** Semana 4  
**Objetivo:** Validar toda funcionalidad v0.2 excepto semántica  

#### Test Suite Beta (15-20 casos adicionales)

```bash
# Test search por nombre archivo
pytest test/test_search_by_name.py -v \
    -k "test_simple_text or test_filename_match"

# Test exclusion patterns
pytest test/test_exclusion.py -v \
    -k "test_git_patterns or test_sensitive_files"

# Test export formato Markdown
pytest test/test_export_format.py -v \
    -k "test_markdown_headers or test_reference_links"
```

**Criterio de Promoción (Beta Freeze):**
- T-01~T-12 todos aprobados ✓
- T-13 (security check) ≥ 95% coverage
- T-14, T-15 validados ✓
- Benchmark consistente: < 30s
- CI stable por 3 builds consecutivos

---

### 3.3 Fase Gamma (Semántica Opcional)

**Duración:** Semana 5+  
**Objetivo:** Validar búsqueda semántica con modelos externos  

#### Consideraciones Especiales

| Factor | Impacto en Testing | Mitigación |
|--------|-------------------|------------|
| Modelo externo requiere internet | Tests dependientes de red | - Mock embedding models<br>- Test offline fallback path<br>- CI split: online + offline modes |
| Costos de inference variables | Benchmark inconsistent | - Fix price per query<br>- Baseline tokens/second vs cost ratio |

#### Test Suite Gamma (10-20 casos adicionales)

```bash
# Test semántica con mock
pytest test/test_semantic_search.py \
    -k "test_embedding_lookup or test_relevance_sorting" \
    --mock-embeddings-enabled

# Test fallback a textual si semántica fall
pytest test/test_semantic_fallback.py -v \
    -k "test_textual_fallback" \
```

**Criterio de Promoción (Semantics Ready):**
- [x] Semántica opt-in documentada claramente
- [ ] Fallback funcional < 30s sin modelo
- [ ] Benchmark con semántica: < 60s aceptable
- [ ] Zero data loss in cross-compatibility tests

---

## 4. Tabla de Decisión (Go/No-Go)

### 4.1 Decision Points por Fase

```markdown
┌─────────────┬──────────────────┬──────────────────────────────────────────┐
│ Fase         │ Promoción        │ Decision Criteria                                                                 │
├─────────────┼──────────────────┼──────────────────────────────────────────┤
│ Alpha (S2-3)│ Green + 80%      │ - T-01~T-12 todos ✓<br>- Performance < 30s<br>- No critical failures            │
├─────────────┼──────────────────┼──────────────────────────────────────────┤
│ Beta (S4)   | Green + Stable   │ - Alpha metrics met<br>- T-13~T-15 validados<br>- CI 3x stable                  │
├─────────────┼──────────────────┼──────────────────────────────────────────┤
│ Gamma (S5+) | Beta + Semantics | - Full suite green<br>- Fallback tested<br>- Documentation review approved      │
└─────────────┴──────────────────┴──────────────────────────────────────────┘
```

### 4.2 Go/No-Go Criteria Detallados

#### ✅ GO para Alpha:
- [ ] T-01~T-04 (Compatibilidad v0.1): 100% ✓
- [ ] T-05~T-12 (Core v0.2): ≥80% pasando
- [ ] Performance benchmark < 30s consistent (3 runs)
- [ ] Zero regression en v0.1 tests
- [ ] Security check T-13: no secrets leaked

#### ✅ GO para Beta:
- Todo Alpha criteria
- [ ] T-13~T-15: ≥90% coverage
- [ ] Edge cases documentados y testeados
- [ ] Benchmarks consistent por 3 builds
- [ ] CI stable (no failures en 24h)

#### ✅ GO para Gamma:
- Todo Beta criteria
- [ ] Semántica mock tested successfully
- [ ] Fallback verified < 30s
- [ ] Arquitecto de seguridad approval (T-13 full review)
- [ ] Stakeholders confirm semántica opt-in acceptable

---

## 5. Test Environment y Datos de Prueba

### 5.1 Setup de Ecosistema de Pruebas

```yaml
# pytest.ini / conftest.py
[pytest]
addopts = -v --cov=core --cov-report=term-missing --cov-report=html
markers =
    compatibility: tests for v0.1 compatibility
    semantic: tests requiring model external access
    integration: end-to-end scenarios
    performance: benchmark measurements
    security: data integrity and privacy checks

# Fixture de proyectos de prueba
@fixture
def test_projects():
    """Proyectos de prueba pre-cargados"""
    return {
        'small_project': {...},  # 10 archivos
        'medium_project': {...}, # 500 archivos
        'large_project': {...},  # 5000+ archivos
    }

# Fixture mock embeddings (Gamma phase)
@fixture
def mock_embedding_model():
    """Mock para tests sin internet"""
    return MockEmbeddingModel(dimensions=768)
```

### 5.2 Sets de Datos de Prueba

| Set | Tamaño | Uso |
|-----|--------|-----|
| `minimal` | 1 proyecto, 10 archivos | Tests unitarios core |
| `realistic` | 2 proyectos, 500+ archivos | Integration testing |
| `stress` | 3 proyectos, 5000+ archivos | Performance/load tests |
| `edge` | Proyectos con edge cases | Boundary/exception tests |

### 5.3 Criterios de Edge Cases

```python
# Casos de borde que DEBEN testearse
EDGE_CASES = [
    {"name": "empty_context", "desc": "Tarea sin archivos relevantes"},
    {"name": "max_tokens_limit", "desc": "Contexto al límite exacto"},
    {"name": "semantics_disabled", "desc": "Semántica OFF + query semántica"},
    {"name": "secret_file", "desc": "Archivo con secretos detectable"},
    {"name": "cross_project", "desc": "Query de proyecto no existente"},
    {"name": "expired_context", "desc": "Contexto pasado expiration"},
    {"name": "duplicate_task", "desc": "Mismas tareas diferentes IDs"},
]
```

---

## 6. Métricas y Benchmarks

### 6.1 Métricas de Rendimiento (Benchmarks)

| Métrica | Objetivo v0.1 | Objetivo v0.2 Alpha | Objetivo v0.2 Beta | Objetivo v0.2 Gamma |
|---------|---------------|---------------------|--------------------|---------------------|
| Escaneo proyecto medio | < 5 min | < 5 min | < 5 min | < 5 min (+semántica opcional) |
| Búsqueda sin semántica | - | < 30s | < 30s | N/A |
| Generación contexto pequeño | ~10s | ~5-15s | ~5-15s | ~15-60s (semántica ON) |
| Query simple | - | < 2s | < 2s | < 2s |
| Memory usage | Aislado | Aislado + temp cache | Aislado + temp cache | Aislado + vector index |

### 6.2 Métricas de Calidad

| Métrica | Objetivo | Medida en Pruebas |
|---------|----------|-------------------|
| Coverage test | ≥85% core, ≥70% extensiones | pytest --cov-report= |
| Flakiness | 0 failures en 10 runs | CI stability check |
| Fallback time | < 30s sin modelo | Mock + network disabled |

---

## 7. Criterios de Aceptación por Requisito Funcional

### 7.1 Tabla Maestra (Resumen)

| # | Requisito | Estado v0.2 | Criterio Final de Acceptance |
|---|-----------|-------------|-------------------------------|
| F-1 | Búsqueda por nombre archivo | ✅ Compatible v0.1 + extensión | - Método `search_by_filename()` existe<br>- Filtrado por glob patterns funciona<br>- Performance < 5s (pequeños), < 30s (grandes) |
| F-2 | Búsqueda por contenido | ✅ + fragmentación inteligente | - Full-text search disponible<br>- Relevancia ranking funcional<br>- No requiere semántica para funcionar |
| F-3 | Recuperación de documentación | ✅ Auto-detección | - `README.md`, docstrings encontrados<br>- Relevancia ponderada si semántica ON<br>- Contexto no truncado por decisión arbitraria |
| F-4 | Identificación componentes relacionados | ✅ NUEVO | - Funciones/public APIs identificadas<br>- Dependencias importadas detectadas<br>- Gráficos estructura disponibles (opcional) |
| F-5 | Contexto específico tarea | ✅ NUEVO | - `build_task_context()` existe<br>- Contextos persistidos en DB<br>- Query por tarea < 30s |
| F-6 | Historial cambios relevantes | ✅ Nueva lógica | - Filtrado por keywords de tarea<br>- Cambios recientes priorizados<br>- Registro audit transparente |
| F-7 | Exportación paquetes Markdown | ✅ NUEVO estructurado | - Formatos MD + JSON disponibles<br>- Headers, delimiters, refs visibles<br>- Valid HTML (si rendered) |
| F-8 | Límites contexto configurables | ✅ tokens vs líneas | - `--size tokens N` limitado preciso<br>- Token counter <5% error<br>- Truncamiento inteligente semántico |
| F-9 | Referencias archivos originales | ✅ Hash + path + límites | - File reference siempre trackable<br>- SHA-256 hash calculado<br>- Líneas start/end precisos (1-based) |
| F-10 | Registro contexto entregado | ✅ Nueva tabla contexts | - `contexts` table insert completa<br>- Hash content correcto<br>- Query context history funcional |

### 7.2 Criterio de Aceptación Detallado por Requisito

#### F-1: Búsqueda por Nombre Archivo

**Test Case:** `pytest test/test_search.py::test_filename_search`

```python
def test_filename_search():
    # Setup
    ctx = PCM()
    ctx.register_project(path)
    
    # Act - Search by filename pattern
    results = ctx.search("config", project_id=p.id, case_sensitive=False)
    
    # Assert
    assert len(results) > 0  # Al menos un resultado encontrado
    assert any('config' in r.path.lower() for r in results)
```

#### F-5: Contexto Específico por Tarea

**Test Case:** `pytest test/test_task_contexts.py::test_build_task_context`

```python
def test_build_task_context():
    ctx = PCM()
    
    # Given - proyecto con archivos relevantes
    project_id = ctx.register_project(test_path)
    
    # When
    task_desc = "modificar configuración de API"
    context_result = build_task_context(project_id, task_desc)
    
    # Then
    assert 'TaskContext' in type(context_result).__name__
    assert context_result.task_description == task_desc
    assert isinstance(context_result.content, str)
    assert len(context_result.context_files) >= 1
    
    # Verify persistencia
    from storage.database import get_project_contexts
    saved = get_project_contexts(project_id, task_desc)
    assert len(saved) > 0
```

#### F-8: Límites Configurables de Contexto

**Test Case:** `pytest test/test_context_limits.py::test_token_limit`

```python
def test_token_limit():
    from core.contextualize import build_task_context, count_tokens
    
    project_id = ctx.register_project(test_path)
    
    # Test con límite tokens muy estricto
    small_content, _ = build_task_context(project_id, "task", size=100)
    
    # Assert - total tokens <= limite
    token_count = count_tokens(small_content)
    assert token_count <= 100 + 5  # ±5% allowed tolerance
    
    # Test fallback a línea cuando tokens exceden
    if token_count > 200:
        assert '##' in small_content  # Truncado visible
```

---

## 8. Tabla de Estado de Pruebas (Tracking)

### 8.1 Template de Tracking

| ID | Requisito | Fase | Status | Pasos | Bloqueantes | Notas |
|----|-----------|------|--------|-------|-------------|-------|
| T-01 | Compatibilidad v0.1 | Alpha | ⏳ Pendiente | - | - | Escala inicial |
| T-02 | Listar proyectos | Alpha | ⏳ Pendiente | - | - | DB check |
| ... | ... | ... | ... | ... | ... | ... |

### 8.2 Status Legend

- 🟢 **PASS** - Prueba aprobada, resultado consistente (≥10 runs)
- 🟡 **WARN** - Resultado inconsistente o coverage <50%
- 🔴 **FAIL** - Test falla consistentemente >3 veces
- ⏳ **PENDING** - No ejecutado aún o requiere setup
- ⚠️ **BLOCKED** - Faltan dependencias/prereq

---

## 9. Plan de Contingencia y Rollback

### 9.1 Escenarios Fallidos

| Escenario | Detección | Respuesta |
|-----------|-----------|-----------|
| Semántica > 60s sin fallback | Performance benchmark fail | Activar fallback automático a textual search |
| Secrets leak en logs | Security audit detection | Rollback inmediato + cleanup logs |
| DB migration fallida | Migration script exit code != 0 | Revert con backup v0.1, manual migration opcional |
| Coverage < 70% core | CI green but coverage warn | Code review → patch tests → retest |

### 9.2 Rollback Plan (si v0.2 no es aprobado)

```bash
# Script rollback completo
rollback_pcm_v02.py {
    - Stop services usando contextos v0.2
    - Restore data from PCM/BACKUPS/projects.db.backup
    - Drop tables contexts, context_files, semantic_index
    - Remove new columns (semantic_enabled, default_context_size)
    - Revert CLI extensions uninstalled
}

# Verificación rollback
verify_rollback.sh {
    - run all v0.1 tests → expect PASS
    - verify projects table intact ✓
    - verify contexts table dropped ✓
    - smoke test CLI commands ✓
}
```

---

## 10. Anexos

### A. Scripts de Ejecución Pruebas Completas

```bash
# Ejecutar todo el suite con coverage report
pytest \
    --cov=core,storage,cli \
    --cov-report=term-missing \
    --cov-report=html:coverage_report \
    -v \
    test/v02_test_suite.py

# Ejecutar solo funcionalidades críticas (Go/No-Go)
pytest \
    --tb=short \
    -m compatibility,security,critical_path \
    test/v02_go_no_go_checks.py

# Benchmarks completos (separate run para no contaminar)
pytest-benchmark \
    --export-json=benchmark_results.json \
    test/benchmarks/
```

### B. Referencias Cruzadas

| Documento | Sección Relacionada | Propósito |
|-----------|--------------------|----------|
| PCM_V02_DOS.md | 3-5, Arquitectura técnica | Especificación funcional y algoritmos |
| PCM_V02_DATA_MODEL.md | 2-6, Modelos de datos | Schema SQL y entidades Python |
| PCM_V02_TEST_PLAN.md | - (este documento) | Plan de validación y aceptación |

---

*Documento finalizado por Arquitecto de Pruebas v0.2*  
*Este plan debe ser aprobado antes de iniciación de pruebas formales*
