from uuid import uuid4

from agent.criteria import resolve_criteria
from agent.engine import RadarAgent
from agent.storage import AgentStore
from domain import Filters
from sources import catalog_snapshot


def test_followup_updates_only_explicit_condition(tmp_path):
    sid = str(uuid4())
    store = AgentStore(tmp_path / 'audit.sqlite3')
    agent = RadarAgent(store, lambda *_: {'role': 'assistant', 'content': '확인했어요.', 'tool_calls': []})
    first = agent.run('국내만, 온라인만, 마감까지 7일 초과인 대회 찾아줘.', sid)
    assert first['criteria']['explicit'] == {'country': 'kr', 'mode': 'online', 'remaining_gt': 7}
    second = agent.run('이전 조건에서 오프라인으로 바꿔줘.', sid)
    assert second['criteria']['explicit'] == {'mode': 'offline'}
    outcome = second['criteria']['effective']
    assert (outcome['country'], outcome['mode'], outcome['remaining_gt'], outcome['team_size']) == ('kr', 'offline', 7, None)
    seen_messages=[]
    def inspect_fresh(messages, specs):
        seen_messages.extend(messages)
        return {'role':'assistant','content':'확인했어요.','tool_calls':[]}
    agent.model=inspect_fresh
    fresh = agent.run('해커톤 소개해줘.', sid)
    assert not any('직전 대화 요약' in m['content'] for m in seen_messages)
    assert fresh['criteria']['explicit'] == {} and fresh['criteria']['effective']['mode'] == 'all'
    assert resolve_criteria('온라인만 빼고', {}, Filters().model_dump())[2] == {}


def test_chat_returns_excluded_reason(tmp_path):
    contest = next(row for row in catalog_snapshot()['items'] if row.get('team_max') == 1)
    turns = iter([
        {'role': 'assistant', 'content': None, 'tool_calls': [{'id': 'detail', 'type': 'function',
          'function': {'name': 'get_contest_detail', 'arguments': '{"contest_id":"'+contest['id']+'"}'}}]},
        {'role': 'assistant', 'content': '공고를 확인했어요.', 'tool_calls': []},
    ])
    result = RadarAgent(AgentStore(tmp_path / 'audit.sqlite3'), lambda *_: next(turns)).run(
        '3명이 참가할 수 있는지 봐줘.')
    assert result['excluded_items'][0]['id'] == contest['id']
    assert any('인원' in reason for reason in result['excluded_items'][0]['reasons'])


def test_explicit_search_runs_when_model_skips_tools(tmp_path):
    stub = lambda *_: {'role': 'assistant', 'content': '확인했어요.', 'tool_calls': []}
    agent = RadarAgent(AgentStore(tmp_path / 'audit.sqlite3'), stub)
    result = agent.run('국내만 온라인만 검색해줘.')
    assert result['tool_calls'] == ['search_contests']
    assert any(e['kind'] == 'rule_decision' for e in result['events'])


def test_search_accepts_sort_and_an_omitted_reference_date(tmp_path):
    calls = iter([
        {'role':'assistant','content':None,'tool_calls':[{'id':'search','type':'function',
         'function':{'name':'search_contests','arguments':'{"as_of":"","sort":"deadline","constraints":{"remaining_gt":361}}'}}]},
        {'role':'assistant','content':'확인했어요.','tool_calls':[]},
    ])
    agent = RadarAgent(AgentStore(tmp_path / 'audit.sqlite3'), lambda *_:next(calls))
    result = agent.run('마감까지 360일 초과 대회 검색해줘.')
    response = next(e['result'] for e in result['events'] if e['kind']=='tool_response')
    assert response['ok'] and response['data']['date_notice'] is None
    assert response['data']['effective_filters']['remaining_gt']==360
    assert response['data']['effective_filters']['sort']=='deadline'
