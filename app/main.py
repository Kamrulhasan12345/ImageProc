from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_health import router as health_router
from app.api.routes_preset import router as preset_router
from app.api.routes_transform import router as transform_router
from app.config import get_settings
from app.utils.file_io import ensure_directories
from app.utils.logger import configure_logging


@asynccontextmanager
async def lifespan(_: FastAPI):
	settings = get_settings()
	ensure_directories(settings.upload_dir, settings.output_dir)
	yield


def create_app() -> FastAPI:
	settings = get_settings()
	configure_logging(debug=settings.debug)

	application = FastAPI(
		title=settings.app_name,
		version=settings.app_version,
		debug=settings.debug,
		lifespan=lifespan,
	)

	application.add_middleware(
		CORSMiddleware,
		allow_origins=settings.cors_allow_origins,
		allow_credentials=True,
		allow_methods=["*"],
		allow_headers=["*"],
	)

	application.include_router(health_router)
	application.include_router(transform_router)
	application.include_router(preset_router)

	return application


app = create_app()

