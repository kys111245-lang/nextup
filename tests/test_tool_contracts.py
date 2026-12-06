import json
from types import SimpleNamespace
from uuid import uuid4

import pytest

import briefs
import sources
from agent import engine
from agent.storage import AgentStore


@pytest.mark.parametrize('name', [name for name, _, _ in engine.TOOL_SPECS if name not in engine.PROVIDERS])
def test_normal_invalid_and_missing_key(name, tmp_path, monkeypatch):
    monkeypatch.delenv('GMS_KEY', raising=False)
    monkeypatch.delenv('GMS_API_KEY', raising=False)
    snapshot = sources.catalog_snapshot()
    row = snapshot['items'][0]
    cid = row['id']
    catalog = tmp_path / 'catalog.json'
    catalog.write_text(json.dumps(snapshot), encoding='utf-8')
    monkeypatch.setattr(sources, 'DATA', catalog)
    monkeypatch.setattr(sources, '_LAST_REFRESH', float('-inf'))
    monkeypatch.setattr(briefs, 'CACHE', tmp_path / 'briefs.json')
    document = {'kind': 'html', 'url': row['url'], 'text': '제출물은 5쪽 이하의 기획서이며 참가팀은 홈페이지에 제출합니다.'}
    collector = lambda _: ([document], [])
    def respond(*args):
        return {'facts': [{'section':'deliverables','text':'기획서 제출','source_index':0,'quote':document['text']}]}
    monkeypatch.setattr(engine, 'summarize', lambda key: briefs.summarize(key, collector, respond))
    def feeds(url, **_):
        body = {'hackathons': []} if 'devpost' in url else {'response': []}
        return SimpleNamespace(status_code=200, content=b'{}', text='<rss/>', json=lambda:body,
                               raise_for_status=lambda:None)
    monkeypatch.setattr(sources.requests, 'get', feeds)
    store = AgentStore(tmp_path / 'agent.sqlite3')
    sid = str(uuid4())
    from domain import Team
    store.save_memory(sid, {'team': Team(size=3).model_dump()})

    def invoke(arguments, message='최신 목록 갱신과 도구 검증'):
        turns = iter([
            {'role':'assistant','content':None,'tool_calls':[{'id':'check','type':'function',
             'function':{'name':name,'arguments':json.dumps(arguments)}}]},
            {'role':'assistant','content':'검증 완료','tool_calls':[]},
        ])
        out = engine.RadarAgent(store, lambda *_:next(turns)).run(message, sid)
        return next(event['result'] for event in out['events'] if event['kind']=='tool_response')

    valid = {
        'search_contest_evidence': {'query':row['title'][:30]},
        'search_contests': {}, 'summarize_contest': {'contest_id':cid},
        'get_contest_detail': {'contest_id':cid}, 'check_team_fit': {'contest_ids':[cid]},
        'compare_contests': {'contest_ids':[cid]}, 'refresh_contests': {},
    }
    invalid = {
        'search_contest_evidence': {'query':42}, 'search_contests': {'constraints':{'ai_only':'yes'}},
        'summarize_contest': {'contest_id':False}, 'get_contest_detail': {'contest_id':[]},
        'check_team_fit': {'contest_ids':'bad'}, 'compare_contests': {'contest_ids':[]},
        'refresh_contests': {'unexpected':True},
    }
    assert invoke(valid[name])['ok'] is True
    assert invoke(invalid[name])['error']['code'] == 'BAD_ARGUMENT'
    if name == 'summarize_contest':
        briefs.CACHE.unlink()
        monkeypatch.setattr(engine, 'summarize', lambda key: briefs.summarize(key, collector, briefs.extract))
        assert invoke(valid[name])['error']['code'] == 'MISSING_KEY'
    else:
        # Non-LLM tools don't require a key. Their normal calls above ran with both key variables empty.
        assert not __import__('os').getenv('GMS_KEY')
    missing = engine.RadarAgent(store).run('안녕하세요', sid)
    assert any(event.get('code') == 'MISSING_KEY' for event in missing['events'])
