import numpy as np

from app.core.registry import registered_operations, resolve_operation
from app.schemas.request import Operation


def apply_operations(image: np.ndarray, operations: list[Operation]) -> tuple[np.ndarray, list[str]]:
	output = image.copy()
	applied: list[str] = []

	for operation in operations:
		name = operation.type.lower().strip()
		operator = resolve_operation(name)
		if operator is None:
			available = ", ".join(registered_operations())
			raise ValueError(f"Unsupported operation '{name}'. Available: {available}")

		try:
			output = operator(output, operation.params)
		except Exception as exc:
			raise ValueError(f"Operation '{name}' failed: {exc}") from exc

		applied.append(name)

	return output, applied
