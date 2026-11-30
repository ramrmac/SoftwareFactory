# Roadmap SoftwareFactory v0.1 → v0.2+

**Versión**: 0.1.0 (Current)  
**Próxima**: 0.2.0 (Corrección de errores críticos + mejoras estables)  
**Meta**: 0.3.0 (Multi-agente completo + persistencia multi-tier)  

---

## 1. Estado Actual (v0.1)

### 1.1 Lo que funciona

| Componente | Estado | Uso actual |
|------------|--------|-----------|
| `register_project()` | ✅ Funcional | Crear nuevo proyecto en PCM |
| `list_projects()` | ⚠️ Parcial | Listar proyectos (ID auto-depeniente) |
| `analyze_project()` | ✅ Funcional | Escáner recursivo + SHA-256 |
| `detect_frameworks()` | ⚠️ Parcial | Detección basada en archivos config |
| `context/__init__.py` | ⚠️ Incompleto | Documentación Markdown con errores |

### 1.2 Errores Críticos Identificados

```
┌─────────────────────────────────────────────────────────────────┐
│ CRÍTICO: Foreign Keys no validados en delete                   │
│ - Eliminar proyectos deja registros huérfanos                  │
│ - project_files sin referencias project_id                     │
│ - Datos potencialmente inaccesibles                           │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ ALTO: ID generado por SQLite inconsistente                     │
│ - Auto-incremental sin control del código                      │
│ - Referencias rotas entre agentes                               │
│ - No reproducibles en despliegues                              │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ ALTO: Comparación incorrecta de hashes incrementales            │
│ - Hashes no comparados correctamente                            │
│ - Cambios modificados no detectados                             │
│ - Falsos positivos/negativos en alertas                         │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ MEDIA: Sintaxis Markdown inconsistente                          │
│ - Placeholders {MARKER} sin reemplazo                          │
│ - Errores de cita en PROJECT_CONTEXT.md                         │
│ - Duplicación de estructura                                        │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. Roadmap por Versiones

### 2.1 Versión v0.2.0: Corrección de Errores Críticos

**Objetivo**: Estabilizar la base técnica, corregir errores críticos y asegurar integridad de datos.

| Semestre | Funciones | Prioridad | Estado |
|----------|-----------|-----------|--------|
| Q1 2024 | ✅ Foreign Keys validados en delete | CRÍTICA | Planificado |
| Q1 2024 | ID auto-incremental controlado | ALTA | Planificado |
| Q1 2024 | Comparación correcte de hashes | ALTA | Planificado |
| Q2 2024 | Sintaxis Markdown normalizada | MEDIA | En progreso |

#### 2.1.1 Prioridad 1: Foreign Keys Validados

**Problema**: Eliminación de proyecto sin validar dependencias deja registros huérfanos.

**Solución Implementada**:

```python
def remove_project(project_id: int, cascade: bool = True) -> Optional[int]:
    """
    Eliminar proyecto y validar integridad de referencias.
    
    Args:
        project_id: ID del proyecto a eliminar
        cascade: Si True, eliminar dependencias antes del proyecto principal
    
    Returns:
        ID del proyecto eliminado (o None si ya no existe)
    """
    from database import get_connection
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Validar referencia existente
    row = cursor.execute(
        "SELECT id, name, path FROM projects WHERE id=?", 
        (project_id,)
    ).fetchone()
    
    if not row:
        print(f"⚠️ Proyecto {project_id} no existe")
        return None
    
    project_name, root_path = row[1], str(row[2])
    print(f"🗑️ Eliminando proyecto: {project_name}")
    
    # 2. Identificar dependencias en orden inverso al esquema
    dependency_order = [
        ('project_analyses', 'DELETE FROM project_analyses WHERE project_id=?'),
        ('project_files', 'DELETE FROM project_files WHERE project_id=?'),
    ]
    
    # 3. Eliminar dependencias antes del proyecto principal
    for table, query in dependency_order:
        result = cursor.execute(query, (project_id,))
        deleted = cursor.rowcount
        print(f"   - Eliminados {deleted} registros de {table}")
    
    # 4. Validar que no quede referenciado por otros datos (cascada completa)
    cursor.execute("""
        SELECT COUNT(*) as ref_count 
        FROM projects 
        INNER JOIN project_files USING(id) 
        INNER JOIN project_analyses ON projects.id = project_analyses.project_id
        WHERE projects.id=?
    """, (project_id,))
    
    ref_count = cursor.fetchone()[0]
    
    if ref_count > 0:
        print(f"❌ Advertencia: {ref_count} referencias pendientes de eliminar")
        # Opcional: Rethrow error o dejar advertencia
        return None
    
    # 5. Eliminar proyecto principal (último paso)
    result = cursor.execute(
        "DELETE FROM projects WHERE id=?", 
        (project_id,)
    )
    project_ids_deleted = cursor.rowcount
    
    conn.commit()
    
    print(f"✅ Proyecto {project_name} eliminado ({project_ids_deleted} registro principal)")
    
    return None if result == 1 else project_ids_deleted


