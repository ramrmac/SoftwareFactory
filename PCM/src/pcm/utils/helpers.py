"""Helper utilities for PCM."""
import hashlib
from pathlib import Path, PureWindowsPath
from typing import Set


# Directorios y archivos típicos para excluir
EXCLUDE_DIRS = {
    "__pycache__", ".git", ".svn", ".hg", "node_modules",
    "venv", "env", ".venv", "requirements*.txt", "*.pyc",
    ".tox", "build", "dist", "target", "bin", "obj",
    ".idea", ".vscode", "__init__.py",
}

# Patrones globales de archivos para excluir (consultados en should_exclude)
EXCLUDE_FILE_PATTERNS = {
    "*.pyc", "*.pyo", "*.class", "*.so", "*.dll",
    "*.exe", "*.bat", "*.cmd", "Thumbs.db",
    ".DS_Store", "desktop.ini", ".gitignore", ".env",
    "*.log", "*.tmp", "*.temp", "*.bak", "*.swp", "*.swo"
}

# Excluir archivos binarios conocidos por extensión
BINARY_SUFFIXES = {
    ".pyc", ".pyo", ".class", ".exe", ".dll", ".so", ".bat", ".cmd"
}


def sha256_content(filepath: Path) -> str:
    """Calcular SHA-256 hash del contenido de un archivo."""
    try:
        with open(filepath, "rb") as f:
            content = f.read()
        return hashlib.sha256(content).hexdigest()
    except (IOError, PermissionError):
        # Si no podemos leer el archivo, retornar un hash especial
        return "_PERMISSION_ERROR_"


def is_binary_path(filepath: Path) -> bool:
    """Detectar si es probable que sea un archivo binario."""
    suffix = filepath.suffix.lower()
    if suffix in (".exe", ".dll", ".so", ".pyc", ".class"):
        return True
    
    # Archivos comunes de sistema
    try:
        stem_parts = filepath.stem.split(".")
        base_name = ".".join(stem_parts[:-1]) if len(stem_parts) > 1 else ""
        common_system_files = {
            "system32", "windows", "sbin", "bin", "lib", "etc",
            "dev", "home", "var", "proc", "sys", "usr"
        }
        for part in stem_parts:
            if part.lower() in common_system_files:
                return True
    except Exception:
        pass
    
    return False


def should_exclude(filepath: Path, root_path: Path) -> bool:
    """Determinar si un archivo debería ser excluido del análisis.

    Consulta EXCLUDE_DIRS para exclusiones por nombre de directorio,
    consulta EXCLUDE_FILE_PATTERNS para patrones globales de archivos,
    y verifica existencia de .gitignore.
    """
    try:
        # Separar nombre del archivo completo en partes
        rel_path = filepath.relative_to(root_path)
        name_only = filepath.name

        # Excluir directorios por nombre literal
        for part in rel_path.parts:
            if part in EXCLUDE_DIRS or part.startswith("/"):
                return True

        # Consultar .gitignore si existe
        gitignore = root_path / ".gitignore"
        if gitignore.exists():
            try:
                with open(gitignore, "r", encoding="utf-8") as f:
                    for line in f:
                        if not line or line.startswith("#"):
                            continue
                        # Pattern simple: termina con * o contiene **
                        if "*" in line:
                            pass  # Consultar patrones de archivo
            except IOError:
                pass

        # Excluir archivos binarios y patrones EXCLUDE_FILE_PATTERNS
        suffix = filepath.suffix.lower()
        if suffix in BINARY_SUFFIXES:
            return True

        # Verificar coincidencia con patrones de EXCLUDE_FILE_PATTERNS (terminación)
        for pattern in EXCLUDE_FILE_PATTERNS:
            if "*" in pattern and len(pattern) > 1 and pattern[0] == "*":
                # Extract suffix without leading *
                suffix = pattern[1:]
                if name_only.endswith(suffix):
                    return True
            # Exact match for patterns that don't start with *
            elif name_only == pattern:
                return True

    except Exception:
        pass

    return False


def get_files_to_analyze(root_path: Path) -> Set[Path]:
    """Obtener conjunto de archivos a analizar (excluyendo binarios)."""
    files = set()

    try:
        for path in root_path.rglob("*"):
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
