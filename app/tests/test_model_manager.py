"""Tests for model manager"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
from tempfile import TemporaryDirectory
from core.model_manager import ModelManager


class MockConfig:
    """Mock configuration for testing"""
    def __init__(self, token=None):
        self.token = token
    
    def get(self, key, default=None):
        configs = {
            'model.id': 'test/model',
            'model.path': './models/test',
            'device.primary': 'CPU',
            'device.backup': 'CPU',
            'context.max_tokens': 4096
        }
        return configs.get(key, default)
    
    def get_token(self):
        return self.token


class TestModelManager:
    """Test suite for ModelManager"""
    
    @pytest.fixture
    def model_manager(self):
        """Create model manager for testing"""
        config = MockConfig()
        return ModelManager(config, language='en')
    
    def test_initialization(self, model_manager):
        """Test model manager initialization"""
        assert model_manager.model_id == 'test/model'
        assert model_manager.device == 'CPU'
        assert model_manager.lang == 'en'
    
    def test_download_model_already_exists(self, model_manager):
        """Test download when model already exists"""
        with TemporaryDirectory() as tmpdir:
            model_manager.model_path = tmpdir
            # Create dummy file to simulate existing model
            (Path(tmpdir) / "dummy.txt").touch()
            
            result = model_manager.download_model()
            assert result == tmpdir
    
    @patch('core.model_manager.snapshot_download')
    def test_download_model_new(self, mock_download, model_manager):
        """Test downloading new model"""
        with TemporaryDirectory() as tmpdir:
            model_manager.model_path = tmpdir
            
            mock_download.return_value = None
            
            result = model_manager.download_model()
            mock_download.assert_called_once()
            assert result == tmpdir
    
    @patch('core.model_manager.snapshot_download')
    def test_download_model_with_token(self, mock_download):
        """Test downloading model with authentication token"""
        config = MockConfig(token='test_token')
        model_manager = ModelManager(config, language='en')
        
        with TemporaryDirectory() as tmpdir:
            model_manager.model_path = tmpdir
            mock_download.return_value = None
            
            model_manager.download_model()
            mock_download.assert_called_with(
                model_manager.model_id,
                local_dir=tmpdir,
                ignore_patterns=["*.h5", "*.ot", "*.msgpack"],
                token='test_token'
            )
    
    def test_get_model_info(self, model_manager):
        """Test getting model information"""
        info = model_manager.get_model_info()
        
        assert info['model_id'] == 'test/model'
        assert info['device'] == 'CPU'
        assert 'max_context' in info
    
    def test_optimize_pipeline(self, model_manager):
        """Test pipeline optimization"""
        mock_pipeline = Mock()
        optimized = model_manager.optimize_pipeline(mock_pipeline)
        
        assert optimized == mock_pipeline
    
    @patch('core.model_manager.ov.LLMPipeline')
    def test_load_pipeline_success(self, mock_llm_pipeline, model_manager):
        """Test successful pipeline loading"""
        mock_pipeline = Mock()
        mock_llm_pipeline.return_value = mock_pipeline

        pipeline = model_manager.load_pipeline("/test/path")

        assert pipeline == mock_pipeline
        assert model_manager.active_device == 'CPU'
        mock_llm_pipeline.assert_called_once()

    @patch('core.model_manager.ov.LLMPipeline')
    def test_load_pipeline_with_backup(self, mock_llm_pipeline, model_manager):
        """Test pipeline loading with fallback to backup device"""
        # Make primary device fail
        mock_llm_pipeline.side_effect = [
            Exception("Primary device failed"),
            Mock()  # Backup device succeeds
        ]

        model_manager.backup_device = "GPU"

        pipeline = model_manager.load_pipeline("/test/path")

        assert pipeline is not None
        assert mock_llm_pipeline.call_count == 2
        # Reported device must be the one that actually loaded
        assert model_manager.active_device == "GPU"
        assert model_manager.get_model_info()['device'] == "GPU"
    
    @patch('core.model_manager.ov.LLMPipeline')
    def test_load_pipeline_all_fail(self, mock_llm_pipeline, model_manager):
        """Test pipeline loading when all devices fail"""
        mock_llm_pipeline.side_effect = Exception("All devices failed")
        
        with pytest.raises(Exception):
            model_manager.load_pipeline("/test/path")
