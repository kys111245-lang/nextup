from uuid import uuid4

from fastapi.testclient import TestClient

from agent.storage import AgentStore
from app import main, planning


def test_plan_lifecycle_and_overlap(tmp_path, monkeypatch):
    monkeypatch.setattr(main.agent, 'store', AgentStore(tmp_path / 'plans.sqlite3'))
    monkeypatch.setattr(planning, 'catalog_snapshot', lambda: {'items': [{'id': 'real', 'title': '해커톤'}]})
    client = TestClient(main.app)
    sid = str(uuid4())
    base = f'/api/plans/{sid}'
    payload = {'contest_id': 'real', 'title': '기획서 검토', 'date': '2026-12-01', 'start': '09:00', 'end': '10:00'}
    first = client.post(base, json=payload)
    assert first.status_code == 201
    original = first.json()['plan']
    second = client.post(base, json=payload | {'title': '팀 회의', 'start': '09:30', 'end': '11:00'})
    assert second.status_code == 201 and second.json()['overlaps'][0]['id'] == original['id']
    path = base + '/' + original['id']
    assert client.get(path).json() == original
    update = client.put(path, json=payload | {'start': '08:00', 'end': '09:30', 'status': 'done'}).json()
    assert update['overlaps'] == []
    assert update['plan']['created_at'] == original['created_at']
    assert client.get(f"/api/plans/{uuid4()}/{original['id']}").status_code == 404
    assert client.post(base, json=payload | {'end': '08:30'}).status_code == 422
    assert client.delete(path).json() == {'deleted': True}
    assert len(client.get(base).json()) == 1


def test_draft_does_not_save_and_missing_key_is_visible(tmp_path, monkeypatch):
    monkeypatch.setattr(main.agent, 'store', AgentStore(tmp_path / 'plans.sqlite3'))
    monkeypatch.setattr(planning, 'catalog_snapshot', lambda: {'items': [{'id': 'real', 'title': '해커톤'}]})
    monkeypatch.setattr(planning, 'model_turn', lambda *_: {
        'tool_calls': [{'function': {'name': 'draft_plan', 'arguments': '{"title":"팀 회의","notes":"공고 확인"}'}}],
    })
    client = TestClient(main.app)
    base = f'/api/plans/{uuid4()}'
    assert client.post(base + '/draft/real').json()['title'] == '팀 회의'
    assert client.get(base).json() == []
    monkeypatch.delenv('GMS_KEY', raising=False)
    monkeypatch.delenv('GMS_API_KEY', raising=False)
    from agent.engine import model_turn
    monkeypatch.setattr(planning, 'model_turn', model_turn)
    monkeypatch.setattr(main.agent, 'model', model_turn)
    assert client.post(base + '/draft/real').status_code == 503
    sid = base.rsplit('/', 1)[-1]
    rid = str(uuid4())
    response = client.post('/api/chat', json={'message': '안녕', 'session_id': sid, 'request_id': rid}).json()
    events = client.get(f'/api/chat/{sid}/{rid}/events').json()['events']
    assert events == response['events']
    assert any(e.get('code') == 'MISSING_KEY' for e in events)
    assert client.get(f'/api/chat/{uuid4()}/{rid}/events').json()['events'] == []
