(()=>{
 const get=k=>document.getElementById(k),room='https://shiming-ai.github.io/shiming/friday-room.html#/'
 if(get('room30')){
 const sel=get('room30'),b=get('invite30'),field=get('url30')
 const reset=()=>{field.hidden=true;field.value=get('view30').href=room+sel.value;b.textContent='复制公开链接'}
 sel.onchange=reset;reset()
 b.onclick=async()=>{
 const url=field.value
 try{await navigator.clipboard.writeText(url);if(field.value===url)b.textContent='已复制'}
 catch{field.hidden=false;field.select();b.textContent='请手动复制'}
 }
 return
 }
 const topic=()=>{
 const selected=s=>[...document.querySelectorAll('#'+s+' input:checked')].map(x=>x.value)
 const a=selected('projects11'),b=selected('ways')
 get('talkRoom30').href=room+'contact?t='+encodeURIComponent([...a,...b].join(' · ')||'合作咨询')
 }
 topic();document.addEventListener('input',topic)
 get('resetForm').addEventListener('click',topic);get('talkRoom30').addEventListener('click',topic)
})()
;(()=>{
const el=id=>document.getElementById(id)
if(!el('ways'))return
const eq=el('hAmt').closest('details'),sales=el('clients').closest('details'),profile=document.querySelector('#select .profile44'),contact=el('contact').closest('label')
const optional=profile.querySelector('.more25')
if(optional&&contact)optional.append(contact)
const q=new URLSearchParams(location.search)
function sync(){
 const wants=[...el('ways').querySelectorAll(':checked')].map(i=>i.value),projects=[...el('projects11').querySelectorAll(':checked')].map(i=>i.value)
 const amount=['hAmt','rAmt','cAmt'].some(id=>Number(el(id).value)>0)
 const equity=wants.includes('权益受让')||amount
 const label=profile.querySelector('summary')
 label.textContent=profile.open?'合作方式与资源（多选）':wants.length?'调整合作方式与资源':'选择合作方式与资源'
 eq.classList.toggle('quiet30',!equity&&wants.length>0)
 sales.classList.toggle('quiet30',!sales.open&&wants.length>0&&!wants.some(v=>['渠道代理','项目合伙','商业授权','联合经营'].includes(v)))
 if(projects.length===1&&projects[0]==='AI 营 Pro'&&wants.length===1&&wants[0]==='产品采购'){
 el('matchDetail').textContent='年度订阅 · 每日精选与完整案例库'
 el('select').querySelector('h2').textContent='咨询 AI 营年度订阅'
 }else el('select').querySelector('h2').textContent='生成合作简报'
}
document.addEventListener('input',sync);profile.addEventListener('toggle',sync)
el('resetForm').addEventListener('click',sync)
if(q.get('from')==='camp')el('select').querySelector('h2').textContent='咨询 AI 营年度订阅'
sync()
})()
;(()=>{
 const $=id=>document.getElementById(id),dlg=$('jump30')
 if(!dlg)return
 const input=$('find30'),results=$('hits30')
 const items=[['纸间工位','AI 数字公司 · 任务协作演示','paper'],['AI 营 Pro','每日玩法 · 订阅','camp'],['猎虫 HUNT BUG','研发进展 · 行业试点','hunt'],['小红书工作台','演示 · 版本与授权','red'],['SHIPCHECK','插件验收 · 内测','proof24'],['项目洽谈提纲','权益 · 商机 · 回款','review'],['项目商业模式','产品阶段与验证','case19'],['合作方式','七种方案 · 邀请','join'],['按资源匹配','渠道 · 技术 · 资金','partner'],['投资测算','存量权益转让','invest'],['开放平台','插件 · SHIPCHECK','open'],['产品介绍','产品与进展','products'],['商业版图','100 款计划','plan'],['时铭','创始人','founder']]
 document.querySelectorAll('#projects29 b').forEach((b,i)=>items.push([b.textContent,'可谈的合作方式','join',i]))
 document.querySelectorAll('#routes29 summary b').forEach((b,i)=>items.push([b.textContent,'分工与权益','join',i+4]))
 const invite=$('room30').closest('.invite30')
 invite.id='invite41'
 items.push(['私人会客厅','对外邀请 · 复制公开链接','invite41'])
 document.querySelectorAll('#plist button').forEach((btn,i)=>{
   items.push([btn.querySelector('strong').textContent,'规划 · '+btn.querySelector('span').textContent,'pview',i])
 })
 function render(){
 const norm=s=>s.toLowerCase().replace(/\s/g,'')
 results.replaceChildren()
 const reads=Array.from(document.querySelectorAll('#feed28 button'),btn=>[
   btn.querySelector('b').textContent,'AI 营选读 · '+btn.querySelector('.copy28 span').textContent.split('　').pop(),'camp',btn
 ])
 for(const [title,sub,id,n] of [...items,...reads]){
 if(!norm(title+sub).includes(norm(input.value)))continue
 const a=document.createElement('a');a.href='#'+id
 const headline=document.createElement('b'),detail=document.createElement('small')
 headline.textContent=title;detail.textContent=sub
 a.append(headline,detail)
 a.onclick=e=>{
 e.preventDefault();dlg.close()
 if(id==='camp'&&n){n.click();return}
 let target=$(id)
 if(id==='pview')$('plist').children[n].click()
 if(['red','camp','hunt'].includes(id)){
   chooseProduct(id)
   target=$('products')
 }
 if(target.tagName==='DETAILS')target.open=true
 if(id==='join'){
 if(!$('all29').hidden)$('all29').click()
 if(n<4)$('projects29').children[n].click()
 if(n>=4){target=$('routes29').children[n-4];target.open=true}
 }
 if(location.hash!=='#'+id)history.pushState(null,'','#'+id)
 target.setAttribute('tabindex','-1');target.focus({preventScroll:true});target.scrollIntoView({block:'start'})
 }
 results.append(a)
 }
 results.scrollTop=0
 if(!results.children.length)results.textContent='没有匹配结果，试试「猎虫」「代理」或「会客厅」。'
 }
 function open(){input.value='';render();dlg.showModal();input.focus()}
 $('quick30').onclick=open;$('quit30').onclick=()=>dlg.close()
 new MutationObserver(()=>{if(dlg.open)render()}).observe($('feed28'),{childList:true})
 input.oninput=render
 document.addEventListener('keydown',e=>{
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'&&!document.querySelector('dialog[open]')){e.preventDefault();open()}
 })
 dlg.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&!e.isComposing){e.preventDefault();dlg.close()}
 },true)
 dlg.onkeydown=e=>{
 if(e.isComposing)return
 const a=[...results.children],i=a.indexOf(document.activeElement)
 if(e.key==='Enter'&&e.target===input){e.preventDefault();a[0]?.click()}
 if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();(a[i+(e.key==='ArrowDown'?1:-1)]||input).focus()}
 }
 dlg.onclick=e=>{if(e.target===dlg)dlg.close()}
})()
