from celery import shared_task
from .models import MemoryItem
@shared_task
def daily_cleanup():
    # simplistic cleanup: keep last 10k memories
    ids = list(MemoryItem.objects.order_by('-id').values_list('id', flat=True)[10000:])
    if ids:
        MemoryItem.objects.filter(id__in=ids).delete()
