import os
from celery import Celery
from datetime import timedelta
 
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'aavanam.settings')
app = Celery('aavanam')
app.config_from_object('django.conf:settings', namespace='CELERY')
 
app.conf.timezone = 'Europe/London'
 
app.conf.beat_schedule = {
    "zuva_process": {
        "task": "repository.tasks.run_expiry_notifications",
        "schedule": timedelta(minutes=1),
    },
}
 
app.autodiscover_tasks()