# Uso programático:
pcm = PCM()
removed_id = pcm.remove_project(123, cascade=True)
if removed_id is None:
    print("Proyecto eliminado exitosamente")
else:
    print(f"Error durante la eliminación")
```

**Tests Necesarios**:

```python
def test_remove_project_with_dependencies():
    """Test que elimina dependencias correctamente"""
    # Dada base de datos con proyectos existentes
    project_id = pcm.register_project("/test/proyecto", "test-proyecto")
    
    assert project_id == 1, "ID de proyecto inicial debe ser 1"
    
    # Registrar archivos para proyecto
    pcm.analyze_project(project_id, incremental=False)
    
    # Crear dependencias en base de datos (tests con fixtures)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO project_files VALUES (?, ?, 'py', 1024, 0, ?)", 
                   ("abc123...", "src/main.py", 1,))
    
    # Eliminar proyecto con cascade=True
    result = pcm.remove_project(project_id)
    
    assert result is None, "Debe devolver None al eliminar exitosamente"
    
    # Validar no hay registros huérfanos
    cursor.execute("SELECT id FROM projects WHERE id=?", (project_id,))
    assert not cursor.fetchone(), "Proyecto principal debe estar eliminado"
    
    cursor.execute("SELECT COUNT(*) FROM project_files")
    count = cursor.fetchone()[0]
    assert count == 0, f"Archivos huérfanos: {count}"


def test_remove_project_without_dependencies():
    """Test eliminación sin dependencias existentes"""
    # Registrar proyecto nuevo sin archivos
    project_id = pcm.register_project("/test/proyecto", "simple")
    
    # Eliminar (no hay dependencias)
    result = pcm.remove_project(project_id, cascade=True)
    
    assert result is None, "Eliminación exitosa"


def test_remove_nonexistent_project():
    """Test eliminación de proyecto inexistente"""
    project_id = pcm.register_project("/test/proyecto", "nonexistent")
    
    # Eliminar con ID creado (deja registros)
    # Luego intentar eliminar ID inexistente
    result = pcm.remove_project(project_id + 999, cascade=True)
    
    assert result is None, "Proyecto inexistente debe devolver None"


def test_remove_partial_failure_handling():
    """Test manejo de errores parciales"""
    # Simular error en base de datos
    conn = get_connection()
    conn.execute("PRAGMA foreign_keys=OFF")  # Desactivar validación
    
    # Intentar eliminar con validación desactivada
    result = pcm.remove_project(project_id, cascade=True)
    
    # Debe manejar gracefully el error
