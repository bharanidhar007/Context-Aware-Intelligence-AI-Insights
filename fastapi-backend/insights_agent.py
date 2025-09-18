# This is a simplified copy of the Django agent to be used with FastAPI.
import os, json, time
from sqlalchemy import create_engine, inspect, text
from langchain.chat_models import ChatOpenAI
from langchain.embeddings.openai import OpenAIEmbeddings
from langchain.vectorstores.pgvector import PGVector
from langchain.prompts import PromptTemplate
import pandas as pd
import sqlglot

class InsightsAgent:
    def __init__(self, database_url, openai_key, vector_table_name='memory_vectors'):
        self.engine = create_engine(database_url, pool_pre_ping=True)
        self.inspector = inspect(self.engine)
        self.llm = ChatOpenAI(temperature=0, model='gpt-4o-mini', openai_api_key=openai_key)
        self.emb = OpenAIEmbeddings(openai_api_key=openai_key)
        self.vs = PGVector(connection_string=database_url, collection_name=vector_table_name, embedding_function=self.emb)
        self.schema_doc = self._build_schema_description()

    def _build_schema_description(self):
        out = []
        try:
            for table in self.inspector.get_table_names():
                cols = self.inspector.get_columns(table)
                out.append(f"TABLE: {table} - " + ','.join([c['name'] for c in cols]))
        except Exception:
            out.append('schema error')
        return '\n'.join(out)

    def handle_message(self, user_id, facility_id, message, session_id=None):
        # simplified: do not generate SQL here, just return schema and echo message
        return {'echo': message, 'schema_preview': self.schema_doc[:200]}
