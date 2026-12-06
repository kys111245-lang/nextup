from pathlib import Path
from uuid import uuid4
import json
from sources import refresh_catalog,catalog_snapshot
from agent.engine import RadarAgent
from domain import Team
root=Path(__file__).resolve().parent
r=refresh_catalog();(root/'verification/source-health.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print('SOURCES',json.dumps(r,ensure_ascii=False),flush=True)
agent=RadarAgent();sid=str(uuid4());profile=Team(size=3,student_status='has_nonstudent',adult_status='all_adult',interests=['AI','서비스 기획'],skills='Python 기초, 기획·발표 경험',equipment='노트북',min_preparation_days=7,ai_required=True).model_dump();agent.store.save_memory(sid,{'team':profile})
for label,msg in [('greeting','안녕'),('recommend','우리 팀 조건에 맞는 대회를 찾아줘. 인원과 AI 규정과 마감일을 도구로 확인하고, 미확인은 별도로 설명해줘.')]:
 result=agent.run(msg,sid)
 (root/'verification'/('live-'+label+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps({'case':label,'tool_calls':result['tool_calls'],'answer':result['answer'],'candidate_count':len(result['items']),'logging_failures':result['logging_failures']},ensure_ascii=False),flush=True)
