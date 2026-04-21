import cv2
import numpy as np


def canny(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	threshold1 = float(params.get("threshold1", 100.0))
	threshold2 = float(params.get("threshold2", 200.0))
	aperture_size = int(params.get("aperture_size", 3))
	l2gradient = bool(params.get("l2gradient", False))

	if aperture_size not in {3, 5, 7}:
		raise ValueError("aperture_size must be one of 3, 5, 7")

	gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
	edges = cv2.Canny(
		gray,
		threshold1=threshold1,
		threshold2=threshold2,
		apertureSize=aperture_size,
		L2gradient=l2gradient,
	)
	return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
