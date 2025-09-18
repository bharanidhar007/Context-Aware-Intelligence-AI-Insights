from fastapi import FastAPI
from pydantic import BaseModel
import os, json
from insights_agent import InsightsAgent

app = FastAPI(title='Manufacturing AI Insights - FastAPI')

agent = InsightsAgent(os.getenv('DATABASE_URL','postgres://postgres:example@db:5432/manufacturing'), os.getenv('OPENAI_API_KEY'), os.getenv('VECTOR_TABLE_NAME','memory_vectors'))

class QueryIn(BaseModel):
    user_id: str = 'anon'
    facility_id: str = None
    message: str
    session_id: str = None

@app.post('/api/query/')
def query_agent(payload: QueryIn):
    out = agent.handle_message(payload.user_id, payload.facility_id, payload.message, payload.session_id)
    return out

@app.get('/')
def root():
    return {'status':'ok'}
