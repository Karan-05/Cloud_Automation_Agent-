"""
Serializers for screenshot management.
"""
from rest_framework import serializers
from apps.screenshots.models import Screenshot


class ScreenshotSerializer(serializers.ModelSerializer):
	"""Serializer for Screenshot model."""
	image_url = serializers.SerializerMethodField()
	file_path = serializers.SerializerMethodField()
	metadata = serializers.SerializerMethodField()

	class Meta:
		model = Screenshot
		fields = [
			'id',
			'task',
			'step_number',
			'action_description',
			'url_at_capture',
			'timestamp',
			'image_url',
			'file_path',
			'metadata',
		]
		read_only_fields = ['id', 'timestamp', 'image_url', 'file_path', 'metadata']

	def _build_image_url(self, obj):
		request = self.context.get('request')
		if request:
			return request.build_absolute_uri(f'/api/screenshots/{obj.id}/image/')
		return f'/api/screenshots/{obj.id}/image/'

	def get_image_url(self, obj):
		"""Generate URL for the screenshot image."""
		return self._build_image_url(obj)

	def get_file_path(self, obj):
		"""
		Expose a public-facing path for compatibility with the frontend contract.
		"""
		return self._build_image_url(obj)

	def get_metadata(self, obj):
		return {
			'action': obj.action_description,
			'url': obj.url_at_capture,
		}
