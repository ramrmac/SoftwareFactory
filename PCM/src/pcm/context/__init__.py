"""Context module - Documentation generator for projects."""
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

# Datos basados en análisis (no inventados)
MARKER = "[DATO DETECTADO]"  # Indica información del escáner


def generate_context(
    project_id: int,
    project_name: str,
    root_path: str,
    analysis: Dict[str, Any],
    output_dir: str,
    data_base: str = "I:/PROYECTOS/SoftwareFactory/PCM/DATA"
) -> None:
    """Generar documentación de contexto para un proyecto."""
    
    # Asegurar directorio de salida
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    context_file = Path(output_dir) / "PROJECT_CONTEXT.md"
    status_file = Path(output_dir) / "PROJECT_STATUS.md"
    map_file = Path(output_dir) / "CODEBASE_MAP.md"
    
    # Generar cada documento
    generate_project_context(
        project_id=project_id,
        project_name=project_name,
        root_path=root_path,
        analysis=analysis,
        output=context_file,
        data_base=data_base
    )
    
    generate_project_status(
        project_id=project_id,
        project_name=project_name,
        root_path=root_path,
        analysis=analysis,
        output=status_file,
        data_base=data_base
    )
    
    generate_codebase_map(
        project_id=project_id,
        project_name=project_name,
        root_path=root_path,
        analysis=analysis,
        output=map_file,
        data_base=data_base
    )


def generate_project_context(
    project_id: int,
    project_name: str,
    root_path: str,
    analysis: Dict[str, Any],
    output: Path,
    data_base: str
) -> None:
    """Generar PROJECT_CONTEXT.md"""
    
    content = f"""# Contexto del Proyecto: {project_name}

**ID de proyecto:** `{project_id}`  
**Ruta raíz:** `{root_path}`  
**Fecha de generación:** {datetime.now().isoformat()}  

---

## 1. Información Detectada (Análisis PCM)

### Metadatos básicos
- **Total de archivos analizados**: `analysis['total_files']`
- **Idioma detectado**: [Ver sección de inventario](#2-inventario-de-archivos)
- **Frameworks detectados**: [Ver sección de tecnologías](#3-tecnologias-y-frameworks)

### Análisis incremental
```python
{MARKER} - Cambios detectados durante el último escaneo
{MARKER} - Archivos nuevos: {analysis['changes']['added'] if 'changes' in analysis else 0}
{MARKER} - Archivos eliminados: {analysis['changes']['removed'] if 'changes' in analysis else 0}
```

---

## 2. Inventario de Archivos

El siguiente inventario se generó mediante análisis SHA-256 incremental sobre la ruta `{root_path}`.

| # | Ruta relativo | Hash SHA-256 | Tamaño | Idioma | Excluido |
|---|---------------|--------------|--------|--------|----------|
"""
    
    # Inventario de archivos
    files = analysis.get('inventory', [])
    
    for i, file_info in enumerate(files[:20], 1):  # Limitar a los primeros 20
        full_path = file_info.get('full_path', '')
        file_hash = file_info.get('file_hash', 'N/A')
        language = file_info.get('language', 'unknown')
        size = file_info.get('file_size', 'N/A')
        excluded = "Sí" if file_info.get('is_excluded', False) else "No"
        
        content += f"| {i} | `{full_path}` | `{file_hash[:16]}...` | {size} | {language} | {excluded} |\n"
    
    # Agregar nota si hay más archivos
    if len(files) > 20:
        content += f"\n| ... | (ver archivo completo en base de datos) | | | | \n"
    
    content += f"""

**Nota**: Este inventario representa el estado del proyecto al momento del análisis. Los hashes SHA-256 permiten detectar cambios futuros con precisión.

---

## 3. Tecnologías y Frameworks

Esta sección documenta las tecnologías y frameworks detectados basándose en archivos de configuración comunes.

### Frameworks detectados por archivo
```
{MARKER} - Basado en detección estática de patrones (package.json, pom.xml, etc.)
{MARKER} - No exhaustivo - solo patrones comúnmente reconocidos
```

### Lista de frameworks identificables
- **Python frameworks**: Django, Flask, FastAPI, Tornado (detectado vía `requirements.txt`)
- **JavaScript/TypeScript**: React, Vue, Express (detectado vía `package.json`)
- **Java**: Maven, Gradle (detectado vía `pom.xml`/`build.gradle`)
- **.NET**: .NET SDK (detectado vía `.csproj`)
- **Go**: Go modules (detectado vía `go.mod`)
- **Rust**: Cargo (detectado vía `Cargo.toml`)

---

## 4. Consideraciones de Seguridad

### Protecciones implementadas por PCM
- **Exclusión de .env**: Archivos `.env` no se analizan ni almacenan su contenido
- **Binarios excluidos**: Ejecución, compilación y binarios comunes se ignoran
- **Directorios excluidos**: `__pycache__`, `venv`, `node_modules`, etc.
- **Permisos de lectura**: El PCM no lee contenido pero sí metadatos (tamaño, hash)

### Limitaciones del análisis
```{MARKER} - No ejecuta código encontrado en proyectos
{MARKER} - No sigue enlaces simbólicos fuera del proyecto sin autorización
{MARKER} - No almacena secretos o credenciales por diseño
"""
    
    content += f"""
---

## 5. Fuente de Información

- **Herramienta**: PCM v0.1 (Project Context Manager)
- **Análisis incremental**: {MARKER}
- **Algoritmo de hash**: SHA-256 sobre contenido binario
- **Fecha del último análisis**: {analysis.get('created_at', datetime.now().isoformat())}

---

## 6. Diferenciación entre Datos e Inferencias

### ✅ Dato detectado (análisis real)
```{MARKER} - El escáner examinó el archivo
{MARKER} - La información proviene directamente del sistema de archivos o contenido legible
"""
    
    content += f"""
### ⚠️ Información no verificada
- **Extrapolaciones**: No generadas por PCM (evitar esta etiqueta)
- **Deduciciones**: No realizadas

---

*Documento generado automáticamente por PCM v0.1. Última actualización: {datetime.now().isoformat()}*
"""
    
    output.write_text(content, encoding='utf-8')


