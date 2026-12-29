(()=>{
/* V51 AI营 · 每日商业情报：默认前 3 条 → 展开全部 10 条；早/午/晚切换；历史日期；情报搜索；独立阅读 */
const get=id=>document.getElementById(id)
const feed=get('feed28'),modal=get('play28'),more=get('more28'),dateSel=get('day28'),searchWrap=get('search51'),
      qInput=get('q51'),hits=get('qhits51'),pending=get('pending51'),footNote=get('footNote51'),libBtn=get('lib51')
let data=null,index=null,currentDay=null,currentDate='',current=null,active=null,expanded=false,loaded=false
const dayCache={},searchState={items:null,loading:false}
const fmtDay=d=>String(d||'').slice(5).replace('-','.')
const fmtScore=s=>(Math.round(s*10)/10).toFixed(1)
function fmtPub(p){const t=Date.parse(p);if(isNaN(t))return String(p||'').slice(0,10);const q=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit'}).formatToParts(new Date(t));const g=k=>q.find(x=>x.type===k).value;return `${g('month')}-${g('day')}`}
function el(tag,txt,cls){const e=document.createElement(tag);if(txt!=null)e.textContent=txt;if(cls)e.className=cls;return e}

function shanghai(now){
  const d=now||new Date()
  const p=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(d)
  const g=t=>p.find(x=>x.type===t).value
  const date=`${g('year')}-${g('month')}-${g('day')}`,hh=+g('hour'),mm=+g('minute')
  return {date,minutes:hh*60+mm}
}
const slots=()=> (data&&data.schedule&&data.schedule.slots)||[
  {id:'am',name:'早报',time:'08:00'},{id:'noon',name:'午报',time:'12:30'},{id:'pm',name:'晚报',time:'19:30'}]
const slotMinutes=s=>{const[h,m]=s.time.split(':').map(Number);return h*60+m}
const slotAt=(date,s)=>{const[h,m]=s.time.split(':').map(Number);const[d1,d2,d3]=date.split('-').map(Number);return new Date(Date.UTC(d1,d2-1,d3,h-8,m,0))}

function dayOf(date){
  if(currentDay&&currentDay.date===date)return currentDay
  if(data&&data.date===date)return currentDay={date:data.date,editions:data.editions,backfilled:data.backfilled}
  return dayCache[date]||null
}
async function fetchDay(date){
  const cached=dayOf(date);if(cached)return cached
  if(data&&data.date===date)return currentDay={date:data.date,editions:data.editions,backfilled:data.backfilled}
  if(!(index&&index.dates.some(d=>d.date===date))){const e=new Error('not archived');e.code='missing';throw e}
  const r=await fetch(`archive/${date}.json`,{cache:'no-store'})
  if(!r.ok)throw Error('no day')
  const d=await r.json()
  if(!Array.isArray(d.editions))throw Error('bad day')
  dayCache[date]=d
  return d
}
function isDue(date,slot){
  const t=shanghai()
  if(date<t.date)return true
  if(date>t.date)return false
  return t.minutes>=slotMinutes(slot)
}
function defaultSlotId(date,day){
  const have=(day&&day.editions||[]).map(e=>e.id)
  const t=shanghai()
  if(date===t.date){
    for(const s of [...slots()].reverse())if(t.minutes>=slotMinutes(s)&&have.includes(s.id))return s.id
    if(have.length)return have[have.length-1]
    return (slots().find(s=>t.minutes<slotMinutes(s))||slots()[0]).id
  }
  return have.includes('pm')?'pm':(have[have.length-1]||slots()[0].id)
}

/* ---------- 阅读弹窗 ---------- */
function setList(node,items,render){
  if(!node)return
  node.replaceChildren(...items.map(render))
}
function open(item,day,ed){
  active=item
  get('playtitle28').textContent=item.title
  const tag=day.backfilled?'归档':'当期'
  get('intro28').textContent=`${fmtDay(day.date)} ${ed.name} ${ed.time} · ${item.cat} · ${tag}`
  const why=get('why28');if(why)why.textContent=item.why||''
  const ev=get('event28');if(ev)ev.textContent=item.event||''
  get('insight28').textContent=item.insight||''
  get('customer28').textContent=item.customer||''
  const tools=get('tools28')
  if(tools){
    tools.replaceChildren(...(item.tools||[]).map(t=>{
      const li=el('li'), b=el('b',t.name)
      li.append(b)
      if(t.entry){
        const c=el('code',t.entry)
        if(/^https?:\/\//.test(t.entry)){const a=el('a');a.href=t.entry;a.target='_blank';a.rel='noopener noreferrer';a.append(c);li.append(' ',a)}else li.append(' ',c)
      }
      if(t.use)li.append(' — '+t.use)
      return li
    }))
  }
  get('cost28').textContent=item.cost||'—'
  get('time28').textContent=`${item.time||'—'} · ${item.level||'入门'}`
  get('pricing28').textContent=item.pricing||''
  setList(get('channels28'),item.channels||[],c=>el('li',c))
  setList(get('steps28'),item.steps||[item.step],s=>el('li',s))
  get('risk28').textContent=item.risk||''
  get('metric28').textContent=item.metric||''
  const src=get('source28')
  src.href=item.source.url
  src.textContent=(item.source.name||'原文')+(item.source.published?' · '+fmtPub(item.source.published):'')+' →'
  get('test28').textContent=`AI营评分 ${fmtScore(item.score)} / 10 · 需求明确度、启动成本、时效性、可复制性的编辑判断，不是收益承诺。`
  const read=get('readLink51');if(read)read.href=`i/${day.date}-${encodeURIComponent(item.id)}.html`
  const items=byScore(ed),k=items.indexOf(item),next=get('next34')
  next.hidden=items.length<2
  next.textContent=k===items.length-1?'回到首篇':'下一篇 →'
  next.onclick=()=>open(items[(k+1)%items.length],day,ed)
  if(!modal.open)modal.showModal()
  modal.scrollTop=0
}
const byScore=e=>[...e.items].sort((a,b)=>b.score-a.score)

/* ---------- 列表 ---------- */
function pendingInfo(date,slotId){
  const slot=slots().find(s=>s.id===slotId)||slots()[0]
  const t=shanghai()
  if(date<t.date)return null
  if(date>t.date)return {slot,text:'尚未到发布时间'}
  const target=slotAt(date,slot)
  const mins=Math.max(0,Math.round((target.getTime()-Date.now())/60000))
  const span=mins>=60?`还有 ${Math.floor(mins/60)} 小时 ${mins%60} 分`:`还有 ${mins} 分钟`
  return {slot,text:`${slot.name} ${slot.time} 自动发布 · ${span}`}
}
function renderPending(date,slotId){
  const info=pendingInfo(date,slotId)
  if(!info){pending.hidden=true;return}
  pending.hidden=false
  pending.replaceChildren(el('b',`${fmtDay(date)} ${info.slot.name} ${info.slot.time}`),el('span',info.text))
}
function renderTabs(day,slotId){
  document.querySelectorAll('#studio26 .b28 button').forEach(b=>{
    const s=slots().find(x=>x.id===b.dataset.b)
    const has=!!(day&&(day.editions||[]).some(e=>e.id===b.dataset.b))
    const due=isDue(currentDate,s)
    b.setAttribute('aria-pressed',String(b.dataset.b===slotId))
    b.disabled=false
    b.classList.toggle('pend51',!has)
    b.title=has?'':(due?`${s.name}即将发布`:`${s.time} 自动发布`)
    let sm=b.querySelector('small')
    if(!has&&due&&currentDate===shanghai().date){if(!sm){sm=el('small','更新中');b.append(sm)}}
    else if(sm)sm.remove()
  })
}
function cardNode(x,i,isFirst){
  const btn=el('button','','item51')
  btn.type='button'
  if(isFirst)btn.append(el('span','','art51'))
  else{const art=el('span','','art28');art.style.backgroundPosition=['left','center','right'][x.art||0]+' center';btn.append(art)}
  const copy=el('span','','copy28 copy51')
  const meta=el('span','','meta51')
  meta.append(el('em',String(i+1).padStart(2,'0')),el('span',x.cat),el('s','·'),el('span',fmtScore(x.score)))
  copy.append(meta,el('b',x.title),el('span',x.why||'','why51'))
  if(isFirst)copy.append(el('span','看发生了什么 · 今天怎么做　→','read34'))
  btn.append(copy,el('span','›','arr28'))
  btn.onclick=()=>open(x,currentDay,current)
  return btn
}
function render(){
  if(!currentDay)return
  const items=current&&current.items?byScore(current):[]
  const shown=expanded?items:items.slice(0,3)
  const pressed=document.querySelector('#studio26 .b28 button[aria-pressed="true"]')
  renderTabs(currentDay,current?current.id:(pressed&&pressed.dataset.b))
  if(current){
    get('status28').textContent=`${fmtDay(currentDate)} · ${items.length} 条`
    pending.hidden=true
    more.hidden=items.length<=3
    more.setAttribute('aria-expanded',String(expanded))
    more.textContent=expanded?'收起，只看前 3 条 ↑':`展开其余 ${items.length-shown.length} 条 ↓`
    feed.replaceChildren(...shown.map((x,j)=>cardNode(x,j,j===0)))
  }else{
    const sid=pressed&&pressed.dataset.b
    const isToday=currentDate===shanghai().date
    get('status28').textContent=`${fmtDay(currentDate)} · ${isToday?'待发布':'该批次未发布'}`
    renderPending(currentDate,sid||'am')
    more.hidden=true
    feed.replaceChildren()
  }
  if(dateSel&&dateSel.value!==currentDate)dateSel.value=currentDate
  const idx=index&&index.dates?index.dates:[]
  const total=idx.reduce((n,d)=>n+d.count,0)
  if(footNote)footNote.textContent=`已归档 ${idx.length} 天 · ${total} 条，每条附原文`
  if(libBtn)libBtn.textContent=`情报库 ${total} 条`
  if(window.front38&&items.length)window.front38({date:currentDate,items},()=>open(items[0],currentDay,current))
}
function selectSlot(id,day){
  const ed=day&&(day.editions||[]).find(e=>e.id===id)
  if(ed){current=ed;expanded=false;render();return true}
  current=null;expanded=false;render();return false
}
async function selectDate(date,preferSlot){
  try{
    const day=await fetchDay(date)
    currentDay=day;currentDate=date
    if(dateSel)dateSel.value=date
    const bl=get('brief51');if(bl)bl.href=`brief/${date}.html`
    const slotId=(preferSlot&&day.editions.some(e=>e.id===preferSlot))?preferSlot:defaultSlotId(date,day)
    selectSlot(slotId,day)
  }catch(e){
    currentDay={date,editions:[]};currentDate=date
    const sid=(e&&e.code==='missing'&&preferSlot)?preferSlot:defaultSlotId(date,currentDay)
    const pressed=document.querySelector('#studio26 .b28 button[aria-pressed="true"]')
    current=null;render();
    document.querySelectorAll('#studio26 .b28 button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.b===((preferSlot&&!currentDay.editions.length)?preferSlot:(pressed&&pressed.dataset.b)||sid))))
    render()
  }
}
function buildDateOptions(){
  const ds=(index&&index.dates?index.dates:[]).slice()
  const t=shanghai()
  dateSel.replaceChildren()
  if(!ds.some(d=>d.date===t.date)){
    const o=el('option',`${fmtDay(t.date)} 今日 · 待 ${slots()[0].time}`)
    o.value=t.date;dateSel.append(o)
  }
  for(const d of ds){
    const o=el('option',`${fmtDay(d.date)}${d.date===t.date?' 今日':''} · ${d.count} 条`)
    o.value=d.date;dateSel.append(o)
  }
}
function stepDate(dir){
  const vals=[...dateSel.options].map(o=>o.value).sort()
  const i=vals.indexOf(currentDate),j=i+dir
  if(i<0||j<0||j>=vals.length)return
  selectDate(vals[j],current&&current.id)
}
get('prevDay51').onclick=()=>stepDate(-1)
get('nextDay51').onclick=()=>stepDate(1)
dateSel.onchange=()=>selectDate(dateSel.value,current&&current.id)
document.querySelector('#studio26 .b28').addEventListener('click',e=>{
  const b=e.target.closest('button[data-b]')
  if(!b||b.disabled)return
  selectSlot(b.dataset.b,currentDay)
})
get('more28').onclick=()=>{expanded=!expanded;render()}

/* ---------- 情报搜索（跨日期） ---------- */
async function ensureSearch(){
  if(searchState.items||searchState.loading)return
  searchState.loading=true
  try{
    const r=await fetch('search.json',{cache:'no-store'})
    const d=await r.json()
    searchState.items=Array.isArray(d.items)?d.items:[]
  }catch(e){searchState.items=[]}
  searchState.loading=false
}
function renderHits(){
  const q=(qInput.value||'').trim().toLowerCase()
  hits.hidden=!q
  if(!q){hits.replaceChildren();return}
  const toks=q.split(/\s+/).filter(Boolean)
  const pool=searchState.items||[]
  const rows=[]
  for(const it of pool){
    const hay=(it.t+' '+it.c+' '+it.k+' '+it.src).toLowerCase()
    if(toks.every(t=>hay.includes(t)))rows.push(it)
    if(rows.length>=14)break
  }
  if(!rows.length){hits.replaceChildren(el('div',searchState.loading?'搜索中…':'没有匹配的情报，换个关键词试试','hitEmpty51'));return}
  hits.replaceChildren(...rows.map(it=>{
    const b=el('button','','hit51');b.type='button'
    const batchLabel=(slots().find(s=>s.id===it.b)||{}).name||it.b
    b.append(el('small',`${fmtDay(it.d)} · ${batchLabel} · ${it.c} · ${fmtScore(it.s)}`),el('b',it.t))
    b.onclick=()=>{closeSearch();openById(it.d,it.id)}
    return b
  }))
}
let qTimer=0
qInput.addEventListener('input',()=>{clearTimeout(qTimer);qTimer=setTimeout(renderHits,140)})
qInput.addEventListener('keydown',e=>{if(e.key==='Escape'){qInput.value='';closeSearch();e.stopPropagation()}})
function openSearch(){
  searchWrap.hidden=false;get('searchOpen51').setAttribute('aria-expanded','true')
  ensureSearch().then(renderHits)
  qInput.focus()
}
function closeSearch(){
  searchWrap.hidden=true;get('searchOpen51').setAttribute('aria-expanded','false')
}
get('searchOpen51').onclick=()=>{searchWrap.hidden?openSearch():closeSearch()}
if(libBtn)libBtn.onclick=()=>{if(searchWrap.hidden)openSearch();else qInput.focus()}

/* ---------- 按 id 打开（供更新播报 / 搜索结果使用） ---------- */
async function openById(date,id){
  try{
    const day=await fetchDay(date)
    for(const ed of day.editions){
      const it=ed.items.find(x=>x.id===id)
      if(it){currentDay=day;currentDate=date;current=ed;expanded=false;render();open(it,day,ed);return true}
    }
  }catch(e){}
  return false
}
window.cfDaily={
  openItem:id=>{
    if(current&&current.items.some(x=>x.id===id)){open(current.items.find(x=>x.id===id),currentDay,current);return true}
    if(searchState.items){const f=searchState.items.find(x=>x.id===id);if(f)return openById(f.d,id)}
    return openById(currentDate,id)
  },
  openById,refresh:()=>load()
}

/* ---------- 加载与自动同步 ---------- */
function valid(d){
  const eds=d&&Array.isArray(d.editions)?d.editions:[]
  return eds.length>0&&eds.every(e=>Array.isArray(e.items)&&e.items.every(x=>
    x.id&&x.cat&&x.title&&x.why&&x.event&&x.insight&&x.metric&&x.customer&&x.cost&&x.time&&x.pricing&&x.risk&&
    Array.isArray(x.steps)&&x.steps.length&&Array.isArray(x.tools)&&x.tools.length&&x.channels&&x.channels.length&&
    x.score!=null&&x.source&&x.source.name&&/^https?:\/\//.test(x.source.url||'')))
}
let running=false,lastSig='',urlApplied=false
function urlTarget(){
  try{
    const sp=new URLSearchParams(location.search),qd=sp.get('date'),qs=sp.get('slot')
    if(qd&&index&&index.dates.some(d=>d.date===qd))return{date:qd,slot:(qs&&slots().some(s=>s.id===qs))?qs:undefined}
  }catch(e){}
  return null
}
async function load(){
  if(running)return;running=true
  try{
    const res=await fetch('editions.json',{cache:'no-store'})
    if(!res.ok)throw Error()
    const raw=await res.json()
    if(!valid(raw)||!raw.archive)throw Error()
    data=raw;index=raw.archive
    const sig=data.builtAt+'|'+data.date+'|'+data.editions.map(e=>e.id+':'+e.items.length).join(',')
    if(sig!==lastSig){
      lastSig=sig
      buildDateOptions()
      if(!urlApplied){
        urlApplied=true
        const t=urlTarget()
        if(t){await selectDate(t.date,t.slot);loaded=true}
        else{const wantDate=(index.dates.some(d=>d.date===currentDate))?currentDate:data.date;await selectDate(wantDate,current&&current.id);loaded=true}
      }else{
        const wantDate=(index.dates.some(d=>d.date===currentDate))?currentDate:data.date
        await selectDate(wantDate,current&&current.id)
        loaded=true
      }
    }else if(!loaded){
      urlApplied=true
      const t=urlTarget()
      if(t)await selectDate(t.date,t.slot);else await selectDate(data.date)
      loaded=true
    }
  }catch(e){
    if(!loaded){get('status28').textContent='暂时无法读取';pending.hidden=true}
  }finally{running=false}
}
load()
document.addEventListener('visibilitychange',()=>{if(!document.hidden)load()})
setInterval(()=>{if(!document.hidden){load();if(!pending.hidden)render()}},60000)
})()
