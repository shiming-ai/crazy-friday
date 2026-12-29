(()=>{
const works=[
['有了','AI 软件创造',[7,5],'用一句话描述工具，让原型跟着反馈迭代。','与开发者试做一款小工具，记录从需求到交付的修改轮次。'],
['既有','企业 AI 平台',[4,3],'把团队的业务流程和 AI 工具放进同一个工作空间。','与企业选一条重复流程，对比上线前后的交付时间和返工量。'],
['牛马出逃','人生模拟',[9,8],'留在原岗位、转行或创业，同一笔积蓄能支撑多久？','与职业顾问设计不同人生路径，比较现金流与时间成本。'],
['续杯音乐','AI 音乐体验',[14,15],'让音乐随专注、通勤和休息场景切换。','与音乐人试做授权曲目合集，验证用户是否愿意反复收听。'],
['AI 宠物守护神','宠物影像',[1],'把日常照片做成保留毛色、神态和独特印记的纪念写真。','与宠物店试拍一组样片，核对相似度、修改次数和交付成本。'],
['离谱 LIPPO','创意实验室',[13,11],'把一个大胆的创意做成能被体验、能收到反馈的样本。','与创作者社群发起主题实验，分别记录点赞、询价和付费意愿。']
]
const $=id=>document.getElementById(id), img=$('pzoom').querySelector('img'),full=$('pfull'),big=full.querySelector('img'),pane=full.querySelector('section')
let i=0,j=0
const buttons=works.map(([name,type],idx)=>{
 const b=document.createElement('button')
 b.innerHTML='<strong>'+name+'</strong><span>'+type+'</span>'
 b.onclick=()=>{i=idx;j=0;show()}
 $('plist').append(b);return b
})
function show(){
 const [name,type,ids,desc,team]=works[i]
 buttons.forEach((b,n)=>b.setAttribute('aria-pressed',String(n===i)))
 img.src='portfolio/'+ids[j]+'.webp'
 const label=i===2&&j?'试玩截图':'概念设计稿'
 img.alt=name+' · '+label
 $('pstatus').textContent=label
 $('palt').hidden=ids.length===1
 $('palt').textContent=j?'返回主图':i===2?'查看试玩截图 →':'看另一版设计 →'
 $('pname').textContent=name+' · '+type
 $('pdesc').textContent=desc
 $('pteam').textContent='共创方向　'+team
}
$('palt').onclick=()=>{j=1-j;show()}
function scale(on){pane.classList.toggle('detail',on);$('pscale').textContent=on?'适应屏幕':'查看细节';pane.scrollTo(0,0)}
$('pzoom').onclick=()=>{big.src=img.src;big.alt=img.alt;full.showModal();scale(false)}
$('pscale').onclick=big.onclick=()=>scale(!pane.classList.contains('detail'))
$('pclose').onclick=()=>full.close()
show()
})()
