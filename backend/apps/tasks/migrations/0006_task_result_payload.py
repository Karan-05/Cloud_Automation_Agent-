from django.db import migrations, models


class Migration(migrations.Migration):

	dependencies = [
		('tasks', '0005_task_is_supported_task_plan_context_task_task_type_and_more'),
	]

	operations = [
		migrations.AddField(
			model_name='task',
			name='result_payload',
			field=models.JSONField(blank=True, default=dict),
		),
	]
