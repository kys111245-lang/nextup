"""Daily catalog refresh, shared by the web lifespan and an optional OS job."""
from contextlib import contextmanager
from datetime import datetime,timedelta
from pathlib import Path
from threading import Thread,Event
import json,os
from sources import ROOT,now,catalog_snapshot,refresh_catalog
STATE=ROOT/'data/daily-update.json'
def target_time(current):
 target=current.replace(hour=9,minute=0,second=0,microsecond=0)
 return target if current>=target else target-timedelta(days=1)
def read_state():
 try:return json.loads(STATE.read_text(encoding='utf-8'))
 except (OSError,ValueError):return {}
@contextmanager
def job_lock():
 STATE.parent.mkdir(exist_ok=True);stream=(STATE.parent/'daily-update.lock').open('a+b');acquired=False
 try:
  if stream.tell()==0:stream.write(b'0');stream.flush()
  stream.seek(0)
  try:
   if os.name=='nt':
    import msvcrt
    msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
   else:
    import fcntl
    fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
   acquired=True
  except (OSError,BlockingIOError):pass
  yield acquired
 finally:
  if acquired:
   stream.seek(0)
   if os.name=='nt':
    import msvcrt
    msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
   else:
    import fcntl
    fcntl.flock(stream.fileno(),fcntl.LOCK_UN)
  stream.close()
def due(current,snapshot,state):
 target=target_time(current)
 try:
  if datetime.fromisoformat(snapshot['updated_at'])>=target and any(p.get('ok') for p in snapshot.get('providers',{}).values()):return False
 except (TypeError,ValueError,KeyError):pass
 if state.get('target_day')==str(target.date()):
  if state.get('attempts',0)>=3:return False
  try:
   if current-datetime.fromisoformat(state['last_attempt_at'])<timedelta(hours=1):return False
  except (ValueError,KeyError):pass
 return True
def run_due(current=None,refresh=None):
 current=current or now();refresh=refresh or refresh_catalog
 with job_lock() as acquired:
  if not acquired:return {'status':'running'}
  state=read_state()
  if not due(current,catalog_snapshot(),state):return {'status':'not_due'}
  target_day=str(target_time(current).date());attempts=state.get('attempts',0) if state.get('target_day')==target_day else 0
  try:
   result=refresh();providers=result.get('data',{}).get('providers',{})
   ok=result.get('ok',False) and any(p.get('ok') for p in providers.values())
   status='updated' if ok and all(p.get('ok') for p in providers.values()) else 'partial' if ok else 'failed'
  except Exception:status='failed'
  state={'target_day':target_day,'attempts':attempts+1,'last_attempt_at':current.isoformat(),'status':status}
  temp=STATE.with_suffix('.tmp');temp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8');temp.replace(STATE)
  return state
def update_status():
 current=now();next_run=current.replace(hour=9,minute=0,second=0,microsecond=0)
 if current>=next_run:next_run+=timedelta(days=1)
 return {'enabled':os.getenv('NEXTUP_AUTO_REFRESH','1')!='0','timezone':'Asia/Seoul','daily_time':'09:00','next_run':next_run.isoformat(),'last_run':read_state(),'last_catalog_update':catalog_snapshot().get('updated_at'),'note':'서버 또는 예약 작업을 실행하는 PC가 켜져 있어야 합니다. 놓친 갱신은 다음 실행 시 처리합니다.'}
def start_worker():
 stop=Event()
 def loop():
  while not stop.is_set():
   try:run_due()
   except Exception:pass
   stop.wait(60)
 worker=Thread(target=loop,name='nextup-daily-update',daemon=True);worker.start();return stop,worker
if __name__=='__main__':print(json.dumps(run_due(),ensure_ascii=False))
