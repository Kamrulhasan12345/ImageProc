from fastapi import APIRouter, HTTPException, status
from fastapi import File, Form, UploadFile

from app.config import get_settings
from app.core.presets import get_preset
from app.core.pipeline import apply_operations
from app.schemas.response import TransformResponse
from app.utils.file_io import (
	decode_image_bytes,
	image_meta,
	image_to_base64,
	save_original_upload,
	save_transformed_image,
	to_relative_path,
)
from app.utils.logger import get_logger

router = APIRouter(tags=["presets"])
logger = get_logger(__name__)


@router.post("/preset/{preset_name}", response_model=TransformResponse)
async def apply_preset(
	preset_name: str,
	file: UploadFile = File(..., description="Source image file"),
	output_ext: str | None = Form(default=None, description="Output extension: .jpg, .png, .webp"),
) -> TransformResponse:
	preset_steps = get_preset(preset_name)
	if preset_steps is None:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			detail=f"Preset '{preset_name}' was not found.",
		)

	if file.content_type is not None and not file.content_type.startswith("image/"):
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is not an image.")

	settings = get_settings()
	raw_bytes = await file.read()
	max_bytes = settings.max_upload_size_mb * 1024 * 1024
	if len(raw_bytes) > max_bytes:
		raise HTTPException(
			status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
			detail=f"Upload exceeds {settings.max_upload_size_mb} MB limit.",
		)

	try:
		final_ext = output_ext or settings.default_output_ext
		save_original_upload(
			content=raw_bytes,
			upload_dir=settings.upload_dir,
			source_name=file.filename,
			fallback_ext=final_ext,
		)
		image = decode_image_bytes(raw_bytes)
		processed, applied_ops = apply_operations(image=image, operations=preset_steps)
		transformed_path = save_transformed_image(processed, settings.output_dir, final_ext)
		output = to_relative_path(transformed_path, settings.project_root)
		metadata = image_meta(processed)
		return TransformResponse(
			status="success",
			output=output,
			steps_executed=len(applied_ops),
			metadata=metadata,
			image_base64=image_to_base64(processed, final_ext),
			operations_applied=applied_ops,
		)
	except ValueError as exc:
		logger.warning("Preset '%s' transform failed: %s", preset_name, exc)
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/preset/batch/{preset_name}", response_model=list[TransformResponse])
async def batch_apply_preset(
  preset_name: str,
  files: list[UploadFile] = File(..., description="List of source image files"),
  output_ext: str | None = Form(default=None, description="Output extension: .jpg, .png, .webp"),
) -> list[TransformResponse]:
  preset_steps = get_preset(preset_name)
  if preset_steps is None:
    raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND,
      detail=f"Preset '{preset_name}' was not found.",
    )

  responses = []
  for file in files:
    try:
      response = await apply_preset(preset_name, file, output_ext)
      responses.append(response)
    except HTTPException as exc:
      logger.warning("Batch preset '%s' failed for file '%s': %s", preset_name, file.filename, exc.detail)
      responses.append(TransformResponse(
        status="error",
        output="",
        steps_executed=0,
        metadata={"width": 0, "height": 0, "channels": 0},
        image_base64="",
        operations_applied=[],
      ))

  return responses