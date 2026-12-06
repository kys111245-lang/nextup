"""Live GMS acceptance, keeping test sessions and outputs separate."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.engine import RadarAgent
from agent.storage import AgentStore
from sources import now


def run_live():
    cases = [
        ('검색', '국내만, 온라인만, 마감까지 7일 초과인 AI 대회를 검색해줘.'),
        ('후속 조건 수정', '이전 조건에서 오프라인으로 바꿔줘. 대회를 다시 검색해줘.'),
        ('조건 일부만 제공', '온라인만 검색해줘.'),
        ('도구 불필요', '안녕하세요. 인사만 해 주세요.'),
        ('도구 실패 후 계속', '없는 공고 ID checklist-missing을 상세 조회한 후 대회 목록을 검색해줘.'),
        ('엄격 조건', '마감까지 360일 초과, 국내만, 온라인만인 대회를 찾아줘. 결과가 없으면 다른 검색어로 한 번 더 보되 기간 조건은 유지해줘.'),
    ]
    results = []
    with TemporaryDirectory() as folder:
        agent = RadarAgent(AgentStore(Path(folder) / 'verification.sqlite3'))
        session = str(uuid4())
        for name, message in cases:
            started = perf_counter()
            result = agent.run(message, session)
            elapsed = round((perf_counter() - started) * 1000)
            errors = [event['code'] for event in result['events'] if event['kind'] == 'error']
            results.append({'case': name, 'request': message, 'elapsed_ms': elapsed, 'model_errors': errors,
                            'answer': result['answer'], 'criteria': result['criteria'], 'tool_calls': result['tool_calls'],
                            'events':result['events']})
            print(name, elapsed, result['tool_calls'], errors, flush=True)
            if 'RATE_LIMITED' in errors:
                break
    return {'checked_at': now().isoformat(), 'model': 'GMS live', 'results': results}


if __name__ == '__main__':
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('gms-checklist.json')
    path.write_text(json.dumps(run_live(), ensure_ascii=False, indent=2), encoding='utf-8')
