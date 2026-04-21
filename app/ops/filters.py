import cv2
import numpy as np


def _ensure_odd_positive(value: int, field_name: str) -> int:
	if value <= 0:
		raise ValueError(f"{field_name} must be a positive integer")
	return value if value % 2 == 1 else value + 1


def gaussian_blur(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	kernel = _ensure_odd_positive(int(params.get("kernel", 5)), "kernel")
	sigma = float(params.get("sigma", 0.0))
	return cv2.GaussianBlur(image, (kernel, kernel), sigmaX=sigma)


def blur(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	return gaussian_blur(image, params)


def median_blur(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	kernel = _ensure_odd_positive(int(params.get("kernel", 5)), "kernel")
	return cv2.medianBlur(image, kernel)


def bilateral(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	diameter = int(params.get("diameter", 9))
	sigma_color = float(params.get("sigma_color", 75.0))
	sigma_space = float(params.get("sigma_space", 75.0))

	if diameter <= 0:
		raise ValueError("diameter must be a positive integer")

	return cv2.bilateralFilter(
		image,
		d=diameter,
		sigmaColor=sigma_color,
		sigmaSpace=sigma_space,
	)


def sharpen(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	_ = params
	kernel = np.array(
		[
			[0, -1, 0],
			[-1, 5, -1],
			[0, -1, 0],
		],
		dtype=np.float32,
	)
	return cv2.filter2D(image, ddepth=-1, kernel=kernel)


def denoise(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	method = str(params.get("method", "median")).lower().strip()

	if method == "median":
		kernel = _ensure_odd_positive(int(params.get("kernel", 3)), "kernel")
		return cv2.medianBlur(image, kernel)

	if method == "nlmeans":
		h = float(params.get("h", 10.0))
		h_color = float(params.get("h_color", 10.0))
		template_window_size = int(params.get("template_window_size", 7))
		search_window_size = int(params.get("search_window_size", 21))

		if template_window_size <= 0 or search_window_size <= 0:
			raise ValueError("template_window_size and search_window_size must be positive")

		return cv2.fastNlMeansDenoisingColored(
			src=image,
			dst=None,
			h=h,
			hColor=h_color,
			templateWindowSize=template_window_size,
			searchWindowSize=search_window_size,
		)

	raise ValueError("denoise method must be one of: median, nlmeans")
