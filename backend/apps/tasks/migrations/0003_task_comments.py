"\"\"\"Add TaskComment model.\"\"\""
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

	dependencies = [
		('tasks', '0002_task_planning_fields'),
	]

	operations = [
		migrations.CreateModel(
			name='TaskComment',
			fields=[
				('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
				('author_role', models.CharField(default='analyst', max_length=32)),
				('message', models.TextField()),
				('created_at', models.DateTimeField(auto_now_add=True)),
				('task', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='comments', to='tasks.task')),
			],
			options={
				'db_table': 'task_comments',
				'ordering': ['created_at'],
			},
		),
	]
