"""Call all three providers using real local environment keys; write only counts and status."""
import json
import sys
from pathlib import Path
from time import perf_counter

from dotenv import load_dotenv

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
load_dotenv(root/'.env',encoding='utf-8-sig')
from agent.official_apis import run_official
from sources import now

checks=[
    ('official_kstartup_announcements',''),
    ('official_msit_announcements',''),
    ('official_kakao_venues','코엑스'),
]
results=[]
for tool,query in checks:
    started=perf_counter()
    result=run_official(tool,query,probe=True)
    count=result.get('data',{}).get('received_count',0)
    results.append({'tool':tool,'verified':result['ok'] and count>0,
                    'status':result.get('error',{}).get('code') or ('LIVE_DATA' if count else 'EMPTY_RESPONSE'),
                    'received_count':count,'elapsed_ms':round((perf_counter()-started)*1000)})
print(json.dumps(results,ensure_ascii=False,indent=2))
(root/'verification'/'official-api-live.json').write_text(
    json.dumps({'checked_at':now().isoformat(),'results':results},ensure_ascii=False,indent=2),encoding='utf-8')
sys.exit(0 if all(row['verified'] for row in results) else 1)
