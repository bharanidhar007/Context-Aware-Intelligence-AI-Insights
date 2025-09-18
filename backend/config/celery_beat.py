from celery.schedules import crontab
CELERY_BEAT_SCHEDULE = {
    'daily-memory-cleanup': {
        'task': 'insights.tasks.daily_cleanup',
        'schedule': crontab(hour=3, minute=0),
        'args': ()
    }
}