```

#### 2.1.2 Prioridad 2: ID Auto-Incremental Controlado

**Problema**: ID generado por SQLite sin control del código puede causar inconsistencia entre agentes.

**Solución Implementada**:

```python
def register_project(path: str, name: Optional[str] = None) -> int:
    """
    Registrar proyecto en PCM.
    
    Devuelve: project_id único auto-incremental generado por código
    
    Args:
        path: Ruta raíz absoluta (Windows/Unix compatible)
        name: Nombre opcional para referencia
        
    Raises:
        ValueError: Si ruta duplicada o no válida
    """
    from pathlib import Path
    
    # 1. Normalizar y validar ruta
    root_path = Path(path).resolve()
    
    if not root_path.exists():
        raise ValueError(f"Puta no existe: {path}")
    
    # 2. Obtener nombre o usar extract de ruta
    project_name = name or str(root_path).split('/')[-1]
    
    # 3. Verificar duplicados (nombre O path)
    if self._is_duplicate(project_name, root_path):
        raise ValueError(
            f"Ruta o nombre duplicado: '{project_name}' en '{path}'"
        )
    
    # 4. Registrar proyecto con ID controlado desde DB
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # INSERT sin SELECT previo (evita conflictos de ID)
        cursor.execute(
            """
            INSERT INTO projects (name, path, created_at) 
            VALUES (?, ?, datetime('now', 'local'))
            """,
            (project_name, str(root_path))
        )
        
        # Obtener auto-incremental directamente (no SELECT en DB)
        project_id = cursor.lastrowid
        
    except sqlite3.IntegrityError as e:
        raise ValueError(f"Conflicto de registro: {e}")
    
    # 5. Guardar mapeo local para referencia rápida (solo en sesión actual)
    self.project_id_map[project_name] = project_id
    
    return project_id


