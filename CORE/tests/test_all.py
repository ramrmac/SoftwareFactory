#!/usr/bin/env python3
"""Integration tests for SoftwareFactory core."""

import pytest
from CORE.configuration import AppConfig, DB_PATH


class TestConfig:
    """Test para configuración."""
    
    def test_config_defaults(self):
        """Verificar valores por defecto de configuración."""
        
        config = AppConfig()
        
        assert config.app_name == "SoftwareFactory"
        assert config.version == "0.1.0"
        assert config.log_level == "INFO"
    
    def test_config_from_file(self, tmp_path):
        """Test carga desde archivo JSON."""
        
        test_dir = tmp_path / "test_config.json"
        json_data = {
            'name': 'TestConfig',
            'version': '0.1.0',
            'log_level': 'DEBUG'
        }
        
        with open(test_dir, 'w') as f:
            import json
            json.dump(json_data, f)
        
        config = AppConfig.from_file(str(test_dir))
        
        assert config.app_name == 'TestConfig'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
