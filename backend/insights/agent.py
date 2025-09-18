import os, json, time
from sqlalchemy import create_engine, inspect, text
from langchain.chat_models import ChatOpenAI
from langchain.embeddings.openai import OpenAIEmbeddings
from langchain.vectorstores.pgvector import PGVector
from langchain.prompts import PromptTemplate
import pandas as pd
import sqlglot

MAX_SQL_ROWS = 2000
TOP_K_MEMORY = 6

class InsightsAgent:
    def __init__(self, database_url: str, openai_key: str, vector_table_name: str = 'memory_vectors'):
        self.database_url = database_url
        self.engine = create_engine(database_url, pool_pre_ping=True)
        self.inspector = inspect(self.engine)
        self.openai_key = openai_key or os.getenv('OPENAI_API_KEY')
        self.llm = ChatOpenAI(temperature=0, model='gpt-4o-mini', openai_api_key=self.openai_key)
        self.emb = OpenAIEmbeddings(openai_api_key=self.openai_key)
        # Vectorstore backed by pgvector
        self.vs = PGVector(connection_string=database_url, collection_name=vector_table_name, embedding_function=self.emb)
        self.schema_doc = self._build_schema_description()
        self.sql_prompt = PromptTemplate(input_variables=['schema','question','context'], template=self._sql_prompt_text())
        self.insight_prompt = PromptTemplate(input_variables=['evidence','question','context_summary'], template=self._insight_prompt_text())

    def _build_schema_description(self):
        out = []
        try:
            for table_name in self.inspector.get_table_names():
                cols = self.inspector.get_columns(table_name)
                col_desc = ', '.join([f"{c['name']}:{str(c.get('type'))}" for c in cols])
                out.append(f"TABLE: {table_name} — {col_desc}")
        except Exception as e:
            out.append('Could not introspect schema: ' + str(e))
        schema_text = '\n'.join(out)
        try:
            self.vs.add_texts([schema_text], [{'type':'schema'}])
        except Exception:
            pass
        return schema_text

    def _sql_prompt_text(self):
        return ("You are a SQL-generation assistant for a manufacturing analytics platform. Use this schema:\n{schema}\nContext:{context}\nQuestion:{question}\nReturn JSON {\\"sql\\":...,\\"notes\\":...}.")

    def _insight_prompt_text(self):
        return ("You are an insights generator. Receive evidence CSV/text and question. Return JSON with fields: insights[], evidence_queries[], suggested_okrs[], tasks[], confidence.\nEvidence:{evidence}\nQuestion:{question}\nContext:{context_summary}\nReturn only JSON.")

    def _retrieve_memory(self, facility_id, question):
        try:
            q = question if not facility_id else f"facility:{facility_id} {question}"
            res = self.vs.similarity_search(q, k=TOP_K_MEMORY, filter={"facility_id": facility_id} if facility_id else None)
            return res
        except Exception:
            return []

    def _generate_sql(self, question, context):
        prompt = self.sql_prompt.format(schema=self.schema_doc, question=question, context=context)
        resp = self.llm.generate([{'role':'user','content':prompt}])
        # extract text
        try:
            text_out = resp.generations[0][0].text
        except Exception:
            text_out = str(resp)
        try:
            js = json.loads(text_out)
            return js.get('sql'), js.get('notes')
        except Exception:
            # fallback: return text as SQL
            return text_out, 'no-json'

    def _validate_sql(self, sql):
        try:
            parsed = sqlglot.parse_one(sql, read='postgres')
            if parsed is None:
                raise ValueError('Could not parse SQL')
            if parsed.is_insert() or parsed.is_update() or parsed.is_delete() or parsed.is_ddl():
                raise ValueError('Only SELECT/read queries allowed')
            return True, None
        except Exception as e:
            return False, str(e)

    def _validate_and_run(self, sql):
        ok, err = self._validate_sql(sql)
        if not ok:
            raise ValueError(f'SQL validation failed: {err}')
        lowered = sql.strip().lower()
        if 'limit' not in lowered and 'group by' not in lowered and 'count(' not in lowered:
            sql = sql.rstrip(';') + f' LIMIT {MAX_SQL_ROWS}'
        with self.engine.connect() as conn:
            res = conn.execute(text(sql))
            cols = res.keys()
            rows = [dict(zip(cols, row)) for row in res.fetchmany(MAX_SQL_ROWS)]
        return {'columns': cols, 'rows': rows}

    def _generate_insights(self, evidence_text, question, context_summary):
        prompt = self.insight_prompt.format(evidence=evidence_text, question=question, context_summary=context_summary)
        resp = self.llm.generate([{'role':'user','content':prompt}])
        try:
            text_out = resp.generations[0][0].text
        except Exception:
            text_out = str(resp)
        try:
            return json.loads(text_out)
        except Exception:
            return {'insights':[{'title':'Auto','explanation':text_out}], 'confidence':'low'}

    def _store_memory(self, user_id, facility_id, message, summary):
        try:
            txt = f"user:{user_id} facility:{facility_id} message:{message} summary:{summary}"
            meta = {'user_id': user_id, 'facility_id': facility_id, 'ts': int(time.time())}
            self.vs.add_texts([txt], [meta])
        except Exception:
            pass

    def handle_message(self, user_id, facility_id, message, session_id=None):
        mems = self._retrieve_memory(facility_id, message)
        mem_text = '\n'.join([m.page_content for m in mems]) if mems else ''
        short_ctx = ''
        full_ctx = f"Memory:\n{mem_text}\nSession:{short_ctx}"
        sql, notes = self._generate_sql(message, full_ctx)
        try:
            query_res = self._validate_and_run(sql)
        except Exception as e:
            query_res = {'error': str(e)}
        # evidence as csv
        try:
            import pandas as pd
            df = pd.DataFrame(query_res.get('rows', []))
            evidence = df.head(50).to_csv(index=False) if not df.empty else ''
        except Exception:
            evidence = ''
        insights = self._generate_insights(evidence, message, mem_text[:2000])
        self._store_memory(user_id, facility_id, message, (insights.get('insights') or [{}])[0].get('explanation','')[:500])
        return {'sql_used': sql, 'sql_notes': notes, 'query_result_sample': query_res.get('rows',[]), 'insights': insights}
