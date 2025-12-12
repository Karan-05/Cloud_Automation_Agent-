"\"\"\"Add planning, dry-run, approval fields to Task.\"\"\""
from django.db import migrations, models


class Migration(migrations.Migration):

	dependencies = [
		('tasks', '0001_initial'),
	]

	operations = [
		migrations.AddField(
			model_name='task',
			name='plan_steps',
			field=models.JSONField(blank=True, default=list),
		),
		migrations.AddField(
			model_name='task',
			name='is_dry_run',
			field=models.BooleanField(default=False),
		),
		migrations.AddField(
			model_name='task',
			name='requires_approval',
			field=models.BooleanField(default=False),
		),
		migrations.AddField(
			model_name='task',
			name='approved',
			field=models.BooleanField(default=False),
		),
		migrations.AddField(
			model_name='task',
			name='created_by_role',
			field=models.CharField(default='analyst', max_length=32),
		),
		migrations.AddField(
			model_name='task',
			name='business_summary',
			field=models.TextField(blank=True, null=True),
		),
	]
