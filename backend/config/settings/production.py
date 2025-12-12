"""
Production settings for Cloud Console Manager backend.
For use in deployed desktop application.
"""
from .base import *

DEBUG = False

ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')

# Security settings for production
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# Production logging
LOGGING = {
	'version': 1,
	'disable_existing_loggers': False,
	'formatters': {
		'standard': {
			'format': '{levelname} {asctime} {module} {message}',
			'style': '{',
		},
	},
	'handlers': {
		'file': {
			'class': 'logging.handlers.RotatingFileHandler',
			'filename': BASE_DIR / 'logs' / 'django.log',
			'maxBytes': 10485760,  # 10MB
			'backupCount': 5,
			'formatter': 'standard',
		},
		'console': {
			'class': 'logging.StreamHandler',
			'formatter': 'standard',
		},
	},
	'root': {
		'handlers': ['file', 'console'],
		'level': 'WARNING',
	},
	'loggers': {
		'django': {
			'handlers': ['file', 'console'],
			'level': 'WARNING',
			'propagate': False,
		},
		'apps': {
			'handlers': ['file', 'console'],
			'level': 'INFO',
			'propagate': False,
		},
	},
}

# Create logs directory if it doesn't exist
LOGS_DIR = BASE_DIR / 'logs'
LOGS_DIR.mkdir(exist_ok=True)

# For production with Redis channel layer (optional)
# CHANNEL_LAYERS = {
#     'default': {
#         'BACKEND': 'channels_redis.core.RedisChannelLayer',
#         'CONFIG': {
#             'hosts': [('127.0.0.1', 6379)],
#         },
#     },
# }
