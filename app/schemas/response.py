from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
	status: str = "ok"


class ImageMeta(BaseModel):
	width: int = Field(..., ge=1)
	height: int = Field(..., ge=1)
	channels: int = Field(..., ge=1)


class TransformResponse(BaseModel):
	status: str = "success"
	output: str = Field(..., description="Relative path to transformed output image")
	steps_executed: int = Field(..., ge=0)
	metadata: ImageMeta
	image_base64: str
	operations_applied: list[str] = Field(default_factory=list)
