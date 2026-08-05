import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE','AI_detection_sentence_maker.settings')
app = Celery('AI_detection_sentence_maker')
app.config_from_object('django.conf:settings', namespace ='CELERY')
app.autodiscover_tasks()
