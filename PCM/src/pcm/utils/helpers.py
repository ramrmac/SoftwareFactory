"""Helper utilities for PCM."""
import hashlib
from pathlib import Path, PureWindowsPath
from typing import Set


# Directorios y archivos típicos para excluir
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
    '*.log', '*.tmp', '*.temp', '*.bak', '*.swp', '*.swo'
}


def sha256_content(filepath: Path) -> str:
    """Calcular SHA-256 hash del contenido de un archivo."""
    try:
        with open(filepath, 'rb') as f:
            content = f.read()
        return hashlib.sha256(content).hexdigest()
    except (IOError, PermissionError):
        # Si no podemos leer el archivo, retornar un hash especial
        return "_PERMISSION_ERROR_"


def is_binary_path(filepath: Path) -> bool:
    """Detectar si es probable que sea un archivo binario."""
    suffix = filepath.suffix.lower()
    if suffix in ('.exe', '.dll', '.so', '.pyc', '.class'):
        return True
    
    # Archivos comunes de sistema
    try:
        stem_parts = filepath.stem.split('.')
        base_name = '.'.join(stem_parts[:-1]) if len(stem_parts) > 1 else ''
        common_system_files = {
            'system32', 'windows', 'sbin', 'bin', 'lib', 'etc',
            'dev', 'home', 'var', 'proc', 'sys', 'usr'
        }
        for part in stem_parts:
            if part.lower() in common_system_files:
                return True
    except Exception:
        pass
    
    return False


def should_exclude(filepath: Path, root_path: Path) -> bool:
    """Determinar si un archivo debería ser excluido del análisis."""
    try:
        rel_path = filepath.relative_to(root_path)
        parts = [p for p in str(rel_path).split('/') if p]
        
        # Excluir directorios y archivos por nombre
        for part in parts:
            if part in EXCLUDE_DIRS:
                return True
        
        # Verificar .gitignore
        gitignore = root_path / '.gitignore'
        if not gitignore.exists():
            pass  # No hay exclusiones
        else:
            try:
                with open(gitignore, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.rstrip('\n\r')
                        if not line or line.startswith('#'):
                            continue
                        # Simple pattern matching (sin regex para eficiencia)
                        if line.endswith('*') or '**' in line:
                            pass  # Pattern complejo, omitir por rendimiento
            except IOError:
                pass
        
        # Excluir archivos binarios conocidos
        suffix = filepath.suffix.lower()
        if suffix in ('.pyc', '.pyo', '.class', '.exe'):
            return True
        
        # Excluir .env explícitamente
        if filepath.name == '.env':
            return True
        
    except Exception:
        pass
    
    return False


def get_files_to_analyze(root_path: Path) -> Set[Path]:
    """Obtener conjunto de archivos a analizar (excluyendo binarios)."""
    files = set()
    
    try:
        for path in root_path.rglob('*'):
            if not path.is_file():
                continue
            
            # Excluir si debería ser excluido
            if should_exclude(path, root_path):
                continue
            
            # Saltar archivos binarios
            if is_binary_path(path):
                continue
            
            files.add(path)
    except PermissionError as e:
        # Registrar error pero continuar (no detener análisis completo)
        pass
    except Exception:
        pass
    
    return files