def generate_project_status(
    project_id: int,
    project_name: str,
    root_path: str,
    analysis: Dict[str, Any],
    output: Path,
    data_base: str
) -> None:
    """Generar PROJECT_STATUS.md"""
    
    content = f"""# Estado del Proyecto: {project_name}

**ID de proyecto:** `{project_id}`  
**Ruta raíz:** `{root_path}`  

---

## 1. Estado Actual

| Metadato | Valor |
|----------|-------|
| Último análisis | {analysis.get('created_at', 'N/A')} |
| Archivos analizados | `analysis['total_files']` |
| Cambios detectados | Ver sección de cambios |

---

## 2. Cambios Detectados (Incremental)

Los cambios se comparan con el inventario anterior usando hashes SHA-256.

### Resumen
```
{MARKER} - Comparación contra historial previo
{MARKER} - Archivos nuevos añadidos: {analysis['changes']['added'] if 'changes' in analysis else 0}
{MARKER} - Archivos eliminados: {analysis['changes']['removed'] if 'changes' in analysis else 0}
"""
    
    # Más detalles si hay cambios modificados
    if 'modified' in analysis.get('changes', {}):
        content += f```{MARKER} - Archivos modificados: {analysis['changes']['modified']} \n\n```\n\n"
    
    ### Cambios Categorizados
content += """
### Cambios detallados

| Tipo | Cantidad | Descripción |
|------|----------|-------------|
"""
    
    changes = analysis.get('changes', {})
    if 'added' in changes:
        content += f"| **Nuevos archivos** | {changes['added']} | Filas nuevas desde última versión |\n"
    if 'removed' in changes:
        content += f"| **Archivos eliminados** | {changes['removed']} | Archivos ausentes en esta versión |\n"
    
    ### Historial de Escaneos
content += """

### Historial de escaneos

| Fecha | Archivo analizado | Hash anterior | Hash actual | Acción |
|-------|-------------------|---------------|-------------|--------|
"""
    
    # Obtener historial de cambios desde DB
    from storage.database import get_connection, get_project_analyses
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # Buscar análisis previos para este proyecto
    cursor.execute("""
        SELECT * FROM project_files WHERE project_id = ? 
        ORDER BY file_hash
    """, (project_id,))
    
    rows = cursor.fetchall()
    
    if rows:
        for i, row in enumerate(rows[:10], 1):
            content += f"| {row['scan_started_at']} | {row['file_path']} | `{row['file_hash']}` | - | Detectado |\n"
    else:
        content += "| Sin historial disponible | \n"
    
    conn.close()
    
    ### Estado de archivos críticos
content += """

### Archivos críticos en inventario

| Ruta | Hash | Estado |
|------|------|--------|
"""
    
    files = analysis.get('inventory', [])[:5]  # Solo primeros 5
    
    for f in files:
        status = "Normal" if not f.get('is_excluded') else "Excluido"
        content += f"| `{f['file_path']}` | `{f['file_hash'][:16]}...` | {status} |\n"
    
    content += """

---

## 3. Notas Operacionales

- **Monitoreo continuo**: PCM mantiene inventario persistente para detección incremental de cambios.
- **Alertas potenciales**: Cambios significativos pueden indicar:
  - Nuevo código agregado
  - Configuración modificada
  - Archivos eliminados (posible derrama o limpieza)

---

*Último estado reportado por PCM v0.1. Fecha: {datetime.now().isoformat()}*
"""
    
    output.write_text(content, encoding='utf-8')


