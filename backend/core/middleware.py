"""
Custom middleware for Cloud Console Manager backend.
"""
import logging
import json
from datetime import datetime
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin
from rest_framework.views import exception_handler as drf_exception_handler
from core.exceptions import BaseAppException

logger = logging.getLogger(__name__)


class ErrorHandlingMiddleware(MiddlewareMixin):
	"""
	Middleware to handle exceptions and return formatted error responses.
	"""

	def process_exception(self, request, exception):
		"""
		Process exceptions and return structured error responses.
		"""
		# Log the exception
		logger.error(
			f"Exception occurred: {type(exception).__name__}: {str(exception)}",
			exc_info=True,
			extra={
				'request_path': request.path,
				'request_method': request.method,
			}
		)

		# Handle custom app exceptions
		if isinstance(exception, BaseAppException):
			return JsonResponse(
				{
					'error': {
						'code': exception.default_code,
						'message': str(exception.detail),
						'details': {},
						'timestamp': datetime.utcnow().isoformat() + 'Z',
					}
				},
				status=exception.status_code
			)

		# For other exceptions, return generic error
		return JsonResponse(
			{
				'error': {
					'code': 'internal_server_error',
					'message': 'An internal server error occurred.',
					'details': {'exception': type(exception).__name__} if logger.isEnabledFor(logging.DEBUG) else {},
					'timestamp': datetime.utcnow().isoformat() + 'Z',
				}
			},
			status=500
		)
