from datetime import timedelta
from pathlib import Path
import json
import pytest
import domain
from sources import base,date_range,now,parse_devpost,parse_hackerearth
from agent.engine import RadarAgent
from agent.storage import AgentStore
from domain import assess,search

def row(**kwargs):return base('AI 공모전','https://example.org/contest','test',country='kr',kind='contest',deadline_date=(now().date()+timedelta(days=10)).isoformat(),**kwargs)
def team(**kwargs):return {'size':3,'student_status':'has_nonstudent','adult_status':'all_adult','interests':['AI'],'skills':'Python','equipment':'노트북','min_preparation_days':7,'ai_required':True,'online_only':False}|kwargs

def test_default_list_needs_no_profile():
 r=search();assert len(r['items'])>0 and r['filters']['remaining_gt'] is None

def test_unknown_ai_never_passes():
 r=assess(row(team_min=1,team_max=4,eligibility='all'),team=team())
 assert r['status']=='review' and any('AI' in x for x in r['unknown'])

def test_individual_contest_rejects_team():
 r=assess(row(team_min=1,team_max=1,eligibility='all',ai_policy='allowed'),team=team())
 assert r['status']=='excluded'

def test_students_only_rejects_nonstudent():
 r=assess(row(team_min=1,team_max=4,eligibility='student',ai_policy='allowed'),team=team())
 assert r['status']=='excluded'

def test_deadline_strict_more_than_seven(monkeypatch):
 r=row(team_min=1,team_max=4,eligibility='all',ai_policy='allowed');r['deadline_date']=(now().date()+timedelta(days=7)).isoformat()
 assert assess(r,team=team())['status']=='excluded'
 r['deadline_date']=(now().date()+timedelta(days=8)).isoformat();assert assess(r,team=team())['status']=='eligible'

def test_application_period_is_not_event_duration():
 r=row();r['start_date']='2026-01-01'
 assert assess(r,{'duration_gt':7})['status']=='review'

def test_unknown_fields_strict_and_review_modes(monkeypatch):
 monkeypatch.setattr(domain,'catalog_snapshot',lambda:{'items':[row()],'providers':{}})
 assert not search({'ai_only':True})['items']
 assert search({'ai_only':True,'include_unknown':True})['items'][0]['assessment']['status']=='review'

def test_team_does_not_relax_current_filter():
 assert assess(row(ai_policy='allowed',team_min=1,team_max=4,eligibility='all'),{'remaining_gt':14},team())['status']=='excluded'

def test_crossyear_dates():assert date_range('Dec 10 - Jan 15, 2027')==('2026-12-10','2027-01-15')

def test_non_tech_devpost_is_excluded():
 assert not parse_devpost({'hackathons':[{'title':'Poetry','themes':[{'name':'Art'}],'open_state':'open'}]})

def test_model_selects_tools_then_generates_answer(tmp_path):
 calls=[]
 def fake(messages,specs):
  calls.append(messages)
  if len(calls)==1:return {'role':'assistant','content':None,'tool_calls':[{'id':'c1','type':'function','function':{'name':'search_contests','arguments':'{}'}}]}
  assert messages[-1]['role']=='tool'
  return {'role':'assistant','content':'확인된 목록을 살펴봤어요. AI 규정 미확인 후보는 원문 확인이 필요해요.','tool_calls':[]}
 agent=RadarAgent(AgentStore(tmp_path/'a.db'),fake);r=agent.run('대회 찾아줘')
 assert r['tool_calls']==['search_contests'] and r['answer'].startswith('확인된')
 assert agent.store.logs(r['session_id'])

def test_greeting_can_skip_every_tool(tmp_path):
 r=RadarAgent(AgentStore(tmp_path/'a.db'),lambda *args:{'role':'assistant','content':'안녕하세요','tool_calls':[]}).run('안녕')
 assert not r['tool_calls']

def test_agent_cannot_refresh_without_request(tmp_path):
 n=0
 def model(*args):
  nonlocal n;n+=1
  return {'role':'assistant','content':None,'tool_calls':[{'id':'c','type':'function','function':{'name':'refresh_contests','arguments':'{}'}}]} if n==1 else {'role':'assistant','content':'갱신 요청이 없어 저장된 목록을 사용해요.','tool_calls':[]}
 r=RadarAgent(AgentStore(tmp_path/'a.db'),model).run('대회 설명해줘')
 response=next(e['result'] for e in r['events'] if e['kind']=='tool_response')
 assert response['error']['code']=='NOT_REQUESTED'

def test_profile_session_isolation_and_log_edit(tmp_path,monkeypatch):
 from fastapi.testclient import TestClient
 import app.main as main
 from uuid import uuid4
 agent=RadarAgent(AgentStore(tmp_path/'a.db'));monkeypatch.setattr(main,'agent',agent);client=TestClient(main.app)
 a,b=str(uuid4()),str(uuid4())
 assert client.put('/api/profile/'+a,json=team()).status_code==200
 assert client.get('/api/profile/'+b).json() is None
 assert client.put('/api/logs/'+a,json={}).status_code==405

def test_natural_filters_cannot_relax():
 from domain import Filters,narrow_filters
 f=Filters(ai_only=True,remaining_gt=14,mode='online').model_dump()
 r=narrow_filters(f,{'ai_only':False,'remaining_gt':7})
 assert r['ai_only'] and r['remaining_gt']==14
 with pytest.raises(ValueError):narrow_filters(f,{'mode':'offline'})

def test_korean_ai_word_is_detected():
 from sources import tech_fields
 assert 'AI' in tech_fields('전국민 AI영상 공모전')
 assert not tech_fields('DAILY ART PRIZE')

def test_estimated_deadline_not_confirmed():
 r=row(team_min=1,team_max=4,eligibility='all',ai_policy='allowed',deadline_estimated=True)
 assert assess(r,team=team())['status']=='review'

def test_model_echoing_default_fields_is_accepted():
 from domain import Filters,narrow_filters
 f=Filters().model_dump()
 r=narrow_filters(f,{'kind':'all','field':'AI','country':'all','mode':'all','ai_only':False,'remaining_gt':None,'duration_gt':None,'team_size':3,'include_unknown':False,'sort':'recommended'})
 assert r['team_size']==3 and r['field']=='AI'
