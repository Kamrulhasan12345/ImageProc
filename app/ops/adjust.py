import cv2
import numpy as np


def brightness_contrast(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	alpha = float(params.get("alpha", 1.0))
	beta = float(params.get("beta", 0.0))
	if alpha < 0:
		raise ValueError("alpha must be greater than or equal to 0")
	return cv2.convertScaleAbs(image, alpha=alpha, beta=beta)


def gamma(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	gamma_value = float(params.get("gamma", 1.0))
	if gamma_value <= 0:
		raise ValueError("gamma must be greater than 0")

	table = np.array(
		[((idx / 255.0) ** (1.0 / gamma_value)) * 255.0 for idx in range(256)],
		dtype=np.uint8,
	)
	return cv2.LUT(image, table)
