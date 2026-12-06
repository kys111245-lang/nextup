const $=s=>document.querySelector(s),esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let session=localStorage.getItem('nextup-session')||crypto.randomUUID();localStorage.setItem('nextup-session',session);let saved=new Set(JSON.parse(localStorage.getItem('nextup-saved')||'[]')),profile=null,items=[],view='all',limit=12,busy=false;
const labels={allowed:'AI 활용 허용',conditional:'AI 조건부 허용',prohibited:'AI 사용 금지',unknown:'AI 사용 규정 미확인'},modeLabels={online:'온라인',offline:'오프라인',hybrid:'온·오프라인',unknown:'진행 방식 확인 필요'};
function saveBookmarks(){localStorage.setItem('nextup-saved',JSON.stringify([...saved]));$('#savedcount').textContent=saved.size}saveBookmarks();
function filters(){return{query:$('#query').value.trim(),kind:$('#kind').value,field:$('#field').value,country:$('#country').value,mode:$('#mode').value,ai_only:$('#ai').checked,remaining_gt:$('#remaining').value?Number($('#remaining').value):null,duration_gt:$('#duration').value?Number($('#duration').value):null,team_size:$('#teamFilter').value?Number($('#teamFilter').value):null,include_unknown:$('#unknown').checked,sort:$('#sort').value}}
async function api(url,opts){let r=await fetch(url,opts);let data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'입력과 서버 연결을 확인해 주세요.');return data}
function post(data,method='POST'){return{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}}
function notice(t){$('#notice').textContent=t}
function remainingLabel(r){const d=r.assessment?.remaining_days;if(d===null||d===undefined)return '마감일 확인 필요';if(d<0)return '마감';if(d<1)return '오늘 마감';return (r.deadline_estimated?'약 ':'')+'D−'+Math.floor(d)}
function card(r,i){let a=r.assessment;const title=r.fields.includes('AI')?'AI &\nINNOVATION':'BUILD THE\nNEXT IDEA';let assessment=a&&(view==='match'||r.showAssessment)?`<div class="matchline ${a.status}"><b>${{eligible:'확인된 조건 충족',review:'확인 필요 후보',excluded:'조건 불충족'}[a.status]}</b><br>${esc([...a.reasons,...a.unknown,...a.positive].slice(0,3).join(' · '))}</div>`:'';
return `<article class="contest"><button class="bookmark ${saved.has(r.id)?'selected':''}" data-save="${r.id}" aria-label="${esc(r.title)} 관심 저장" aria-pressed="${saved.has(r.id)}">${saved.has(r.id)?'★':'☆'}</button><div class="poster p${i%6}"><small>${esc(r.source).toUpperCase()} / OPEN CALL</small><b>${title.replace('\n','<br>')}</b><span class="posterlabel">${r.kind==='hackathon'?'HACKATHON':'IDEA COMPETITION'}</span></div><div class="cardbody"><div class="tags"><span class="tag open">${esc(remainingLabel(r))}</span><span class="tag">${r.kind==='hackathon'?'해커톤':'공모전'}</span>${r.fields.map(x=>`<span class="tag ai">${esc(x)}</span>`).join('')}</div><button class="titlebutton" data-detail="${r.id}">${esc(r.title)}</button><div class="organizer">${esc(r.organizer||r.source)} · ${r.country==='kr'?'국내':'해외·글로벌'}</div><div class="carddivider"></div><div class="cardfacts"><span>${esc(modeLabels[r.mode]||'진행 방식 확인 필요')}</span><span>${r.team_min!==null&&r.team_max!==null?`${r.team_min}~${r.team_max}명`:'팀 인원 미확인'}</span></div><div class="policy ${['allowed','conditional'].includes(r.ai_policy)?'verified':''}">${esc(labels[r.ai_policy])}</div>${assessment}<div class="source"><span>${r.source_kind==='curated_official'?'공식 공고 확인':'공개 피드'} · ${esc(r.source)}</span><span>${esc((r.checked_at||'').slice(0,10))} 확인</span></div></div></article>`}
function render(){let visible=items;if(view==='saved')visible=visible.filter(x=>saved.has(x.id));if(view==='soon')visible=visible.filter(x=>x.assessment?.remaining_days!==null&&x.assessment?.remaining_days<=7&&x.assessment?.remaining_days>=0);$('#total').textContent=visible.length;$('#grid').innerHTML=visible.length?visible.slice(0,limit).map(card).join(''):'<div class="empty"><h3>조건에 맞는 대회를 찾지 못했어요.</h3>필터를 초기화하거나 ‘조건 미확인 후보도 보기’를 켜보세요.<br>미확인 규정을 충족으로 처리하지는 않아요.</div>';$('#loadMore').hidden=visible.length<=limit;document.querySelectorAll('[data-save]').forEach(b=>b.onclick=()=>{saved.has(b.dataset.save)?saved.delete(b.dataset.save):saved.add(b.dataset.save);saveBookmarks();render()});document.querySelectorAll('[data-detail]').forEach(b=>b.onclick=()=>detail(b.dataset.detail));}
async function load(){notice('');try{const f=filters(),params=new URLSearchParams();Object.entries(f).forEach(([k,v])=>{if(v!==null)params.set(k,v)});const data=await api('/api/contests?'+params);items=data.items;limit=12;render();$('#coverage').textContent=data.coverage||'공개 피드와 확인된 국내 공고를 모은 목록이에요. 모든 AI·IT 대회를 포괄하지는 않아요.';$('#providers').innerHTML=Object.entries(data.providers||{}).map(([n,v])=>`<span class="provider ${v.ok?'':'fail'}">${esc(n)} · ${v.ok?`${v.count}건 확인`:'갱신 실패 · 저장본 사용'}</span>`).join('');const count=[f.query,f.kind!=='all',f.field!=='all',f.country!=='all',f.mode!=='all',f.ai_only,f.remaining_gt!==null,f.duration_gt!==null,f.team_size!==null].filter(Boolean).length;$('#activeFilters').textContent=count?`필터 ${count}개 적용 · 제외 ${data.excluded_count}건 · 조건 미확인 ${data.unknown_count}건`:'팀 정보 없이도 전체 수집 목록을 둘러볼 수 있어요.'}catch(e){notice(e.message);$('#grid').innerHTML='<div class="empty">목록을 불러오지 못했어요. 서버 연결을 확인해 주세요.</div>'}}
let activeDetail=null;
async function detail(id){activeDetail=id;try{let r=await api('/api/contests/'+id);$('#detailBody').innerHTML=`<div class="tags">${r.fields.map(x=>`<span class="tag ai">${esc(x)}</span>`).join('')}<span class="tag">${r.kind==='contest'?'공모전':'해커톤'}</span></div><h2 class="detailtitle">${esc(r.title)}</h2><p class="detailnote">${esc(r.summary||'자세한 모집 내용은 원문에서 확인해 주세요.')}</p><button id="planForContest" class="outline">준비 계획 만들기</button><div class="detailsgrid"><div class="fact"><small>접수 마감</small>${esc(r.deadline_date||'미확인')}<br>${esc(r.date_note)}</div><div class="fact"><small>참가 인원</small>${r.team_min!==null&&r.team_max!==null?`${r.team_min}~${r.team_max}명`:'허용 범위 미확인'}</div><div class="fact"><small>참가 자격</small>${esc(r.eligibility_note)}</div><div class="fact"><small>진행 방식</small>${esc(modeLabels[r.mode])}</div><div class="fact"><small>생성형 AI 활용</small>${esc(labels[r.ai_policy])}<br>${esc(r.ai_note)}</div><div class="fact"><small>상금·시상</small>${esc(r.prize||'원문 확인 필요')}</div></div><p class="detailnote">대회 실제 진행 기간: ${esc(r.event_start||'미확인')} ~ ${esc(r.event_end||'미확인')}<br>접수 기간과 실제 대회 진행 기간은 다릅니다.</p>${(r.evidence||[]).map(x=>`<div class="evidence"><b>${esc(x.field)}</b><br>${esc(x.text)}<br><a href="${esc(x.url||r.url)}" target="_blank" rel="noopener">근거 원문</a></div>`).join('')}<p class="footnote">${esc(r.source)} · ${esc(r.source_kind==='curated_official'?'공식 공고 확인':'공개 목록 피드')} · ${esc(r.checked_at)}<br>국가 제한, 저작권, AI 활용 공개 의무 등 세부 규정은 원문에서 확인해 주세요.</p><section class="briefpanel"><div class="briefhead"><div><span class="eyebrow gray">ANNOUNCEMENT BRIEF</span><h3>요약부터 제출 준비까지</h3></div><span class="tag ai">AI 분석</span></div><p class="detailnote">공고 본문과 읽을 수 있는 PDF에서 제출물·규격·일정을 정리해요. 없는 정보는 미확인으로 남겨요.</p><button class="primary" id="generateBrief">공고 요약·제출물 분석하기</button><div id="briefStatus" role="status" aria-live="polite"></div><div id="briefBody"></div></section><a class="originlink" href="${esc(r.url)}" target="_blank" rel="noopener">모집 공고 원문 보기</a>`;$('#detailDialog').showModal();$('#planForContest').onclick=()=>openContestPlan(r);$('#generateBrief').onclick=()=>generateBrief(id);if(r.brief)renderBrief(r.brief)}catch(e){notice(e.message)}}
async function loadProfile(){try{profile=await api('/api/profile/'+session);if(profile){$('#teamSize').value=profile.size;$('#student').value=profile.student_status;$('#adult').value=profile.adult_status;$('#prep').value=String(profile.min_preparation_days);$('#interests').value=profile.interests.join(', ');$('#skills').value=profile.skills;$('#equipment').value=profile.equipment;$('#hours').value=profile.daily_hours||'';$('#teamAI').checked=profile.ai_required;$('#teamOnline').checked=profile.online_only;$('#openTeam').textContent=`우리 팀 · ${profile.size}명`}}catch(e){notice(e.message)}}
function openTeam(){$('#teamDialog').showModal()}
$('#teamForm').onsubmit=async e=>{e.preventDefault();try{const team={size:Number($('#teamSize').value),student_status:$('#student').value,adult_status:$('#adult').value,min_preparation_days:Number($('#prep').value),interests:$('#interests').value.split(',').map(x=>x.trim()).filter(Boolean),skills:$('#skills').value,equipment:$('#equipment').value,daily_hours:$('#hours').value?Number($('#hours').value):null,ai_required:$('#teamAI').checked,online_only:$('#teamOnline').checked};await api('/api/profile/'+session,post(team,'PUT'));await loadProfile();$('#teamDialog').close();notice('팀 환경을 저장했어요. 전체 목록은 그대로 유지돼요. 맞춤 추천을 눌러 적용해 보세요.')}catch(e){alert(e.message)}};
async function match(){if(!profile){openTeam();return}try{const data=await api('/api/match/'+session,post(filters()));view='match';items=data.items;limit=12;render();notice(`우리 팀 ${profile.size}명 기준 · 확인된 조건 충족 ${data.eligible_count}건 · 확인 필요 ${data.review_count}건. 자격·AI 규정 미확인은 따로 표시해요.`);$('#activeFilters').textContent='우리 팀 환경과 현재 필터를 함께 비교한 결과';openAI();$('#chatInput').value='우리 팀 조건에 맞는 대회를 찾아서 인원·마감·AI 사용 규정을 도구로 확인하고 설명해줘.'}catch(e){notice(e.message)}}
function openAI(){$('#aiPanel').hidden=false}
function bubble(text,kind){let b=document.createElement('div');b.className='bubble '+kind;b.textContent=text;$('#chatMessages').append(b);$('#chatMessages').scrollTop=$('#chatMessages').scrollHeight;return b}
function renderChatTrace(list, events) {
 const tools = {
  official_kstartup_announcements:'K-Startup 공고 조회', official_msit_announcements:'과기정통부 사업공고 조회',
  official_kakao_venues:'카카오맵 행사장 검색', search_contests:'대회 검색', search_contest_evidence:'공고 근거 검색', get_contest_detail:'상세 조회', check_team_fit:'팀 조건 확인',
  compare_contests:'후보 비교', summarize_contest:'공고 요약', refresh_contests:'목록 갱신',
 };
 const stages = {plan:'요청 분석 및 다음 단계 결정', execute:'도구 실행', respond:'최종 답변'};
 const lines = [];
 for (const event of events) {
  const tool = tools[event.tool] || event.tool;
  let text = '';
  if (event.kind === 'step_enter') text = stages[event.stage] || event.stage;
  if (event.kind === 'tool_request') text = tool + ' 시작';
  if (event.kind === 'tool_response') text = tool + (event.result?.ok === false ? ' 실패 · ' + (event.result.error?.message || '다시 확인해 주세요.') : event.cache_hit ? ' 완료 · 저장 결과 사용' : ' 완료');
  if (event.kind === 'replan') text = '재계획 ' + event.attempt + '회 · ' + event.rationale;
  if (event.kind === 'error') text = event.message;
  if (event.kind === 'rule_decision') text = event.rationale;
  if (event.kind === 'response') text = '최종 답변 생성';
  if (text) {
   const line = document.createElement('li');
   line.textContent = text;
   line.className = event.kind === 'replan' ? 'trace-replan' : '';
   lines.push(line);
  }
 }
 list.replaceChildren(...lines);
}

