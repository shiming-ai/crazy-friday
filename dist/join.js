(()=>{
 const projects=[
 ['Crazy Friday','平台与插件',2,'planet'],
 ['猎虫','获客 · 研发中',0,'beetle'],
 ['小红书工作台','内容运营 · 在售',1,'desk'],
 ['AI 营 Pro','每日玩法 · 在售',3,'news']]
 const choices=[
 ['平台层投资','受让 Crazy Friday 存量权益','equity',[0],'关注整个平台的个人、企业或机构','按美元谈受让金额，先核对持股主体、品牌和代码权属。','约定平台层权益范围，单品与平台的重叠权益不重复计价。'],
 ['单产品投资','分别了解猎虫与小红书工作台','equity',[1,2],'只想参与某一款产品的个人、企业或机构','按人民币分别测算。猎虫处于研发验证期，仅接受意向交流，未开放独立投资。','洽谈所选项目的存量权益，先确认承载主体、收益范围与退出安排。'],
 ['授权合伙','用产品开展自己的业务','license',[2],'有运营团队的服务商或品牌方','说明个人号或企业号、账号规模和使用场景。我们一起确定版本、培训和支持范围。','按期限、账号和使用范围谈授权费。转售、贴牌或二次授权需单独确认。'],
 ['项目合伙','一起负责一个项目的经营','joint',[1,2,3],'愿意持续投入时间、客户或运营团队的伙伴','你负责具体市场与日常运营，我们负责产品迭代。先定一个试点周期和双方负责人。','事先约定成本承担、回款分配和退出方式，按实际经营结果结算。'],
 ['渠道代理','把产品推荐给现有客户','channel',[2,3],'有商家、社群或行业渠道的伙伴','你引荐合适的客户，我们配合演示或提供样刊。先跑通一次从咨询到交付的流程。','按实际回款讨论佣金，先约定客户归属、退款扣回和售后分工。'],
 ['共创合作','把专业经验做成新功能或内容','create',[0,1,2,3],'开发者、创作者和行业专家','带一份脱敏需求或原型，一起做出插件、行业样例或一期 AI 营内容。','制作前确定署名、知识产权和使用权。需要商业发行时，再约定费用或分配方式。'],
 ['企业服务','为团队采购或定制一套方案','custom',[0,1,2,3],'需要解决明确业务问题的企业','提供业务流程、使用人数与验收标准。先确认能否直接采购，猎虫目前只谈试点。','按软件授权或定制范围报价，交付节点、验收与维护写入方案。']]
 const $=id=>document.getElementById(id)
 const rail=$('projects29'),list=$('routes29')
 let selected=-1
 projects.forEach(([name,desc,id,art],i)=>{
 const b=document.createElement('button');b.className=art
 b.innerHTML='<span aria-hidden="true"></span><b>'+name+'</b><small>'+desc+'</small>'
 b.onclick=()=>show(selected===i?-1:i)
 rail.append(b)
 })
 function show(i){
 selected=i
 const share=$('room30')
 share.value=['home','prod/hunt','prod/xhs','prod/aiy'][i]||'home'
 share.dispatchEvent(new Event('change'))
  Array.from(rail.children).forEach((b,k)=>b.setAttribute('aria-pressed',i===k))
 $('all29').hidden=i===-1
 let n=0
 list.replaceChildren()
 choices.forEach(([title,short,role,ids,who,work,terms],k)=>{
 if(i!==-1&&!ids.includes(i))return
 n++
 const d=document.createElement('details');d.name='route29'
 d.innerHTML='<summary><em>0'+(k+1)+'</em><span><b>'+title+'</b><small>'+short+'</small></span><i aria-hidden="true"></i></summary><div class="body29"><dl><dt>适合</dt><dd>'+who+'</dd><dt>分工</dt><dd>'+work+'</dd><dt>合作条款</dt><dd>'+terms+'</dd></dl><div class="links29"><strong>选择项目，带入简报</strong></div></div>'
 const links=d.querySelector('.links29')
 for(const p of (i===-1?ids:[i])){
 const a=document.createElement('a')
 a.href='partner.html?from=join&role='+role+'&product='+projects[p][2]+'#select'
 a.textContent=projects[p][0]+' →'
 links.append(a)
 }
 if(role==='equity'){const a=document.createElement('a');a.href='#invest';a.textContent='先测算比例';a.className='minor29';links.append(a)}
 list.append(d)
 })
 $('count29').textContent=(i===-1?'全部 ':projects[i][0]+' · ')+n+' 种方式'
 }
 $('all29').onclick=()=>show(-1);show(-1)
})()
