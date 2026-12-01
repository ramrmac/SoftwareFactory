"""Configuration Manager - Gestión centralizada de configuración."""

import os
import json
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime

DB_PATH = os.environ.get("SOFTWAREFACTORY_DB_PATH", "DATA/softwarefactory.db")


@dataclass
class AppConfig:
    """Estructura de configuración central."""
    
    app_name: str = "SoftwareFactory"
    version: str = "0.1.0"
    log_level: str = "INFO"
    database_path: str = DB_PATH
    enable_caching: bool = True
    
    @classmethod
    def from_file(cls, path: str) -> 'AppConfig':
        """Cargar configuración desde archivo JSON."""
        config_path = Path(path).resolve()
        if not config_path.exists():
            raise FileNotFoundError(f"Config no existe: {path}")
        
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Compatibilidad legacy: aceptar tanto 'app_name' como 'name'
        if 'app_name' in data:
            name_value = data['app_name']
        elif 'name' in data:
            name_value = data['name']
        else:
            raise KeyError("JSON debe contener 'app_name' o 'name'")
        
        return cls(
            app_name=name_value,
            version=data.get('version', cls.app_name),
            log_level=data.get('log_level', cls.log_level),
            database_path=data.get('database_path', cls.database_path),
            enable_caching=data.get('enable_caching', cls.enable_caching)
    
    def to_json(self, path: Optional[str] = None) -> str:
        """Guardar configuración como JSON."""
        default_path = Path(os.path.dirname(DB_PATH)).joinpath("config.json")
        if path:
            path_obj = Path(path).resolve()
        else:
            path_obj = default_path.resolve()
        
        # Crear directorio si no existe
        path_obj.parent.mkdir(parents=True, exist_ok=True)
        
        data = {
            'app_name': self.app_name,
            'version': self.version,
            'log_level': self.log_level,
            'database_path': self.database_path,
            'enable_caching': self.enable_caching,
        }
        
        with open(path_obj, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        
        return str(path_obj)
