(()=>{
let list=[]
const el=(tag,t)=>{let a=document.createElement(tag);a.textContent=t;return a}
window.pick35=(item,date,items)=>{
 if(items)list=items.filter(x=>x.studio)
 if(!list.length)list=items||[]
 const s=item.studio||{name:item.topic,headline:item.title,outline:item.hook,inquiry:item.buyer,followup:item.steps[0],check:item.test}
 for(const [id,label,title,action,body] of [
 ['red','笔记试写',s.headline,'展开拍摄思路',s.outline],
 ['hunt',item.studio?'模拟询盘':'潜在买家',item.studio?'“'+s.inquiry+'”':s.inquiry,'查看跟进建议',s.followup],
 ['ship','验收练习',s.check,'查看试单目标',item.test]
 ]){
 const box=document.getElementById(id+'35')
 const top=el('div',''),name=el('span',date.slice(5).replace('-','.')+'　'+label+' · '+s.name),swap=el('button','换一例 ↻')
 swap.hidden=list.length<2
 swap.onclick=()=>{window.pick35(list[(list.indexOf(item)+1)%list.length],date);box.querySelector('button').focus({preventScroll:true})}
 top.append(name,swap)
 const detail=el('details','')
 detail.append(el('summary',action),el('div',body))
 box.replaceChildren(top,el('strong',title),detail)
 box.hidden=false
 }
}
})()
