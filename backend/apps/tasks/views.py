"""
Task management views.
"""
import csv
import io
import logging
from asgiref.sync import async_to_sync
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from apps.tasks.models import Task, TaskComment
from apps.tasks.serializers import (
	TaskSerializer,
	TaskCreateSerializer,
	TaskListSerializer,
	TaskCommentSerializer,
)
from apps.tasks.services import task_queue as task_queue_module
from apps.tasks.services import task_executor as task_executor_module
from apps.tasks.services.real_agent import plan_task
from apps.sessions.models import BrowserSession
from apps.governance.services import audit_logger, secret_manager
from core.exceptions import (
	NoActiveSessionError,
	TaskNotFoundError,
	TaskAlreadyCompletedError,
)

logger = logging.getLogger(__name__)

SENSITIVE_KEYWORDS = ['delete', 'terminate', 'shutdown', 'destroy', 'remove']


def _get_task_queue():
	return task_queue_module.task_queue


def _get_task_executor():
	return task_executor_module.task_executor


def _get_active_session():
	return BrowserSession.get_active_session()


def _get_actor_role():
	session = _get_active_session()
	return session.user_role if session else 'analyst'


def _create_task(request):
	try:
		serializer = TaskCreateSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)

		session = _get_active_session()
		if not session:
			raise NoActiveSessionError()

		command = serializer.validated_data['command']
		plan = plan_task(command, session.user_role)
		plan_steps = plan.short_steps()
		business_summary = secret_manager.redact_text(serializer.validated_data.get('business_summary', ''))
		is_dry_run = serializer.validated_data.get('is_dry_run', False)

		task = Task.objects.create(
			session=session,
			command=command,
			status=Task.STATUS_PENDING,
			plan_steps=plan_steps,
			is_dry_run=is_dry_run,
			business_summary=business_summary,
			created_by_role=session.user_role,
			task_type=plan.task_type,
			plan_context=plan.model_dump(),
			is_supported=plan.supported,
			unsupported_reason=plan.reason,
		)

		keyword_risk = any(keyword in command.lower() for keyword in SENSITIVE_KEYWORDS)
		risk_requires_approval = plan.risk_level in {'medium', 'high'} and session.user_role != 'admin'
		task.requires_approval = keyword_risk or risk_requires_approval
		if not task.is_supported:
			task.status = Task.STATUS_PENDING
			task.approved = False
			task.save(update_fields=['status', 'approved'])
		elif task.requires_approval and session.user_role != 'admin':
			task.mark_approval_required()
		else:
			task.mark_auto_approved()

		audit_logger.log(
			event_type='task.created',
			message=f"{session.user_role} submitted task {task.id}",
			session=session,
			task=task,
			actor_role=session.user_role,
			metadata={
				'dry_run': task.is_dry_run,
				'requires_approval': task.requires_approval,
				'plan_steps': plan_steps,
				'task_type': task.task_type,
				'is_supported': task.is_supported,
			},
		)

		response_serializer = TaskSerializer(task)
		return Response({
			'message': 'Task created successfully',
			'task': response_serializer.data,
		}, status=status.HTTP_201_CREATED)

	except ValidationError as exc:
		return Response(exc.detail, status=status.HTTP_400_BAD_REQUEST)
	except NoActiveSessionError as e:
		return Response({'error': str(e)}, status=status.HTTP_409_CONFLICT)
	except Exception as e:
		logger.error(f"Failed to create task: {e}", exc_info=True)
		return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def _list_tasks(request):
	tasks = Task.objects.all()

	status_filter = request.query_params.get('status')
	if status_filter:
		tasks = tasks.filter(status=status_filter)

	task_type = request.query_params.get('task_type')
	if task_type:
		tasks = tasks.filter(task_type=task_type)

	session_id = request.query_params.get('session_id')
	if session_id:
		tasks = tasks.filter(session_id=session_id)

	session = _get_active_session()
	if session and session.user_role != 'admin':
		tasks = tasks.filter(created_by_role=session.user_role)

	paginator = PageNumberPagination()
	paginated_tasks = paginator.paginate_queryset(tasks, request)

	serializer = TaskListSerializer(paginated_tasks, many=True)
	return paginator.get_paginated_response(serializer.data)


@api_view(['GET', 'POST'])
def tasks_root(request):
	"""
	List tasks or create a new one.
	GET /api/tasks/
	POST /api/tasks/
	"""
	if request.method == 'GET':
		return _list_tasks(request)
	return _create_task(request)


@api_view(['POST'])
def create_task(request):
	"""
	Legacy submit endpoint.
	POST /api/tasks/submit/
	"""
	return _create_task(request)


