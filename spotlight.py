"""Known organizer matching: titles mentioning a brand do not imply sponsorship."""
import re
from domain import remaining
from sources import catalog_snapshot
# Explicit organizer names only. Community groups are not the parent company.
ORGANIZERS=[
 ('현대건설',r'현대건설'),('삼성',r'삼성전자|삼성SDS|samsung(?: electronics)?'),
 ('SK',r'SK하이닉스|SK텔레콤|SK이노베이션|SK C&C|SK AX'),('LG',r'LG전자|LG CNS|LG유플러스'),
 ('NAVER',r'네이버|naver'),('Kakao',r'카카오|kakao'),('Google',r'^google(?: cloud)?$'),
 ('AWS',r'^(?:kiro / )?aws$|^amazon web services$'),('Microsoft',r'^microsoft$'),
 ('Atlassian',r'^atlassian$'),('NVIDIA',r'^nvidia$'),('국토교통부',r'국토교통부'),
 ('과학기술정보통신부',r'과학기술정보통신부'),('서울관광재단',r'서울관광재단'),('매경미디어',r'매경미디어')]
def organizer_brand(row):
 name=(row.get('organizer') or '').strip()
 # Avoid parent-company labels on developer communities, fan groups or universities.
 if re.search(r'(?i)developer group|\bgdg\b|student|community|university|대학생|동아리',name):return None
 return next((brand for brand,pattern in ORGANIZERS if re.search(pattern,name,re.I)),None)
def featured_contests(snapshot=None):
 snapshot=snapshot if snapshot is not None else catalog_snapshot();items=[]
 for row in snapshot['items']:
  brand=organizer_brand(row);days=remaining(row)
  if not brand or days is None or days<0 or not set(row.get('fields',[]))&{'AI','IT'}:continue
  if row.get('source_state') in ('closed','ended'):continue
  items.append({k:row.get(k) for k in ('id','title','organizer','source','source_kind','deadline_date','deadline_estimated','kind','fields','prize','checked_at')}|{'brand':brand,'remaining_days':days})
 items.sort(key=lambda r:(r['source_kind']!='curated_official',r['remaining_days'],r['title']))
 # Mix organizers before showing a second event from any one organizer.
 first=[];extra=[];seen=set()
 for item in items:
  (extra if item['brand'] in seen else first).append(item);seen.add(item['brand'])
 return {'items':(first+extra)[:8],'updated_at':snapshot.get('updated_at'),'notice':'등록된 주최·공동주최 명칭을 기준으로 선별합니다. 브랜드 언급만 있는 대회는 제외하며 공식 제휴를 뜻하지 않습니다.'}
