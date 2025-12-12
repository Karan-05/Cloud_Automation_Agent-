"""
Shared utility functions for Cloud Console Manager backend.
"""
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any


def generate_uuid() -> str:
	"""Generate a UUID4 string."""
	return str(uuid.uuid4())


def get_timestamp() -> datetime:
	"""Get current UTC timestamp."""
	return datetime.utcnow()


def ensure_directory_exists(path: str | Path) -> Path:
	"""
	Ensure a directory exists, creating it if necessary.

	Args:
		path: Directory path as string or Path object

	Returns:
		Path object of the directory
	"""
	path_obj = Path(path) if isinstance(path, str) else path
	path_obj.mkdir(parents=True, exist_ok=True)
	return path_obj


def safe_delete_file(file_path: str | Path) -> bool:
	"""
	Safely delete a file if it exists.

	Args:
		file_path: File path as string or Path object

	Returns:
		True if file was deleted, False if it didn't exist
	"""
	try:
		path_obj = Path(file_path) if isinstance(file_path, str) else file_path
		if path_obj.exists() and path_obj.is_file():
			path_obj.unlink()
			return True
		return False
	except Exception:
		return False


def format_error_response(code: str, message: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
	"""
	Format error response in standard structure.

	Args:
		code: Error code
		message: Error message
		details: Additional error details

	Returns:
		Formatted error response dict
	"""
	return {
		'error': {
			'code': code,
			'message': message,
			'details': details or {},
			'timestamp': datetime.utcnow().isoformat() + 'Z',
		}
	}


def truncate_text(text: str, max_length: int = 100) -> str:
	"""
	Truncate text to a maximum length, adding ellipsis if needed.

	Args:
		text: Text to truncate
		max_length: Maximum length

	Returns:
		Truncated text
	"""
	if len(text) <= max_length:
		return text
	return text[:max_length - 3] + '...'
