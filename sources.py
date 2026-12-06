"""Low-volume public-source adapters. JSON feeds are not documented developer APIs."""
from pathlib import Path
from datetime import datetime,date,timezone,timedelta
from hashlib import sha256
from threading import RLock
from html import unescape
import requests,json,re,time,xml.etree.ElementTree as ET
from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode,urljoin
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data/catalog.json';LOCK=RLock();REFRESH_LOCK=RLock();KST=timezone(timedelta(hours=9))
ENDPOINTS={'devpost':'https://devpost.com/api/hackathons','hackerearth':'https://www.hackerearth.com/chrome-extension/events/','kstartup':'https://www.k-startup.go.kr/web/contents/rss/bizpbanc-ongoing.do','wevity':'https://www.wevity.com/'}
_LAST_REFRESH=0
TECH=re.compile(r'(?i)(?<![A-Za-z])AI(?![A-Za-z])|artificial intelligence|machine learning|agentic|retrieval|generative|software|cyber|blockchain|web3|fintech|internet of things|\bIoT\b|AR/VR|low.no code|\bAPI\b|\bSDK\b|\bLLM\b|data science|quantum|open source|\bAX\b|프롬프톤|로봇|인공지능|디지털|데이터|소프트웨어|정보보안|해킹|서비스 기획|코딩|생성형|스마트도시')
def now():return datetime.now(KST)
def clean(s):return re.sub(r'\s+',' ',unescape(re.sub('<[^>]+>',' ',str(s or '')))).strip()
def safe_url(u):
 try:
  p=urlsplit(u)
  if p.scheme not in ('http','https') or not p.hostname or p.username or p.password:return None
  return urlunsplit(('https',p.netloc,p.path,urlencode([(k,v) for k,v in parse_qsl(p.query) if not k.startswith('utm_')]),''))
 except Exception:return None

def base(title,url,source,**kw):
 u=safe_url(url)
 if not u:return None
 return dict(id=sha256(u.encode()).hexdigest()[:16],title=clean(title),url=u,source=source,source_kind='public_feed',checked_at=now().isoformat(),
  kind='hackathon',fields=['IT'],country='global',mode='unknown',organizer=None,summary=None,start_date=None,deadline_date=None,deadline_at=None,
  date_note='원문 날짜 기준 · 마감 시각/시간대 확인 필요',event_start=None,event_end=None,team_min=None,team_max=None,eligibility='unknown',eligibility_note='참가 자격 원문 확인 필요',ai_policy='unknown',ai_note='AI 주제와 생성형 AI 사용 허용은 다릅니다. 사용 규정 미확인.',fee=None,prize=None,evidence=[],**{})|kw

