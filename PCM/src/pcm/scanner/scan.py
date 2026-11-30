"""Scan module - Project analysis functionality."""
from pathlib import Path, PurePath
import hashlib
import json
from typing import Set, List, Dict, Any, Optional

# Directories y archivos típicos para excluir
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


def sha256_content(filepath: Path) -> str:
    """Calcular SHA-256 hash del contenido de un archivo."""
    try:
        with open(filepath, 'rb') as f:
            content = f.read()
        return hashlib.sha256(content).hexdigest()
    except (IOError, PermissionError):
        return "_PERMISSION_ERROR_"


def is_binary_path(filepath: Path) -> bool:
    """Detectar si es probable que sea un archivo binario."""
    suffix = filepath.suffix.lower()
    if suffix in ('.exe', '.dll', '.so', '.pyc', '.class'):
        return True
    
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
        
        for part in parts:
            if part in EXCLUDE_DIRS or part.startswith('.'):
                return True
        
        suffix = filepath.suffix.lower()
        if suffix in ('.pyc', '.pyo', '.class', '.exe') or filepath.name == '.env':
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
            
            if should_exclude(path, root_path):
                continue
            
            if is_binary_path(path):
                continue
            
            files.add(path)
    except Exception:
        pass
    
    return files


def detect_language(filepath: Path) -> str:
    """Detectar el lenguaje de programación basado en extensión."""
    suffix = filepath.suffix.lower()
    
    language_map = {
        '.py': 'python',
        '.js': 'javascript',
        '.ts': 'typescript',
        '.jsx': 'javascript',
        '.tsx': 'typescript',
        '.java': 'java',
        '.c': 'c',
        '.cpp': 'cpp',
        '.cc': 'cpp',
        '.h': 'c',
        '.hpp': 'cpp',
        '.cs': 'csharp',
        '.go': 'golang',
        '.rb': 'ruby',
        '.php': 'php',
        '.pl': 'perl',
        '.rs': 'rust',
        '.swift': 'swift',
        '.kt': 'kotlin',
        '.scala': 'scala',
        '.sh': 'shell',
        '.bash': 'shell',
        '.zsh': 'shell',
        '.conf': 'config',
        '.cfg': 'config',
        '.ini': 'config',
        '.xml': 'xml',
        '.json': 'json',
        '.yaml': 'yaml',
        '.yml': 'yaml',
        '.toml': 'toml',
        '.sql': 'sql',
        '.md': 'markdown',
        '.txt': 'text',
        '.html': 'html',
        '.css': 'css',
    }
    
    return language_map.get(suffix, 'unknown')


def detect_frameworks(root_path: Path) -> List[str]:
    """Detectar frameworks basados en archivos de configuración."""
    frameworks = []
    
    if (root_path / 'package.json').exists():
        with open(root_path / 'package.json', 'r', encoding='utf-8') as f:
            try:
                data = json.load(f)
                main_deps = data.get('dependencies', {})
                framework_names = []
                for key in ['react', 'vue', 'next', 'nestjs', 'express']:
                    if key in main_deps:
                        framework_names.append(key.lower())
                frameworks.extend(framework_names)
            except json.JSONDecodeError:
                pass
    
    requirements_files = set(root_path.rglob('requirements*.txt')) | set(root_path.rglob('pipfile*.txt'))
    pip_conf = root_path / 'pyproject.toml'
    
    for req_file in requirements_files:
        try:
            with open(req_file, 'r', encoding='utf-8') as f:
                content = f.read().lower()
                if 'django' in content or 'flask' in content:
                    frameworks.append('python-framework')
                for framework in ['requests', 'celery', 'fastapi', 'tornado']:
                    if framework in content:
                        frameworks.append(framework.lower())
        except IOError:
            pass
    
    tsconfig = root_path / 'tsconfig.json'
    rollup_conf = root_path / 'rollup.config.js'
    webpack_conf = root_path / 'webpack.config.js'
    
    if tsconfig.exists():
        frameworks.append('typescript')
    
    for conf_file in [rollup_conf, webpack_conf]:
        if conf_file.exists():
            frameworks.append('build-tool')
            break
    
    pom = root_path / 'pom.xml'
    gradle = root_path / 'build.gradle'
    build_gradle = root_path / 'build.gradle.kts'
    
    for f in [pom, gradle, build_gradle]:
        if f.exists():
            frameworks.append('java-build-tool')
            break
    
    csproj = root_path.rglob('.csproj')
    fsproj = root_path.rglob('.fsproj')
    
    for proj_file in set(csproj) | set(fsproj):
        try:
            with open(proj_file, 'r', encoding='utf-8') as f:
                content = f.read()
                if '<Project Sdk="Microsoft.NET.Sdk">' in content:
                    frameworks.append('.net-sdk')
        except IOError:
            pass
    
    go_mod = root_path / 'go.mod'
    if go_mod.exists():
        frameworks.append('golang-modules')
    
    cargo_toml = root_path / 'Cargo.toml'
    if cargo_toml.exists():
        frameworks.append('rust-cargo')
    
    return list(set(frameworks))


def analyze_project(root_path: Path) -> Dict[str, Any]:
    """Analizar un proyecto completo. Retorna el inventario de archivos."""
    files_to_analyze = get_files_to_analyze(root_path)
    inventory = []
    
    for filepath in sorted(files_to_analyze):
        try:
            file_hash = sha256_content(filepath)
            language = detect_language(filepath)
            file_size = filepath.stat().st_size if filepath.stat() else 0
            
            root_frameworks = detect_frameworks(root_path)
            
            inventory.append({
                'file_path': str(filepath.relative_to(root_path)),
                'full_path': str(filepath),
                'file_hash': file_hash,
                'language': language,
                'file_size': file_size,
                'is_excluded': False
            })
        except (IOError, PermissionError):
            pass
    
    return {
        'root_path': str(root_path),
        'total_files': len(inventory),
        'inventory': inventory
    }
