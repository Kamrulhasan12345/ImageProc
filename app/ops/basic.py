import cv2
import numpy as np


def resize(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	width = int(params.get("width", image.shape[1]))
	height = int(params.get("height", image.shape[0]))
	if width <= 0 or height <= 0:
		raise ValueError("width and height must be positive integers")

	interpolation = cv2.INTER_AREA if width < image.shape[1] or height < image.shape[0] else cv2.INTER_LINEAR
	return cv2.resize(image, (width, height), interpolation=interpolation)


def rotate(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	angle = float(params.get("angle", 0.0))
	scale = float(params.get("scale", 1.0))
	if scale <= 0:
		raise ValueError("scale must be greater than 0")

	height, width = image.shape[:2]
	center = (width / 2.0, height / 2.0)
	transform = cv2.getRotationMatrix2D(center=center, angle=angle, scale=scale)
	return cv2.warpAffine(
		image,
		transform,
		(width, height),
		flags=cv2.INTER_LINEAR,
		borderMode=cv2.BORDER_REFLECT,
	)


def flip(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	mode = str(params.get("mode", "horizontal")).lower().strip()
	code_lookup = {"horizontal": 1, "vertical": 0, "both": -1}
	if mode not in code_lookup:
		raise ValueError("mode must be one of: horizontal, vertical, both")
	return cv2.flip(image, code_lookup[mode])


def grayscale(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	_ = params
	gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
	return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