async function chat(message) {
 if (busy || !message.trim()) return;
 busy = true;
 openAI();
 bubble(message, 'user');
 $('#chatInput').value = '';
 $('#chatSend').disabled = true;
 const waiting = bubble('요청을 처리하고 있어요…', 'assistant');
 waiting.setAttribute('role', 'status');
 const requestId = crypto.randomUUID();
 const trace = document.createElement('details');
 trace.className = 'trace';
 trace.open = true;
 trace.innerHTML = '<summary>실행 과정 · 처리 중</summary><ol></ol>';
 const traceList = trace.querySelector('ol');
 $('#chatMessages').append(trace);
 let finished = false;
 let timer;
 async function poll() {
  try {
   const {events} = await api('/api/chat/' + session + '/' + requestId + '/events');
   if (!finished) renderChatTrace(traceList, events);
  } catch { /* The chat response also includes the complete trace. */ }
  if (!finished) timer = setTimeout(poll, 800);
 }
 timer = setTimeout(poll, 500);
 try {
  const result = await api('/api/chat', post({message, session_id:session, request_id:requestId, filters:filters()}));
  finished = true;
  waiting.textContent = result.answer;
  renderChatTrace(traceList, result.events);
  trace.querySelector('summary').textContent = '실행 과정 · 도구 ' + result.tool_calls.length + '회' +
   (result.events.some(event => event.kind === 'error') ? ' · 오류 발생' : ' · 처리 완료');
  for (const row of (result.items || []).filter(x => x.assessment.status !== 'excluded').slice(0,5)) {
   const button = document.createElement('button');
   button.className = 'chatlink';
   button.textContent = row.title + ' · ' + (row.assessment.status === 'review' ? '확인 필요' : '확인된 조건 충족');
   button.onclick = () => detail(row.id);
   $('#chatMessages').append(button);
  }
  if (result.excluded_items?.length) {
   const excluded = document.createElement('details');
   excluded.className = 'trace excludedTrace';
   excluded.open = true;
   const heading = document.createElement('summary');
   heading.textContent = '후보에서 제외된 이유';
   excluded.append(heading);
   for (const row of result.excluded_items) {
    const entry = document.createElement('p');
    entry.textContent = row.title + ' · ' + row.reasons.join(' / ');
    excluded.append(entry);
   }
   $('#chatMessages').append(excluded);
  }
  if (result.items?.length) {
   view = 'match';
   items = result.items;
   limit = 12;
   render();
  }
 } catch (error) {
  waiting.textContent = error.message;
  trace.querySelector('summary').textContent = '실행 과정 · 요청 실패';
 } finally {
  finished = true;
  clearTimeout(timer);
  busy = false;
  $('#chatSend').disabled = false;
  $('#chatMessages').scrollTop = $('#chatMessages').scrollHeight;
 }
}
$('#chatForm').onsubmit=e=>{e.preventDefault();chat($('#chatInput').value)};document.querySelectorAll('[data-prompt]').forEach(b=>b.onclick=()=>chat(b.dataset.prompt));$('#openAI').onclick=openAI;$('#closeAI').onclick=()=>$('#aiPanel').hidden=true;$('#openTeam').onclick=$('#ctaTeam').onclick=openTeam;$('#recommendHero').onclick=match;$('#search').onclick=()=>{view='all';load()};$('#query').onkeydown=e=>{if(e.key==='Enter'){view='all';load()}};for(const id of ['kind','field','country','mode','remaining','duration','teamFilter','ai','unknown','sort'])$('#'+id).onchange=()=>{if(view==='match')view='all';load()};$('#moreFilters').onclick=()=>$('#extraFilters').hidden=!$('#extraFilters').hidden;$('#loadMore').onclick=()=>{limit+=12;render()};$('#resetFilters').onclick=()=>{$('#query').value='';for(const id of ['kind','field','country','mode'])$('#'+id).value='all';for(const id of ['remaining','duration','teamFilter'])$('#'+id).value='';$('#ai').checked=$('#unknown').checked=false;$('#sort').value='recommended';view='all';load()};document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>{document.querySelectorAll('[data-view]').forEach(x=>x.classList.toggle('active',x===b));view=b.dataset.view;limit=12;load()});document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>$('#'+b.dataset.close).close());$('#refresh').onclick=async()=>{const b=$('#refresh');b.disabled=true;b.textContent='출처를 확인하고 있어요…';try{const r=await api('/api/refresh',{method:'POST'});await load();await loadFeatured();await loadUpdateStatus();notice(r.ok?'최신 목록 확인을 마쳤어요. 출처별 성공·실패 상태를 아래에서 확인할 수 있어요.':r.error.message)}catch(e){notice(e.message)}finally{b.disabled=false;b.textContent='목록 새로 확인'}};
$('#openLogs').onclick=async()=>{try{let rows=await api('/api/logs');$('#logBody').innerHTML=rows.length?rows.map(x=>`<div class="logrow">${esc(x.session_id.slice(0,8))} · 요청 ${x.request_count} · 이벤트 ${x.event_count}<button data-log="${esc(x.session_id)}">조회</button></div>`).join(''):'아직 Agent 실행 기록이 없어요.';$('#logsDialog').showModal();document.querySelectorAll('[data-log]').forEach(b=>b.onclick=async()=>{let events=await api('/api/logs/'+b.dataset.log),p=document.createElement('pre');p.textContent=JSON.stringify(events,null,2);b.parentElement.append(p);b.disabled=true})}catch(e){notice(e.message)}};
load();loadProfile();

