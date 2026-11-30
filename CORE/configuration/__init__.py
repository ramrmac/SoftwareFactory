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
        
        return cls(**data)
    
    def to_json(self, path: Optional[str] = None) -> str:
        """Guardar configuración como JSON."""
        path = path or Path(os.path.dirname(DB_PATH)).joinpath("config.json")
        path = path.resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        
        data = {
            'name': self.app_name,
            'version': self.version,
            'log_level': self.log_level,
            'database_path': self.database_path,
            'enable_caching': self.enable_caching,
        }
        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        
        return str(path)
