from datetime import date,datetime
from pydantic import BaseModel,Field,ConfigDict
from typing import Literal
from sources import now,catalog_snapshot

class Filters(BaseModel):
 model_config=ConfigDict(extra='forbid')
 query:str=Field('',max_length=150)
 kind:Literal['all','contest','hackathon']='all'
 field:Literal['all','AI','IT']='all'
 country:Literal['all','kr','global']='all'
 mode:Literal['all','online','offline','hybrid']='all'
 ai_only:bool=False
 remaining_gt:int|None=Field(None,ge=0,le=365)
 duration_gt:int|None=Field(None,ge=0,le=365)
 team_size:int|None=Field(None,ge=1,le=30)
 include_unknown:bool=False
 sort:Literal['recommended','deadline','latest']='recommended'
class Team(BaseModel):
 model_config=ConfigDict(extra='forbid')
 size:int=Field(ge=1,le=30)
 student_status:Literal['all_student','has_nonstudent','unknown']='unknown'
 adult_status:Literal['all_adult','includes_minor','unknown']='unknown'
 interests:list[str]=Field(default_factory=list,max_length=10)
 skills:str=Field('',max_length=500)
 equipment:str=Field('',max_length=300)
 daily_hours:int|None=Field(None,ge=1,le=16)
 min_preparation_days:int=Field(7,ge=0,le=365)
 ai_required:bool=True
 online_only:bool=False

def remaining(row):
 if row.get('deadline_at'):
  try:return (datetime.fromisoformat(row['deadline_at'])-now()).total_seconds()/86400
  except ValueError:pass
 if row.get('deadline_date'):
  try:return (date.fromisoformat(row['deadline_date'])-now().date()).days
  except ValueError:pass
 return None

def duration(row):
 try:return (date.fromisoformat(row['event_end'])-date.fromisoformat(row['event_start'])).days
 except (ValueError,TypeError,KeyError):return None

def assess(row,filters=None,team=None):
 f=Filters.model_validate(filters or {}).model_dump();hard=[];unknown=[];warnings=[];positive=[];days=remaining(row)
 if days is not None and days<0:hard.append('接수 마감 경과'.replace('接','접'))
 text=' '.join(str(row.get(k) or '') for k in ['title','summary','organizer'])
 if f['query'] and f['query'].casefold() not in text.casefold():hard.append('검색어 불일치')
 for k in ('kind','country'):
  if f[k]!='all' and row.get(k)!=f[k]:hard.append('대회 유형 불일치' if k=='kind' else '국내·해외 조건 불일치')
 if f['field']!='all' and f['field'] not in row.get('fields',[]):hard.append('분야 불일치')
 requested_mode='online' if team and team.get('online_only') else f['mode']
 if requested_mode!='all':
  if row.get('mode')=='unknown':unknown.append('진행 방식 미확인')
  elif row['mode']!=requested_mode:hard.append('진행 방식 불일치')
 minimum=max(team['min_preparation_days'],f['remaining_gt'] or 0) if team else f['remaining_gt']
 if minimum is not None:
  if row.get('deadline_estimated'):unknown.append('D-day 환산 추정 마감일 · 정확한 날짜 확인 필요')
  if days is None:unknown.append('마감일 미확인')
  elif days<=minimum:hard.append(f'마감까지 {minimum}일 초과 조건 불충족')
  else:positive.append(f'마감까지 {int(days)}일 남음')
 if f['duration_gt'] is not None:
  total=duration(row)
  if total is None:unknown.append('대회 실제 진행 기간 미확인')
  elif total<=f['duration_gt']:hard.append('대회 진행 기간 조건 불충족')
 size=team['size'] if team else f['team_size']
 if size:
  low,high=row.get('team_min'),row.get('team_max')
  if low is not None and size<low or high is not None and size>high:hard.append('팀 인원 조건 불충족')
  elif low is None or high is None:unknown.append('팀 인원 허용 범위 미확인')
  else:positive.append('팀 인원 범위 충족')
 if f['ai_only'] or team and team['ai_required']:
  if row.get('ai_policy')=='prohibited':hard.append('생성형 AI 사용 금지')
  elif row.get('ai_policy') not in ('allowed','conditional'):unknown.append('생성형 AI 사용 규정 미확인')
  elif row['ai_policy']=='conditional':warnings.append(row.get('ai_note') or 'AI 사용 조건 확인 필요')
  else:positive.append('AI 활용 허용 근거 있음')
 if team:
  eligibility=row.get('eligibility')
  if eligibility=='student':
   if team['student_status']=='has_nonstudent':hard.append('전원 대학(원)생 조건 불충족')
   elif team['student_status']=='unknown':unknown.append('팀원 전원 학생 여부 미입력')
  elif eligibility=='organization':hard.append('기관·기업 단위 참가 대상')
  elif eligibility=='unknown':unknown.append('참가 자격 미확인')
  if row.get('adult_only'):
   if team['adult_status']=='includes_minor':hard.append('성년 참가 조건 불충족')
   elif team['adult_status']=='unknown':unknown.append('팀원 성년 여부 확인 필요')
  if row.get('extra_eligibility'):unknown.append(row['extra_eligibility'])
  if row.get('required_equipment') and not team.get('equipment'):unknown.append('필요 장비 사용 가능 여부 미입력')
  if row.get('country')=='global':warnings.append('거주 국가·지역 제한 및 원문 규정 확인 필요')
  matches=[x for x in team.get('interests',[]) if x.casefold() in text.casefold() or x in row.get('fields',[])]
  if matches:positive.append('관심 분야 일치: '+', '.join(matches))
 if row.get('source_kind')!='curated_official':warnings.append('목록 피드 기반 · 상세 참가 규정 확인 필요')
 return {'status':'excluded' if hard else 'review' if unknown else 'eligible','reasons':hard,'unknown':unknown,'warnings':warnings,'positive':positive,'remaining_days':None if days is None else round(days,1),'score':len(positive)*10-len(unknown)*2}

