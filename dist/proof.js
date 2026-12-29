(()=>{
const $=id=>document.getElementById(id)
const tabs=(selector,call)=>{
 const all=[...document.querySelectorAll(selector+' button')]
 all.forEach((b,i)=>b.onclick=()=>{all.forEach(x=>x.setAttribute('aria-pressed',String(x===b)));call(i)})
 all[0].click()
}
const cards=[
 ['需要统一售后口径的客服主管','一套基于授权手册的问答库，随答案附原文出处。','用未参与建库的问题盲测，分别记录答对、答错和转人工。过期政策必须拒答。','按手册更新频率讨论维护服务，先核算逐条复核成本。'],
 ['需要多语言产品介绍的出海团队','一版授权数字人口播短片，附术语表和可修改字幕。','由目标语言使用者核对产品名、数字和承诺，确认肖像与声音授权范围。','换语言或新版本发布时复用脚本，记录每次改版工时。'],
 ['需要固定栏目视觉的品牌内容团队','同一选题的两版封面与可编辑母版。','核对手机缩略图的可读性、素材授权和后续替换步骤。','按栏目续做，先确认客户自行换图后还需要哪些服务。'],
 ['想区分播放量与到店订单的门店负责人','一个探店脚本、两段不同开场和到店核销记录表。','分别标记两条视频的咨询来源，以实际核销单去重，不用播放量代替成交。','先扣除拍摄、优惠和投放成本，再决定是否按月合作。']
]
function showCard(i){
 const dialog=$('spec19'),dl=dialog.querySelector('dl')
 $('specTitle').textContent=data[0][i][0]
 dl.replaceChildren()
 cards[i].forEach((value,k)=>{const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=['买家','交付','验收','复购'][k];dd.textContent=value;dl.append(dt,dd)})
 dialog.showModal();dialog.scrollTop=0
}
let type=0,page=0
const data=window.fridayIndex
const field=$('q19')
const pageSize=4
function show(autoselect=false){
 const query=field.value.trim().toLowerCase()
 const groups=data.map(rows=>rows.filter(row=>row.join(' ').toLowerCase().includes(query)))
 if(autoselect&&!groups[type].length&&groups.some(g=>g.length))type=groups.findIndex(g=>g.length)
 document.querySelectorAll('.types19 button').forEach((b,i)=>{
 b.querySelector('b').textContent=groups[i].length
 b.setAttribute('aria-pressed',String(i===type))
 })
 const rows=groups[type],total=Math.ceil(rows.length/pageSize)
 $('total19').textContent=(query?'匹配 ':'全部 ')+rows.length+' 条'
 $('pos19').textContent=total?(page+1)+' / '+total:'—'
 $('prev19').disabled=page===0;$('next19').disabled=page+1>=total
 const list=$('rows19')
 list.replaceChildren()
 for(const entry of rows.slice(page*pageSize,(page+1)*pageSize)){
 const [title,cat]=entry
 const id=data[0].indexOf(entry)
 const li=document.createElement('li'),name=document.createElement('span'),tag=document.createElement('span')
 name.textContent=title;tag.textContent=cat;if(id>=0&&id<4){const button=document.createElement('button');button.onclick=()=>showCard(id);tag.textContent=cat+' ＋';button.append(name,tag);li.append(button)}else li.append(name,tag)
 list.append(li)
 }
 if(!rows.length)list.textContent=groups.some(g=>g.length)?'当前分类无匹配，试试有结果的分类。':'没有匹配项，试试「报价」或「视频」。'
}
field.oninput=()=>{page=0;show(true)}
$('prev19').onclick=()=>{page--;show()}
$('next19').onclick=()=>{page++;show()}
$('clear19').onclick=()=>{field.value='';type=page=0;show()}
tabs('.types19',i=>{type=i;page=0;show()})
const steps32=[
 ['验收清单','标出页面位置，方便产品和开发逐项复查。'],
 ['开发任务','将页面位置、预期效果和验收要求整理成提示词，可交给 AI 编程工具。'],
 ['版本对照','并排比较两次检查记录，团队可以逐项确认改动，再决定是否发布。']]
tabs('.pick19',i=>{
 const [name,description]=steps32[i]
 $('caption19').innerHTML='<b>'+name+'</b>'+description
})
const catalog=$('catalog26')
$('browse26').onclick=()=>{catalog.showModal();catalog.scrollTop=0}

})()
