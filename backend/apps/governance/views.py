"""
Governance API views (audit logs, metrics).
"""
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.governance.models import AuditLog
from apps.governance.serializers import AuditLogSerializer, MetricsSerializer
from apps.tasks.models import Task


@api_view(['GET'])
def list_logs(request):
	"""Return paginated audit logs."""
	logs = AuditLog.objects.all()[:200]
	serializer = AuditLogSerializer(logs, many=True)
	return Response(serializer.data)


@api_view(['GET'])
def get_metrics(request):
	"""Return aggregate metrics for dashboards."""
	metrics = {
		'total_tasks': Task.objects.count(),
		'pending_tasks': Task.objects.filter(status='pending').count(),
		'running_tasks': Task.objects.filter(status='running').count(),
		'completed_tasks': Task.objects.filter(status='completed').count(),
		'failed_tasks': Task.objects.filter(status='failed').count(),
		'roles': {},
	}
	for role in Task.objects.values_list('created_by_role', flat=True).distinct():
		if role:
			metrics['roles'][role] = Task.objects.filter(created_by_role=role).count()

	serializer = MetricsSerializer(metrics)
	return Response(serializer.data)
