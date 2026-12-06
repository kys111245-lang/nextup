"""Publisher는 구독자를 몰라도 동작. Logger는 LLM 없이 원본 이벤트를 저장한다."""
from copy import deepcopy
from datetime import datetime, timezone
import os,re
from threading import RLock


def redact(value):
    if isinstance(value,dict):
        return {k:('[redacted]' if re.search(r'password|authorization|api.?key|access.?token|secret',k,re.I) else redact(v)) for k,v in value.items()}
    if isinstance(value,list):return [redact(x) for x in value]
    if isinstance(value,str):
        for k,v in os.environ.items():
            if k.endswith(('_KEY','_TOKEN')) and v and len(v)>4:value=value.replace(v,'[redacted]')
        return re.sub(r'([?&](?:key|apiKey|api_key|apikey)=)[^&\s]+',r'\1[redacted]',value,flags=re.I)
    return value

class EventBus:
    def __init__(self,session_id,request_id):
        self.session_id=session_id;self.request_id=request_id
        self.events=[];self.subscribers=[];self.failures=0;self.lock=RLock()
    def subscribe(self,callback):self.subscribers.append(callback)
    def emit(self,kind,stage=None,**payload):
        with self.lock:
            event=redact({'session_id':self.session_id,'request_id':self.request_id,'sequence':len(self.events)+1,
                          'timestamp':datetime.now(timezone.utc).isoformat(),'kind':kind,'stage':stage,**payload})
            self.events.append(event)
            for callback in tuple(self.subscribers):
                try:callback(deepcopy(event))
                except Exception:self.failures+=1
            return event

class LoggingAgent:
    """관찰 사실을 가공/LLM 요약으로 대체하지 않는다."""
    def __init__(self,store):self.store=store
    def on_event(self,event):self.store.append(event)