const sectionNames={overview:'대회 요약',topic:'주제·목적',eligibility:'참가 조건',deliverables:'제출해야 할 것',format:'제출 규격',method:'제출 방법',timeline:'주요 일정',judging:'평가 기준',ai:'AI 활용 규정',cautions:'주의 사항'};
async function generateBrief(id){const button=$('#generateBrief');button.disabled=true;$('#briefStatus').textContent='공고 원문을 읽고 AI가 정리하고 있어요. 본문과 근거를 확인하는 데 잠시 걸릴 수 있어요.';try{const r=await api('/api/contests/'+id+'/summary',{method:'POST'});if(activeDetail!==id)return;if(!r.ok){$('#briefStatus').textContent=r.error.message;if(r.previous)renderBrief(r.previous);return}renderBrief(r.data);$('#briefStatus').textContent=r.cached?'최근 저장된 요약을 불러왔어요.':'원문과 근거 문구를 대조해 요약했어요.'}catch(e){if(activeDetail===id)$('#briefStatus').textContent=e.message}finally{if(activeDetail===id)button.disabled=false}}
function renderBrief(brief){let html=`<div class="brieftimestamp">${esc(brief.generated_at.slice(0,16).replace('T',' '))} 분석 · 원문 ${brief.sources.length}건</div>`;for(const [key,label] of Object.entries(sectionNames)){const facts=brief.sections[key]||[];html+=`<section class="briefsection"><h4>${esc(label)} ${!facts.length?'<span class="unknownbadge">미확인</span>':''}</h4>${facts.length?facts.map(f=>`<div class="brieffact"><p>${f.scope==='unclear'?'<span class="unknownbadge">적용 범위 확인 필요</span>':''}${f.requirement==='required'?'<span class="requiredtag">필수</span>':f.requirement==='optional'?'<span class="optionaltag">선택</span>':''}${esc(f.text)}</p><details><summary>근거 확인</summary>${f.quote?`<blockquote>${esc(f.quote)}</blockquote>`:'<small>원문에 근거 문구가 있는지 대조했어요.</small>'}<a href="${esc(f.source_url)}" target="_blank" rel="noopener">${f.source_kind==='pdf'?'PDF 원문':'공고 원문'} 확인</a></details></div>`).join(''):'<p class="unknowntext">읽은 공고 본문에서 확인하지 못했어요. 요건이 없다는 의미는 아니에요.</p>'}</section>`}
const storageKey='nextup-checklist-'+brief.contest_id;let checked=new Set();try{checked=new Set(JSON.parse(localStorage.getItem(storageKey)||'[]'))}catch{}html+=`<section class="briefsection checklist"><div class="briefhead"><h4>제출 준비 체크리스트</h4><button class="textbutton" id="downloadChecklist">텍스트 저장</button></div><p class="unknowntext">공고에서 확인한 항목을 준비·확인 목록으로 옮겼어요. 체크는 이 브라우저에 저장돼요.</p>${brief.checklist.length?brief.checklist.map(x=>`<label class="check checklistitem"><input type="checkbox" data-check="${esc(x.id)}" ${checked.has(x.id)?'checked':''}><span><small>${esc(x.group)} · ${{required:'필수',optional:'선택',unspecified:'구분 미확인'}[x.requirement]}</small>${esc(x.text)}</span></label>`).join(''):'<p class="unknowntext">확인된 제출 준비 항목이 없어요. 원문을 확인해 주세요.</p>'}</section><p class="briefnotice">${esc(brief.notice)}</p>${brief.notices.map(x=>`<p class="briefnotice">${esc(x)}</p>`).join('')}`;$('#briefBody').innerHTML=html;$('#generateBrief').textContent='저장된 요약 다시 확인';for(const b of document.querySelectorAll('[data-check]'))b.onchange=()=>{b.checked?checked.add(b.dataset.check):checked.delete(b.dataset.check);localStorage.setItem(storageKey,JSON.stringify([...checked]))};$('#downloadChecklist').onclick=()=>{const text=[brief.title,'분석 시각: '+brief.generated_at,'',...brief.checklist.map(x=>`${checked.has(x.id)?'[완료]':'[ ]'} ${x.group}: ${x.text}\n근거: ${x.source_url}`),'',brief.notice].join('\n');const u=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'})),a=document.createElement('a');a.href=u;a.download='NEXTUP-제출체크리스트.txt';a.click();URL.revokeObjectURL(u)}}

// Featured events are independent of search/team filters below the banner.
let featuredRows=[],featuredIndex=0,featuredTimer=null,featuredPaused=false,featuredHover=false,featuredFocus=false;
const featuredThemes=['peach','lavender','sky','mint'];
function renderFeatured(){
 const r=featuredRows[featuredIndex];if(!r)return;
 const root=$('#featuredHero');root.className='featuredhero '+featuredThemes[featuredIndex%featuredThemes.length];
 const days=Math.floor(r.remaining_days),deadline=(r.deadline_estimated?'예상 ':'')+(days===0?'오늘 마감':`D−${days}`);
 $('#featuredSlide').innerHTML=`<div class="featuredcontent"><span class="eyebrow">NEXTUP SPOTLIGHT · 주목할 대회</span><div class="featuredlabels"><span>${esc(r.brand)}</span><span>${r.kind==='hackathon'?'해커톤':'공모전'}</span><span>${esc(deadline)}</span></div><h1>${esc(r.title)}</h1><p>${esc(r.organizer)}<br><small>${esc(r.deadline_date)} 접수 마감${r.deadline_estimated?' · 원문 날짜 확인 필요':''}</small></p><button id="featuredOpen" class="darkbutton">대회 살펴보기 <span aria-hidden="true">↗</span></button><small class="featuredsource">${esc(r.source_kind==='curated_official'?'확인한 공고':'공개 목록')} · ${esc(r.source)} · ${esc((r.checked_at||'').slice(0,10))} 확인</small></div><div class="featuredvisual" aria-hidden="true"><div class="featuredhalo"></div><span class="featurednumber">${String(featuredIndex+1).padStart(2,'0')}</span><div class="featuredbrand"><small>YOUR NEXT CHALLENGE</small><b>${esc(r.brand)}</b><span>${r.fields.includes('AI')?'AI × POSSIBILITY':'BUILD WHAT’S NEXT'}<br>${r.kind==='hackathon'?'HACKATHON':'IDEA COMPETITION'}</span><i>↗</i></div><span class="featuredstamp">FIND YOUR<br>NEXT UP!</span></div>`;
 $('#featuredOpen').onclick=()=>detail(r.id);
 $('#featuredCount').textContent=`${String(featuredIndex+1).padStart(2,'0')} / ${String(featuredRows.length).padStart(2,'0')}`;
 $('#featuredDots').innerHTML=featuredRows.map((row,i)=>`<button aria-label="${i+1}번 배너: ${esc(row.title)}" aria-current="${i===featuredIndex?'true':'false'}" data-slide="${i}"></button>`).join('');
 document.querySelectorAll('[data-slide]').forEach(b=>b.onclick=()=>moveFeatured(Number(b.dataset.slide)));
 $('#featuredPrev').disabled=$('#featuredNext').disabled=featuredRows.length<2;
}
function moveFeatured(index){featuredIndex=(index+featuredRows.length)%featuredRows.length;renderFeatured();restartFeatured()}
function restartFeatured(){clearInterval(featuredTimer);featuredTimer=null;const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;if(featuredPaused||featuredHover||featuredFocus||document.hidden||reduced||featuredRows.length<2)return;featuredTimer=setInterval(()=>{featuredIndex=(featuredIndex+1)%featuredRows.length;renderFeatured()},7000)}
async function loadFeatured(){try{const data=await api('/api/featured');const previous=featuredRows[featuredIndex]?.id;featuredRows=data.items||[];featuredIndex=Math.max(0,featuredRows.findIndex(x=>x.id===previous));$('#featuredHero').hidden=!featuredRows.length;$('#heroFallback').hidden=!!featuredRows.length;if(featuredRows.length)renderFeatured();restartFeatured()}catch(e){/* Keep the introductory banner when the featured feed is unavailable. */}}
async function loadUpdateStatus(){try{const data=await api('/api/updates');const date=data.last_catalog_update?new Date(data.last_catalog_update).toLocaleString('ko-KR',{timeZone:'Asia/Seoul'}):'아직 없음';const state=data.last_run?.status;$('#updateStatus').textContent=`${data.enabled?'매일 오전 9시 자동 갱신 · 한국 시간':'자동 갱신 꺼짐'} · 마지막 목록 확인 ${date}${state==='failed'?' · 최근 자동 갱신 실패, 저장 목록 표시':state==='partial'?' · 일부 출처 갱신 실패, 해당 저장본 유지':''}`;}catch(e){}}
$('#featuredPrev').onclick=()=>moveFeatured(featuredIndex-1);$('#featuredNext').onclick=()=>moveFeatured(featuredIndex+1);
$('#featuredPause').onclick=()=>{featuredPaused=!featuredPaused;$('#featuredPause').textContent=featuredPaused?'▶':'Ⅱ';$('#featuredPause').setAttribute('aria-label',featuredPaused?'배너 자동 넘김 재생':'배너 자동 넘김 일시정지');restartFeatured()};
$('#featuredHero').addEventListener('mouseenter',()=>{featuredHover=true;restartFeatured()});$('#featuredHero').addEventListener('mouseleave',()=>{featuredHover=false;restartFeatured()});
$('#featuredHero').addEventListener('focusin',()=>{featuredFocus=true;restartFeatured()});$('#featuredHero').addEventListener('focusout',e=>{if(!$('#featuredHero').contains(e.relatedTarget)){featuredFocus=false;restartFeatured()}});
$('#featuredHero').addEventListener('keydown',e=>{if(e.key==='ArrowLeft'){e.preventDefault();moveFeatured(featuredIndex-1)}if(e.key==='ArrowRight'){e.preventDefault();moveFeatured(featuredIndex+1)}});
document.addEventListener('visibilitychange',restartFeatured);loadFeatured();loadUpdateStatus();
// A tab left open overnight gets fresh server data without resetting team filters.
setInterval(()=>{if(!document.hidden){loadFeatured();loadUpdateStatus();if(view!=='match')load()}},300000);