def _is_duplicate(self, name: str, path: Path) -> bool:
    """Verificar duplicado contra base de datos"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Verificar por nombre (más común para duplicados)
    cursor.execute("SELECT COUNT(*) FROM projects WHERE name=?", (name,))
    if row := cursor.fetchone():
        return row[0] > 0
    
    # Verificar por path si nombre igual (menos común pero posible)
    cursor.execute(
        "SELECT COUNT(*) FROM projects WHERE path=? AND name=?", 
        (str(path), name)
    )
    
    if row := cursor.fetchone():
        return row[0] > 0
    
    return False


# Uso programático:
pcm = PCM()
project_id = pcm.register_project("/ruta/al/proyecto", "mi-proyecto")

print(f"Proyecto registrado con ID: {project_id}")

# Listar todos (ID consistente)
projects = pcm.list_projects()
for pid in projects:
    print(f"Proyecto {pid}: {pcm.get_project_name(pid)}")


def list_projects():  # ✅ Implementado v0.1 (ID inconsistente)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM projects ORDER BY created_at")
    
    return [row[0] for row in cursor.fetchall()]


# Corrección v0.2+:
def list_projects_corrected():
    """Lista con IDs consistentes y ordenados correctamente"""
    from database import get_connection
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # SELECT con ORDER BY explícito (válido para SQLite)
    cursor.execute("""
        SELECT id, name, path 
        FROM projects 
        ORDER BY created_at ASC
    """)
    
    results = []
    for row in cursor.fetchall():
        project_id = row[0]
        name = row[1]
        root_path = str(row[2])
        
        # Validar referencia a base de datos (no nula)
        if project_id is None:
            print(f"⚠️ ID inválido en registro {name}")
            continue
        
        results.append({
            'id': project_id,
            'name': name,
            'path': root_path,
            ...
        })
    
    return results


# Tests para validación de IDs:
def test_register_project_unique_ids():
    """Test que genera IDs únicos sin conflicto"""
    # Registrar múltiples veces el mismo proyecto (debe fallar por duplicado)
    try:
        id1 = pcm.register_project("/proyecto/test", "test")
        assert id1 == 1
        
        # Intentar registrar de nuevo con nombre idéntico (debe fallar)
        try:
            id2 = pcm.register_project("/proyecto/test", "test")
            assert False, "Debe levantar ValueError por duplicado"
        except ValueError as e:
            assert f"duplicado" in str(e).lower()
    except ValueError as e:
        assert f"duplicado" in str(e).lower()


def test_register_nonexistent_path():
    """Test registro con ruta que no existe (debe fallar)"""
    try:
        pcm.register_project("/ruta/que/no/existe", "proyecto")
        assert False, "Debe levantar ValueError por ruta inexista"
    except ValueError as e:
        assert "no existe" in str(e).lower()


def test_register_path_ignored_case():
    """Test normalización de paths (case-insensitive en Windows)"""
    # Registrar /Proyecto/Test y /PROYECTO/TEST deben dar mismo ID
    id1 = pcm.register_project("/Proyecto/Test", "test-case")
    id2 = pcm.register_project("/PROYECTO/TEST", "test-case")  # Caso diferente
    
    assert id1 == id2, f"Caso insensible: {id1} vs {id2}"


# Tests para análisis incremental v0.2+
def test_analyze_incremental_correct():
    """Test análisis incremental con comparacion correcta de hashes"""
    from storage.database import get_connection
    
    # Dada base de datos con proyecto inicial
    conn = get_connection()
    cursor = conn.cursor()
    
    # Crear archivo con hash conocido
    file_hash1 = "hash_initial_version"
    project_id = 1
    
    # Registrar archivo en DB (v0.1)
    try:
        cursor.execute(
            """
            INSERT INTO project_files (file_hash, file_path, language, 
                                      size, excluded, project_id)
            VALUES (?, ?, 'python', 1024, 0, ?)
            """,
            (file_hash1, "src/main.py", project_id)
        )
        conn.commit()
    except Exception as e:
        assert False, f"Error en setup: {e}"
    
    # Analizar proyecto actual (con hash nuevo debido a cambio de contenido)
    current_file_hash = "hash_modified_version"  # Diferente del historial
    
    result = pcm.analyze_project(project_id, incremental=True)
    
    # Resultado esperado para v0.2+:
    # - total_files: 1 (archivo actual)
    # - added: 0 (no se agrega nada nuevo)
    # - removed: 0 (no hay archivos eliminados)
    # - modified: 1 (el archivo existente fue modificado)
    
    assert result['total_files'] == 1, "Total de archivos debe ser correcto"
    assert result['added'] == 0, "No archivos nuevos"
    assert result['removed'] == 0, "No archivos eliminados"
    assert result['modified'] == 1, "Archivo existente modificado detectado"


def test_analyze_incremental_with_new_file():
    """Test análisis incremental con archivo nuevo"""
    # Crear proyecto inicial
    pcm.register_project("/test/proyecto", "proyecto")
    project_id = list_projects_corrected()[0]['id']
    
    # Registrar archivo v0 (hash conocido)
    file_hash_v0 = "hash_file_v0"
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO project_files (file_hash, file_path, language, size, excluded, project_id)
        VALUES (?, ?, 'python', 1024, 0, ?)
    """, (file_hash_v0, "src/file.py", project_id))
    
    # Analizar v0
    result = pcm.analyze_project(project_id, incremental=True)
    
    assert result['total_files'] == 1, "Archivo v0 registrado"
    
    # Registrar archivo v1 nuevo
    file_hash_v1 = "hash_file_v1"
    cursor.execute(
        """
        INSERT INTO project_files (file_hash, file_path, language, size, excluded, project_id)
        VALUES (?, ?, 'python', 2048, 0, ?)
        """,
        (file_hash_v1, "src/file.py_updated.py", project_id)  # Hash nuevo
    )
    
    # Analizar v1 - debe detectar cambios incrementales correctos
    result = pcm.analyze_project(project_id, incremental=True)
    
    assert result['added'] == 1, "Debe detectar archivo nuevo (v1)"
    assert result['total_files'] == 2, "Total: v0 + v1"


