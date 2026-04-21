from typing import Any

from pydantic import BaseModel, Field, model_validator


class Operation(BaseModel):
	type: str = Field(..., min_length=1, description="Registered operation type")
	params: dict[str, Any] = Field(default_factory=dict, description="Operation-specific parameters")

	@model_validator(mode="before")
	@classmethod
	def normalize_payload(cls, data: Any) -> Any:
		if not isinstance(data, dict):
			return data

		payload = dict(data)
		op_type = payload.pop("type", None)
		if op_type is None:
			op_type = payload.pop("name", None)

		params = payload.pop("params", {})
		if params is None:
			params = {}
		if not isinstance(params, dict):
			raise ValueError("'params' must be a JSON object when provided")

		if payload:
			params = {**params, **payload}

		return {
			"type": op_type,
			"params": params,
		}
