const officialForm = $('#officialForm');
const officialStatus = $('#officialStatus');
const officialResults = $('#officialResults');

$('#openOfficial').onclick = () => $('#officialDialog').showModal();

function officialLink(url, label) {
 if (!url) return null;
 const link = document.createElement('a');
 link.href = url;
 link.target = '_blank';
 link.rel = 'noopener noreferrer';
 link.textContent = label;
 return link;
}

officialForm.onsubmit = async event => {
 event.preventDefault();
 const data = new FormData(officialForm);
 const source = data.get('source');
 data.delete('source');
 const submit = officialForm.querySelector('[type="submit"]');
 submit.disabled = true;
 officialResults.replaceChildren();
 officialStatus.textContent = '공식 API에 조회하고 있어요…';
 try {
  const result = await api('/api/official/' + encodeURIComponent(source) + '?' + new URLSearchParams(data));
  if (!result.ok) {
   officialStatus.textContent = result.error.message;
   return;
  }
  const {items, page, source:label} = result.data;
  officialStatus.textContent = label + ' · ' + page + '페이지 · 표시 결과 ' + items.length + '건';
  for (const item of items) {
   const card = document.createElement('article');
   card.className = 'planRow';
   const title = document.createElement('strong');
   title.textContent = item.title;
   card.append(title);
   for (const [key, prefix] of Object.entries({organizer:'기관',department:'부서',address:'주소',closes_on:'마감',posted_on:'게시',target:'대상'})) {
    if (!item[key]) continue;
    const line = document.createElement('p');
    line.textContent = prefix + ' · ' + item[key];
    card.append(line);
   }
   const links = document.createElement('div');
   links.className = 'planActions';
   const original = officialLink(item.url, source === 'kakao' ? '카카오맵에서 보기' : '공고 원문');
   const attachment = officialLink(item.attachment_url, item.attachment_name || '첨부 보기');
   if (original) links.append(original);
   if (attachment) links.append(attachment);
   card.append(links);
   officialResults.append(card);
  }
 } catch (error) {
  officialStatus.textContent = error.message;
 } finally {
  submit.disabled = false;
 }
};
