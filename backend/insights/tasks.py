from celery import shared_task
from .models import Report
from .reporting import generate_competitor_report
import traceback

@shared_task
def generate_report_task(report_id, payload):
    try:
        # call reporting generator (scrape + analysis)
        result = generate_competitor_report(payload)
        Report.objects.filter(id=report_id).update(status='done', result=result)
    except Exception as e:
        Report.objects.filter(id=report_id).update(status='failed', result={'error': str(e), 'trace': traceback.format_exc()})
