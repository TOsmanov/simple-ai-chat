"""
Model management: downloading, loading, and optimization
"""
import sys
import openvino_genai as ov
from pathlib import Path
from huggingface_hub import snapshot_download, login
from utils.colors import print_colored
from utils.i18n import get_text

class ModelManager:
    def __init__(self, config, language='en'):
        self.config = config
        self.lang = language
        self.model_id = config.get('model.id')
        self.model_path = config.get('model.path')
        self.device = config.get('device.primary', 'CPU')
        self.backup_device = config.get('device.backup', 'CPU')
        # Normalized accessor: strips whitespace, returns None when empty
        if hasattr(config, 'get_token'):
            self.token = config.get_token()
        else:
            self.token = config.get('hf_token') or None
        # Device the pipeline was actually loaded on (set by load_pipeline)
        self.active_device = None

    def download_model(self):
        """Download model from Hugging Face"""
        model_dir = Path(self.model_path)

        if model_dir.exists() and any(model_dir.iterdir()):
            print_colored(get_text('model_loaded', self.lang).format(self.model_id), 'success')
            return str(model_dir)

        # Authenticate if token provided
        if self.token:
            try:
                login(token=self.token)
                print_colored(get_text('authenticated', self.lang), 'success')
            except Exception as e:
                print_colored(f"Auth warning: {e}", 'warning')

        print_colored(get_text('downloading', self.lang).format(self.model_id), 'stat')

        try:
            snapshot_download(
                self.model_id,
                local_dir=self.model_path,
                ignore_patterns=["*.h5", "*.ot", "*.msgpack"],
                token=self.token
            )
            print_colored(get_text('downloaded', self.lang), 'success')
            return str(model_dir)
        except Exception as e:
            if "401" in str(e) or "GatedRepoError" in str(e):
                print_colored("❌ Model requires authentication! Add hf_token to config.yml", 'error')
                print_colored("🔑 Get token: https://huggingface.co/settings/tokens", 'stat')
            raise

    def load_pipeline(self, model_path):
        """Load OpenVINO pipeline with fallback to backup device"""
        print_colored(get_text('loading_device', self.lang).format(self.device), 'stat', end=' ')

        try:
            pipeline = ov.LLMPipeline(model_path, self.device)
            self.active_device = self.device
            print_colored("✅", 'success')
            return pipeline
        except Exception as e:
            print_colored(f"❌ {str(e)[:80]}", 'error')

            # Try backup device
            if self.backup_device != self.device:
                print_colored(get_text('trying_backup', self.lang), 'warning')
                try:
                    pipeline = ov.LLMPipeline(model_path, self.backup_device)
                    self.active_device = self.backup_device
                    print_colored(get_text('loaded_backup', self.lang).format(self.backup_device), 'success')
                    return pipeline
                except Exception as e2:
                    print_colored(f"Failed to load on backup device: {e2}", 'error')
                    raise
            else:
                raise

    def get_model_info(self, pipeline=None):
        """Get model information"""
        info = {
            'model_id': self.model_id,
            'model_path': self.model_path,
            'device': self.active_device or self.device,
            'max_context': self.config.get('context.max_tokens', 4096)
        }

        if pipeline:
            try:
                # Try to get model config if available
                info['model_type'] = str(type(pipeline))
            except:
                pass

        return info

    def optimize_pipeline(self, pipeline):
        """Apply optimization to pipeline (placeholder for future optimizations)"""
        # This method can be extended with various optimizations:
        # - Enable KV cache
        # - Set performance hints
        # - Configure thread counts
        # - Enable model compression if available

        # For now, just return the pipeline
        return pipeline
