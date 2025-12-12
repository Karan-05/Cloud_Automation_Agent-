"""
Task management URL patterns.
"""
from django.urls import path
from apps.tasks import views

urlpatterns = [
	path('', views.tasks_root, name='tasks-root'),
	path('submit/', views.create_task, name='create-task'),
	path('<uuid:task_id>/', views.get_task, name='get-task'),
	path('<uuid:task_id>/execute/', views.execute_task, name='execute-task'),
	path('<uuid:task_id>/approve/', views.approve_task, name='approve-task'),
	path('<uuid:task_id>/screenshots/', views.get_task_screenshots, name='task-screenshots'),
	path('<uuid:task_id>/comments/', views.task_comments, name='task-comments'),
	path('<uuid:task_id>/evidence/', views.get_task_evidence, name='task-evidence'),
	path('<uuid:task_id>/report/', views.download_task_report, name='task-report'),
	path('current/', views.get_current_task, name='current-task'),
	path('<uuid:task_id>/pause/', views.pause_task, name='pause-task'),
	path('<uuid:task_id>/resume/', views.resume_task, name='resume-task'),
	path('<uuid:task_id>/cancel/', views.cancel_task, name='cancel-task'),
]
