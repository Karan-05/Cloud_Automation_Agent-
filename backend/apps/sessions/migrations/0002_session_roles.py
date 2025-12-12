"""Add role metadata to BrowserSession."""
from django.db import migrations, models


class Migration(migrations.Migration):

	dependencies = [
		('browser_sessions', '0001_initial'),
	]

	operations = [
		migrations.AddField(
			model_name='browsersession',
			name='user_name',
			field=models.CharField(default='demo', max_length=100),
		),
		migrations.AddField(
			model_name='browsersession',
			name='user_role',
			field=models.CharField(choices=[('admin', 'Admin'), ('analyst', 'Analyst'), ('mlops', 'MLOps'), ('devops', 'DevOps'), ('bo', 'Business Owner')], default='analyst', max_length=32),
		),
		migrations.AddField(
			model_name='browsersession',
			name='permission_grants',
			field=models.JSONField(blank=True, default=dict),
		),
	]