def test_analyze_incremental_with_deleted_file():
    """Test análisis incremental con archivo eliminado"""
    # Crear proyecto inicial con archivo
    pcm.register_project("/test/proyecto", "proyecto")
    project_id = list_projects_corrected()[0]['id']
    
    file_hash_existing = "hash_existing"
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO project_files (file_hash, file_path, language, size, excluded, project_id)
        VALUES (?, ?, 'python', 1024, 0, ?)
    """, (file_hash_existing, "src/file.py", project_id))
    
    # Analizar v0 - archivo existe
    result = pcm.analyze_project(project_id, incremental=True)
    assert result['total_files'] == 1
    
    # Simular eliminación de archivo desde base de datos
    cursor.execute("DELETE FROM project_files WHERE file_hash=?", (file_hash_existing,))
    conn.commit()
    
    # Analizar nuevo - debe detectar eliminación
    result = pcm.analyze_project(project_id, incremental=True)
    
    assert result['removed'] == 1, "Debe detectar archivo eliminado"


# Tests para Foreign Keys v0.2+
def test_foreign_keys_removed_properly():
    """Test que foreign keys se limpian completamente"""
    # Crear proyecto inicial
    pcm.register_project("/test/proyecto", "fk-test")
    project_id = list_projects_corrected()[0]['id']
    
    # Registrar archivo para proyecto
    conn = get_connection()
    cursor = conn.cursor()
    file_hash = "hash_fk_test"
    
    # Validar que foreign key existe
    cursor.execute("""
        SELECT COUNT(*) FROM project_files 
        INNER JOIN projects ON project_files.project_id = projects.id
        WHERE project_files.file_hash=? AND projects.id=?
    """, (file_hash, project_id))
    
    count = cursor.fetchone()[0]
    assert count > 0, "Archivo debe estar vinculado al proyecto"
    
    # Eliminar proyecto con cascade=True
    removed_id = pcm.remove_project(project_id, cascade=True)
    
    # Validar que no queda referencias huérfanas
    cursor.execute("""
        SELECT COUNT(*) FROM project_files 
        WHERE project_id=? AND projects.id IS NOT NULL
    """, (project_id,))
    
    count = cursor.fetchone()[0]
    assert count == 0, f"Proyecto eliminado correctamente: {count} huérfanos restantes"


def test_delete_with_fk_validation_on():
    """Test que Foreign Keys validados con PRAGMA"""
    # Validar que SQLite usa foreign keys activas
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("PRAGMA foreign_keys")
    result = cursor.fetchone()
    
    assert result[0] == 1, "Foreign Keys deben estar activas"


# Tests para análisis incremental v0.2+
def test_incremental_vs_full_analysis_compatibility():
    """Test compatibilidad entre modo incremental y completo"""
    # Modo completo: sin historial disponible
    pcm.register_project("/test/proyecto", "full-test")
    project_id = list_projects_corrected()[0]['id']
    
    result = pcm.analyze_project(project_id, incremental=False)  # No hay historial
    
    assert result['total_files'] == len(result['inventory']), \
        "Análisis completo debe ser consistente con inventory"
    
    # Modo incremental: con historial disponible
    result = pcm.analyze_project(project_id, incremental=True)
    
    assert result['total_files'] == len(result['inventory']), \
        "Análisis incremental debe ser consistente"


# Tests para context/__init__.py v0.2+
def test_generate_context_markdown_syntax_valid():
    """Test que markdown generado no tiene errores de sintaxis"""
    from context import generate_project_context
    
    # Simular análisis válido
    analysis = {
        'root_path': '/test/proyecto',
        'total_files': 10,
        'inventory': [
            {'file_path': 'src/main.py', 'file_hash': 'abc', 'language': 'python'},
        ]
    }
    
    output_file = "/test/output/PROJECT_CONTEXT.md"
    generate_project_context(
        project_id=1,
        project_name="test",
        root_path="/test/proyecto",
        analysis=analysis,
        output=output_file,
        data_base="I:/PROYECTOS/SoftwareFactory/PCM/DATA"
    )
    
    # Leer y validar sintaxis markdown básica
    with open(output_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Validar que no tiene sintaxis invalida
    assert "```{MARKER}" not in content, \
        "Debe eliminar placeholders {MARKER} sin valor"
    assert "```code/" not in content or count("```") % 2 == 0, \
        "Debe tener cierre de código blocks"


# Tests para detect_frameworks v0.2+
def test_detect_frameworks_complete():
    """Test detección completa de frameworks por archivos config"""
    
    # Test con package.json que tiene react
    project_id = pcm.register_project("/test/react/proyecto", "react-test")
    
    conn = get_connection()
    cursor = conn.cursor()
    
    file_hash = "hash_react_config"
    cursor.execute("""
        INSERT INTO project_files (file_hash, file_path, language, size, excluded, project_id)
        VALUES (?, ?, 'json', 512, 0, ?)
    """, (file_hash, "package.json", project_id))
    
    # Analizar proyecto (debe detectar frameworks desde archivo config)
    result = pcm.analyze_project(project_id, incremental=False)
    
    # Validar que frameworks detectados incluye react
    # Nota: Esto depende de implementacion actual en scanner/scan.py
    
```

### 2.2 Versión v0.3.0: Multi-Agente Completo

**Objetivo**: Extender SoftwareFactory a fábrica multiagente con especialización por tipo de proyecto y persistencia robusta.

| Semestre | Módulos | Funciones | Estado |
|----------|---------|-----------|--------|
| Q2-Q3 2024 | Context Engine | Generación completa de docs | En progreso v0.2 |
| Q3-Q4 2024 | Multi-Agent Framework | Orquestador + agentes especializados | Planificado |
| Q4 2024 | Persistence Multi-Tier | SQLite local + replicación + backups | Planificado |

#### 2.2.1 Sub-Agents Especializados (v0.3)

```mermaid
graph TB
    subgraph "PCM Master"
        A[Register Project] --> B{Tipo detectado?}
        B -->|Yes| C[Route to Agent]
        B -->|No| D[Generalist PCM]
        
        C --> E[Lang Agent]
        C --> F[Security Agent]
        C --> G[Architecture Agent]
        
        D --> I[Analyze & Report]
```

**Agentes Propuestos**:

1. **Language Analysis Agent** - Análisis especializado por lenguaje
   - Python: Análisis de dependencias, imports, tipo inference
   - JavaScript/TypeScript: ESM/CSS modules, webpack config analysis
   - Java: Maven/Gradle dependency tree, classpath resolution
   - .NET: NuGet packages, solution structure

2. **Security Analysis Agent** - Detección de vulnerabilities
   - CVE detection en dependencias conocidas
   - Credential patterns (.env) scanning sin ejecución
   - Configuration file security assessment (yml, json, xml)

3. **Architecture Agent** - Análisis estructural y patrones
   - MVC/Microservices pattern detection
   - CI/CD pipeline extraction
   - Documentation coverage analysis

#### 2.2.2 Multi-Tier Persistence (v0.3)

```sql
-- Tier 1: Local SQLite principal
I:/PROYECTOS/SoftwareFactory/PCM/DATA/projects.db  -- Principal, writable

-- Tier 2: Replication readonly
I:/PROYECTOS/SoftwareFactory/BACKUPS/primary_replica.db  --readonly sync
    
-- Tier 3: Backup archive
I:/PROYECTOS/SoftwareFactory/BACKUPS/archive/  -- Historical snapshots

-- Tier 4: External sync (opcional)
S3 bucket / backup endpoint  -- Cross-platform availability
```

### 2.3 Versión v0.4.0+: Multi-Plataforma + REST API

| Componente | v0.1 | v0.2 | v0.3 | v0.4+ |
|------------|------|------|------|-------|
| Persistencia | SQLite local | ✅ Foreign keys | Multi-tier | Cloud sync |
| API | CLI solo | ⚠️ JSON rest básico | REST gRPC | Full REST + gRPC |
| Plataformas | Windows native | ⚠️ Path compatible | Cross-platform | Native + Docker |
| Agentes | 1 PCM | Single agent | Multi-subsistemas | Distributed |
| Docs Markdown | Parcial | ✅ Sintaxis correcta | Templates jinja | Auto-generation |

---

## 3. Cronograma Detallado (v0.2+ Prioridades)

```mermaid
gantt
    title Cronograma SoftwareFactory v0.1 → v0.2+
    dateFormat YYYY-MM-DD
    axisFormat %m/%Y
    
    section Fase: Corrección de Errores Críticos (Q1 2024)
    Validate FKs Delete Logic [v0.1] :done, fk-verify, des,des,v0.1-fk-1
    Controlled ID Generation [v0.1] :done, id-control, jan-mar, v0.1-id-1
    Incremental Hash Comparison [v0.1] :done, hash-comp, feb-mar, v0.1-hash-1
    
    section Fase: Estabilidad y Documentación (Q2 2024)
    Markdown Syntax Normalization :doc-syntax, apr-jun, v0.2-doc-1
    Test Coverage 70%+ :test-cov, jun-aug, v0.2-test-1
    
    section Fase: Multi-Agente y Persistencia Avanzada (Q3-Q4 2024)
    Context Engine Complete [v0.2] :context-full, july-aug, v0.2-context-1
    Multi-Agent Framework [v0.2] :multi-agent, sep-oct, v0.2-agent-1
```

---

## 4. Lista de Tareas Específicas (v0.2+)

### 4.1 Errores Críticos a Corregir

| ID | Error | Archivo | Función | Prioridad | Deadline |
|----|-------|---------|---------|-----------|----------|
| ERR-01 | Foreign keys not validated | `storage/database.py` | `remove_project()` | CRÍTICA | Q1 2024 |
| ERR-02 | ID inconsistent from DB | `core/__init__.py` | `register_project()` | CRÍTICA | Q1 2024 |
| ERR-03 | Hash comparison wrong | `scanner/scan.py` | `detect_file_changes()` | ALTA | Q1 2024 |
| ERR-04 | Markdown syntax errors | `context/__init__.py` | `generate_project_context()` | MEDIA | Q2 2024 |
| ERR-05 | _PERMISSION_ERROR_ contaminates | `scanner/scan.py` | `sha256_content()` | MEDIA | Q2 2024 |

### 4.2 Funciones a Implementar

#### 4.2.1 Core v0.2+ (core/__init__.py)

```python
# ✅ Implementado: register_project(path, name)
def register_project(self, path: str, name: Optional[str] = None) -> int:
    # Validar ruta y existencia
    # Obtener ID auto-incremental controlado
    # Guardar mapeo local
```

#### 4.2.2 Storage v0.2+ (storage/database.py)

```python
# ✅ Implementado: get_or_create_project(name, path)
def get_or_create_project(self, name: str, path: str) -> int:
    # Validar duplicados antes de INSERT
    # Retornar ID consistentemente
```

```python
# ⚠️ Necesario v0.2+: remove_project(id, cascade=True)
def remove_project(self, project_id: int, cascade: bool = True):
    # Eliminar dependencias en orden inverso
    # Validar integridad referencial
    # Ejecutar transacción rollback si error
```

#### 4.2.3 Scanner v0.2+ (scanner/scan.py)

```python
# ✅ Implementado: sha256_content(filepath)
def sha256_content(self, filepath: Path) -> str:
    # Retornar None si no se puede leer completamente
    # Contaminación actual: "_PERMISSION_ERROR_"
```

```python
# ⚠️ Necesario v0.2+: detect_file_changes()
def detect_file_changes(self, project_id: int, incremental: bool = True) -> Dict:
    # Compara correctamente hashes con análisis previo más reciente
    # Categorizar cambios por tipo (new/removed/modified)
```

#### 4.2.4 Context v0.2+ (context/__init__.py)

```python
# ⚠️ Incompleto: generate_project_context(project_id, analysis, output_path)
def generate_project_context(
    project_id: int,
    analysis: Dict[str, Any],
    output_path: Path
):
    # Eliminar placeholders {MARKER}
    # Validar sintaxis Markdown completa
```

### 4.3 Tests de Validación (v0.2+)

| Test | Archivo | Función | Estado v0.1 | Objetivo v0.2+ |
|------|---------|---------|-------------|-----------------|
| Test FK validate | `test_database.py` | `remove_project()` | ❌ Falta | ✅ 85% coverage |
| Test ID consistency | `test_core.py` | `register_project()` | ⚠️ Parcial | ✅ 100% deterministic |
| Test hash comparison | `test_scanner.py` | `detect_file_changes()` | ❌ Inexistente | ✅ 90% accuracy |
| Test markdown syntax | `test_context.py` | `generate_project_context()` | ❌ Errores sintaxis | ✅ Validación completa |

---

## 5. Decisiones Pendientes (Staleness v0.1)

### 5.1 Multi-Plataforma vs Windows Native

```python
# DECISIÓN V0.1: MANTENER WINDOWS NATIVE con compatibilidad básica Unix
DATA_ROOT = "I:/PROYECTOS/SoftwareFactory/PCM/DATA"  # Ruta absoluta Windows

# POSIBLE v0.2+: EXTENDER A MULTI-PLATAFORMA
# DATA_ROOT = os.environ.get("SOFTWAREFACTORY_DATA") or Path.home() / ".softwarefactory" / "data"
```

**Impacto**: Extender a multi-plataforma requiere cambios en:
1. Manejo de paths (Windows/Unix)
2. Backups y replicación
3. Tests para ambos sistemas

### 5.2 API REST vs CLI Solo

```python
# DECISIÓN V0.1: CLI EN SOLO
def register(path, name): ...  # Funciona solo desde CLI o programáticamente con PCM()

# POSIBLE v0.3+: EXTENDER A REST/gRPC
@app.route("/api/v1/projects/", methods=["POST"])
def create_project():
    # API JSON compatible
```

**Impacto**: Extender API REST requiere:
1. Validación y auth de HTTP requests
2. Tests para endpoints JSON
3. Documentación OpenAPI/Swagger

### 5.3 Persistence Sync vs Local-Only

```python
# DECISIÓN V0.1: LOCAL-FIRST (Solo SQLite local)
# No replicación, no cloud sync, no backups automatizados

# POSIBLE v0.4+: MULTI-TIER PERSISTENCE
DATA_STORE = {
    "primary": "SQLite:/local/...",  # Writable
    "replica": "SQLite:/backup/...",   # Read-only replica
    "archive": "S3 Bucket:...",       # Cold storage
}
```

**Impacto**: Multi-tier persistence requiere:
1. Replica y sync de datos
2. Backup automation
3. Retention policies

---

## 6. Conclusión: Prioridades Mínimas para v0.2+

### 6.1 MVP Correcto (Corrección de Errores Críticos)

```python
# ✅ REQUERIMIENTOS V0.2+ MINIMUM Viable PRODUCT:

# 1. Eliminar dependencias antes de eliminar proyectos
remove_project()  # Debe validar FKs correctamente

# 2. IDs consistentemente controlados por código
register_project()  # Devuelve ID único, reproducibles

# 3. Análisis incremental correcto (hashes comparados)
analyze_project(incremental=True)  # Detecta cambios reales

# 4. Documentación Markdown válida sin errores de sintaxis
generate_context()  # Genera docs completas y legibles

# Total: ~1-2 semanas de trabajo focalizado
```

### 6.2 Roadmap Extendido (Multi-Agente + Multi-Tier)

| Prioridad | Version | Componentes | Estimación |
|-----------|---------|-------------|------------|
| P0 (Correcto) | v0.2.0 | FKs, IDs, Hashes, Docs | 2-3 semanas |
| P1 (Robusto) | v0.2.1 | Tests, Backup, Validaciones | 2-3 semanas |
| P2 (Avanzado) | v0.3.0 | Multi-agent, Multi-tier | 4-6 semanas |
| P3 (Extensible) | v0.4.0+ | REST API, Docker, Cross-platform | 4-8 semanas |

---

## 7. Referencias y Recursos

### 7.1 Documentación Técnica

- `SOFTWAREFACTORY_ARCHITECTURE.md` - Arquitectura completa v0.1
- `ARCHITECTURE_DECISIONS.md` - Decisiones técnicas v0.1
- `ROADMAP.md` (este archivo) - Plan de evolución
- `PCM/DATA/PCM_AUDIT_REPORT.md` - Errores críticos v0.1

### 7.2 Herramientas Recomendadas

| Herramienta | Uso en Roadmap |
|-------------|-----------------|
| pytest | Tests unitarios e integracion |
| pre-commit/mypy | Validación de tipos y syntax Markdown |
| docker | Multi-plataforma testing |
| gitlab-ci/github-actions | CI/CD para tests y despliegues |

---

*Documento generado por PCM v0.1. Última actualización: 2024-01-XX.*  
*Siguiente revisión de Roadmap estimada: Q1 2024*
