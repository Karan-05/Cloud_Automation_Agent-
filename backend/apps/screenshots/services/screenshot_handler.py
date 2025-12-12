"""
Screenshot handler service for capturing and storing screenshots.
"""
import logging
from pathlib import Path
from django.conf import settings
from PIL import Image, ImageDraw, ImageFont
from apps.screenshots.models import Screenshot
from apps.tasks.models import Task
from core.utils import ensure_directory_exists

logger = logging.getLogger(__name__)


class ScreenshotHandler:
	"""
	Manages screenshot capture and storage.
	"""

	def __init__(self):
		self.screenshots_dir = Path(settings.SCREENSHOTS_DIR)
		ensure_directory_exists(self.screenshots_dir)

	async def capture(
		self,
		task: Task,
		step: int,
		action_desc: str,
		browser_page,
		url: str
	) -> Screenshot:
		"""
		Capture and store a screenshot.

		Args:
			task: Task instance
			step: Step number
			action_desc: Action description
			browser_page: Browser page object for screenshot
			url: Current URL

		Returns:
			Created Screenshot instance
		"""
		try:
			# Generate filename
			filename = f'task_{task.id}_step_{step}.png'
			file_path = self.screenshots_dir / filename

			# Capture screenshot from browser
			# This will be implemented when we integrate with browser-use
			# For now, we'll just create the record
			screenshot_data = await browser_page.screenshot()

			# Save to file
			file_path.write_bytes(screenshot_data)

			# Create database record
			screenshot = Screenshot.objects.create(
				task=task,
				step_number=step,
				file_path=str(file_path),
				action_description=action_desc,
				url_at_capture=url
			)

			logger.info(f"Captured screenshot for task {task.id}, step {step}")
			return screenshot

		except Exception as e:
			logger.error(f"Failed to capture screenshot: {e}", exc_info=True)
			raise

	def create_placeholder_screenshot(
		self,
		task: Task,
		step: int,
		action_desc: str,
		url: str
	) -> Screenshot:
		"""
		Create a placeholder screenshot file for mock execution.
		"""
		filename = f'task_{task.id}_step_{step}_placeholder.png'
		file_path = self.screenshots_dir / filename

		width, height = 1280, 720
		image = Image.new('RGB', (width, height), color=(15, 23, 42))
		draw = ImageDraw.Draw(image)
		font = ImageFont.load_default()
		text = (
			f"Cloud Console Manager (mock)\n\n"
			f"Task: {task.command}\n"
			f"Step: {step}\n"
			f"{action_desc}"
		)
		draw.multiline_text((40, 80), text, fill=(255, 255, 255), font=font, spacing=12)
		image.save(file_path, format='PNG')

		screenshot = Screenshot.objects.create(
			task=task,
			step_number=step,
			file_path=str(file_path),
			action_description=action_desc,
			url_at_capture=url,
		)

		logger.info(f"Created placeholder screenshot for task {task.id}, step {step}")
		return screenshot

	def get_screenshot_path(self, screenshot_id: str) -> Path | None:
		"""
		Get file path for a screenshot.

		Args:
			screenshot_id: Screenshot ID

		Returns:
			Path to screenshot file, or None if not found
		"""
		try:
			screenshot = Screenshot.objects.get(id=screenshot_id)
			path = Path(screenshot.file_path)

			if path.exists():
				return path
			else:
				logger.warning(f"Screenshot file not found: {path}")
				return None

		except Screenshot.DoesNotExist:
			logger.warning(f"Screenshot not found: {screenshot_id}")
			return None

	def get_task_screenshots(self, task_id: str) -> list[Screenshot]:
		"""
		Get all screenshots for a task.

		Args:
			task_id: Task ID

		Returns:
			List of Screenshot instances
		"""
		return list(Screenshot.objects.filter(task_id=task_id).order_by('step_number'))

	def delete_screenshot(self, screenshot_id: str) -> bool:
		"""
		Delete a screenshot and its file.

		Args:
			screenshot_id: Screenshot ID

		Returns:
			True if deleted successfully
		"""
		try:
			screenshot = Screenshot.objects.get(id=screenshot_id)
			file_path = Path(screenshot.file_path)

			# Delete file
			if file_path.exists():
				file_path.unlink()

			# Delete database record
			screenshot.delete()

			logger.info(f"Deleted screenshot {screenshot_id}")
			return True

		except Screenshot.DoesNotExist:
			logger.warning(f"Screenshot not found: {screenshot_id}")
			return False
		except Exception as e:
			logger.error(f"Failed to delete screenshot: {e}")
			return False


# Singleton instance
screenshot_handler = ScreenshotHandler()
