import base64
import binascii
from pathlib import Path
from uuid import uuid4

import cv2
import numpy as np

_VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def ensure_directories(*directories: Path) -> None:
	for directory in directories:
		directory.mkdir(parents=True, exist_ok=True)


def normalize_ext(ext: str) -> str:
	normalized = ext.strip().lower()
	if not normalized.startswith("."):
		normalized = f".{normalized}"
	if normalized not in _VALID_EXTENSIONS:
		raise ValueError("Unsupported output extension. Use one of: .jpg, .jpeg, .png, .webp")
	if normalized == ".jpeg":
		return ".jpg"
	return normalized


def infer_ext_from_filename(filename: str | None, fallback: str = ".jpg") -> str:
	if filename is None or not filename.strip():
		return normalize_ext(fallback)

	try:
		suffix = Path(filename).suffix
		if suffix:
			return normalize_ext(suffix)
	except ValueError:
		pass

	return normalize_ext(fallback)


def decode_image_bytes(content: bytes) -> np.ndarray:
	if not content:
		raise ValueError("Image payload is empty")

	array = np.frombuffer(content, dtype=np.uint8)
	image = cv2.imdecode(array, cv2.IMREAD_COLOR)
	if image is None:
		raise ValueError("Could not decode image bytes")
	return image


def encode_image_bytes(image: np.ndarray, ext: str = ".jpg", jpeg_quality: int = 95) -> bytes:
	extension = normalize_ext(ext)
	encode_params: list[int] = []

	if extension == ".jpg":
		quality = int(np.clip(jpeg_quality, 1, 100))
		encode_params = [cv2.IMWRITE_JPEG_QUALITY, quality]

	ok, encoded = cv2.imencode(extension, image, encode_params)
	if not ok:
		raise ValueError("Could not encode image")
	return encoded.tobytes()


def save_original_upload(
	content: bytes,
	upload_dir: Path,
	source_name: str | None,
	fallback_ext: str = ".jpg",
) -> Path:
	ensure_directories(upload_dir)
	extension = infer_ext_from_filename(source_name, fallback=fallback_ext)
	output_path = upload_dir / f"{uuid4().hex}_original{extension}"
	output_path.write_bytes(content)
	return output_path


def save_transformed_image(image: np.ndarray, output_dir: Path, ext: str) -> Path:
	ensure_directories(output_dir)
	extension = normalize_ext(ext)
	output_path = output_dir / f"{uuid4().hex}{extension}"
	output_path.write_bytes(encode_image_bytes(image, extension))
	return output_path


def to_relative_path(path: Path, root: Path) -> str:
	try:
		relative = path.relative_to(root)
	except ValueError:
		relative = path
	return relative.as_posix()


def image_to_base64(image: np.ndarray, ext: str = ".jpg") -> str:
	encoded_bytes = encode_image_bytes(image=image, ext=ext)
	return base64.b64encode(encoded_bytes).decode("ascii")


def base64_to_image(image_base64: str) -> np.ndarray:
	try:
		image_bytes = base64.b64decode(image_base64, validate=True)
	except (binascii.Error, ValueError) as exc:
		raise ValueError("Invalid base64 image payload") from exc
	return decode_image_bytes(image_bytes)


def infer_mime_type(ext: str) -> str:
	extension = normalize_ext(ext)
	if extension == ".jpg":
		return "image/jpeg"
	if extension == ".png":
		return "image/png"
	return "image/webp"


def image_meta(image: np.ndarray) -> dict[str, int]:
	height, width = image.shape[:2]
	channels = 1 if image.ndim == 2 else image.shape[2]
	return {
		"width": int(width),
		"height": int(height),
		"channels": int(channels),
	}
