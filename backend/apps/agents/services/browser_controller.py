"""
Browser controller service for managing browser-use Browser instance.
"""
import logging
from typing import Optional, Any
from pathlib import Path
from django.conf import settings

logger = logging.getLogger(__name__)


class BrowserController:
	"""
	Wraps browser-use Browser class with additional functionality.
	Manages browser configuration, CDP exposure, and cookie persistence.
	"""

	def __init__(self):
		self.browser: Optional[Any] = None
		self.cdp_port = settings.BROWSER_CDP_PORT

	async def create_browser(
		self,
		profile_path: str,
		cookies_path: str | None = None,
		headless: bool = False
	):
		"""
		Create Browser instance with persistence configuration.

		Args:
			profile_path: Path to browser profile directory
			cookies_path: Path to cookies file (optional)
			headless: Whether to run in headless mode

		Returns:
			Browser instance
		"""
		try:
			from browser_use import Browser

			# Create browser with CDP exposed
			self.browser = Browser(
				headless=headless,
				user_data_dir=profile_path,
				args=[
					f'--remote-debugging-port={self.cdp_port}',
					'--disable-blink-features=AutomationControlled',
				],
				keep_alive=True,
			)

			# Load cookies if provided
			if cookies_path:
				await self._load_cookies(cookies_path)

			logger.info(f"Browser created with CDP on port {self.cdp_port}")
			return self.browser

		except Exception as e:
			logger.error(f"Failed to create browser: {e}", exc_info=True)
			raise

	def get_cdp_endpoint(self) -> str:
		"""
		Get WebSocket endpoint for CDP connection.

		Returns:
			WebSocket endpoint URL
		"""
		return f'ws://localhost:{self.cdp_port}/devtools/browser'

	def get_debug_port(self) -> int:
		"""
		Get Chrome DevTools port number.

		Returns:
			CDP port number
		"""
		return self.cdp_port

	async def inject_user_click(self, x: int, y: int) -> None:
		"""
		Forward user click to browser page.

		Args:
			x: X coordinate
			y: Y coordinate
		"""
		if not self.browser:
			logger.warning("Browser not initialized")
			return

		try:
			# Get current page
			page = await self.browser.get_current_page()
			if page:
				await page.mouse.click(x, y)
				logger.debug(f"Injected user click at ({x}, {y})")
		except Exception as e:
			logger.error(f"Failed to inject click: {e}")

	async def save_cookies(self) -> list[dict]:
		"""
		Export current browser cookies.

		Returns:
			List of cookie dictionaries
		"""
		if not self.browser:
			logger.warning("Browser not initialized")
			return []

		try:
			# Get current context
			context = await self.browser.get_current_context()
			if context:
				cookies = await context.cookies()
				logger.info(f"Exported {len(cookies)} cookies")
				return cookies
			return []
		except Exception as e:
			logger.error(f"Failed to save cookies: {e}")
			return []

	async def _load_cookies(self, cookies_path: str) -> None:
		"""
		Load cookies into browser.

		Args:
			cookies_path: Path to cookies file
		"""
		if not self.browser:
			logger.warning("Browser not initialized")
			return

		try:
			from apps.sessions.services.cookie_manager import cookie_manager

			# Extract session ID from cookies path
			session_id = Path(cookies_path).stem.replace('.cookies', '')

			# Load cookies
			cookies = cookie_manager.load_cookies(session_id)
			if cookies:
				context = await self.browser.get_current_context()
				if context:
					await context.add_cookies(cookies)
					logger.info(f"Loaded {len(cookies)} cookies into browser")
		except Exception as e:
			logger.error(f"Failed to load cookies: {e}")

	async def check_gcp_login_status(self) -> bool:
		"""
		Detect if user is logged into GCP.

		Returns:
			True if logged in
		"""
		if not self.browser:
			return False

		try:
			page = await self.browser.get_current_page()
			if page:
				# Check for GCP console elements
				url = page.url
				if 'console.cloud.google.com' in url:
					# Check if on a project page (indicates login)
					return '/project/' in url or '/home' in url
			return False
		except Exception as e:
			logger.error(f"Failed to check login status: {e}")
			return False

	async def close(self) -> None:
		"""Close the browser."""
		if self.browser:
			try:
				await self.browser.close()
				logger.info("Browser closed")
			except Exception as e:
				logger.error(f"Failed to close browser: {e}")
			finally:
				self.browser = None


# Singleton instance
browser_controller = BrowserController()
