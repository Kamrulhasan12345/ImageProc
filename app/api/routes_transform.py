import json
from json import JSONDecodeError

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from pydantic import TypeAdapter, ValidationError
from typing import List

from app.config import get_settings
from app.core.pipeline import apply_operations
from app.schemas.request import Operation
from app.schemas.response import ImageMeta, TransformResponse
from app.utils.file_io import (
	decode_image_bytes,
	image_meta,
	image_to_base64,
	save_original_upload,
	save_transformed_image,
	to_relative_path,
)
from app.utils.logger import get_logger

router = APIRouter(tags=["transform"])
logger = get_logger(__name__)
_operation_list_adapter = TypeAdapter(list[Operation])


def _parse_operations(raw_operations: str) -> list[Operation]:
	if not raw_operations.strip():
		return []

	try:
		parsed = json.loads(raw_operations)
	except JSONDecodeError as exc:
		raise HTTPException(
			status_code=status.HTTP_400_BAD_REQUEST,
			detail=f"Invalid operations JSON: {exc.msg}",
		) from exc

	try:
		return _operation_list_adapter.validate_python(parsed)
	except ValidationError as exc:
		raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.errors()) from exc


def _build_transform_response(image, operations_applied: list[str], output_ext: str, output: str) -> TransformResponse:
	metadata = ImageMeta(**image_meta(image))
	return TransformResponse(
		status="success",
		output=output,
		steps_executed=len(operations_applied),
		metadata=metadata,
		image_base64=image_to_base64(image=image, ext=output_ext),
		operations_applied=operations_applied,
	)


@router.post("/transform", response_model=TransformResponse)
async def transform(
	file: UploadFile = File(..., description="Source image file"),
	operations: str = Form(default="[]", description="JSON array of operations"),
	output_ext: str | None = Form(default=None, description="Output extension: .jpg, .png, .webp"),
) -> TransformResponse:
	settings = get_settings()

	if file.content_type is not None and not file.content_type.startswith("image/"):
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is not an image.")

	raw_bytes = await file.read()

	max_bytes = settings.max_upload_size_mb * 1024 * 1024
	if len(raw_bytes) > max_bytes:
		raise HTTPException(
			status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
			detail=f"Upload exceeds {settings.max_upload_size_mb} MB limit.",
		)

	try:
		parsed_operations = _parse_operations(operations)
		final_ext = output_ext or settings.default_output_ext
		save_original_upload(
			content=raw_bytes,
			upload_dir=settings.upload_dir,
			source_name=file.filename,
			fallback_ext=final_ext,
		)
		image = decode_image_bytes(raw_bytes)
		processed, applied_ops = apply_operations(image=image, operations=parsed_operations)
		transformed_path = save_transformed_image(processed, settings.output_dir, final_ext)
		output = to_relative_path(transformed_path, settings.project_root)
		return _build_transform_response(processed, applied_ops, final_ext, output)
	except ValueError as exc:
		logger.warning("Transform request failed: %s", exc)
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/test-upload")
async def create_upload_files(files: List[UploadFile]):
    return {"filenames": [file.filename for file in files]}


@router.post("/transform/batch", response_model=list[TransformResponse])
async def batch_transform(
  files: list[UploadFile] = File(..., description="List of source image files"),
  operations: str = Form(default="[]", description="JSON array of operations to apply to all images"),
  output_ext: str | None = Form(default=None, description="Output extension: .jpg, .png, .webp"),
) -> List[TransformResponse]:
  settings = get_settings()

  try:
    parsed_operations = _parse_operations(operations)
    final_ext = output_ext or settings.default_output_ext
    responses = []
    for file in files:
      if file.content_type is not None and not file.content_type.startswith("image/"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"File '{file.filename}' is not an image.")

      raw_bytes = await file.read()
      max_bytes = settings.max_upload_size_mb * 1024 * 1024
      if len(raw_bytes) > max_bytes:
        raise HTTPException(
          status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
          detail=f"File '{file.filename}' exceeds {settings.max_upload_size_mb} MB limit.",
        )

      save_original_upload(
        content=raw_bytes,
        upload_dir=settings.upload_dir,
        source_name=file.filename,
        fallback_ext=final_ext,
      )
      image = decode_image_bytes(raw_bytes)
      processed, applied_ops = apply_operations(image=image, operations=parsed_operations)
      transformed_path = save_transformed_image(processed, settings.output_dir, final_ext)
      output = to_relative_path(transformed_path, settings.project_root)
      response = _build_transform_response(processed, applied_ops, final_ext, output)
      responses.append(response)

    return responses
  except ValueError as exc:
    logger.warning("Batch transform request failed: %s", exc)
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc