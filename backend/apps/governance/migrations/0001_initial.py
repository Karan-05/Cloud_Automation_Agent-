"\"\"\"Initial governance migration.\"\"\""
from django.db import migrations, models
import django.utils.timezone
import django.db.models.deletion


class Migration(migrations.Migration):

	initial = True

	dependencies = [
		('browser_sessions', '0001_initial'),
		('tasks', '0001_initial'),
	]

	operations = [
		migrations.CreateModel(
			name='Secret',
			fields=[
				('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
				('name', models.CharField(max_length=100, unique=True)),
				('value', models.CharField(max_length=500)),
				('redaction_hint', models.CharField(default='***', max_length=50)),
				('created_at', models.DateTimeField(auto_now_add=True)),
			],
			options={
				'db_table': 'secrets',
				'ordering': ['name'],
			},
		),
		migrations.CreateModel(
			name='AuditLog',
			fields=[
				('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
				('event_type', models.CharField(max_length=100)),
				('actor_role', models.CharField(default='unknown', max_length=50)),
				('message', models.CharField(max_length=500)),
				('metadata', models.JSONField(blank=True, default=dict)),
				('created_at', models.DateTimeField(default=django.utils.timezone.now)),
				('session', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='audit_logs', to='browser_sessions.browsersession')),
				('task', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='audit_logs', to='tasks.task')),
			],
			options={
				'db_table': 'audit_logs',
				'ordering': ['-created_at'],
			},
		),
	]
