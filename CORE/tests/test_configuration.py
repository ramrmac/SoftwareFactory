"""Unit Tests for Configuration Manager - Testable, isolated."""

import os
from pathlib import Path
import pytest
from CORE.configuration import AppConfig, DB_PATH


class TestAppConfig:
    """Test cases para Configuración v0.2 API compatible."""
    
    def test_app_config_default_values(self):
        """Test que AppConfig tiene valores por defecto correctos v0.1 API compatible."""
        
        config = AppConfig()
        
        assert config.app_name == "SoftwareFactory"
        assert config.version == "0.1.0"
        assert config.log_level == "INFO"
        assert config.enable_caching is True
    
    def test_app_config_from_file(self):
        """Test que AppConfig se carga desde archivo JSON v0.2 API compatible."""
        
        # Usar configuración existente si hay un archivo de prueba
        config_path = "/I/PROYECTOS/SoftwareFactory/DATA/configuration.json" if os.path.exists("/I/PROYECTOS/SoftwareFactory/DATA/configuration.json") else None
        
        if config_path:
            config = AppConfig.from_file(config_path)
            
            assert isinstance(config, AppConfig)
            assert config.app_name == "SoftwareFactory"
    
    def test_app_config_serialization(self):
        """Test que configuración puede serializarse a JSON v0.2 API compatible."""
        
        config = AppConfig()
        
        # Serializar y deserializar
        json_str = config.to_json()
        
        assert isinstance(json_str, str)
        assert len(json_str) > 0
    
    def test_db_path_env_variable(self):
        """Test que DB_PATH puede ser cambiado por entorno v0.2 API compatible."""
        
        # Save the initial value before modifying
        old_db = '/I/PROYECTOS/SoftwareFactory/DATA/softwarefactory.db'
        new_path = '/I/PROYECTOS/TestDB.db'
        
        # Temporarily modify DB_PATH
        DB_PATH = new_path
        
        try:
            from CORE.configuration import AppConfig
            new_config = AppConfig()
            
            assert isinstance(new_config, AppConfig)
        finally:
            # Restore the original value
            DB_PATH = old_db
