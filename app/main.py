from contextlib import asynccontextmanager
import os
from pathlib import Path
from typing import Literal
from uuid import UUID
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from agent.official_apis import run_official
from domain import Filters,Team,search,assess
from sources import catalog_snapshot,refresh_catalog,now
from agent.engine import RadarAgent,TOOL_SPECS
from briefs import summarize,get_cached
from app.planning import planning_router
ROOT=Path(__file__).resolve().parent.parent
from spotlight import featured_contests
from daily_update import start_worker,update_status
@asynccontextmanager
async def lifespan(app):
 handle=start_worker() if os.getenv('NEXTUP_AUTO_REFRESH','1')!='0' else None
 yield
 if handle:handle[0].set()
app=FastAPI(title='NEXTUP · AI·IT 공모전 레이더',lifespan=lifespan);agent=RadarAgent()
app.include_router(planning_router(agent))
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/')
def home():return FileResponse(ROOT/'static/index.html')
@app.get('/api/contests')
def contests(query:str='',kind:str='all',field:str='all',country:str='all',mode:str='all',ai_only:bool=False,remaining_gt:int|None=None,duration_gt:int|None=None,team_size:int|None=None,include_unknown:bool=False,sort:str='recommended'):
 try:return search(Filters(query=query,kind=kind,field=field,country=country,mode=mode,ai_only=ai_only,remaining_gt=remaining_gt,duration_gt=duration_gt,team_size=team_size,include_unknown=include_unknown,sort=sort).model_dump())
 except ValueError:raise HTTPException(422,'필터 입력을 확인하세요.')
@app.get('/api/featured')
def featured():return featured_contests()
@app.get('/api/updates')
def updates():return update_status()
@app.get('/api/contests/{contest_id}')
def detail(contest_id:str):
 row=next((x for x in catalog_snapshot()['items'] if x['id']==contest_id),None)
 if not row:raise HTTPException(404,'공고를 찾지 못했습니다.')
 return row|{'assessment':assess(row),'brief':get_cached(contest_id)}
@app.post('/api/refresh')
def refresh():return refresh_catalog()
@app.get('/api/profile/{session_id}')
def profile(session_id:UUID):return agent.store.memory(str(session_id)).get('team')
@app.put('/api/profile/{session_id}')
def save_profile(session_id:UUID,team:Team):
 sid=str(session_id);memory=agent.store.memory(sid);memory['team']=team.model_dump();agent.store.save_memory(sid,memory);return {'ok':True,'team':team.model_dump()}
class Request(BaseModel):
 message:str=Field(min_length=1,max_length=1500)
 session_id:UUID
 request_id:UUID|None=None
 filters:Filters=Field(default_factory=Filters)
@app.post('/api/chat')
def chat(body:Request):return agent.run(body.message,str(body.session_id),body.filters.model_dump(),str(body.request_id) if body.request_id else None)
@app.post('/api/match/{session_id}')
def match(session_id:UUID,filters:Filters):
 team=agent.store.memory(str(session_id)).get('team')
 if not team:raise HTTPException(400,'팀 환경을 먼저 저장해 주세요.')
 results=[]
 # Keep the base filter's hard constraints; unknowns are shown separately for review.
 for row in search(filters.model_copy(update={'include_unknown':True}).model_dump())['items']:
  verdict=assess(row,filters.model_dump(),team);results.append(row|{'assessment':verdict})
 results.sort(key=lambda x:({'eligible':0,'review':1,'excluded':2}[x['assessment']['status']],-x['assessment']['score']))
 return {'items':results,'team':team,'eligible_count':sum(x['assessment']['status']=='eligible' for x in results),'review_count':sum(x['assessment']['status']=='review' for x in results)}
@app.get('/api/logs')
def logs():return agent.store.sessions()
@app.get('/api/logs/{session_id}')
def events(session_id:UUID):return agent.store.logs(str(session_id))
@app.delete('/api/logs/{session_id}')
def delete_events(session_id:UUID):return {'deleted':agent.store.delete_logs(str(session_id))}
@app.get('/api/config')
def config():return {'today':str(now().date()),'coverage':catalog_snapshot().get('coverage'),'tools':[{'name':n,'description':d,'parameters':s} for n,d,s in TOOL_SPECS]}

@app.post("/api/contests/{contest_id}/summary")
def summary(contest_id:str):return summarize(contest_id)

@app.get('/api/chat/{session_id}/{request_id}/events')
def chat_events(session_id: UUID, request_id: UUID):
    return {'events': agent.store.request_logs(str(session_id), str(request_id))}

@app.get('/api/official/{source}', tags=['공식 외부 API'])
def official_lookup(source: Literal['kstartup','msit','kakao'], query: str = '', page: int = 1):
    tools = {'kstartup':'official_kstartup_announcements','msit':'official_msit_announcements','kakao':'official_kakao_venues'}
    return run_official(tools[source], query, page)
