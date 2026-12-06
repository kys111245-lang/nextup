from datetime import datetime,timedelta
import json
import daily_update as daily
from sources import KST
from spotlight import featured_contests,organizer_brand

def at(day=19,hour=10):return datetime(2026,11,day,hour,tzinfo=KST)
def row(i,org='Google',**kw):return {'id':str(i),'title':'AI 해커톤','organizer':org,'deadline_date':'2099-12-31','source':'Devpost','source_kind':'public_feed','fields':['AI','IT'],'kind':'hackathon',**kw}
def test_featured_uses_organizer_not_title():
 assert organizer_brand(row(1,'학생 동아리',title='Google AWS 해커톤')) is None
 assert organizer_brand(row(1,'Google Developer Groups Windsor')) is None
 assert organizer_brand(row(1,'Kiro / AWS'))=='AWS'
 assert organizer_brand(row(1,'창업진흥원 · 현대건설 · SVC Seoul'))=='현대건설'
def test_featured_excludes_closed_unknown_nontech_and_balances():
 rows=[row(1),row(2),row(3,'Atlassian'),row(4,'AWS',deadline_date='2001-01-01'),row(5,'AWS',deadline_date=None),row(6,'AWS',fields=['ART']),row(7,'AWS',source_state='closed')]
 result=featured_contests({'items':rows})['items']
 assert [r['id'] for r in result]==['1','3','2']
def test_daily_boundary_and_restart_catchup():
 assert daily.target_time(at(hour=8))==at(day=18,hour=9)
 assert daily.target_time(at(hour=9))==at(hour=9)
 assert daily.due(at(),{'updated_at':at(day=18).isoformat()},{})
 assert not daily.due(at(),{'updated_at':at().isoformat(),'providers':{'one':{'ok':True}}},{})
def test_failed_run_throttles_and_caps_attempts():
 state={'target_day':'2026-11-19','attempts':1,'last_attempt_at':at().isoformat()}
 assert not daily.due(at()+timedelta(minutes=10),{},state)
 assert daily.due(at()+timedelta(hours=1),{},state)
 state['attempts']=3
 assert not daily.due(at()+timedelta(hours=2),{},state)
 assert daily.due(at(day=20),{},state)
def test_daily_state_and_no_duplicate_refresh(tmp_path,monkeypatch):
 monkeypatch.setattr(daily,'STATE',tmp_path/'daily.json');snapshot={};calls=[]
 monkeypatch.setattr(daily,'catalog_snapshot',lambda:snapshot)
 def refresh():
  calls.append(1);snapshot.update(updated_at=at().isoformat(),providers={'one':{'ok':True}})
  return {'ok':True,'data':{'providers':snapshot['providers']}}
 assert daily.run_due(at(),refresh)['status']=='updated'
 assert daily.run_due(at(),refresh)['status']=='not_due'
 assert len(calls)==1 and json.loads(daily.STATE.read_text())['attempts']==1
 with daily.job_lock() as acquired:
  assert acquired and daily.run_due(at(),refresh)['status']=='running'
def test_failure_keeps_catalog_and_records_retry(tmp_path,monkeypatch):
 monkeypatch.setattr(daily,'STATE',tmp_path/'daily.json');monkeypatch.setattr(daily,'catalog_snapshot',lambda:{})
 def fail():raise RuntimeError('offline')
 assert daily.run_due(at(),fail)['status']=='failed'
 assert daily.read_state()['attempts']==1

def test_update_and_featured_routes(monkeypatch):
 from fastapi.testclient import TestClient
 import app.main as main
 monkeypatch.setattr(main,'featured_contests',lambda:{'items':[]})
 monkeypatch.setattr(main,'update_status',lambda:{'daily_time':'09:00','timezone':'Asia/Seoul'})
 client=TestClient(main.app)
 assert client.get('/api/featured').json()=={'items':[]}
 assert client.get('/api/updates').json()['daily_time']=='09:00'
