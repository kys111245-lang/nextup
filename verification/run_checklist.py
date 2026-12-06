"""Repeatable checklist runs with scripted model decisions and the real agent/tools."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from agent.engine import RadarAgent, TOOL_SPECS
from agent.storage import AgentStore
from app import main
from sources import catalog_snapshot, now


def run_suite(store):
    contest = catalog_snapshot()['items'][0]
    key = contest['id']
    search = ('search_contests', {})
    detail = ('get_contest_detail', {'contest_id': key})
    scenarios = [
        ('한 번에 충족', '목록을 검색하고 첫 후보의 상세를 알려줘.', [search, detail], '공고 상세를 확인했어요.'),
        ('재계획', '첫 검색이 비면 다른 키워드를 써줘.', [('search_contests', {'query':'__nothing__'}), search, search], '조건을 유지해 다른 후보를 확인했어요.'),
        ('상한 도달', '맞는 항목이 나올 때까지 계속 찾아줘.', [('search_contests', {'query':'__nothing__'})]*8, ''),
        ('도구 하나 실패', '없는 공고도 조회하고 목록 검색은 계속해줘.', [('get_contest_detail', {'contest_id':'missing'}), search], '상세 조회는 실패했지만 목록을 확인했어요.'),
        ('도구 불필요', '안녕하세요', [], '안녕하세요.'),
        ('보조 근거 검색', '대회 관련 근거를 찾아줘.', [('search_contest_evidence', {'query':contest['title'][:30]}), ('search_contest_evidence', {'query':'__nothing__'})], '공고 근거 조회를 마쳤어요.'),
    ]
    logs = []
    for label, prompt, calls, final in scenarios:
        queue = iter(calls)
        def model(messages, specs):
            call = next(queue, None)
            if call is None:
                return {'role':'assistant','content':final,'tool_calls':[]}
            name,args = call
            if name=='get_contest_detail' and label=='한 번에 충족':
                args={'contest_id':json.loads(messages[-1]['content'])['data']['items'][0]['id']}
            return {'role':'assistant','content':None,'tool_calls':[{'id':str(uuid4()),'type':'function',
                    'function':{'name':name,'arguments':json.dumps(args)}}]}
        agen = RadarAgent(store, model)
        started = perf_counter()
        result = agen.run(prompt)
        elapsed = round((perf_counter()-started)*1000)
        events = result['events']
        assert events==store.logs(result['session_id'])
        responses = [e for e in events if e['kind']=='tool_response']
        replans = sum(e['kind']=='replan' for e in events)
        assert any(e['kind']=='llm_decision' and e['rationale'] for e in events)
        if label=='한 번에 충족': assert len(responses)==2 and all(e['result']['ok'] for e in responses)
        if label=='재계획': assert replans and any(e.get('cache_hit') for e in responses)
        if label=='상한 도달': assert replans==3 and result['limited'] and '상한' in result['answer']
        if label=='도구 하나 실패': assert not responses[0]['result']['ok'] and responses[1]['result']['ok']
        if label=='도구 불필요': assert not responses
        if label=='보조 근거 검색': assert responses[0]['result']['ok'] and responses[1]['result']['error']['code']=='NO_RESULTS'
        logs.append({'case':label,'request':prompt,'elapsed_ms':elapsed,'replans':replans,'result':result})
    date_turns = iter([
        {'role':'assistant','content':None,'tool_calls':[{'id':'future','type':'function',
         'function':{'name':'search_contests','arguments':'{"as_of":"2099-01-01"}'}}]},
        {'role':'assistant','content':'현재 목록 기준으로 확인했어요.','tool_calls':[]},
    ])
    date_result = RadarAgent(store,lambda *_:next(date_turns)).run('2099년 1월 1일 기준으로 찾아줘.')
    date_data=next(e['result']['data'] for e in date_result['events'] if e['kind']=='tool_response')
    assert date_data['requested_date']=='2099-01-01' and date_data['checked_date']==str(now().date()) and date_data['date_notice']
    assert next(e['result']['data'] for e in logs[0]['result']['events'] if e['kind']=='tool_response')['date_notice'] is None
    store.delete_logs(date_result['session_id'])
    model = lambda *_: {'role':'assistant','content':'안녕하세요','tool_calls':[]}
    isolated=RadarAgent(store,model).run('안녕',logging_enabled=False)
    assert isolated['answer']=='안녕하세요' and not store.logs(isolated['session_id'])
    class BrokenLog(AgentStore):
        def append(self,event): raise OSError('test failure')
    broken=RadarAgent(BrokenLog(store.path),model).run('안녕')
    assert broken['answer']=='안녕하세요' and broken['logging_failures']>0
    main.agent.store=store
    client=TestClient(main.app)
    sid=logs[0]['result']['session_id']
    assert len(client.get('/api/logs').json())==len(logs)
    assert client.get('/api/logs/'+sid).json()==logs[0]['result']['events']
    assert client.put('/api/logs/'+sid,json={}).status_code==405
    assert client.delete('/api/logs/'+sid).status_code==200
    assert client.get('/api/logs/'+sid).json()==[]
    for row in logs[1:]:
        assert store.logs(row['result']['session_id'])==row['result']['events']
    assert {x['name'] for x in client.get('/api/config').json()['tools']}=={x[0] for x in TOOL_SPECS}
    return logs, date_result, client.get('/openapi.json').json()


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        logs, date_result, schema = run_suite(AgentStore(Path(tmp)/'audit.sqlite3'))
    root = Path(__file__).resolve().parent
    (root/'checklist-runs.json').write_text(json.dumps({
        'checked_at':now().isoformat(),'model':'scripted test double','scenarios':logs,'reference_date_case':date_result,
        'checks':['event persistence and isolation','unsubscribed run','logger failure continues','log API list/read/delete and no update','tool registry matches config'],
    }, ensure_ascii=False, indent=2),encoding='utf-8')
    (root.parent/'docs'/'openapi.json').write_text(json.dumps(schema,ensure_ascii=False,indent=2),encoding='utf-8')
    for case in logs: print(case['case'],case['elapsed_ms'],'ms','replans',case['replans'])
