from collections.abc import Callable

import numpy as np

from app.ops import adjust, basic, edges, filters, threshold

OperationFn = Callable[[np.ndarray, dict[str, object]], np.ndarray]

OPS: dict[str, OperationFn] = {
	"resize": basic.resize,
	"rotate": basic.rotate,
	"grayscale": basic.grayscale,
	"blur": filters.blur,
	"sharpen": filters.sharpen,
	"threshold": threshold.threshold,
	"adaptive_threshold": threshold.adaptive_threshold,
	"canny": edges.canny,
	"denoise": filters.denoise,
	"brightness_contrast": adjust.brightness_contrast,
	# Backward-compatible aliases from earlier scaffold versions.
	"gaussian_blur": filters.blur,
	"binary_threshold": threshold.threshold,
	"flip": basic.flip,
	"gamma": adjust.gamma,
	"median_blur": filters.median_blur,
	"bilateral": filters.bilateral,
}


def registered_operations() -> list[str]:
	return sorted(OPS)


def resolve_operation(name: str) -> OperationFn | None:
	return OPS.get(name.lower().strip())
