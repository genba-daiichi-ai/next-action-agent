const $ = (s) => document.querySelector(s);
const sessionId = localStorage.getItem('naa_session') || crypto.randomUUID();
localStorage.setItem('naa_session', sessionId);
let currentProblem = '';
let currentQuestions = [];

const panels = ['#inputPanel','#questionPanel','#loadingPanel','#cardPanel'];
function showPanel(id){ panels.forEach(p=>$(p).classList.toggle('hidden',p!==id)); }
function setStep(n){ document.querySelectorAll('.step').forEach((el,i)=>{el.classList.toggle('active',i+1===n);el.classList.toggle('done',i+1<n)}); }
function toast(msg){ const t=$('#toast');t.textContent=msg;t.classList.add('show');setTimeout(()=>t.classList.remove('show'),2600); }
function escapeHtml(v=''){return String(v).replace(/[&<>'"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));}
function fmtDate(v){if(!v)return '—';return new Intl.DateTimeFormat('ja-JP',{year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date(v));}

async function api(url, options={}){
  const res=await fetch(url,{headers:{'Content-Type':'application/json'},...options});
  const data=await res.json().catch(()=>({detail:'通信エラーが発生しました。'}));
  if(!res.ok) throw new Error(data.detail||'処理に失敗しました。');
  return data;
}

$('#problem').addEventListener('input',e=>$('#count').textContent=e.target.value.length);
$('#analyzeBtn').addEventListener('click',()=>runAnalyze([]));
$('#answerBtn').addEventListener('click',()=>{
  const answers=currentQuestions.map((q,i)=>({question:q,answer:$(`#answer${i}`).value.trim()}));
  if(answers.some(a=>!a.answer)){toast('すべての質問に回答してください。');return;}
  runAnalyze(answers);
});
$('#newBtn').addEventListener('click',resetForm);

async function runAnalyze(answers){
  currentProblem=$('#problem').value.trim();
  if(currentProblem.length<5){toast('困りごとをもう少し入力してください。');return;}
  showPanel('#loadingPanel');setStep(2);
  $('#loadingTitle').textContent=answers.length?'最初に試す一歩を選んでいます':'現場の状況を整理しています';
  try{
    const data=await api('/api/analyze',{method:'POST',body:JSON.stringify({session_id:sessionId,problem:currentProblem,answers})});
    if(data.status==='needs_clarification') renderQuestions(data); else if(data.status==='saved'){renderCard(data.card);await loadHistory();}
    else throw new Error('予期しない応答です。');
  }catch(e){showPanel('#inputPanel');setStep(1);toast(e.message);}
}

function renderQuestions(data){
  currentQuestions=(data.questions||[]).slice(0,2);
  $('#summaryText').textContent=data.summary||'状況を整理しました。';
  $('#questionForm').innerHTML=currentQuestions.map((q,i)=>`<div class="question"><label for="answer${i}">${i+1}. ${escapeHtml(q)}</label><input id="answer${i}" maxlength="500" placeholder="短くても大丈夫です"></div>`).join('');
  showPanel('#questionPanel');setStep(2);
}

function cardHtml(c){
  const ideas=(c.ideas||[]).map((x,i)=>`<div class="idea ${i===c.selected_index?'selected':''}"><b>${i===c.selected_index?'✓ ':''}${escapeHtml(x.title)}</b><p>${escapeHtml(x.action)}</p></div>`).join('');
  const trace=(c.agent_steps||[]).map((x,i)=>`<li><span>${i+1}</span>${escapeHtml(x)}</li>`).join('');
  return `<article class="result-card"><div class="result-top"><div><small>IMPROVEMENT CARD</small><h2>まずここから試してみましょう</h2></div><div class="saved-badge">● Firestoreに保存済み</div></div><div class="card-body"><div class="meta"><span class="tag">${escapeHtml(c.category)}</span><span class="tag priority">優先度 ${escapeHtml(c.priority)}</span><span class="tag">確認日 ${fmtDate(c.check_date)}</span></div><div class="label">FIRST ACTION</div><div class="first-action"><h3>${escapeHtml(c.first_action)}</h3><p>${escapeHtml(c.selection_reason)}</p></div><div class="label">3 OPTIONS / AI SELECTION</div><div class="ideas">${ideas}</div><div class="card-grid"><div class="info-box"><div class="label">課題の整理</div><b>${escapeHtml(c.summary)}</b></div><div class="info-box"><div class="label">確認の目印</div><b>${escapeHtml(c.success_signal)}</b></div></div>${trace?`<div class="agent-trace"><div class="label">AUTONOMOUS AGENT FLOW</div><ol>${trace}</ol></div>`:''}${c.safety_note?`<div class="safe-note">安全メモ：${escapeHtml(c.safety_note)}</div>`:''}</div></article>`;
}
function renderCard(c){$('#cardPanel').innerHTML=cardHtml(c);showPanel('#cardPanel');setStep(3);toast('改善カードを記録しました。');}

async function loadHistory(){
  try{
    const {cards}=await api(`/api/cards/${encodeURIComponent(sessionId)}`);
    if(!cards.length)return;
    $('#history').classList.remove('hidden');
    $('#historyList').innerHTML=cards.map(historyHtml).join('');
    document.querySelectorAll('[data-feedback]').forEach(b=>b.addEventListener('click',()=>submitFeedback(b.dataset.card,b.dataset.feedback)));
  }catch(e){console.warn(e);}
}

function historyHtml(c){
  const reviewed=c.status==='reviewed';
  return `<article class="history-item" id="history-${c.card_id}"><div class="history-main"><div><small>${fmtDate(c.created_at)} · ${escapeHtml(c.category)}</small><h3>${escapeHtml(c.first_action)}</h3><p>確認日 ${fmtDate(c.check_date)}</p></div><span class="status ${reviewed?'reviewed':'pending'}">${reviewed?'結果を記録済み':'確認待ち'}</span></div>${reviewed?`<div class="next-box"><b>次の小さな一歩</b><p>${escapeHtml(c.next_action)}</p></div>`:`<div class="feedback"><b>前回の改善はどうでしたか？</b><textarea id="note-${c.card_id}" placeholder="気づいたことがあれば入力してください（任意）"></textarea><div class="feedback-buttons"><button data-card="${c.card_id}" data-feedback="worked">うまくいった</button><button data-card="${c.card_id}" data-feedback="partly">少し変化があった</button><button data-card="${c.card_id}" data-feedback="not_worked">うまくいかなかった</button></div></div>`}</article>`;
}

async function submitFeedback(cardId,result){
  const note=$(`#note-${cardId}`).value.trim();toast('結果を整理しています…');
  try{const data=await api(`/api/cards/${cardId}/feedback`,{method:'POST',body:JSON.stringify({session_id:sessionId,result,note})});await loadHistory();toast('結果と次の一歩を記録しました。');}
  catch(e){toast(e.message);}
}
function resetForm(){currentProblem='';currentQuestions=[];$('#problem').value='';$('#count').textContent='0';showPanel('#inputPanel');setStep(1);window.scrollTo({top:0,behavior:'smooth'});}
loadHistory();
