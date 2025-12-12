"""
Shared helpers for building structured capability result payloads.
"""
from __future__ import annotations

from typing import Any
from django.utils import timezone

from .models import CapabilityType, PlanTaskParameters


def build_result_payload(
	capability: CapabilityType,
	parameters: PlanTaskParameters,
	columns: list[dict[str, Any]],
	resources: list[dict[str, Any]],
	metrics: dict[str, Any] | None = None,
	notes: str | None = None,
) -> dict[str, Any]:
	payload = {
		'capability': capability.value,
		'parameters': parameters.model_dump(),
		'columns': columns,
		'resources': resources,
		'metrics': metrics or {},
		'generated_at': timezone.now().isoformat(),
	}
	if notes:
		payload['notes'] = notes
	return payload