@api_view(['GET'])
def get_task(request, task_id):
	"""
	Get specific task details.
	GET /api/tasks/{id}/
	"""
	task = get_object_or_404(Task, id=task_id)
	serializer = TaskSerializer(task)
	return Response(serializer.data)


@api_view(['GET'])
def get_current_task(request):
	"""
	Get currently running task.
	GET /api/tasks/current/
	"""
	task = Task.get_current_task()

	if task:
		serializer = TaskSerializer(task)
		return Response({
			'has_current_task': True,
			'task': serializer.data,
		})
	else:
		return Response({
			'has_current_task': False,
			'task': None,
		})


@api_view(['POST'])
def execute_task(request, task_id):
	"""
	Trigger task execution from Run step.
	POST /api/tasks/{id}/execute/
	"""
	task = get_object_or_404(Task, id=task_id)

	if task.status not in [Task.STATUS_PENDING, Task.STATUS_APPROVED]:
		return Response({
			'error': 'Task is not pending execution'
		}, status=status.HTTP_409_CONFLICT)

	if not task.session.is_active:
		return Response({
			'error': 'The associated session is not active'
		}, status=status.HTTP_409_CONFLICT)

	if not task.is_supported:
		return Response({
			'error': task.unsupported_reason or 'Task not supported for automation yet.'
		}, status=status.HTTP_400_BAD_REQUEST)

	if task.requires_approval and not task.approved:
		return Response({
			'error': 'Task requires approval before execution'
		}, status=status.HTTP_409_CONFLICT)

	queue = _get_task_queue()
	executor = _get_task_executor()

	if queue.contains(task.id):
		return Response({
			'message': 'Task already queued',
			'task': TaskSerializer(task).data,
		})

	queue.enqueue(task)

	if not executor.is_executing():
		next_task = queue.dequeue()
		if next_task:
			executor.start_execution(next_task)

	audit_logger.log(
		event_type='task.execution_scheduled',
		message=f"{_get_actor_role()} scheduled execution for {task.id}",
		session=task.session,
		task=task,
		actor_role=_get_actor_role(),
	)

	return Response({
		'message': 'Task execution scheduled',
		'task': TaskSerializer(task).data,
	})


