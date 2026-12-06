const plansDialog = $('#plansDialog');
const planForm = $('#planForm');
const planList = $('#planList');
const planPath = '/api/plans/' + session;
let activePlan = null;

function planNotice(text, warning = false) {
 const element = $('#plansNotice');
 element.textContent = text;
 element.classList.toggle('planWarning', warning);
}

function editPlan(plan) {
 activePlan = plan;
 planList.hidden = true;
 planForm.hidden = false;
 $('#planContest').textContent = plan.contest_title;
 for (const name of ['title', 'date', 'start', 'end', 'owner', 'notes', 'status']) {
  const value = plan[name] || '';
  planForm.elements[name].value = ['start', 'end'].includes(name) ? value.slice(0,5) : value;
 }
}

function openContestPlan(contest) {
 $('#detailDialog').close();
 planNotice('');
 editPlan({
  contest_id:contest.id, contest_title:contest.title, status:'todo',
  date:new Intl.DateTimeFormat('sv-SE', {timeZone:'Asia/Seoul'}).format(new Date()),
 });
 plansDialog.showModal();
}

async function showPlans(message = '', warning = false) {
 activePlan = null;
 planForm.hidden = true;
 planList.hidden = false;
 planNotice(message, warning);
 planList.textContent = '저장된 계획을 불러오고 있어요…';
 try {
  const plans = await api(planPath);
  if (activePlan) return;
  planList.replaceChildren();
  if (!plans.length) planList.textContent = '저장된 계획이 없어요. 대회 상세에서 준비 계획을 만들 수 있어요.';
  for (const plan of plans) {
   const row = document.createElement('article');
   row.className = 'planRow';
   const status = {todo:'예정', doing:'진행 중', done:'완료'}[plan.status];
   row.innerHTML = `<strong>${esc(plan.title)}</strong><p>${esc(plan.contest_title)}</p>
    <p>${esc(plan.date)} · ${esc(plan.start.slice(0,5))}–${esc(plan.end.slice(0,5))} · ${esc(status)}${plan.owner ? ' · '+esc(plan.owner) : ''}</p>
    <small>생성 ${esc(new Date(plan.created_at).toLocaleString('ko-KR',{timeZone:'Asia/Seoul'}))}</small>
    <div class="planActions"><button class="outline" data-edit>상세·수정</button><button class="outline" data-remove>삭제</button></div>`;
   row.querySelector('[data-edit]').onclick = async () => {
    try {
     const saved = await api(planPath + '/' + plan.id);
     planNotice('');
     editPlan(saved);
    } catch (error) { planNotice(error.message, true); }
   };
   row.querySelector('[data-remove]').onclick = async () => {
    if (!confirm('이 준비 계획을 삭제할까요?')) return;
    try {
     await api(planPath + '/' + plan.id, {method:'DELETE'});
     await showPlans('계획을 삭제했어요.');
    } catch (error) { planNotice(error.message, true); }
   };
   planList.append(row);
  }
 } catch (error) {
  planList.replaceChildren();
  planNotice(error.message, true);
 }
}

$('#openPlans').onclick = () => { plansDialog.showModal(); showPlans(); };
$('#backToPlans').onclick = () => showPlans();

$('#draftPlan').onclick = async () => {
 const plan = activePlan;
 const button = $('#draftPlan');
 button.disabled = true;
 planNotice('공고와 팀 환경을 바탕으로 AI 초안을 작성하고 있어요…');
 try {
  const draft = await api(planPath + '/draft/' + encodeURIComponent(plan.contest_id), {method:'POST'});
  if (activePlan !== plan) return;
  if (!planForm.elements.title.value) planForm.elements.title.value = draft.title;
  const notes = planForm.elements.notes;
  const combined = (notes.value ? notes.value + '\n\n' : '') + draft.notes;
  if (combined.length > notes.maxLength) {
   planNotice('메모 한도를 넘었어요. 기존 메모를 줄인 뒤 초안을 다시 요청해 주세요.', true);
   return;
  }
  notes.value = combined;
  planNotice('초안을 작성했어요. 날짜와 시간을 정한 뒤 저장해 주세요.');
 } catch (error) {
  if (activePlan === plan) planNotice(error.message, true);
 } finally { button.disabled = false; }
};

planForm.onsubmit = async event => {
 event.preventDefault();
 const plan = activePlan;
 const payload = Object.fromEntries(new FormData(planForm));
 if (!payload.title.trim() || payload.start >= payload.end) {
  planNotice('할 일을 입력하고 종료 시각을 시작 시각보다 늦게 정해 주세요.', true);
  return;
 }
 const save = planForm.querySelector('[type=submit]');
 save.disabled = true;
 try {
  const result = await api(planPath + (plan.id ? '/' + plan.id : ''),
   post({...payload, contest_id:plan.contest_id}, plan.id ? 'PUT' : 'POST'));
  const clashes = result.overlaps.map(item => item.title + ' (' + item.start.slice(0,5) + '–' + item.end.slice(0,5) + ')');
  if (activePlan === plan) await showPlans(clashes.length ? '저장했어요. 시간이 겹치는 계획 · ' + clashes.join(', ') : '준비 계획을 저장했어요.', Boolean(clashes.length));
 } catch (error) {
  if (activePlan === plan) planNotice(error.message, true);
 } finally { save.disabled = false; }
};
