from app.schemas.request import Operation

PRESETS: dict[str, list[Operation]] = {
	"document_scan": [
		Operation(type="grayscale"),
		Operation(type="denoise", params={"method": "median", "kernel": 3}),
		Operation(type="adaptive_threshold", params={"block_size": 11, "c": 2}),
	],
	"edge_extract": [
		Operation(type="grayscale"),
		Operation(type="blur", params={"kernel": 5}),
		Operation(type="canny", params={"threshold1": 90, "threshold2": 180}),
	],
	"thumbnail": [
		Operation(type="resize", params={"width": 320, "height": 320}),
		Operation(type="sharpen"),
	],
}


def get_preset(name: str) -> list[Operation] | None:
	preset = PRESETS.get(name)
	if preset is None:
		return None
	return [step.model_copy(deep=True) for step in preset]


def preset_names() -> list[str]:
	return sorted(PRESETS)
