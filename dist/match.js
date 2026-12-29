(()=>{
const el=id=>document.getElementById(id)
const areas=[
['AI STORE　/　自营产品在售','从一次交付到年度订阅','工作台按软件版本洽谈，AI 营按年订阅。前者看团队是否扩大使用，后者看用户到期后是否续费。','查看 AI 营每日玩法','#camp'],
['FRIDAY GROWTH　/　研发验证','商机值不值得跟进？','猎虫计划保留需求来源，供人核验。试点先对比每条有效商机的耗时和成本，再讨论企业订阅。','了解猎虫','#hunt'],
['FRIDAY X　/　市场规划','个人订阅，团队授权','从 SHIPCHECK 发布验收插件起步，计划为开发团队提供一套覆盖开发、验收和发布的工具。插件市场尚未开放交易。','查看 SHIPCHECK 流程','#proof24'],
['FRIDAY CONNECT　/　规划','让多个产品共用一项能力','计划把可复用的 AI 工作流封装成 API 和工具接口。先验证调用成本、权限与稳定性，再评估按量计费。','洽谈技术合作','partner.html?from=partner&role=developer&product=2#select'],
['FRIDAY LAB　/　长期计划','每款产品都要过三关','目标孵化 100 款产品。每周五复盘需求、付费和持续使用情况，优先投入能重复交付的方向。','看下一阶段计划','projects.html#page11'],
['FRIDAY PARTNER　/　开放洽谈','资源可以换来什么合作？','有客户可以谈渠道，有行业经验可以做试点。授权、经营分成和股权分别约定。','匹配我的资源','#partner']]
const roles=[
['小红书工作台','渠道代理试点','channel',1,'定制渠道简报','引荐一家想做小红书的商家','演示选题、创作和复盘流程','按回款结算的佣金规则和售后分工'],
['小红书工作台','企业采购','buy',1,'定制采购简报','提供一份脱敏任务和团队人数','用实际任务演示协作流程','个人号或企业号、席位和授权范围'],
['开发者开放平台','插件共创','developer',2,'定制共创简报','列出插件用途和所需权限','用 SHIPCHECK 演示发布前核验','接入权限、授权范围和维护分工'],
['AI 营 Pro','内容合作','content',3,'定制内容简报','选一个读者群和一个主题','制作一期可试读的图文玩法','如何记录有效咨询、付费与分成'],
['猎虫 HUNT BUG','行业试点','trial',0,'定制试点简报','提供授权样本，定义有效商机','对比人工与辅助核验结果','单条核验成本、耗时和误判率'],
['创始人存量权益','项目受让','equity',null,'按预算测算','选择项目、币种和预算','按项目分列拟议价格和比例','权属和交割条件。转让款归创始人，未来融资另议']]
function bind(selector,fn){
 const list=[...document.querySelectorAll(selector)]
 list.forEach((btn,i)=>btn.addEventListener('click',()=>{
  list.forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));fn(i,btn.textContent)
 }))
 list[list[0].parentElement.id==='orbit'?2:0].click()
}
bind('#orbit button',i=>{
 const [stage,title,why,action,url]=areas[i]
 el('phase').textContent=stage;el('thesis').textContent=title;el('reason').textContent=why;el('learn').textContent=action;el('learn').href=url
})
let index=0,label='',rev=0
const inputs=[...document.querySelectorAll('#whatif input')]
function clear(){
 rev++;el('brief15').hidden=true;el('brief15').value=''
 el('copy15').textContent=index===5?'复制意向':'复制邀约'
}
bind('.pick15 button',(i,name)=>{
 index=i;label=name;clear()
 const [project,title,role,p,action,give,act,check]=roles[i]
 el('project25').textContent=project
 el('fit').parentNode.dataset.art=i
 el('give25').textContent=give;el('do25').textContent=act;el('check25').textContent=check
 el('wave25').innerHTML=Array.from({length:26},(_,k)=>{const dy=k*1.7,y=25+dy,peak=3+i*3+dy*.22;return '<path d="M0 '+(y+20)+' C48 '+(116-dy)+' 72 '+peak+' 111 '+(peak+dy*.65)+' S155 '+(85-dy)+' 190 '+(12+dy)+'" opacity="'+(.35+k*.022)+'"/>'}).join('')
 el('fit').textContent=title
 el('go15').textContent=action
 el('go15').href=i===5?'partner.html?from=partner&role=equity#calc':'partner.html?from=partner&role='+role+'&product='+p+'#select'
 el('whatif').hidden=i!==0;el('multi25').href=el('go15').href.split('#')[0]+'&multi=1#select';sync25()
})
function sync25(){
 if(index!==0)return
 const base=el('go15').href.split('#')[0]
 const hash=el('whatif').open&&inputs.every(f=>f.validity.valid&&Number.isFinite(f.valueAsNumber))?'#estimate-'+inputs.map(f=>f.valueAsNumber).join('-'):'#select'
 el('multi25').href=base+'&multi=1'+hash;el('go15').href=base+hash
}
el('whatif').ontoggle=()=>{clear();sync25()}
el('go15').addEventListener('click',sync25)
el('multi25').addEventListener('click',sync25)
function simulate(){
 sync25()
 clear()
 const [count,rate,unit]=inputs.map(i=>i.valueAsNumber)
 const valid=inputs.every(i=>Number.isFinite(i.valueAsNumber)&&i.validity.valid)
 const orders=Math.floor(count*Math.round(rate*10)/1000)
 el('sales15').textContent=valid?orders+' 单　·　¥'+(orders*unit).toLocaleString('zh-CN'):'请填写有效数值，转化率为 0 至 100%'
}
inputs.forEach(i=>i.oninput=simulate)
simulate()
el('copy15').onclick=async()=>{
 const ticket=++rev
 let note='时铭你好，我关注'+roles[index][0]+'的'+roles[index][1]+'。\n'+['我可以邀请商家参与演示，希望一起确认试点范围、结算口径和售后分工。','我可以提供脱敏任务和团队人数，希望看一次工作流演示并了解交付范围。','我可以列出插件用途和所需权限，希望沟通接入、授权与维护分工。','希望选一个受众明确的主题试做内容，按咨询和付费结果讨论合作。','我可以协助定义有效需求，希望用授权样本对比核验耗时和单条成本。','我想先了解标的权属、经营记录和具体交易条件。'][index]
 if(index===0&&el('whatif').open&&el('sales15').textContent.includes('¥')){
 const [a,b,c]=inputs.map(i=>i.value)
 note+='\n假设可触达 '+a+' 家，转化率 '+b+'%，单价 ¥'+c+'，预计 '+el('sales15').textContent+'。未扣成本与分成，仅作讨论。'
 }
 if(window.__cfSign)note+='\n\n'+window.__cfSign()
 const field=el('brief15');field.value=note;field.hidden=false
 try{await navigator.clipboard.writeText(note);if(ticket===rev)el('copy15').textContent='已复制'}
 catch{if(ticket===rev){field.focus();field.select();el('copy15').textContent='请手动复制'}}
}
})()
