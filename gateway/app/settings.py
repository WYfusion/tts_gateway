from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_env: str = 'dev'
    app_name: str = 'tts-gateway'
    api_token: str = 'change-me-dev-token'
    voice_config: str = './configs/voices.yaml'
    data_dir: str = './data'
    upload_dir: str = './data/uploads'
    output_dir: str = './data/outputs'
    max_upload_mb: int = 20
    max_text_chars: int = 800
    default_audio_format: str = 'aac'
    public_base_url: str = 'http://127.0.0.1:8000'
    ffmpeg_bin: str = 'ffmpeg'

    @property
    def app_root(self) -> Path:
        return Path(__file__).resolve().parent.parent

    def resolve_path(self, path: str) -> Path:
        raw = Path(path)
        if raw.is_absolute():
            return raw
        return (self.app_root / raw).resolve()

    def ensure_dirs(self) -> None:
        for d in [self.data_dir, self.upload_dir, self.output_dir]:
            self.resolve_path(d).mkdir(parents=True, exist_ok=True)

settings = Settings()
