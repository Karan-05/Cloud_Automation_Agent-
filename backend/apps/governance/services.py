"""
Utility services for governance (audit logging + secret redaction).
"""
from __future__ import annotations

import logging
from typing import Any

from django.conf import settings

from django.db.utils import OperationalError

from apps.governance.models import AuditLog, Secret

logger = logging.getLogger(__name__)


class SecretManager:
	"""Simple helper around Secret model with in-memory cache."""

	def __init__(self):
		self._cache: dict[str, Secret] = {}
		self._load_cache()

	def _load_cache(self) -> None:
		try:
			for secret in Secret.objects.all():
				self._cache[secret.name] = secret
		except OperationalError:
			self._cache = {}

	def redact_text(self, value: str) -> str:
		if not value:
			return value

		result = value
		for secret in self._cache.values():
			if secret.value and secret.value in result:
				result = result.replace(secret.value, secret.redaction_hint)
		for hint in settings.SECRET_REDACT_HINTS:
			if hint and hint in result:
				result = result.replace(hint, '***')
		return result

	def register_secret(self, name: str, value: str, redaction_hint: str = '***') -> Secret:
		secret, _ = Secret.objects.update_or_create(
			name=name,
			defaults={'value': value, 'redaction_hint': redaction_hint},
		)
		self._cache[secret.name] = secret
		return secret


class AuditLogger:
	"""Centralized audit logger."""

	def log(
		self,
		event_type: str,
		message: str,
		session=None,
		task=None,
		actor_role: str = 'unknown',
		metadata: dict[str, Any] | None = None,
	) -> AuditLog:
		data = {
			'event_type': event_type,
			'message': secret_manager.redact_text(message),
			'actor_role': actor_role,
			'session': session,
			'task': task,
			'metadata': metadata or {},
		}
		audit = AuditLog.objects.create(**data)
		logger.debug("AuditLog created: %s", audit)
		return audit


secret_manager = SecretManager()
audit_logger = AuditLogger()
