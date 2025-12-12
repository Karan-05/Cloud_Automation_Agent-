"""
Browser profile manager service.
"""
import logging
import shutil
from pathlib import Path
from django.conf import settings
from core.utils import ensure_directory_exists

logger = logging.getLogger(__name__)


class ProfileManager:
	"""
	Manages browser profile directories for session persistence.
	"""

	def __init__(self):
		self.profiles_dir = Path(settings.BROWSER_PROFILE_DIR)
		ensure_directory_exists(self.profiles_dir)

	def create_profile(self, session_id: str) -> str:
		"""
		Create a new browser profile directory.

		Args:
			session_id: Session ID to create profile for

		Returns:
			Path to profile directory
		"""
		profile_path = self.profiles_dir / str(session_id)
		ensure_directory_exists(profile_path)

		logger.info(f"Created profile directory for session {session_id}")
		return str(profile_path)

	def get_profile_path(self, session_id: str) -> str | None:
		"""
		Get path to existing profile directory.

		Args:
			session_id: Session ID

		Returns:
			Path to profile directory, or None if doesn't exist
		"""
		profile_path = self.profiles_dir / str(session_id)

		if profile_path.exists():
			return str(profile_path)
		return None

	def delete_profile(self, session_id: str) -> bool:
		"""
		Delete a browser profile directory.

		Args:
			session_id: Session ID

		Returns:
			True if profile was deleted
		"""
		profile_path = self.profiles_dir / str(session_id)

		if profile_path.exists():
			try:
				shutil.rmtree(profile_path)
				logger.info(f"Deleted profile for session {session_id}")
				return True
			except Exception as e:
				logger.error(f"Failed to delete profile: {e}")
				return False
		return False

	def profile_exists(self, session_id: str) -> bool:
		"""
		Check if profile directory exists.

		Args:
			session_id: Session ID

		Returns:
			True if profile exists
		"""
		profile_path = self.profiles_dir / str(session_id)
		return profile_path.exists()


# Singleton instance
profile_manager = ProfileManager()
