"""
Django base settings for Cloud Console Manager backend.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Build paths inside the project
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Load environment variables from both backend/.env and repo root .env if present
load_dotenv(BASE_DIR / '.env')
load_dotenv(BASE_DIR.parent / '.env')

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-dev-key-change-in-production')
DEBUG = os.environ.get('DJANGO_DEBUG', 'True').lower() == 'true'
ALLOWED_HOSTS = [host.strip() for host in os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1]').split(',') if host.strip()]
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in os.environ.get('DJANGO_CSRF_TRUSTED_ORIGINS', 'http://localhost:3000,http://127.0.0.1:3000').split(',') if origin.strip()]

# Application definition
INSTALLED_APPS = [
	'django.contrib.admin',
	'django.contrib.auth',
	'django.contrib.contenttypes',
	'django.contrib.sessions',
	'django.contrib.messages',
	'django.contrib.staticfiles',

	# Third party apps
	'rest_framework',
	'corsheaders',
	'channels',

	# Local apps
	'apps.agents',
	'apps.tasks',
	'apps.chat',
	'apps.sessions',
	'apps.screenshots',
	'apps.governance',
]

MIDDLEWARE = [
	'django.middleware.security.SecurityMiddleware',
	'corsheaders.middleware.CorsMiddleware',
	'django.contrib.sessions.middleware.SessionMiddleware',
	'django.middleware.common.CommonMiddleware',
	'django.middleware.csrf.CsrfViewMiddleware',
	'django.contrib.auth.middleware.AuthenticationMiddleware',
	'django.contrib.messages.middleware.MessageMiddleware',
	'django.middleware.clickjacking.XFrameOptionsMiddleware',
	'core.middleware.ErrorHandlingMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
	{
		'BACKEND': 'django.template.backends.django.DjangoTemplates',
		'DIRS': [],
		'APP_DIRS': True,
		'OPTIONS': {
			'context_processors': [
				'django.template.context_processors.debug',
				'django.template.context_processors.request',
				'django.contrib.auth.context_processors.auth',
				'django.contrib.messages.context_processors.messages',
			],
		},
	},
]

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

# Database
DEFAULT_SQLITE_PATH = Path(os.environ.get('DJANGO_DB_PATH', BASE_DIR / 'db.sqlite3'))
DATABASES = {
	'default': {
		'ENGINE': 'django.db.backends.sqlite3',
		'NAME': DEFAULT_SQLITE_PATH,
		'ATOMIC_REQUESTS': False,
		'OPTIONS': {
			'timeout': 20,
		},
	}
}

# Ensure Django always sees ATOMIC_REQUESTS flag on every configured DB
for db_config in DATABASES.values():
	db_config.setdefault('ATOMIC_REQUESTS', False)

# Password validation
AUTH_PASSWORD_VALIDATORS = [
	{'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
	{'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
	{'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
	{'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'storage'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# REST Framework configuration
REST_FRAMEWORK = {
	'DEFAULT_RENDERER_CLASSES': [
		'rest_framework.renderers.JSONRenderer',
	],
	'DEFAULT_PARSER_CLASSES': [
		'rest_framework.parsers.JSONParser',
	],
	'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
	'PAGE_SIZE': 50,
	'DATETIME_FORMAT': '%Y-%m-%dT%H:%M:%S.%fZ',
}

# Channels configuration
CHANNEL_LAYERS = {
	'default': {
		'BACKEND': 'channels.layers.InMemoryChannelLayer',
	}
}

# CORS settings (for development with Electron)
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True

# Browser configuration
BROWSER_CDP_PORT = int(os.environ.get('BROWSER_CDP_PORT', 9222))
BROWSER_PROFILE_DIR = os.environ.get('BROWSER_PROFILE_DIR', str(BASE_DIR / 'storage' / 'profiles'))
BROWSER_COOKIES_DIR = os.environ.get('BROWSER_COOKIES_DIR', str(BASE_DIR / 'storage' / 'cookies'))

# Agent configuration
AGENT_MODEL = os.environ.get('AGENT_MODEL', 'ChatBrowserUse')
AGENT_MAX_FAILURES = int(os.environ.get('AGENT_MAX_FAILURES', 5))
AGENT_MAX_RETRIES = int(os.environ.get('AGENT_MAX_RETRIES', 6))
AGENT_USE_MOCK = os.environ.get('AGENT_USE_MOCK', 'true').lower() == 'true'

# Storage configuration
SCREENSHOTS_DIR = os.environ.get('SCREENSHOTS_DIR', str(BASE_DIR / 'storage' / 'screenshots'))
MAX_SCREENSHOTS_PER_TASK = int(os.environ.get('MAX_SCREENSHOTS_PER_TASK', 100))

# WebSocket configuration
WEBSOCKET_HEARTBEAT_INTERVAL = int(os.environ.get('WEBSOCKET_HEARTBEAT_INTERVAL', 30))

# Google Cloud configuration
GOOGLE_CLOUD_PROJECT = os.environ.get('GOOGLE_CLOUD_PROJECT', '')
GOOGLE_CLOUD_LOCATION = os.environ.get('GOOGLE_CLOUD_LOCATION', 'us-central1')
GOOGLE_APPLICATION_CREDENTIALS = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS', '')

# Secret redaction hints (comma separated env)
SECRET_REDACT_HINTS = [
	value.strip()
	for value in os.environ.get('SECRET_REDACT_HINTS', '').split(',')
	if value.strip()
]