@api_view(['POST'])
def pause_task(request, task_id):
	"""
	Pause task execution.
	POST /api/tasks/{id}/pause/
	"""
	try:
		task = Task.objects.filter(id=task_id).first()
		if not task:
			return Response({
				'error': 'Task not found'
			}, status=status.HTTP_404_NOT_FOUND)

		if task.status != 'running':
			return Response({
				'error': 'Task is not currently running'
			}, status=status.HTTP_409_CONFLICT)

		# Pause through agent manager
		from apps.agents.services.agent_manager import agent_manager
		async_to_sync(agent_manager.pause_execution)()

		task.status = 'paused'
		task.save()

		audit_logger.log(
			event_type='task.paused',
			message=f"{_get_actor_role()} paused task {task.id}",
			task=task,
			session=task.session,
			actor_role=_get_actor_role(),
		)

		return Response({
			'message': 'Task paused successfully',
		})

	except Exception as e:
		logger.error(f"Failed to pause task: {e}", exc_info=True)
		return Response({
			'error': str(e)
		}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
def resume_task(request, task_id):
	"""
	Resume paused task.
	POST /api/tasks/{id}/resume/
	"""
	try:
		task = Task.objects.filter(id=task_id).first()
		if not task:
			return Response({
				'error': 'Task not found'
			}, status=status.HTTP_404_NOT_FOUND)

		if task.status != 'paused':
			return Response({
				'error': 'Task is not currently paused'
			}, status=status.HTTP_409_CONFLICT)

		# Resume through agent manager
		from apps.agents.services.agent_manager import agent_manager
		async_to_sync(agent_manager.resume_execution)()

		task.status = 'running'
		task.save()

		audit_logger.log(
			event_type='task.resumed',
			message=f"{_get_actor_role()} resumed task {task.id}",
			task=task,
			session=task.session,
			actor_role=_get_actor_role(),
		)

		return Response({
			'message': 'Task resumed successfully',
		})

	except Exception as e:
		logger.error(f"Failed to resume task: {e}", exc_info=True)
		return Response({
			'error': str(e)
		}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
def cancel_task(request, task_id):
	"""
	Cancel/abort task.
	POST /api/tasks/{id}/cancel/
	"""
	try:
		task = Task.objects.filter(id=task_id).first()
		if not task:
			return Response({
				'error': 'Task not found'
			}, status=status.HTTP_404_NOT_FOUND)

		if task.status in ['completed', 'failed']:
			raise TaskAlreadyCompletedError()

		# Cancel through agent manager
		from apps.agents.services.agent_manager import agent_manager
		async_to_sync(agent_manager.stop_execution)()

		task.mark_cancelled('Task cancelled by user')

		audit_logger.log(
			event_type='task.cancelled',
			message=f"{_get_actor_role()} cancelled task {task.id}",
			task=task,
			session=task.session,
			actor_role=_get_actor_role(),
		)

		return Response({
			'message': 'Task cancelled successfully',
		})

	except TaskAlreadyCompletedError as e:
		return Response({
			'error': str(e)
		}, status=status.HTTP_409_CONFLICT)
	except Exception as e:
		logger.error(f"Failed to cancel task: {e}", exc_info=True)
		return Response({
			'error': str(e)
		}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
def approve_task(request, task_id):
	"""Approve a pending task (admin only)."""
	session = _get_active_session()
	if not session or session.user_role != 'admin':
		return Response({'error': 'Admin role required'}, status=status.HTTP_403_FORBIDDEN)

	task = get_object_or_404(Task, id=task_id)
	task.mark_auto_approved()

	audit_logger.log(
		event_type='task.approved',
		message=f"Admin approved task {task.id}",
		session=session,
		task=task,
		actor_role=session.user_role,
	)

	return Response({'message': 'Task approved'}, status=status.HTTP_200_OK)


@api_view(['GET', 'POST'])
def task_comments(request, task_id):
	task = get_object_or_404(Task, id=task_id)
	if request.method == 'GET':
		comments = task.comments.all()
		serializer = TaskCommentSerializer(comments, many=True)
		return Response(serializer.data)

	session = _get_active_session()
	if not session:
		return Response({'error': 'Active session required'}, status=status.HTTP_409_CONFLICT)

	serializer = TaskCommentSerializer(data=request.data)
	serializer.is_valid(raise_exception=True)
	TaskComment.objects.create(
		task=task,
		author_role=session.user_role,
		message=secret_manager.redact_text(serializer.validated_data['message']),
	)

	audit_logger.log(
		event_type='task.comment',
		message=f"{session.user_role} commented on task {task.id}",
		session=session,
		task=task,
		actor_role=session.user_role,
	)

	return Response({'message': 'Comment added'}, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def get_task_evidence(request, task_id):
	"""Return evidence bundle (plan, screenshots, comments)."""
	task = get_object_or_404(Task, id=task_id)

	from apps.screenshots.models import Screenshot
	from apps.screenshots.serializers import ScreenshotSerializer
	screenshots = Screenshot.objects.filter(task=task).order_by('timestamp')
	serializer = ScreenshotSerializer(screenshots, many=True, context={'request': request})

	comments = TaskCommentSerializer(task.comments.all(), many=True).data

	return Response({
		'task': TaskSerializer(task).data,
		'screenshots': serializer.data,
		'comments': comments,
	})


@api_view(['GET'])
def download_task_report(request, task_id):
	"""Generate a CSV report for business stakeholders."""
	task = get_object_or_404(Task, id=task_id)
	buffer = io.StringIO()
	writer = csv.writer(buffer)
	writer.writerow(['Task ID', str(task.id)])
	writer.writerow(['Command', task.command])
	writer.writerow(['Status', task.status])
	writer.writerow(['Dry Run', task.is_dry_run])
	writer.writerow(['Requires Approval', task.requires_approval])
	writer.writerow(['Approved', task.approved])
	writer.writerow(['Plan Steps'] + task.plan_steps)
	writer.writerow(['Result', task.result_summary or ''])

	response = HttpResponse(buffer.getvalue(), content_type='text/csv')
	response['Content-Disposition'] = f'attachment; filename="task-{task.id}.csv"'
	return response


@api_view(['GET'])
def get_task_screenshots(request, task_id):
	"""
	Get screenshots for a specific task.
	GET /api/tasks/{id}/screenshots/
	"""
	try:
		task = get_object_or_404(Task, id=task_id)

		from apps.screenshots.models import Screenshot
		from apps.screenshots.serializers import ScreenshotSerializer

		screenshots = Screenshot.objects.filter(task=task).order_by('timestamp')
		serializer = ScreenshotSerializer(screenshots, many=True, context={'request': request})

		return Response({
			'task_id': str(task.id),
			'screenshots': serializer.data,
		})

	except Exception as e:
		logger.error(f"Failed to get task screenshots: {e}", exc_info=True)
		return Response({
			'error': str(e)
		}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