def date_range(text):
 months={x:i+1 for i,x in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'])}
 m=re.fullmatch(r'([A-Za-z]{3}) (\d{1,2})\s*[-–]\s*(?:([A-Za-z]{3}) )?(\d{1,2}), (\d{4})',text.strip())
 if not m:return None,None
 a,d,b,e,y=m.groups();b=b or a;y=int(y)
 try:return date(y-int(months[a]>months[b]),months[a],int(d)).isoformat(),date(y,months[b],int(e)).isoformat()
 except (ValueError,KeyError):return None,None

def tech_fields(text):
 if not TECH.search(text):return []
 return ['AI','IT'] if re.search(r'(?i)(?<![A-Za-z])AI(?![A-Za-z])|artificial intelligence|machine learning|agentic|generative|\bLLM\b|\bAX\b|프롬프톤|인공지능|생성형',text) else ['IT']

def parse_devpost(body):
 if not isinstance(body.get('hackathons'),list):raise ValueError('목록 응답 형식 변경')
 out=[]
 for r in body['hackathons']:
  themes=[clean(x.get('name')) for x in r.get('themes',[])];fields=tech_fields(r.get('title','')+' '+' '.join(themes))
  if not fields or r.get('invite_only') or r.get('open_state') not in ('open','upcoming'):continue
  start,end=date_range(r.get('submission_period_dates',''))
  row=base(r['title'],r['url'],'Devpost',fields=fields,mode='online' if r.get('displayed_location',{}).get('location')=='Online' else 'unknown',organizer=r.get('organization_name'),start_date=start,deadline_date=end,prize=clean(r.get('prize_amount')),summary=' · '.join(themes),source_state=r.get('open_state'),provider_id=str(r.get('id')))
  if row:out.append(row)
 return out

def parse_hackerearth(body):
 if not isinstance(body.get('response'),list):raise ValueError('목록 응답 형식 변경')
 out=[]
 for r in body['response']:
  if 'hackathon' not in str(r.get('url','')):continue
  fields=tech_fields(r.get('title','')+' '+clean(r.get('description')))
  if not fields:continue
  end=r.get('end_utc_tz');deadline=None
  try:
   dt=datetime.fromisoformat(end)
   if dt<=now():continue
   deadline=dt.astimezone(KST).date().isoformat()
  except (ValueError,TypeError):dt=None
  row=base(r['title'],r['url'],'HackerEarth',fields=fields,summary=clean(r.get('description'))[:250],deadline_date=deadline,deadline_at=dt.isoformat() if dt else None,date_note='원본 UTC 마감 시각을 한국 시간으로 환산' if dt else '날짜 미확인')
  if row:out.append(row)
 return out

def parse_kstartup(text):
 root=ET.fromstring(text);out=[]
 for item in root.findall('.//item'):
  title=clean(item.findtext('title'));description=clean(item.findtext('description'))
  if not re.search('공모전|해커톤|경진대회|챌린지',title) or re.search('청중|평가단|심사위원|서포터즈',title):continue
  fields=tech_fields(title+' '+description)
  if not fields:continue
  row=base(title,item.findtext('link'),'K-Startup',kind='contest',country='kr',fields=fields,source_kind='official_rss',summary=description[:250] or None)
  if row:out.append(row)
 return out

def parse_wevity(text):
 out=[]
 for block in re.findall(r'<li\b[^>]*>.*?</li>',text,re.S|re.I):
  if 'gbn=view' not in block or '접수중' not in clean(block):continue
  match=re.search(r'<a\s[^>]*href=["\']([^"\']*gbn=view[^"\']*)["\'][^>]*>(.*?)</a>',block,re.S|re.I)
  if not match:continue
  href,title=match.groups();title=clean(re.sub(r'<span.*?</span>','',title,flags=re.S))
  fields=tech_fields(title)
  category=re.search(r'<div class="sub-tit">(.*?)</div>',block,re.S)
  if not fields and category and clean(category[1])=='분야 : 웹/모바일/IT':fields=['IT']
  if not fields:continue
  organizer=re.search(r'<div class="organ">(.*?)</div>',block,re.S)
  dday=re.search(r'D-(\d+)',clean(block));deadline=(now().date()+timedelta(days=int(dday[1]))).isoformat() if dday else None
  u=urljoin('https://www.wevity.com/',unescape(href));p=urlsplit(u)
  # Drop listing context so the same notice on different pages deduplicates.
  u=urlunsplit((p.scheme,p.netloc,p.path,urlencode([(k,v) for k,v in parse_qsl(p.query) if k in ('c','s','gbn','ix')]),''))
  row=base(title,u,'위비티',kind='hackathon' if re.search('해커톤|프롬프톤|메이커톤',title) else 'contest',country='kr',fields=fields,
   organizer=clean(organizer[1]) if organizer else None,summary='AI·IT 관련 모집 공고. 상세 참가 규정은 원문 확인이 필요합니다.',source_kind='public_html',deadline_date=deadline,
   deadline_estimated=bool(deadline),date_note='목록 D-day를 확인일 기준으로 환산한 추정 날짜. 정확한 마감은 원문 확인 필요.',evidence=[])
  if row:out.append(row)
 return out

def load_catalog():
 if DATA.exists():return json.loads(DATA.read_text(encoding='utf-8'))
 return {'items':[],'providers':{},'updated_at':None}

def catalog_snapshot():
 with LOCK:return load_catalog()

def save_catalog(value):
 DATA.parent.mkdir(exist_ok=True);temp=DATA.with_suffix('.tmp');temp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');temp.replace(DATA)

def refresh_catalog():
 global _LAST_REFRESH
 with REFRESH_LOCK:
  if time.monotonic()-_LAST_REFRESH<60:return {'ok':False,'error':{'code':'RATE_LIMITED','message':'최근 갱신 후 60초 동안은 저장된 목록을 사용합니다.'}}
  _LAST_REFRESH=time.monotonic();snapshot=catalog_snapshot();rows={r['id']:r for r in snapshot['items']};reports={}
  for source,url in ENDPOINTS.items():
   existing=sum(r['source'].lower().replace('-','')==source for r in rows.values())
   try:
    fetched=[];pages=0
    # Bounded pagination; site feed itself may impose smaller limits.
    for page in range(1,21 if source=='devpost' else 6 if source=='wevity' else 2):
     if page>1:time.sleep(3 if source=='wevity' else 1)
     response=requests.get(url,params={'page':page,'status[]':'open'} if source=='devpost' else {'c':'find','s':'1','gub':'1','cidx':'20','gp':page} if source=='wevity' else None,headers={'User-Agent':'NextUpRadar/1.0 (educational local prototype)','Accept':'application/json, application/rss+xml;q=0.9'},timeout=(5,20))
     if response.status_code in (401,403,406,429):raise ValueError('접근 제한 · 재시도하지 않음')
     response.raise_for_status()
     if len(response.content)>5_000_000:raise ValueError('응답 크기 초과')
     body=response.text if source in ('kstartup','wevity') else response.json()
     batch=parse_devpost(body) if source=='devpost' else parse_hackerearth(body) if source=='hackerearth' else parse_wevity(body) if source=='wevity' else parse_kstartup(body)
     fetched.extend(batch);pages+=1
     if source=='wevity':
      if not batch:break
      continue
     if source!='devpost' or not body.get('hackathons'):break
     meta=body.get('meta',{})
     if isinstance(meta.get('total_count'),int) and page*meta.get('per_page',9)>=meta['total_count']:break
    # Keep curated verified fields when a feed re-lists the same URL.
    for row in fetched:
     previous=rows.get(row['id'])
     if previous and previous.get('source_kind')=='curated_official':
      previous['listing_checked_at']=now().isoformat();continue
     rows[row['id']]=row
    reports[source]={'ok':True,'count':len(fetched),'pages':pages,'checked_at':now().isoformat(),'notice':'AI·IT 항목만 수집. 전체 플랫폼 전수 수집이 아닙니다.'}
   except (requests.RequestException,ValueError,ET.ParseError,KeyError,TypeError):
    reports[source]={'ok':False,'count':0,'checked_at':now().isoformat(),'notice':'원본 응답 확인 실패. 이전 목록은 각 확인 시각과 함께 유지합니다.'}
  snapshot={'items':list(rows.values()),'providers':reports,'updated_at':now().isoformat(),'coverage':'Devpost 모집 중 목록 최대 20페이지, HackerEarth 공개 피드, K-Startup RSS, 위비티 IT 분야 최대 5페이지 및 출처 확인 국내 공고. 전 세계 모든 공모전을 보장하지 않습니다.'}
  with LOCK:save_catalog(snapshot)
  return {'ok':True,'data':{'total':len(rows),'providers':reports,'updated_at':snapshot['updated_at']}}
