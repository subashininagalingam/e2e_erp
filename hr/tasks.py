from celery import shared_task

from . import services


@shared_task
def close_stale_sessions_task():
    return services.close_stale_sessions()


@shared_task
def lunch_alerts_task():
    return services.run_lunch_alerts()
