import json
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app


def _sample_image_bytes() -> bytes:
	image = np.zeros((96, 128, 3), dtype=np.uint8)
	cv2.rectangle(image, (16, 16), (112, 80), (255, 255, 255), thickness=-1)
	ok, encoded = cv2.imencode(".png", image)
	assert ok
	return encoded.tobytes()


@pytest.fixture
def api_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
	monkeypatch.setenv("IMAGEPROC_PROJECT_ROOT", str(tmp_path))
	monkeypatch.setenv("IMAGEPROC_UPLOAD_DIR", str(tmp_path / "uploads"))
	monkeypatch.setenv("IMAGEPROC_OUTPUT_DIR", str(tmp_path / "outputs"))
	monkeypatch.setenv("IMAGEPROC_DEFAULT_OUTPUT_EXT", ".png")
	get_settings.cache_clear()

	app = create_app()
	with TestClient(app) as client:
		yield client, tmp_path

	get_settings.cache_clear()


def test_health(api_client):
	client, _ = api_client
	response = client.get("/health")

	assert response.status_code == 200
	assert response.json() == {"status": "ok"}


def test_transform_pipeline_success(api_client):
	client, workspace = api_client
	operations = json.dumps(
		[
			{"type": "grayscale"},
			{"type": "threshold", "thresh": 130},
			{"type": "resize", "width": 64, "height": 64},
		]
	)

	response = client.post(
		"/transform",
		files={"file": ("sample.png", _sample_image_bytes(), "image/png")},
		data={"operations": operations, "output_ext": ".png"},
	)

	assert response.status_code == 200
	payload = response.json()
	assert payload["status"] == "success"
	assert payload["steps_executed"] == 3
	assert payload["output"].startswith("outputs/")
	assert payload["operations_applied"] == ["grayscale", "threshold", "resize"]
	assert payload["metadata"]["width"] == 64
	assert payload["metadata"]["height"] == 64
	assert payload["image_base64"]
	assert (workspace / payload["output"]).exists()
	assert any((workspace / "uploads").iterdir())


def test_preset_success(api_client):
	client, workspace = api_client
	response = client.post(
		"/preset/document_scan",
		files={"file": ("invoice.png", _sample_image_bytes(), "image/png")},
		data={"output_ext": ".png"},
	)

	assert response.status_code == 200
	payload = response.json()
	assert payload["status"] == "success"
	assert payload["steps_executed"] == 3
	assert payload["output"].startswith("outputs/")
	assert payload["operations_applied"] == ["grayscale", "denoise", "adaptive_threshold"]
	assert (workspace / payload["output"]).exists()


def test_invalid_operation_returns_400(api_client):
	client, _ = api_client
	operations = json.dumps([{"type": "not_supported_op"}])

	response = client.post(
		"/transform",
		files={"file": ("sample.png", _sample_image_bytes(), "image/png")},
		data={"operations": operations, "output_ext": ".png"},
	)

	assert response.status_code == 400
	assert "Unsupported operation" in response.json()["detail"]


def test_invalid_preset_returns_404(api_client):
	client, _ = api_client
	response = client.post(
		"/preset/unknown_preset",
		files={"file": ("sample.png", _sample_image_bytes(), "image/png")},
		data={"output_ext": ".png"},
	)

	assert response.status_code == 404
	assert "was not found" in response.json()["detail"]
