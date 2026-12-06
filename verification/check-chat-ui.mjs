/** Render the production chat path with recorded inputs and an isolated DOM stub. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

class Element {
  children = [];
  textContent = '';
  className = '';
  nodes = {};
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
  querySelector(selector) { return this.nodes[selector] ??= new Element(); }
  setAttribute() {}
}
const fields = Object.fromEntries(['#chatInput','#chatSend','#chatMessages'].map(key => [key,new Element()]));
const recorded = JSON.parse(fs.readFileSync(new URL('./checklist-runs.json', import.meta.url), 'utf8'));
const replay = recorded.scenarios.find(item => item.case === '재계획').result;
const failed = recorded.scenarios.find(item => item.case === '도구 하나 실패').result.events
  .find(event => event.kind === 'tool_response' && !event.result.ok);
const response = {...replay, items:[], events:[failed, ...replay.events], excluded_items:[
  {title:'개인 참가 대회', reasons:['팀 인원 조건 불충족']},
]};
let pendingPost;
const scope = vm.createContext({
  document:{createElement:()=>new Element()}, session:'test', busy:false,
  crypto:{randomUUID:()=> 'test-request'}, openAI(){}, filters(){return{};}, post:x=>x,
  $:key=>fields[key], bubble:()=>new Element(), setTimeout:()=>1, clearTimeout(){},
  api:()=>new Promise(resolve => {pendingPost=resolve;}),
});
const source=fs.readFileSync(new URL('../static/app.js', import.meta.url), 'utf8');
const code=source.slice(source.indexOf('function renderChatTrace'), source.indexOf("$('#chatForm').onsubmit"));
vm.runInContext(code, scope);
const chat=scope.chat('대회 찾아줘');
const trace=fields['#chatMessages'].children[0];
assert.match(trace.innerHTML,/처리 중/);
pendingPost(response);
await chat;
const lines=trace.querySelector('ol').children.map(x=>x.textContent);
assert.match(lines[0],/실패/);
assert.ok(lines.find(line=>/재계획/.test(line)));
assert.equal(lines.at(-1),'최종 답변 생성');
const exclusions=fields['#chatMessages'].children.at(-1);
assert.equal(exclusions.children[0].textContent,'후보에서 제외된 이유');
assert.match(exclusions.children[1].textContent,/팀 인원 조건 불충족/);
console.log('PASS: pending status, tool failure, replan, completion, exclusion reason. DOM stub; no browser capture.');
