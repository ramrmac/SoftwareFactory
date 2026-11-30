"""Context Manager - v0.2 Core: Generación de contextos por tarea."""

import sys
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Set
from datetime import datetime, timedelta
import hashlib
import json
import re
import os

# ✅ CORRECCIÓN: Ruta Windows funcional
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from storage.database import (
    get_or_create_project,
    list_projects,
    get_project,
    remove_project,
    create_task_context,
    get_task_context,
    list_task_contexts,
)


# Patrones de exclusión para archivos binarios/temperarios
EXCLUDE_PATTERNS = [
    '*.pyc', '*.pyo', '*.class', '*.so', '*.dll',
    '*.exe', '*.bat', '*.cmd', 'Thumbs.db',
    '.DS_Store', 'desktop.ini', '.gitignore',
    '.env', '*.log', '*.tmp', '*.temp', '*.bak'
]

# Categorías de archivos por tipo
FILE_CATEGORIES = {
    'python': [r'.*\.py$', r'mypy\.ini$', r'setup\.py$'],
    'javascript': [r'.*\.js$', r'test\..*\.js$', r'jest\.config\.js$'],
    'typescript': [r'.*\.ts$', r'test\..*\.ts$', r'tsconfig\.json$'],
    'java': [r'.*\.java$', r'.gradle/', r'pom\.xml$', r'build\.gradle'],
    'c++': [r'.*\.cpp$', r'.*\.hpp$', r'.*\.cc$'],
    'go': [r'.*\.go$', r'go\.mod$', r'.github/'],
    'rust': [r'.*\.rs$', r'Cargo\.toml$', r'build\.rs$'],
    'config': [r'.*\.json$', r'.*\.yaml$', r'.*\.yml$', r'.*\.ini$', r'.*\.toml$'],
}


