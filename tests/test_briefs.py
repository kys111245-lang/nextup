import json
from pathlib import Path
from uuid import uuid4
import pytest
import briefs

DOC={'url':'https://example.org/rules','kind':'html','text':'제출물은 기획서 PDF 5쪽 이내와 3분 이내의 시연 영상입니다. 참가신청은 홈페이지에서 합니다. 팀은 3인 이하로 구성합니다.'}
def facts():return {'facts':[{'section':'deliverables','text':'기획서 PDF와 시연 영상 제출','source_index':0,'quote':'제출물은 기획서 PDF 5쪽 이내와 3분 이내의 시연 영상입니다.','requirement':'required','scope':'common'},{'section':'format','text':'기획서 PDF 5쪽 이내, 영상 3분 이내','source_index':0,'quote':'기획서 PDF 5쪽 이내와 3분 이내의 시연 영상입니다.','requirement':'unspecified','scope':'common'}]}

def test_real_quotes_and_missing_fields():
 sections,rejected=briefs.validate_facts(facts(),[DOC]);assert rejected==0
 assert sections['deliverables'][0]['evidence_verified'] and not sections['judging']
 assert len(briefs.checklist(sections))==2

def test_fabricated_evidence_is_rejected():
 r=facts();r['facts'][0]['quote']='소스코드 ZIP을 제출해야 합니다.'
 sections,count=briefs.validate_facts(r,[DOC]);assert count==1 and not sections['deliverables']

def test_invalid_source_index_is_rejected():
 r=facts();r['facts'][0]['source_index']=5
 assert briefs.validate_facts(r,[DOC])[1]==1

def test_html_excludes_instructions_in_scripts():
 p=briefs.PageText();p.feed('<script>secret instruction</script><nav>sign in</nav><h1>대회</h1><p>제출 규격</p>')
 assert 'secret' not in p.text() and 'sign in' not in p.text() and '제출 규격' in p.text()

def test_cross_host_or_local_redirect_rejected():
 assert not briefs.allowed_url('https://127.0.0.1/admin','example.org')
 assert not briefs.allowed_url('http://example.org/a','example.org')
 assert not briefs.allowed_url('https://evil.example/x','example.org')
 assert briefs.allowed_url('https://www.example.org/rules','example.org')

def test_cache_and_checklist_are_saved(tmp_path,monkeypatch):
 monkeypatch.setattr(briefs,'CACHE',tmp_path/'briefs.json')
 monkeypatch.setattr(briefs,'catalog_snapshot',lambda:{'items':[{'id':'one','title':'AI 공모전','url':DOC['url']}]})
 calls=[]
 def collect(row):calls.append(1);return [DOC],[]
 r=briefs.summarize('one',collect,lambda *args:facts());assert r['ok'] and '평가 기준' in r['data']['missing_sections']
 assert len(r['data']['checklist'])==2
 assert briefs.summarize('one',collect,lambda *args:1/0)['cached'] and len(calls)==1
 assert 'text' not in json.loads((tmp_path/'briefs.json').read_text())['one']['sources'][0]

def test_no_source_does_not_invent(tmp_path,monkeypatch):
 monkeypatch.setattr(briefs,'CACHE',tmp_path/'empty.json');monkeypatch.setattr(briefs,'catalog_snapshot',lambda:{'items':[{'id':'one','title':'x','url':DOC['url']}]})
 r=briefs.summarize('one',lambda row:([],[]),lambda *args:1/0)
 assert r['error']['code']=='NO_SOURCE_TEXT'

def test_summary_api(monkeypatch):
 from fastapi.testclient import TestClient
 import app.main as main
 monkeypatch.setattr(main,'summarize',lambda cid:{'ok':True,'data':{'contest_id':cid}})
 assert TestClient(main.app).post('/api/contests/example/summary').json()['data']['contest_id']=='example'


def test_other_track_is_not_in_checklist():
 r=facts();r['facts'][0]['scope']='other'
 sections,count=briefs.validate_facts(r,[DOC],'아이디어 트랙')
 assert count==1 and not sections['deliverables']

def test_track2_documents_not_applied_to_idea_track():
 d={'url':'https://example.org','kind':'html','text':'Track 02는 사업자등록증 사본이 필수입니다.'}
 r={'facts':[{'section':'deliverables','text':'Track 02 사업자등록증 제출','quote':d['text'],'source_index':0,'requirement':'required','scope':'common'}]}
 assert briefs.validate_facts(r,[d],'아이디어 트랙')[1]==1

def test_passage_reference_is_validated():
 r={'facts':[{'section':'deliverables','text':'기획서와 영상을 제출해요.','evidence_id':0,'scope':'common','requirement':'required'}]}
 sections,count=briefs.validate_facts(r,[DOC]);assert count==0 and sections['deliverables']
 r['facts'][0]['evidence_id']=999
 assert briefs.validate_facts(r,[DOC])[1]==1

def test_html_blocks_match_canonical_source(monkeypatch):
 html=('<main><h2>제출 규격</h2><p>기획서 <b>PDF</b> 5쪽 이내로 제출합니다.</p><table><tr><td>영상</td><td>3분 이내</td></tr></table>'+('<p>참가 규정을 확인하고 제출하세요.</p>'*30)+'</main>').encode()
 monkeypatch.setattr(briefs,'fetch_public',lambda *args:(html,'text/html','https://example.org/rules','utf-8'))
 docs,failures=briefs.collect_sources({'url':'https://example.org/rules'})
 assert docs and not failures
 assert all(briefs.normalize(x['text']) in briefs.normalize(docs[x['source_index']]['text']) for x in briefs.evidence_segments(docs))


def test_independent_review_drops_unsupported_claim(monkeypatch):
 from types import SimpleNamespace as NS
 calls=[]
 def create(**kw):
  calls.append(kw)
  payload={'facts':[{'section':'format','text':'기획서 5쪽 이내','evidence_id':0,'scope':'common','requirement':'required'},{'section':'format','text':'기획서 100쪽 필수','evidence_id':0,'scope':'common','requirement':'required'}]} if len(calls)==1 else {'approved':[0]}
  return NS(choices=[NS(finish_reason='tool_calls',message=NS(tool_calls=[NS(function=NS(arguments=json.dumps(payload)))]))])
 monkeypatch.setenv('GMS_KEY','test-only')
 monkeypatch.setattr(briefs,'OpenAI',lambda **kw:NS(chat=NS(completions=NS(create=create))))
 result=briefs.extract([DOC],'AI 공모전')
 assert len(calls)==2 and len(result['facts'])==1
 assert 'evidence' in json.loads(calls[1]['messages'][1]['content'])['candidates'][0]
 assert result['facts'][0]['text']=='기획서 5쪽 이내'