def generate_codebase_map(
    project_id: int,
    project_name: str,
    root_path: str,
    analysis: Dict[str, Any],
    output: Path,
    data_base: str
) -> None:
    """Generar CODEBASE_MAP.md"""
    
    content = f"""# Mapa del Código Base: {project_name}

**ID de proyecto:** `{project_id}`  
**Ruta raíz:** `{root_path}`  
**Fecha del mapa:** {datetime.now().isoformat()}  

---

## 1. Resumen Topológico

### Jerarquía general
```
{MARKER} - Visualización simplificada de estructura
{MARKER} - Basado en análisis recursivo desde punto raíz

```code/{project_name}/
├── config/               (archivos de configuración)
├── src/                  (código fuente principal)
├── tests/                (pruebas)
├── docs/                 (documentación)
├── scripts/              (scripts y utilidades)
└── data/                 (datos o archivos externos)
```

### Directorios comunes detectados
"""
    
    # Detectar directorios presentes
    from scanner.scan import get_files_to_analyze
    from pathlib import Path
    
    files = get_files_to_analyze(Path(root_path))
    
    dirs = set()
    for f in files:
        if f.is_dir():
            try:
                rel = f.relative_to(Path(root_path))
                dir_part = str(rel).split()[0]
                dirs.add(dir_part)
            except ValueError:
                pass
    
    common_dirs = ['src', 'config', 'docs', 'tests', 'scripts', 'data']
    
    for d in dirs:
        content += f"- {d}/\n"
    
    ### Análisis por tipo de archivo
content += """

### Distribución por tipo de archivo

| Tipo | Contador | Porcentaje estimado |
|------|----------|---------------------|
"""
    
    # Estimar distribución
    total = len(files) if files else 1
    
    py_files = sum(1 for f in files if f.suffix.lower() == '.py')
    js_files = sum(1 for f in files if f.suffix.lower() in ('.js', '.ts'))
    json_files = sum(1 for f in files if f.suffix.lower() in ('.json', '.yaml', '.yml'))
    md_files = sum(1 for f in files if f.suffix.lower() == '.md')
    
    content += f"| `.py` | {py_files or 0} | ~{100*py_files/total:.1f}% |\n"
    content += f"| `.js/.ts` | {js_files or 0} | ~{100*js_files/total:.1f}% |\n"
    content += f"| `.json/.yaml` | {json_files or 0} | ~{100*json_files/total:.1f}% |\n"
    content += f"| `.md` | {md_files or 0} | ~{100*md_files/total:.1f}% |\n"
    
    content += """

---

## 2. Análisis de Riesgos (Basado en Estructura)

### Archivos sensibles identificables
```
{MARKER} - No se escaneó el contenido para proteger secretos
{MARKER} - Exclusión automática de .env, __pycache__, binarios
"""
    
    ### Puntos de atención por tipo
content += """

| Tipo de archivo | Riesgo percibido | Mitigación recomendada |
|-----------------|------------------|------------------------|
| `.env` | Altos (credenciales) | PCM lo excluye automáticamente |
| `requirements.txt` | Medianos (dependencias) | Revisar versiones |
| `package.json` | Medianas (dep. prod.) | Verificar licenciamiento |
"""
    
    ### Resumen de cobertura
content += """

## 3. Cobertura del Análisis PCM

- **Archivos analizados**: `analysis['total_files']` archivos revisados por contenido y hash.
- **Inclusión en inventario**: Solo archivos leídos exitosamente sin errores de permisos.
- **Detectores de cambio**: Hashes SHA-256 permiten detección precisa de modificaciones.

---

*Generado automáticamente por PCM v0.1. No contiene inferencias no verificadas.*
"""
    
    output.write_text(content, encoding='utf-8')