def tokenize_text(text: str, min_length: int = 3) -> List[str]:
    """Tokenizar texto en palabras clave relevantes."""
    tokens = re.findall(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', text.lower())
    return [t for t in tokens if len(t) >= min_length]


def is_relevant_to_task(content: str, keywords: Set[str]) -> bool:
    """Verificar si contenido es relevante para tarea basada en palabras clave."""
    content_tokens = tokenize_text(content)
    return any(kw.lower() in ' '.join(content_tokens).lower() for kw in keywords)


def estimate_tokens(text: str) -> int:
    """Estimar número de tokens usando regla empírica simple."""
    # Regla aproximada: 1 token ≈ 4 caracteres en Python/JS/TS
    return max(1, len(text) // 4)


def calculate_sha256(filepath: Path) -> str:
    """Calcular SHA-256 hash de contenido de archivo."""
    try:
        with open(filepath, 'rb') as f:
            content = f.read()
        return hashlib.sha256(content).hexdigest()
    except (IOError, PermissionError):
        return None


def extract_function_signatures(root_path: Path, filepaths: List[str]) -> Dict[str, List[str]]:
    """Extraer nombres de funciones/clases importantes por archivo."""
    signatures = {}
    
    for fp in filepaths:
        filepath = root_path / fp
        if not filepath.exists():
            continue
        
        content = None
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
        except (IOError, UnicodeDecodeError):
            continue
        
        # Búsqueda simple de nombres públicos (evitar private si posible)
        pattern_public = r'(def|class)\s+(\w+)(?:\s*[:=]\s*(?:\[.*?\])?)?'
        matches = re.findall(pattern_public, content)
        
        if matches:
            file_key = str(fp).lower()
            sigs = [m[0] for m in matches if len(m) > 1 and '_' not in m[1].startswith('_')]
            signatures[file_key] = sigs
    
    return signatures


def detect_documentation_files(root_path: Path, all_files: Set[str]) -> List[str]:
    """Detectar archivos de documentación."""
    doc_patterns = [r'README\.(md|txt)$', r'doc/', r'docs/', r'.*\.md$', r'#.*#']
    
    return sorted(all_files & set(re.findall(r'\b.*\b', ' '.join(doc_patterns), re.IGNORECASE)))


def build_full_content(project_path: Path, filepaths: List[str], keywords: Set[str]) -> str:
    """Generar contenido completo para archivo incluyendo documentación."""
    content_parts = []
    
    for fp in filepaths:
        filepath = project_path / fp
        if not filepath.exists():
            continue
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extraer docstrings o comentarios iniciales
            lines = content.split('\n')
            docstring_start = None
            for i, line in enumerate(lines):
                if ('"""' in line or "'''" in line) and i < 10:
                    docstring_start = i + 1
                    break
            
            # Limitar líneas para control de tokens
            end_line = min(docstring_start + 50 if docstring_start else len(lines), 200)
            snippet = '\n'.join(lines[:end_line])
            
            content_parts.append(snippet)
        except (IOError, UnicodeDecodeError):
            continue
    
    return '\n\n---\n\n'.join(content_parts)


def generate_task_context(
    project_id: int,
    task_description: str,
    priority: int = 1,
    include_changes_history: bool = False,
    max_tokens: int = 2000,
) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Generar contexto relevante para una tarea específica.
    
    Args:
        project_id: ID del proyecto
        task_description: Descripción de la tarea
        priority: Prioridad (1-5)
        include_changes_history: Incluir historial de cambios recientes
        max_tokens: Límite máximo de tokens en el contexto
    
    Returns:
        Tuple(contexto, file_references):
            - Dict completo con contenido Markdown y metadatos
            - Lista de dicts con referencias a archivos originales
    """
    p = get_project(project_id)
    if not p:
        return None, []
    
    root_path = Path(p['path'])
    project_name = p['name']
    
    # Extraer palabras clave relevantes
    task_tokens = tokenize_text(task_description)
    keywords = set(tk for tk in task_tokens if len(tk) > 3)
    
    # Escanear proyecto para encontrar archivos potenciales
    all_files = {}
    try:
        for root, dirs, files in os.walk(root_path):
            # Filtrar exclusiones
            dirs[:] = [d for d in dirs if not d.startswith('.') and not any(d in EXCLUDE_PATTERNS for p in EXCLUDE_PATTERNS)]
            
            for f in files:
                full_path = Path(root) / f
                rel_path = str(full_path.relative_to(root_path))
                
                # Detectar categoría de archivo
                for cat, patterns in FILE_CATEGORIES.items():
                    if any(re.match(p, rel_path) for p in patterns):
                        all_files[rel_path] = {'language': cat, 'patterns': patterns}
                        break
                
                # Solo archivos no excluidos
                is_excluded = False
                for pattern in EXCLUDE_PATTERNS:
                    if re.match(pattern, f):
                        is_excluded = True
                        break
                
                if not is_excluded and rel_path not in all_files.values():
                    # Archivo potencialmente relevante
                    all_files[rel_path] = {'language': 'unknown', 'patterns': []}
    except Exception:
        pass
    
    if not all_files or len(all_files) < 1:
        return None, []
    
    # Identificar archivos relevantes por categoría
    relevant_by_cat = {}
    for fp, info in all_files.items():
        cat = info.get('language', 'unknown')
        if cat not in ['unknown']:
            key = f"{cat.upper()}"
            if key not in relevant_by_cat:
                relevant_by_cat[key] = []
            relevant_by_cat[key].append(fp)
    
    # Prioritizar categorías según naturaleza de tarea
    category_priorities = {
        'CODE': 5,      # Código principal
        'CONFIG': 4,    # Configuración
        'TEST': 3,      # Pruebas
        'CI_CD': 3,     # CI/CD
        'DOC': 2,       # Documentación
        'OTHER': 1,     # Otros
    }
    
    # Priorizar archivos por categoría
    prioritized_files = []
    for cat in ['CODE', 'TEST', 'CI_CD', 'CONFIG', 'DOC']:
        if cat in relevant_by_cat:
            prioritized_files.extend(relevant_by_cat[cat])
    
    # Añadir otros archivos si queda margen de tokens
    if len(prioritized_files) < max_tokens // 15:
        for fp, info in all_files.items():
            if fp not in prioritized_files and 'CODE' not in str(info):
                prioritized_files.append(fp)
    
    # Construir contenido del contexto
    content_parts = []
    file_references = []
    token_count = 0
    
    # Encabezado y resumen
    summary_lines = [
        f"# Contexto para Tarea: {task_description}",
        "",
        f"## Proyecto: {project_name}",
        "Este paquete de contexto contiene los elementos relevantes identificados para cumplir con la tarea descrita.",
        "",
        "---",
        "",
    ]
    summary_content = '\n'.join(summary_lines)
    content_parts.append(summary_content)
    
    for idx, fp in enumerate(prioritized_files[:max_tokens // 15]):
        filepath = root_path / fp
        
        if not filepath.exists():
            continue
        
        # Calcular hash del archivo
        file_hash = calculate_sha256(filepath)
        
        # Extraer información relevante (funciones públicas, docstrings)
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            rel_path = str(fp).lower()
            
            # Contar tokens iniciales
            est_tokens = estimate_tokens(content)
            token_usage = token_count + est_tokens
            
            if token_usage > max_tokens:
                break
            
            # Extraer funciones públicas (nombre sin underscore inicial)
            public_funcs = []
            for match in re.finditer(r'(def|class)\s+(\w+)(?:\s*[:=]\s*(?:\[.*?\])?)?', content):
                func_name = match.group(2)
                if '_' not in func_name:
                    public_funcs.append(func_name)
            
            # Construir sección de archivo
            file_section = [
                f"## Archivo {idx + 1}: {fp}",
                "---",
                f"**Tipo:** {info.get('language', 'unknown')}",
                f"**Hash (SHA-256):** `{file_hash[:16]}...`",
                "",
            ]
            
            # Agregar funciones públicas encontradas
            if public_funcs:
                file_section.extend([
                    "**Funciones/Clases Públicas:** " + ', '.join(public_funcs[:10]),
                    "",
                ])
            
            # Contenido relevante del archivo (limitar líneas)
            lines = content.split('\n')
            end_idx = min(200, len(lines))
            snippet = '\n'.join(lines[:end_idx])
            
            file_section.extend([f"**Contenido:**\n```", snippet + "```\n"])
            
            content_parts.append('\n'.join(file_section))
            
            # Referencia al archivo original
            file_references.append({
                'file_path': fp,
                'full_path': str(filepath),
                'hash': file_hash,
                'language': info.get('language', 'unknown'),
                'lines_start': 1,
                'lines_end': end_idx,
                'relevance_score': min(0.95, est_tokens / max(1, max_tokens // 15)),
            })
            
            token_count += est_tokens
            
        except (IOError, UnicodeDecodeError):
            continue
    
    # Agregar sección de referencias si hay archivos
    if file_references:
        content_parts.extend([
            "---",
            "",
            f"## Referencia Original ({len(file_references)} archivos)",
            "Los siguientes elementos han sido seleccionados para estar relacionados con la tarea:\n\n",
        ])
        
        for ref in file_references[:10]:
            ref_section = [
                f"- **{ref['file_path']}**\n"
                f"  - Hash: `{ref['hash'][:16]}...`\n"
                f"  - Lenguaje: {ref['language']}\n",
            ]
            content_parts.append('\n'.join(ref_section))
        
        content_parts.extend([f"*(Total tokens estimado: ~{token_count})`"] + [
            "---",
            "",
            "Fin del contexto.",
        ])
    
    # Generar contenido final
    context_content = '\n'.join(content_parts)
    
    # Guardar contexto en DB
    try:
        context_id = create_task_context(
            project_id=project_id,
            task_description=task_description,
            priority=priority,
            content=context_content,
            file_references=file_references
        )
        
        # Verificar límites de tokens en contenido guardado
        saved_tokens = estimate_tokens(context_content)
        if saved_tokens > max_tokens:
            context_content = context_content[:max(2000 * 4, len(content_content) - 500)]
    except Exception:
        content_id = None
    
    # Agregar historial de cambios si se incluye
    if include_changes_history and 'file_changes' in globals():
        changes_info = get_file_changes(project_id, keywords)
        if changes_info:
            content_parts.extend([
                "---",
                "",
                f"## Cambios Recientes ({len(changes_info)} cambios)",
                ""
            ])
            
            for change in changes_info[:5]:
                change_section = [
                    f"- **{change['file_path']}**\n"
                    f"  - Acción: {change['action'].upper()}\n"
                    f"  - Hash anterior: `{change.get('hash_old') or 'N/A'}`\n"
                    f"  - Hash nuevo: `{change.get('hash_new') or 'N/A'}`",
                ]
                content_parts.append('\n'.join(change_section))
        
            context_content = '\n'.join(content_parts)
    
    return {
        'id': context_id,
        'project_id': project_id,
        'project_name': project_name,
        'task_description': task_description,
        'priority': priority,
        'content': context_content,
        'token_count': estimate_tokens(context_content),
    }, file_references


def search_contexts(
    project_id: int,
    query: str,
    limit: int = 10,
) -> List[Dict[str, Any]]:
    """
    Buscar contextos relevantes por descripción de tarea.
    
    Args:
        project_id: ID del proyecto
        query: Texto de búsqueda
        limit: Número máximo de resultados
    
    Returns:
        Lista de contextos ordenados por relevancia
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT c.id, c.project_id, c.task_description, c.content, c.priority, 
               COUNT(cf.id) as file_count, COALESCE(AVG(cf.relevance_score), 0) as avg_relevance
        FROM contexts c
        LEFT JOIN context_files cf ON c.id = cf.context_id
        WHERE c.project_id = ? AND (c.task_description LIKE ? OR c.content LIKE ?)
        ORDER BY CASE WHEN avg_relevance IS NOT NULL THEN avg_relevance ELSE 0 END DESC, 
               created_at DESC
        LIMIT ?
    """, (project_id, f'%{query}%', f'%{query}%', limit))
    
    results = cursor.fetchall()
    conn.close()
    
    contexts = []
    for row in results:
        context = {
            'id': row[0],
            'project_id': row[1],
            'task_description': row[2],
            'priority': row[3] if len(row) > 3 else 1,
            'content_preview': row[4][:500] + "..." if len(row) > 4 else "",
            'file_count': row[5] if len(row) > 5 else 0,
            'avg_relevance': row[6] if len(row) > 6 else 0.0
        }
        contexts.append(context)
    
    return contexts


def get_context_with_references(
    context_id: int,
) -> Optional[Dict[str, Any]]:
    """Obtener contexto completo con referencias a archivos."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Obtener contexto base
    cursor.execute("""
        SELECT * FROM contexts WHERE id = ?
    """, (context_id,))
    
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    
    content = row[0]  # content es el 2do campo en schema de contextos
    project_id = row[1]
    task_description = row[3]
    priority = row[4] if len(row) > 4 else 1
    created_at = row[5] if len(row) > 5 else ""
    hash_blob = row[6] if len(row) > 6 else b""
    
    conn.close()
    
    return {
        'id': context_id,
        'project_id': project_id,
        'task_description': task_description,
        'priority': priority,
        'content': content,
        'created_at': created_at,
        'token_count': len(content) // 4,
    }


# ============================================================================
# GESTIÓN DE CAMBIOS RELEVANTES V0.2
# ============================================================================

def get_file_changes(
    project_id: int,
    keywords: Optional[Set[str]] = None,
    limit: int = 10,
) -> List[Dict[str, Any]]:
    """
    Obtener cambios relevantes para una tarea.
    
    Args:
        project_id: ID del proyecto
        keywords: Palabras clave de la tarea
        limit: Número máximo de cambios
    
    Returns:
        Lista de dicts con información sobre los cambios
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Filtrar por palabras clave si se proporcionan
    where_conditions = []
    if keywords:
        placeholders = ','.join('?' * len(keywords))
        where_conditions.append(f"task_keywords LIKE '{json.dumps(list(keywords))}'")
    
    query = f"""
        SELECT fc.*, pf.file_path, pl.language
        FROM file_changes fc
        JOIN project_files pf ON pf.file_hash = pf.file_path
        LEFT JOIN project_analysis pl ON pl.file_hash = pf.file_hash
        WHERE fc.project_id = ? {', '.join(where_conditions) if where_conditions else ''}
        ORDER BY fc.created_at DESC
        LIMIT ?
    """
    
    query_params = [project_id] + (keywords or []) + [limit]
    
    cursor.execute(query, query_params)
    rows = cursor.fetchall()
    conn.close()
    
    changes = []
    for row in rows:
        change = {
            'id': row[0],
            'project_id': row[1],
            'file_path': row[2] if len(row) > 2 else None,
            'action': row[3],  # added/modified/removed
            'hash_old': row[4],
            'hash_new': row[5],
            'language': row[6] if len(row) > 6 else None
        }
        changes.append(change)
    
    return changes


# ============================================================================
# EXPORTACIÓN V0.2
# ============================================================================

def generate_markdown_export(
    contexts: List[Dict[str, Any]],
    project_name: Optional[str] = None,
) -> str:
    """
    Generar exportación Markdown de múltiples contextos.
    
    Args:
        contexts: Lista de contextos a exportar
        project_name: Nombre del proyecto (opcional para header)
    
    Returns:
        String Markdown completo
    """
    if not contexts:
        return "# No hay contextos para exportar\n"
    
    md_lines = [
        f"# Paquete de Contextos PCM v0.2",
        "",
        f"**Proyecto:** {project_name or 'Varios'}",
        f"**Generado:** {datetime.now().isoformat()}",
        "",
        "---",
        "",
    ]
    
    for idx, ctx in enumerate(contexts):
        md_lines.extend([
            f"## Contexto {idx + 1}: {ctx.get('task_description', 'Sin descripción')} {ctx.get('priority', 'N/A')}/5",
            "",
            f"**Proyecto:** {ctx.get('project_name', 'N/A')}",
            f"**ID de contexto:** {ctx.get('id', 'N/A')}",
            f"**Tokens estimado:** ~{ctx.get('token_count', 0)}",
            "",
        ])
        
        content = ctx.get('content', '')
        md_lines.append(content)
        
        md_lines.extend([
            "---",
            "",
        ])
    
    return '\n'.join(md_lines)


def generate_json_export(
    contexts: List[Dict[str, Any]],
) -> str:
    """
    Generar exportación JSON de múltiples contextos.
    
    Args:
        contexts: Lista de contextos a exportar
    
    Returns:
        String JSON válido
    """
    import json
    
    export_data = {
        'exported_at': datetime.now().isoformat(),
        'contexts': []
    }
    
    for ctx in contexts:
        export_data['contexts'].append({
            'id': ctx.get('id'),
            'project_id': ctx.get('project_id'),
            'task_description': ctx.get('task_description'),
            'priority': ctx.get('priority'),
            'content_preview': ctx.get('content', '')[:5000],
            'token_count': ctx.get('token_count', 0),
        })
    
    return json.dumps(export_data, indent=2)


if __name__ == '__main__':
    # Test básico de contextualización v0.2
    print("PCM Context Manager v0.2 - Módulo cargado correctamente")
