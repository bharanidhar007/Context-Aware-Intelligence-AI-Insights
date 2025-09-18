import os, json, threading
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .models import Report, MemoryItem
from .serializers import ReportSerializer, MemorySerializer
from .agent import InsightsAgent
from .tasks import generate_report_task

AGENT = None
def get_agent():
    global AGENT
    if AGENT is None:
        AGENT = InsightsAgent(os.getenv('DATABASE_URL'), os.getenv('OPENAI_API_KEY'), os.getenv('VECTOR_TABLE_NAME','memory_vectors'))
    return AGENT

@api_view(['GET'])
def api_root(request):
    return Response({'status':'ok','version':'mvp-1'})

@api_view(['POST'])
def create_report(request):
    data = request.data
    r = Report.objects.create(competitor=data.get('competitor'), domain=data.get('domain'), email=data.get('email'))
    # use celery task
    generate_report_task.delay(r.id, data)
    return Response({'id': r.id, 'status': r.status})

@api_view(['GET'])
def get_report(request, pk):
    try:
        r = Report.objects.get(id=pk)
    except Report.DoesNotExist:
        return Response({'error':'not found'}, status=status.HTTP_404_NOT_FOUND)
    return Response(ReportSerializer(r).data)

@api_view(['POST'])
def query_agent(request):
    payload = request.data
    agent = get_agent()
    out = agent.handle_message(user_id=payload.get('user_id','anon'), facility_id=payload.get('facility_id'), message=payload.get('message'), session_id=payload.get('session_id'))
    return Response(out)

@api_view(['POST'])
def add_memory(request):
    data = request.data
    m = MemoryItem.objects.create(facility_id=data.get('facility_id'), content=data.get('content'), metadata=data.get('metadata', {}))
    return Response(MemorySerializer(m).data)
