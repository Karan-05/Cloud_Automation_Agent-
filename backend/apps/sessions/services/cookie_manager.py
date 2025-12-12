"""
Cookie manager service for browser session persistence.
"""
import json
import logging
from pathlib import Path
from cryptography.fernet import Fernet
from django.conf import settings
from core.utils import ensure_directory_exists, safe_delete_file

logger = logging.getLogger(__name__)


class CookieManager:
	"""
	Handles cookie persistence for auto-login.
	Encrypts cookies at rest for security.
	"""

	def __init__(self):
		self.cookies_dir = Path(settings.BROWSER_COOKIES_DIR)
		ensure_directory_exists(self.cookies_dir)

		# Generate or load encryption key
		self._encryption_key = self._get_or_create_key()
		self._cipher = Fernet(self._encryption_key)

	def _get_or_create_key(self) -> bytes:
		"""Get or create encryption key for cookies."""
		key_file = self.cookies_dir / '.key'

		if key_file.exists():
			return key_file.read_bytes()
		else:
			key = Fernet.generate_key()
			key_file.write_bytes(key)
			# Restrict permissions on key file
			key_file.chmod(0o600)
			return key

	def save_cookies(self, cookies: list[dict], session_id: str) -> str:
		"""
		Save browser cookies to encrypted storage.

		Args:
			cookies: List of cookie dictionaries from browser
			session_id: Session ID to associate cookies with

		Returns:
			Path to saved cookies file
		"""
		try:
			cookie_file = self.cookies_dir / f'{session_id}.cookies'

			# Serialize and encrypt cookies
			cookies_json = json.dumps(cookies)
			encrypted_data = self._cipher.encrypt(cookies_json.encode())

			# Write encrypted data
			cookie_file.write_bytes(encrypted_data)
			cookie_file.chmod(0o600)

			logger.info(f"Saved {len(cookies)} cookies for session {session_id}")
			return str(cookie_file)
		except Exception as e:
			logger.error(f"Failed to save cookies: {e}")
			raise

	def load_cookies(self, session_id: str) -> list[dict] | None:
		"""
		Load and decrypt cookies for a session.

		Args:
			session_id: Session ID to load cookies for

		Returns:
			List of cookie dictionaries, or None if not found
		"""
		try:
			cookie_file = self.cookies_dir / f'{session_id}.cookies'

			if not cookie_file.exists():
				logger.warning(f"No cookies found for session {session_id}")
				return None

			# Read and decrypt
			encrypted_data = cookie_file.read_bytes()
			decrypted_data = self._cipher.decrypt(encrypted_data)
			cookies = json.loads(decrypted_data.decode())

			logger.info(f"Loaded {len(cookies)} cookies for session {session_id}")
			return cookies
		except Exception as e:
			logger.error(f"Failed to load cookies: {e}")
			return None

	def check_validity(self, session_id: str) -> bool:
		"""
		Check if saved cookies exist and are valid.

		Args:
			session_id: Session ID to check

		Returns:
			True if valid cookies exist
		"""
		cookie_file = self.cookies_dir / f'{session_id}.cookies'
		return cookie_file.exists()

	def clear_cookies(self, session_id: str) -> bool:
		"""
		Remove stored cookies for a session.

		Args:
			session_id: Session ID to clear cookies for

		Returns:
			True if cookies were deleted
		"""
		cookie_file = self.cookies_dir / f'{session_id}.cookies'
		deleted = safe_delete_file(cookie_file)

		if deleted:
			logger.info(f"Cleared cookies for session {session_id}")
		return deleted


# Singleton instance
cookie_manager = CookieManager()
