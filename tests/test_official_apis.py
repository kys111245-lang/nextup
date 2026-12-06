import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from agent import official_apis as api
from agent.engine import RadarAgent
from agent.storage import AgentStore
from app.main import app

CASES = [
    ('kstartup','official_kstartup_announcements','KSTARTUP_SERVICE_KEY', api.KSTARTUP,
     {'data':[{'biz_pbanc_nm':'AI 해커톤','detl_pg_url':'https://www.k-startup.go.kr/notice'}]}, 'serviceKey'),
    ('msit','official_msit_announcements','MSIT_SERVICE_KEY', api.MSIT,
     {'response':{'header':{'resultCode':'00'},'body':{'items':{'item':[{'subject':'AI 경진대회','fileUrl':'https://www.msit.go.kr/file'}]}}}}, 'ServiceKey'),
    ('kakao','official_kakao_venues','KAKAO_REST_API_KEY', api.KAKAO,
     {'documents':[{'place_name':'AI 전시장', 'road_address_name':'서울 전시장로 1','place_url':'http://place.map.kakao.com/123'}]}, None),
]


@pytest.mark.parametrize('source,tool,key,url,payload,key_param', CASES)
def test_provider_contract(source,tool,key,url,payload,key_param,monkeypatch,tmp_path):
    monkeypatch.delenv(key, raising=False)
    assert api.run_official(tool,'AI')['error']['code']=='MISSING_KEY'
    assert api.run_official(tool,'AI',6)['error']['code']=='BAD_ARGUMENT'
    monkeypatch.setenv(key,'private-token%2B')
    calls=[]
    def get(actual_url, **kwargs):
        calls.append(actual_url)
        assert actual_url==url and kwargs['allow_redirects'] is False
        if key_param:
            assert kwargs['params'][key_param]=='private-token+'
        else:
            assert kwargs['headers']['Authorization']=='KakaoAK private-token%2B'
        return SimpleNamespace(status_code=200,content=b'json',json=lambda:payload)
    monkeypatch.setattr(api.requests,'get',get)
    result=TestClient(app).get(f'/api/official/{source}',params={'query':'AI'}).json()
    assert result['ok'] and result['data']['items'][0]['title'].startswith('AI')
    assert 'private-token' not in json.dumps(result)
    if source=='kakao':
        assert result['data']['items'][0]['url']=='https://place.map.kakao.com/123'
    turns=iter([
        {'role':'assistant','content':None,'tool_calls':[{'id':'test','type':'function','function':{'name':tool,'arguments':'{"query":"AI"}'}}]},
        {'role':'assistant','content':'공식 정보를 확인했어요.','tool_calls':[]},
    ])
    answer=RadarAgent(AgentStore(tmp_path/'agent.sqlite3'),lambda *_:next(turns)).run('공식 서비스 검사')
    assert answer['tool_calls']==[tool] and len(calls)==2
    assert 'private-token' not in json.dumps(answer)
    event=next(e for e in answer['events'] if e['kind']=='tool_response')
    assert event['result']['ok']
    if source=='kakao':
        assert 'items' not in event['result']['data']
    monkeypatch.setattr(api.requests,'get',lambda *a,**kw:SimpleNamespace(status_code=403))
    r=api.run_official(tool,'AI')
    assert r['error']['code']=='AUTH_DENIED' and 'private-token' not in json.dumps(r)


def test_gov_gateway_rate_limit(monkeypatch):
    monkeypatch.setenv('KSTARTUP_SERVICE_KEY','test')
    monkeypatch.setattr(api.requests,'get',lambda *a,**kw:SimpleNamespace(
        status_code=200, content=b'xml', text='<returnReasonCode>22</returnReasonCode>',
        json=lambda:json.loads('xml')))
    assert api.run_official('official_kstartup_announcements','AI')['error']['code']=='RATE_LIMITED'