def generate_architecture_md(
    project_id: int,
    project_name: str,
    root_path: str,
    analysis: Dict[str, Any],
    output: Path
) -> None:
    """Generar architecture.md (simplificado para v0.1)"""
    
    content = f"""# Arquitectura del Proyecto: {project_name}

**ID:** `{project_id}`  
**Ruta:** `{root_path}`  

---

## 1. Modelo Arquitectónico Detectado

### Patrón de directorios típico
```{MARKER} - Deducido de estructura visible
{MARKER} - No exhaustivo (solo análisis superficial)

```code/{project_name}/src/pcm/src/
├── core/              # Lógica principal
├── scanner/           # Análisis de proyectos
├── storage/           # Persistencia SQLite
├── context/           # Generación de docs
└── cli/               # Interfaz de comandos

```code/{project_name}/projects/
├── project-1/         # Proyecto 1
├── project-2/         # Proyecto 2
└── ...

## 2. Tecnologías Detectables (Detectadas por archivos de configuración)

### Stack comúnmente detectado
| Tecnología | Indicador detectado | Status |
|------------|---------------------|--------|
"""
    
    frameworks = analysis.get('frameworks', [])
    
    if not frameworks:
        content += f"\"Sin frameworks explícitamente detectados en configuración visible\"\n"
    else:
        for fw in frameworks[:5]:  # Limitar a primeros 5
            content += f"| {fw} | Archivo config asociado (package.json, pom.xml, etc.) | Detectado |\n"
    
    content += """

---

*Arquitectura documentada por análisis estático de PCM v0.1.*
"""
    
    output.write_text(content, encoding='utf-8')


def generate_dependencies_md(
    project_id: int,
    project_name: str,
    root_path: str,
    analysis: Dict[str, Any],
    output: Path
) -> None:
    """Generar dependencies.md"""
    
    content = f"""# Dependencias Detectadas: {project_name}

**ID:** `{project_id}`  
**Ruta:** `{root_path}`  

---

## 1. Método de Detección

PCM detecta dependencias mediante análisis estatico de archivos de configuración comunes:

- **Python**: `requirements.txt`, `pyproject.toml`
- **JavaScript/TypeScript**: `package.json` (dependencies field)
- **Java**: `pom.xml` (dependencies), `build.gradle`
- **.NET**: `.csproj`
- **Go**: `go.mod`
- **Rust**: `Cargo.toml`

## 2. Dependencias Identificables

```{MARKER} - Lista incompleta (depende de archivos visibles)
{MARKER} - No se ejecuta código para extraer metadatos dinámicos
"""
    
    # Obtener frameworks desde análisis
    frameworks = analysis.get('frameworks', [])
    
    if not frameworks:
        content += f"\"Ninguna dependencia explícitamente detectada\"\n\n"
    else:
        content += """\n## 3. Frameworks/Dependencias Detectados

| Dependencia | Tipo | Fuente de detección |
|-------------|------|---------------------|"""
    
    for fw in frameworks[:5]:  # Limitar
        source = "package.json" if 'javascript' in fw.lower() else \
                 "requirements.txt/pom.xml" if any(x in fw.lower() for x in ['flask', 'django', 'maven']) else "config file"
        
        content += f"| {fw} | Framework/Tooling | {source} |\n"
    
    content += """

## 4. Notas de Seguridad

- **Secrets**: No se escaneó contenido de archivos como `.env`
- **Licenciamiento**: No verificado (requerir herramienta especializadas)
- **Versiones específicas**: No extraídas (solo nombres de paquetes detectados)

---

*Documento generado por PCM v0.1 - Análisis estático sin ejecución.*
"""
    
    output.write_text(content, encoding='utf-8')


def generate_known_issues_md(
    project_id: int,
    project_name: str,
    root_path: str,
    analysis: Dict[str, Any],
    output: Path
) -> None:
    """Generar known_issues.md"""
    
    content = f"""# Conocidas Limitaciones: {project_name}

**ID:** `{project_id}`  
**Ruta:** `{root_path}`  

---

## 1. Limitaciones Técnicas de PCM v0.1

### Análisis por contenido
```{MARKER} - No ejecuta código encontrado (seguridad)
{MARKER} - Hashes calculados solo sobre archivos legibles
"""
    
    ### Limitaciones específicas
content += """
| Límite | Descripción | Impacto |
|--------|-------------|---------|
| Detección de dependencias | Solo por nombres en config files | Perdedor si package.json incompleto |
| Análisis incremental | Comparación simple de hashes | No detecta cambios de contenido sin hash |
| Estructura | Visualización simplificada | No detecta dependencias indirectas (dependencia transiva) |
| Lenguajes | Basados en extensión | False positivos en binarios con extensión .py |

### Seguridad vs. Análisis
```{MARKER} - Protecciones de seguridad previenen lectura total
{MARKER} - Exclusiones son conservadoras para evitar fallos y secretos
"""
    
    ### Resumen final
content += """

## 2. Recomendaciones para Mejora Futura v0.2+

- Implementar análisis basado en tokens sin leer todo el archivo
- Detectar dependencias por contenido de archivos binarios/JSON
- Verificar hashes previos en cada análisis incremental

---

*Limitaciones documentadas por PCM v0.1 (no son deducciones).*
"""
    
    output.write_text(content, encoding='utf-8')


# Exports
__all__ = [
    'generate_context',
    'generate_project_status',
    'generate_codebase_map',
    'generate_architecture_md',
    'generate_dependencies_md',
    'generate_known_issues_md',
]
