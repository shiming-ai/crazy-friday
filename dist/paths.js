(()=>{
const $=s=>document.querySelector(s),btns=[...document.querySelectorAll('.paths38 button')],main=$('#feature38'),side=$('#side38')
const rows=[
 ['AI 营 Pro · 每日选读','看一单 AI 服务怎么做','#camp','看工作台演示','#red'],
 ['合作方案 · 7 种方式','看看你的资源适合哪个项目','#partner','比较合作方式','#join'],
 ['受邀交流 · 创始人存量权益','对比三个项目的商业模式','#case19','估值与测算','#invest']
]
let mode=0,cover='portfolio/30.webp'
function show(i){
 mode=i
 const tip=$('#tip40')
 tip.href=['#camp','#partner','#review'][i]
 tip.textContent=['选一篇 AI 营玩法给我','按资源匹配合作方案','准备一份洽谈提纲'][i]+' →'
 tip.onclick=e=>{
  if(!mode&&!$('#scout34').disabled){e.preventDefault();$('#help').close();$('#scout34').click()}
  if(mode===2)$('#review').open=true
 }
 main.querySelector('img').src=[cover,'workbench.jpg','007.webp'][i]
 main.querySelector('img').style.objectPosition=i?'center':main.querySelector('img').dataset.side||'center'
 btns.forEach((b,j)=>b.setAttribute('aria-pressed',i===j))
 const [label,title,url,alt,more]=rows[i]
 main.querySelector('small').textContent=label
 main.querySelector('strong').textContent=title
 main.href=url;side.href=more;side.textContent=alt
}
show(0)
btns.forEach((b,i)=>b.onclick=()=>show(i))
window.front38=(issue,read)=>{
 main.onclick=e=>{if(!mode&&!e.metaKey&&!e.ctrlKey){e.preventDefault();read()}}
 const first=issue.items[0]
 cover=first.cover||'daily.webp'
 main.querySelector('img').dataset.side=first.cover?'center':['left','center','right'][first.art]||'center'
 rows[0][0]='AI 营 Pro　/　'+issue.date.slice(5).replace('-','.')+' 选读'
 rows[0][1]=issue.items[0].title
 if(!mode)show(0)
}
$('#related38').onclick=()=>$('#play28').close()
})()
;(()=>{
 const q=s=>document.querySelector(s),items=[...document.querySelectorAll('.agenda37 li')]
 const copy=q('#copy40'),clear=q('#clear40'),out=q('#out40'),status=q('#status40')
 let revision=0
 function sync(){
  revision++
  const sel=items.filter(li=>li.querySelector('input').checked)
  copy.disabled=clear.disabled=!sel.length
  copy.textContent=sel.length?'复制提纲 · '+sel.length+' 项':'请先选择项目'
  out.hidden=true;status.textContent=''
  const sign43=(window.__cfSign?window.__cfSign():'')
 out.value=sel.length?['Crazy Friday · 洽谈提纲',...sel.map(li=>li.firstElementChild.textContent+'｜'+li.querySelector('strong').textContent+'\n'+li.querySelector('p').textContent),q('.note37 p').textContent,sign43].join('\n\n'):''
 }
 items.forEach((li,i)=>{
  const label=document.createElement('label'),c=document.createElement('input'),a=document.createElement('a'),nav=document.createElement('nav')
  c.type='checkbox';c.onchange=sync;c.setAttribute('aria-label','选择'+li.firstElementChild.textContent)
  label.append(c,'加入提纲');a.href=['#proof24','#hunt','#red'][i];a.textContent=['看插件内测','看模拟询盘','看排期示例'][i]+' →'
  nav.append(label,a);li.append(nav)
 })
 clear.onclick=()=>{items.forEach(li=>li.querySelector('input').checked=false);sync()}
 copy.onclick=async()=>{
  const token=++revision
  try{await navigator.clipboard.writeText(out.value);if(token===revision)status.textContent='已复制所选项目的洽谈提纲'}
  catch{if(token===revision){out.hidden=false;out.focus();out.select();status.textContent='已选中提纲，请手动复制'}}
 }
 sync()
})()
