from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
	app_name: str = "ImageProc API"
	app_version: str = "0.1.0"
	debug: bool = False
	default_output_ext: str = ".png"
	max_upload_size_mb: int = 10
	cors_allow_origins: list[str] = ["*"]
	project_root: Path = PROJECT_ROOT
	upload_dir: Path = PROJECT_ROOT / "uploads"
	output_dir: Path = PROJECT_ROOT / "outputs"

	model_config = SettingsConfigDict(
		env_file=".env",
		env_prefix="IMAGEPROC_",
		extra="ignore",
	)


@lru_cache
def get_settings() -> Settings:
	return Settings()
