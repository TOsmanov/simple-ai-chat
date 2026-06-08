"""Tests for configuration loader"""
import pytest
import yaml
from pathlib import Path
from tempfile import TemporaryDirectory
from core.config_loader import ConfigLoader


class TestConfigLoader:
    """Test suite for ConfigLoader"""
    
    def test_default_config_creation(self):
        """Test that default config is created if not exists"""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yml"
            loader = ConfigLoader(str(config_path))
            
            assert config_path.exists()
            assert loader.get('language') in ['ru', 'en']
            assert loader.get('model.id') is not None
    
    def test_load_existing_config(self):
        """Test loading existing configuration"""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yml"
            
            # Create test config
            test_config = {
                'language': 'ru',
                'model': {'id': 'test/model', 'path': './test'},
                'gen': {'max_new_tokens': 256}
            }
            
            with open(config_path, 'w') as f:
                yaml.dump(test_config, f)
            
            loader = ConfigLoader(str(config_path))
            
            assert loader.get('language') == 'ru'
            assert loader.get('model.id') == 'test/model'
            assert loader.get('gen.max_new_tokens') == 256
    
    def test_get_nested_key(self):
        """Test getting nested configuration keys"""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yml"
            loader = ConfigLoader(str(config_path))
            
            assert loader.get('gen.max_new_tokens') == 512
            assert loader.get('device.primary') == 'CPU'
    
    def test_get_default_value(self):
        """Test getting default value for missing key"""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yml"
            loader = ConfigLoader(str(config_path))
            
            assert loader.get('nonexistent.key', 'default') == 'default'
    
    def test_get_token_empty(self):
        """Test getting token when not set"""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yml"
            loader = ConfigLoader(str(config_path))
            
            assert loader.get_token() is None
    
    def test_get_token_with_value(self):
        """Test getting token when set"""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yml"
            
            test_config = {'hf_token': 'test_token_123'}
            with open(config_path, 'w') as f:
                yaml.dump(test_config, f)
            
            loader = ConfigLoader(str(config_path))
            assert loader.get_token() == 'test_token_123'
    
    def test_get_language(self):
        """Test getting language setting"""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yml"
            loader = ConfigLoader(str(config_path))
            
            # Should return valid language
            assert loader.get_language() in ['ru', 'en']
    
    def test_get_system_prompt(self):
        """Test getting system prompt for current language"""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yml"
            
            test_config = {
                'language': 'ru',
                'system_prompt': {
                    'ru': 'Russian prompt',
                    'en': 'English prompt'
                }
            }
            
            with open(config_path, 'w') as f:
                yaml.dump(test_config, f)
            
            loader = ConfigLoader(str(config_path))
            assert loader.get_system_prompt() == 'Russian prompt'
    
    def test_get_gen_config(self):
        """Test getting generation configuration"""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yml"
            loader = ConfigLoader(str(config_path))
            
            gen_config = loader.get_gen_config()
            
            assert 'max_new_tokens' in gen_config
            assert 'temperature' in gen_config
            assert 'top_p' in gen_config
            assert 'do_sample' in gen_config
