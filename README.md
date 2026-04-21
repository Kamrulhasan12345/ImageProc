# ImageProc

<p align="left">
    <a href="https://www.python.org/">
        <img alt="Python 3.13+" src="https://img.shields.io/badge/Python-3.13%2B-3776AB?logo=python&logoColor=white">
    </a>
    <a href="https://fastapi.tiangolo.com/">
        <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.136-009688?logo=fastapi&logoColor=white">
    </a>
    <a href="https://opencv.org/">
        <img alt="OpenCV" src="https://img.shields.io/badge/OpenCV-4.x-5C3EE8?logo=opencv&logoColor=white">
    </a>
    <a href="https://docs.pytest.org/">
        <img alt="Tests" src="https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white">
    </a>
</p>

Production-minded image processing API built with FastAPI + OpenCV.

ImageProc accepts uploaded images, runs configurable transformation pipelines, persists originals and generated outputs, and returns structured metadata plus a base64-encoded processed image.

## Table of Contents

- [Why ImageProc](#why-imageproc)
- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [API Overview](#api-overview)
- [Request and Response Contracts](#request-and-response-contracts)
- [Presets](#presets)
- [Operations Reference](#operations-reference)
- [Configuration](#configuration)
- [Project Layout](#project-layout)
- [Testing](#testing)
- [Production Deployment Notes](#production-deployment-notes)
- [Contributing](#contributing)
- [License](#license)

## Why ImageProc

- Typed request/response contracts with FastAPI + Pydantic.
- Deterministic, composable operation pipelines.
- Safe defaults: upload size limits and output extension validation.
- Built-in presets for common workflows.
- Disk persistence for both original uploads and transformed results.
- OpenAPI docs out of the box at `/docs`.

## Architecture

```mermaid
flowchart LR
        A[Client] -->|multipart form| B[FastAPI Route]
        B --> C[Validate Inputs]
        C --> D[Decode Image Bytes]
        D --> E[Apply Operation Pipeline]
        E --> F[Write outputs/]
        C --> G[Write uploads/]
        E --> H[Build TransformResponse]
```

Core modules:

- `app/api`: HTTP routes and request parsing.
- `app/core/pipeline.py`: execution engine for ordered operations.
- `app/core/registry.py`: operation registration and aliases.
- `app/core/presets.py`: reusable preset pipelines.
- `app/ops`: OpenCV-backed image transformations.
- `app/utils/file_io.py`: encoding/decoding and filesystem persistence.

## Quick Start

### Prerequisites

- Python 3.13+
- [uv](https://docs.astral.sh/uv/)

### Install Dependencies

```bash
uv sync
```

### Run the API

```bash
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Alternative launcher:

```bash
uv run python main.py
```

Open docs:

- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI schema: http://127.0.0.1:8000/openapi.json

## API Overview

| Method | Endpoint                      | Description                                    |
| ------ | ----------------------------- | ---------------------------------------------- |
| GET    | `/health`                     | Liveness check.                                |
| POST   | `/transform`                  | Apply custom operation pipeline to one image.  |
| POST   | `/transform/batch`            | Apply the same pipeline to multiple images.    |
| POST   | `/preset/{preset_name}`       | Apply named preset to one image.               |
| POST   | `/preset/batch/{preset_name}` | Apply named preset to multiple images.         |
| POST   | `/test-upload`                | Debug endpoint that echoes uploaded filenames. |

## Request and Response Contracts

### Multipart Fields

`POST /transform` and `POST /transform/batch`:

- `file` or `files`: image upload(s).
- `operations`: JSON array of operation objects.
- `output_ext` (optional): `.jpg`, `.jpeg`, `.png`, `.webp`.

`POST /preset/{preset_name}` and `POST /preset/batch/{preset_name}`:

- `file` or `files`: image upload(s).
- `output_ext` (optional): `.jpg`, `.jpeg`, `.png`, `.webp`.

### Operation Payload Format

Canonical format:

```json
[
	{ "type": "resize", "params": { "width": 800, "height": 600 } },
	{ "type": "grayscale" }
]
```

Shorthand format (extra keys are merged into `params`):

```json
[
	{ "type": "threshold", "thresh": 130 },
	{ "type": "rotate", "angle": 15, "scale": 1.0 }
]
```

### Response Shape

Successful transform responses return:

```json
{
	"status": "success",
	"output": "outputs/6c5b6b4de2b64635a62b8f0f2da2f635.png",
	"steps_executed": 3,
	"metadata": {
		"width": 800,
		"height": 600,
		"channels": 3
	},
	"image_base64": "...",
	"operations_applied": ["grayscale", "threshold", "resize"]
}
```

### Error Semantics

Common status codes:

- `400`: invalid image content, unsupported operation, or operation runtime failure.
- `404`: preset not found.
- `413`: upload exceeds configured max size.
- `422`: malformed `operations` payload schema.

Batch behavior differs by endpoint:

- `POST /transform/batch` fails the request on first invalid file.
- `POST /preset/batch/{preset_name}` returns a response item per file and marks failed items with `status: "error"`.

### Example Calls

Custom pipeline:

```bash
curl -X POST "http://127.0.0.1:8000/transform" \
    -F "file=@sample.png" \
    -F 'operations=[{"type":"grayscale"},{"type":"threshold","thresh":130},{"type":"resize","width":640,"height":640}]' \
    -F "output_ext=.png"
```

Preset pipeline:

```bash
curl -X POST "http://127.0.0.1:8000/preset/document_scan" \
    -F "file=@invoice.png" \
    -F "output_ext=.png"
```

Batch transform:

```bash
curl -X POST "http://127.0.0.1:8000/transform/batch" \
    -F "files=@page1.png" \
    -F "files=@page2.png" \
    -F 'operations=[{"type":"grayscale"},{"type":"adaptive_threshold","block_size":11,"c":2}]' \
    -F "output_ext=.png"
```

## Presets

| Name            | Pipeline                                                                                |
| --------------- | --------------------------------------------------------------------------------------- |
| `document_scan` | `grayscale -> denoise(method=median,kernel=3) -> adaptive_threshold(block_size=11,c=2)` |
| `edge_extract`  | `grayscale -> blur(kernel=5) -> canny(threshold1=90,threshold2=180)`                    |
| `thumbnail`     | `resize(width=320,height=320) -> sharpen`                                               |

## Operations Reference

| Operation             | Key Params                                                | Defaults                   | Notes                                       |
| --------------------- | --------------------------------------------------------- | -------------------------- | ------------------------------------------- |
| `resize`              | `width`, `height`                                         | source dimensions          | Width/height must be positive.              |
| `rotate`              | `angle`, `scale`                                          | `0.0`, `1.0`               | Reflect border mode.                        |
| `flip`                | `mode`                                                    | `horizontal`               | `horizontal`, `vertical`, `both`.           |
| `grayscale`           | none                                                      | -                          | Returns 3-channel grayscale image.          |
| `blur`                | `kernel`, `sigma`                                         | `5`, `0.0`                 | Gaussian blur (`kernel` normalized to odd). |
| `median_blur`         | `kernel`                                                  | `5`                        | Kernel normalized to odd.                   |
| `bilateral`           | `diameter`, `sigma_color`, `sigma_space`                  | `9`, `75`, `75`            | Edge-preserving smoothing.                  |
| `sharpen`             | none                                                      | -                          | 3x3 sharpening kernel.                      |
| `denoise`             | `method`, method-specific params                          | `method=median`            | `median` or `nlmeans`.                      |
| `threshold`           | `thresh`, `max_value`                                     | `127`, `255`               | Binary threshold in grayscale space.        |
| `adaptive_threshold`  | `max_value`, `block_size`, `c`                            | `255`, `11`, `2`           | `block_size` must be >1 and odd.            |
| `canny`               | `threshold1`, `threshold2`, `aperture_size`, `l2gradient` | `100`, `200`, `3`, `false` | `aperture_size` must be 3, 5, or 7.         |
| `brightness_contrast` | `alpha`, `beta`                                           | `1.0`, `0.0`               | `alpha` must be >= 0.                       |
| `gamma`               | `gamma`                                                   | `1.0`                      | `gamma` must be > 0.                        |

Backward-compatible aliases:

- `gaussian_blur` -> `blur`
- `binary_threshold` -> `threshold`

## Configuration

Settings are loaded from environment variables (prefix: `IMAGEPROC_`) and optional `.env` file.

| Variable                       | Default         | Description                                   |
| ------------------------------ | --------------- | --------------------------------------------- |
| `IMAGEPROC_APP_NAME`           | `ImageProc API` | API title used by FastAPI docs.               |
| `IMAGEPROC_APP_VERSION`        | `0.1.0`         | API version string.                           |
| `IMAGEPROC_DEBUG`              | `false`         | Enables debug mode and verbose logs.          |
| `IMAGEPROC_DEFAULT_OUTPUT_EXT` | `.png`          | Default output image extension.               |
| `IMAGEPROC_MAX_UPLOAD_SIZE_MB` | `10`            | Maximum accepted upload size per file.        |
| `IMAGEPROC_CORS_ALLOW_ORIGINS` | `[*]`           | Allowed CORS origins (JSON list recommended). |
| `IMAGEPROC_PROJECT_ROOT`       | repository root | Base path used for relative output paths.     |
| `IMAGEPROC_UPLOAD_DIR`         | `uploads/`      | Directory for original uploads.               |
| `IMAGEPROC_OUTPUT_DIR`         | `outputs/`      | Directory for transformed outputs.            |

## Project Layout

```text
.
|-- app
|   |-- api
|   |   |-- routes_health.py
|   |   |-- routes_preset.py
|   |   `-- routes_transform.py
|   |-- core
|   |   |-- pipeline.py
|   |   |-- presets.py
|   |   `-- registry.py
|   |-- ops
|   |   |-- adjust.py
|   |   |-- basic.py
|   |   |-- edges.py
|   |   |-- filters.py
|   |   `-- threshold.py
|   |-- schemas
|   |   |-- request.py
|   |   `-- response.py
|   |-- utils
|   |   |-- file_io.py
|   |   `-- logger.py
|   |-- config.py
|   `-- main.py
|-- outputs
|-- tests
|   |-- conftest.py
|   `-- test_api.py
|-- uploads
|-- main.py
`-- pyproject.toml
```

## Testing

Run the focused API tests:

```bash
uv run pytest tests/test_api.py -q
```

Run all tests:

```bash
uv run pytest -q
```

Covered scenarios include:

- Health check behavior.
- Successful custom transform pipeline.
- Successful preset pipeline.
- Unsupported operation handling.
- Unknown preset handling.

## Production Deployment Notes

1. Run behind a reverse proxy and bind to `0.0.0.0`.
2. Use multiple workers for CPU-bound workloads when appropriate.
3. Mount persistent storage for `uploads/` and `outputs/`.
4. Tighten `IMAGEPROC_CORS_ALLOW_ORIGINS` for non-dev environments.
5. Tune `IMAGEPROC_MAX_UPLOAD_SIZE_MB` to your traffic profile.

Example production launch:

```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
```

## Contributing

Issues and pull requests are welcome.

Recommended contribution flow:

1. Fork the repository.
2. Create a feature branch.
3. Add or update tests with your change.
4. Submit a pull request with a clear description and usage notes.

## License

No `LICENSE` file is currently present.

If you plan to publish this repository as open source, add a license (for example MIT, Apache-2.0, or GPL-3.0) before release.
