(()=>{
const by=id=>document.getElementById(id)
const box=by('lab18'),body=by('space18')
const amounts=[...document.querySelectorAll('.quotes a')]
const links=amounts.map((a,i)=>{
 const row=document.createElement('div'),price=document.createElement('a')
 row.className='deal18'
 a.replaceWith(row)
 price.append(a.querySelector('strong'))
 row.append(a,a.querySelector('span'),price)
 return price
})
window.applyRatio18=part=>links.forEach((a,i)=>{
 a.href='partner.html?from=invest&role=equity&product='+[2,0,1][i]+'&part='+part+'#calc'
 a.setAttribute('aria-label','带入'+amounts[i].textContent+' '+part+'% 测算')
})
window.applyRatio18(10)
by('view18').onclick=()=>{by('zoom').querySelector('img').src='hunt.jpg';by('zoom').querySelector('img').alt='猎虫研发登录页';by('zoom').showModal()}
document.querySelectorAll('figure img').forEach(im=>im.addEventListener('click',()=>by('zoom').querySelector('img').alt=im.alt))
const schedule=[
['新产品发布','发布前','收集用户最担心的三个问题','发布日','用一段操作录屏回答最常见的问题','发布后','按评论中的追问补一篇使用指南'],
['团队采购','周一','整理采购方最常问的权限问题','周三','演示两名成员如何分工审核','周五','汇总试用申请，区分咨询和采购需求'],
['插件上架','准备期','公开一次权限说明的修改过程','上架前','用截图讲清安装与卸载步骤','上架后','按支持请求更新常见问题']]
function panel(title,markup){by('name18').textContent=title;body.innerHTML=markup}
function red(){
 panel('一周内容排期','<div class="opts18">'+schedule.map(a=>'<button>'+a[0]+'</button>').join('')+'</div><ol aria-live="polite"></ol><span class="hint18">预设排期示例，未连接账号或发布内容。</span>')
 const buttons=body.querySelectorAll('button')
 buttons.forEach((b,i)=>b.onclick=()=>{
 buttons.forEach(x=>x.setAttribute('aria-pressed',String(x===b)))
 const a=schedule[i]
 body.querySelector('ol').innerHTML=[1,3,5].map(j=>'<li><b>'+a[j]+'</b>'+a[j+1]+'</li>').join('')
 })
 buttons[0].click()
}
document.querySelectorAll('[data-demo]').forEach(b=>b.onclick=()=>{red();box.showModal();box.scrollTop=0})
})()
