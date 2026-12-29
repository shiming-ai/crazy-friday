(()=>{
 /* 手机端导航（只新增，桌面端不显示） */
 const b=document.getElementById('mbtn'),nav=document.getElementById('mnav')
 if(b&&nav){
  const set=o=>{nav.classList.toggle('open',o);b.setAttribute('aria-expanded',String(o));b.setAttribute('aria-label',o?'关闭导航':'导航菜单')}
  b.addEventListener('click',e=>{e.stopPropagation();set(!nav.classList.contains('open'))})
  nav.addEventListener('click',e=>{if(e.target.closest('a'))set(false)})
  document.addEventListener('click',e=>{if(nav.classList.contains('open')&&!e.target.closest('header'))set(false)})
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open'))set(false)})
 }

 /* 联系方式：源码中不出现明文，点击后再解码显示 */
 const ENC=["WTI1MzQ4MTYyUg==", "NjA1NjFtaWhzWQ==", "bW9jLmxpYW1nQDYwNTYxbWlocw=="]
 let CACHE=null
 const ids=()=>CACHE||(CACHE=ENC.map(s=>atob(s).split('').reverse().join('')))
 const copyText=async(v,btn,label)=>{
  try{await navigator.clipboard.writeText(v);btn.textContent='已复制';btn.classList.add('copied')}catch{btn.textContent='请手动复制'}
  setTimeout(()=>{btn.textContent=label;btn.classList.remove('copied')},1600)
 }
 document.querySelectorAll('.c43row[data-ch]').forEach(row=>{
  const idx=+row.getAttribute('data-ch'),btn=row.querySelector('.c43act'),val=row.querySelector('.c43val')
  if(!btn)return
  if(idx<2){
   btn.setAttribute('aria-label','显示微信号')
   btn.addEventListener('click',async()=>{
    if(btn.dataset.state!=='shown'){
     val.textContent=ids()[idx];val.classList.remove('masked')
     btn.dataset.state='shown';btn.textContent='复制';btn.setAttribute('aria-label','复制微信号')
    }else{await copyText(ids()[idx],btn,'复制')}
   })
  }else{
   btn.setAttribute('aria-label','复制邮箱')
   btn.addEventListener('click',async()=>{await copyText(ids()[idx],btn,'复制')})
  }
 })
 window.__cfSign=()=>{const v=ids();return '—— 时铭 · Crazy Friday｜微信 '+v[0]+'（备注：合作方式 + 项目）｜备用微信 '+v[1]+'｜'+v[2]}
})()