def search(filters=None, *, include_exclusions=False):
 f=Filters.model_validate(filters or {});snapshot=catalog_snapshot();items=[];excluded=0;unknown_count=0;exclusions=[]
 for row in snapshot['items']:
  verdict=assess(row,f.model_dump())
  if verdict['reasons']:
   excluded+=1
   if include_exclusions and len(exclusions)<50 and verdict['reasons']!=['접수 마감 경과']:
    exclusions.append(row|{'assessment':verdict})
   continue
  if verdict['unknown']:
   unknown_count+=1
   if not f.include_unknown:continue
  items.append(row|{'assessment':verdict})
 if f.sort=='deadline':items.sort(key=lambda r:r.get('deadline_at') or r.get('deadline_date') or '9999')
 elif f.sort=='latest':items.sort(key=lambda r:r.get('checked_at',''),reverse=True)
 else:items.sort(key=lambda r:(r.get('country')!='kr',r.get('deadline_date') or '9999'))
 return {'items':items,**({'exclusions':exclusions} if include_exclusions else {}),'total':len(items),'catalog_count':len(snapshot['items']),'excluded_count':excluded,'unknown_count':unknown_count,'providers':snapshot.get('providers',{}),'updated_at':snapshot.get('updated_at'),'coverage':snapshot.get('coverage'),'filters':f.model_dump()}


def narrow_filters(current,extra):
 if not isinstance(extra,dict):raise ValueError('추가 조건 형식 오류')
 allowed={'kind','field','country','mode','ai_only','remaining_gt','duration_gt','team_size','include_unknown','sort'}
 if set(extra)-allowed:raise ValueError('허용되지 않은 추가 조건')
 merged=dict(current)
 for key,value in extra.items():
  if value is None or key=='include_unknown':continue
  if key=='sort':
   merged[key]=value;continue
  if key in ('kind','field','country','mode'):
   old=merged[key]
   if value=='all':continue
   if old!='all' and old!=value and not (key=='field' and old=='IT' and value=='AI'):raise ValueError('기존 필터와 충돌')
   merged[key]=value
  elif key=='ai_only':merged[key]=bool(merged[key] or value)
  elif key in ('remaining_gt','duration_gt'):
   if value is not None:merged[key]=max(merged[key] or 0,value)
  elif key=='team_size':
   if merged[key] is not None and value!=merged[key]:raise ValueError('기존 인원 필터 변경 불가')
   merged[key]=value
 return Filters.model_validate(merged).model_dump()
