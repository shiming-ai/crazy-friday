(()=>{
/* 更新播报：AI 营每日情报的 editions.json 一变，右下角信号灯亮起；点开看这次到底新增/更新了什么（每条带具体数字与出处） */
const KEY='cf_intel_v1', wrap=document.createElement('div')
wrap.id='intel51'
wrap.dataset.state='idle'
wrap.innerHTML=`
<button id="lamp51" type="button" aria-haspopup="dialog" aria-expanded="false" aria-controls="panel51" aria-label="AI 营更新播报，点击查看更新了什么">
<span class="dot51" aria-hidden="true"></span><span id="lab51">更新</span>
</button>
<section id="panel51" class="panel51" role="dialog" aria-label="AI 营 · 更新播报" hidden>
<header class="phead51"><div><b>更新播报</b><small id="when51"></small></div><button id="close51" type="button" aria-label="关闭更新播报">×</button></header>
<p id="lede51" class="lede51"></p>
<div id="list51" class="list51"></div>
<footer id="foot51" class="pfoot51"></footer>
</section>`
document.body.appendChild(wrap)

const lamp=wrap.querySelector('#lamp51'),lab=wrap.querySelector('#lab51'),panel=wrap.querySelector('#panel51'),
 closeBtn=wrap.querySelector('#close51'),when=wrap.querySelector('#when51'),lede=wrap.querySelector('#lede51'),
 list=wrap.querySelector('#list51'),foot=wrap.querySelector('#foot51')
let cur=null,curKey='',isOpen=false

const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
function readSnap(){try{const s=JSON.parse(localStorage.getItem(KEY)||'null');return s&&typeof s==='object'&&s.key?s:null}catch(e){return null}}
function writeSnap(s){try{localStorage.setItem(KEY,JSON.stringify(s))}catch(e){}}
function fmtDT(dt){try{const p=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(new Date(dt));const g=t=>p.find(x=>x.type===t).value;return g('month')+'-'+g('day')+' '+g('hour')+':'+g('minute')}catch(e){return ''}}
const fmtDay=d=>String(d||'').slice(5).replace('-','.')
const firstSent=s=>{const t=String(s||'').trim();if(!t)return '';const i=t.indexOf('。');let x=(i>0?t.slice(0,i):t).replace(/\s+/g,' ');return x.length>58?x.slice(0,56)+'…':x}

function flatten(d){const out=[];for(const e of d.editions||[])for(const it of e.items||[])out.push({id:it.id,title:it.title,cat:it.cat||'',score:it.score,why:it.why||'',metric:it.metric||'',src:(it.source&&it.source.name)||'',_eid:e.id,_ename:e.name||'',_etime:e.time||''});return out}
function fp(d){
  let h=5381
  for(const e of d.editions||[])for(const it of e.items||[]){const s=it.id+'|'+it.title+'|'+it.score+'|'+(it.why||'');for(let i=0;i<s.length;i++)h=((h*33)^s.charCodeAt(i))>>>0}
  return (d.builtAt||'')+'|'+(d.updatedAt||'')+'|'+h
}
function diffOf(prevItems,all){
  const pm=new Map(prevItems.map(x=>[x.id,x])),cm=new Set(all.map(x=>x.id))
  const added=[],changed=[],removed=[]
  for(const it of all){const p=pm.get(it.id);if(!p){added.push(it);continue}
    if(p.title!==it.title||p.score!==it.score||(p.why||'')!==(it.why||''))changed.push({it,p})}
  for(const p of prevItems)if(!cm.has(p.id))removed.push(p)
  return {added,changed,removed}
}
function groupsOf(items){
  const m=new Map()
  for(const it of items){const k=it._eid||'x';if(!m.has(k))m.set(k,{id:k,name:it._ename,time:it._etime,items:[]});m.get(k).items.push(it)}
  return [...m.values()]
}
function view(prev,cur){
  const all=flatten(cur),total=all.length,eds=(cur.editions||[]).length,build=fmtDT(cur.builtAt)
  if(!prev)return {mode:'first',groups:groupsOf(all),count:total,prevSaved:'',
    lede:`${fmtDay(cur.date)} 这期共 ${eds} 批 ${total} 条，最近更新在 ${build}。每条都带硬数字和出处，点开能看原文与第一步。`}
  if(prev.key===curKey)return {mode:'read',groups:[],count:0,prevSaved:prev.savedAt||'',
    lede:`你已经看过最新版（${build}）：${eds} 批 ${total} 条，没有新的更新。下面是本期评分最高的 3 条：`}
  const d=diffOf(prev.items||[],all)
  const count=d.added.length+d.changed.length+d.removed.length
  if(!count)return {mode:'same',groups:[],count:0,prevSaved:prev.savedAt||'',
    lede:`数据版本刷新了（${build}），但条目没有增删改。`}
  const rows=[]
  for(const it of d.added)rows.push({...it,_tag:'新增'})
  for(const c of d.changed){const b=[];if(c.p.title!==c.it.title)b.push('标题有改动');if(c.p.score!==c.it.score)b.push(`评分 ${c.p.score} → ${c.it.score}`);if((c.p.why||'')!==(c.it.why||''))b.push('简介有改动');rows.push({...c.it,_tag:'更新',_note:b.join('；')||'有改动'})}
  for(const r of d.removed)rows.push({...r,_tag:'撤下',_gone:1})
  const bits=[]
  if(d.added.length)bits.push(`新增 ${d.added.length} 条`)
  if(d.changed.length)bits.push(`更新 ${d.changed.length} 条`)
  if(d.removed.length)bits.push(`撤下 ${d.removed.length} 条`)
  return {mode:'diff',groups:groupsOf(rows),count,prevSaved:prev.savedAt||'',
    lede:`你上次看的是 ${fmtDT(prev.savedAt)} 那版。这次${bits.join('、')}：`}
}

function rowHTML(it){
  const tag=it._tag
  const cls=tag==='新增'?'new':tag==='更新'?'upd':tag==='撤下'?'off':''
  const hard=firstSent(it.metric),src=it.src?`<span class="src51"> · ${esc(it.src)}</span>`:''
  return `<button class="it51" type="button" data-id="${esc(it.id)}"${it._gone?' disabled':''}>
    <span class="row51">${tag?`<span class="tag51 ${cls}">${tag}</span>`:''}<span>${esc(it.cat||'')}</span><em>${it.score!=null?(Math.round(it.score*10)/10).toFixed(1):''}</em></span>
    <b>${esc(it.title)}</b>${it._note?`<small>${esc(it._note)}</small>`:''}
    ${hard?`<p class="hard51">${esc(hard)}${src}</p>`:''}</button>`
}
function render(v){
  const total=flatten(cur).length,eds=(cur.editions||[]).length
  when.textContent=`AI 营情报 · ${fmtDay(cur.date)} · ${eds} 批 ${total} 条 · ${fmtDT(cur.builtAt)} 更新`
  lede.textContent=v.lede
  let html=''
  if(v.mode==='first'||v.mode==='diff'){
    for(const g of v.groups){
      html+=`<div class="grp51"><b>${esc(g.name||'')}${g.time?` ${esc(g.time)}`:''}<i> · ${g.items.length} 条</i></b>${g.items.map(rowHTML).join('')}</div>`
    }
  }else if(v.mode==='read'){
    const top=flatten(cur).sort((a,b)=>b.score-a.score).slice(0,3)
    html=`<div class="grp51"><b>本期评分最高 3 条<i> · 点开验证</i></b>${top.map(rowHTML).join('')}</div>`
  }
  list.innerHTML=html
  list.scrollTop=0
  foot.innerHTML=`<b>只记在本机</b>：${v.prevSaved?`上次打开 ${fmtDT(v.prevSaved)}`:'第一次打开'} · 数据一变，这里会亮起来。`
  wrap.dataset.ready='1'
}

function setState(s){wrap.dataset.state=s}
function setLamp(v){
  if(v.mode==='first'){lab.textContent=`更新 ${v.count} 条`;lamp.setAttribute('aria-label',`AI 营更新播报：本期 ${v.count} 条，点击查看具体更新`)}
  else if(v.mode==='diff'){lab.textContent=`${v.count} 条变化`;lamp.setAttribute('aria-label',`AI 营更新播报：这次有 ${v.count} 条变化，点击查看`)}
  else{lab.textContent='已是最新';lamp.setAttribute('aria-label','AI 营更新播报：已是最新，点击查看本期要点')}
}

async function pull(first){
  try{
    const r=await fetch('editions.json',{cache:'no-store'})
    if(!r.ok)return
    const d=await r.json()
    if(!d||!Array.isArray(d.editions)||!d.editions.length)return
    const k=fp(d)
    if(!cur){cur=d;curKey=k}
    else if(k!==curKey){
      cur=d;curKey=k
      const v=view(readSnap(),cur)
      if(v.mode==='diff'||v.mode==='first'){setState('unread');setLamp(v)}
      if(isOpen)render(view(readSnap(),cur))
      return
    }
    if(first||!wrap.dataset.ready){
      const v=view(readSnap(),cur)
      if(v.mode==='first'||v.mode==='diff'){setState('unread');setLamp(v)}else{setState('read');setLamp(v)}
      render(v)
    }
  }catch(e){}
}

function adopt(){
  if(!cur)return
  writeSnap({key:curKey,savedAt:new Date().toISOString(),items:flatten(cur).map(x=>({id:x.id,title:x.title,score:x.score,why:x.why}))})
  setState('read')
  setLamp(view(readSnap(),cur))
}
function openPanel(){
  if(!cur)return
  const prev=readSnap(),v=view(prev,cur)
  panel.hidden=false;isOpen=true;lamp.setAttribute('aria-expanded','true')
  adopt()
  render(v)
}
function closePanel(){panel.hidden=true;isOpen=false;lamp.setAttribute('aria-expanded','false')}

lamp.addEventListener('click',()=>{isOpen?closePanel():openPanel()})
closeBtn.addEventListener('click',closePanel)
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&isOpen)closePanel()})
document.addEventListener('click',e=>{if(isOpen&&!wrap.contains(e.target))closePanel()})
list.addEventListener('click',e=>{
  const b=e.target.closest('button.it51[data-id]')
  if(!b||b.disabled)return
  const id=b.dataset.id
  closePanel()
  let ok=false
  try{ok=!!(window.cfDaily&&window.cfDaily.openItem&&window.cfDaily.openItem(id))}catch(err){ok=false}
  if(!ok){location.hash='#studio26';try{window.dispatchEvent(new CustomEvent('cf:intel-open',{detail:{id}}))}catch(err){}}
})

wrap.dataset.ready=''
pull(true)
setInterval(()=>{if(!document.hidden)pull(false)},300000)
document.addEventListener('visibilitychange',()=>{if(!document.hidden)pull(false)})
window.cfIntel={open:openPanel,close:closePanel,refresh:()=>pull(true)}
})()
