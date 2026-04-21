import cv2
import numpy as np


def threshold(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	thresh = float(params.get("thresh", 127.0))
	max_value = float(params.get("max_value", 255.0))

	gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
	_, thresholded = cv2.threshold(gray, thresh=thresh, maxval=max_value, type=cv2.THRESH_BINARY)
	return cv2.cvtColor(thresholded, cv2.COLOR_GRAY2BGR)


def binary_threshold(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	return threshold(image, params)


def adaptive_threshold(image: np.ndarray, params: dict[str, object]) -> np.ndarray:
	max_value = float(params.get("max_value", 255.0))
	block_size = int(params.get("block_size", 11))
	c = float(params.get("c", 2.0))

	if block_size <= 1:
		raise ValueError("block_size must be greater than 1")
	if block_size % 2 == 0:
		block_size += 1

	gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
	thresholded = cv2.adaptiveThreshold(
		gray,
		maxValue=max_value,
		adaptiveMethod=cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
		thresholdType=cv2.THRESH_BINARY,
		blockSize=block_size,
		C=c,
	)
	return cv2.cvtColor(thresholded, cv2.COLOR_GRAY2BGR)
