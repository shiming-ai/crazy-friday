(()=>{
const $=s=>document.querySelector(s),screen=$('#model39'),mini=null,pins=[...document.querySelectorAll('#pins39 button')],job=$('#job42')
const colors=['#85ffd3','#a5c3ff','#ffc582'],places=[[-3.05,.86],[0,-.14],[3.15,.75]]
const story=[
 [['文案','拟一篇上新笔记','先写桂花的香气，再邀请顾客周末到店。'],['设计','准备两版封面','一版拍奶泡上的桂花，一版拍倒入咖啡的瞬间。'],['运营','核对发布信息','周五发预告，等店主确认供应门店和时段。']],
 [['销售','筛选邀约对象','初次接触的采购看交付周期，老客户看流程变化。'],['编辑','起草两封邀约','分别给新老客户写一段可以直接回复的邀请。'],['助理','整理预约表','核对展位号、日期和时区，排查时段冲突。']],
 [['策划','拆分 15 秒脚本','开灯 3 秒，调光 9 秒，桌面全景 3 秒。'],['剪辑','对齐字幕','把每一行字幕放回对应的操作镜头。'],['制片','检查交付','核对总时长和素材授权，缺少的画面列入补拍清单。']]
]
const robots=[]
let selected=0,angle=.48,target=.48,drag=null,seen=false,small=false,frame=0,last=0
const reduce=matchMedia('(prefers-reduced-motion: reduce)')
function paint(cv,theta,t){
 const c=cv.getContext('2d'),miniature=cv===mini,co=Math.cos(theta),si=Math.sin(theta)
 c.setTransform(cv.width/1050,0,0,cv.height/750,0,0);c.clearRect(0,0,1050,750)
 const P=(x,y,z)=>[525+81*(co*x-si*z),465+81*(.48*(si*x+co*z)-.877*y)]
 function poly(color,...p){c.fillStyle=color;c.beginPath();for(const q of p)c.lineTo(...q);c.closePath();c.fill()}
 function line(a,b,color,w=1){c.beginPath();c.moveTo(...a);c.lineTo(...b);c.strokeStyle=color;c.lineWidth=w;c.stroke()}
 function glow([x,y],r,h){const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,h);g.addColorStop(1,h.slice(0,7)+'00');c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r)}
 function ellipse(x,y,w,h,color,rot=0){c.beginPath();c.ellipse(x,y,w,h,rot,0,Math.PI*2);c.fillStyle=color;c.fill()}
 function box(x,y,z,w,h,d,top,front,right){
 const a=x-w/2,b=x+w/2,l=z-d/2,r=z+d/2,k=y+h
 poly(front,P(a,y,r),P(b,y,r),P(b,k,r),P(a,k,r))
 poly(right,P(b,y,l),P(b,k,l),P(b,k,r),P(b,y,r))
 poly(top,P(a,k,l),P(b,k,l),P(b,k,r),P(a,k,r))
 }
 const rim=(y,w,col)=>box(0,y,0,w,.055,6.12,col,col,col)
 glow([525,464],445,'#37ffca39')
 box(0,-.48,0,10.1,.36,6.1,'#1f3641','#142633','#0e1e2d');rim(-.22,10.15,'#5dffd3')
 box(0,-.16,0,10.16,.16,6.16,'#394854','#233748','#192d3e')
 for(let i=-5;i<5;i++)for(let j=-3;j<3;j++)box(i+.5,0,j+.5,.987,.018,.987,(i+j)%2?'#344450':'#384954','#162a35','#142530')
 box(-4.96,0,0,.13,3.65,6,'#84b1b2','#416576','#192b3a')
 for(let i=-29;i<30;i+=2)box(-4.86,0,i/10,.08,3.56,.12,'#758994','#314555','#344a5c')
 box(0,0,-2.94,10,.95,.15,'#436274','#1b3044','#34404f')
 const sky=c.createLinearGradient(0,30,0,360);sky.addColorStop(0,'#101c43');sky.addColorStop(.7,'#456591');sky.addColorStop(1,'#e59685')
 poly(sky,P(-5,.9,-2.9),P(-5,3.57,-2.9),P(5,3.57,-2.9),P(5,.9,-2.9))
 for(let i=0;i<32;i++){
 const x=-4.95+i*.31,h=.45+1.55*Math.pow(Math.sin(i*47),4)
 box(x+.13,.9,-2.88,.32,h,.01,'#315979',i%3?'#152c49':'#214165','#1d3457')
 if(!miniature)for(let j=0;j<h-.1;j+=.15)for(let m=0;m<3;m++)if(Math.cos(i*34+j*7+m*13)>.04)line(P(x+m*.09,.96+j,-2.85),P(x+.05+m*.09,.96+j,-2.85),m===1?'#ffcb88':'#80bbec',3)
 }
 for(let i=-5;i<=5;i+=2)box(i,.8,-2.8,.1,2.8,.17,'#61808a','#0c202c','#425c67')
 for(let y of [.85,3.56])box(0,y,-2.84,10.13,.12,.26,'#688589','#182b3a','#395164')
 line(P(-5,3.54,-2.7),P(5,3.54,-2.7),'#95ffed',4)
 for(let j=0;j<3;j++){
 let x=(j-1)*3.1
 line(P(x,3.57,-2),P(x,3,-2),'#6a8794',3)
 box(x,2.94,-2,1.72,.09,.27,'#bd9570','#ffdda1','#ffd491')
 glow(P(x,2.93,-2),93,'#ffc86e65')
 }
 for(let i=0;i<5;i++){const h=[.32,.8,.55,1,.82][i];line(P(-4.74,1.96,1.9-i*.36),P(-4.74,1.96+h,1.82-i*.36),'#87ffcc',11)}
 glow(P(-4.74,2.4,1.1),105,'#51ffc941')
 function plant(x,z){
 box(x,.02,z,.6,.63,.6,'#0a2321','#afc9be','#608585')
 for(let k=0;k<9;k++){let [u,v]=P(x,.7,z),a=Math.sin(k*2.4);ellipse(u+17*a,v-18-k*4,9,27,['#269b78','#79df95','#2bc28c'][k%3],a*.86)}
 }
 plant(-4.25,-1.88);plant(4.34,-1.98)
 for(let j=0;j<3;j++){
 const [x,z]=places[j],col=colors[j],on=j===selected
 let [u,v]=P(x,0,z);ellipse(u,v,127,49,'#04111980',theta*.45)
 glow(P(x,.4,z),153,col+(on?'64':'24'))
 for(let dx of [-1,1])box(x+dx,0,z,.13,1.02,1.1,'#9db7ab','#5f7583','#213747')
 box(x,1,z,2.51,.15,1.42,'#c49d79','#956948','#794e36')
 line(P(x-1.24,1,z+.72),P(x+1.24,1,z+.72),col,on?6:2)
 box(x,1.15,z,1.96,.025,.92,'#20313d','#102436','#26313f')
 box(x,1.17,z-.37,.5,.18,.25,'#97aab6','#576976','#21323b')
 box(x,1.33,z-.43,1.82,1.1,.12,'#99aab7','#06121b','#344657')
 box(x,1.4,z-.34,1.69,.96,.012,'#24475a','#193140','#344859')
 for(let n=0;n<5;n++){
 const w=.48+.66*Math.abs(Math.sin(n*6.78+j+t*.001))
 line(P(x-.68,2.16-n*.15,z-.31),P(x-.68+w,2.16-n*.15,z-.31),n%2?'#80a6bd':col,5)
 }
 glow(P(x,1.83,z-.3),74,col+'36')
 for(let n=0;n<3;n++)for(let k=0;k<8;k++)box(x-.5+k*.139,1.18,z+.24+n*.11,.115,.04,.08,'#c9ddd9','#738894','#53626e')
 box(x+.96,1.15,z+.24,.22,.31,.24,'#64472d','#fff0d6','#beaea4')
 const [rx,ry]=P(x,.94,z+1.13),bob=Math.sin(t*.003+j)*3
 if(!miniature)robots[j]=[rx,ry];c.save();c.translate(rx,ry+bob)
 ellipse(0,52,43,14,'#04111aba')
 function round(x,y,w,h,r,fill){c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=fill;c.fill()}
 let shell=c.createLinearGradient(-45,-55,36,28);shell.addColorStop(0,'#ffffff');shell.addColorStop(.46,'#d8ecef');shell.addColorStop(1,'#486979')
 round(-27,-10,54,49,18,shell);round(-22,16,44,11,5,col)
 for(let a of [-1,1])ellipse(a*33,16,10,16,shell,a*.37)
 line([0,-49],[0,-74],'#b1c7cd',4);ellipse(0,-73,6,6,col);glow([0,-73],21,col+'95')
 round(-44,-61,88,68,29,shell);round(-38,-52,75,49,22,'#091420')
 for(let a of [-1,1]){round(a*15-5,-36,10,Math.cos(t*.004+j)>.986?3:18,5,col);round(a*44-6,-37,12,27,6,col)}
 glow([0,-28],43,col+'35');c.restore()
 if(!miniature){const pos=P(x,3.24,z+.15);pins[j].style.left=(pos[0]+(j-1)*39)/10.5+'%';pins[j].style.top=pos[1]/7.5+'%'}
 }
}
function update(i){
 selected=i
 const roles=story[job.selectedIndex]
 pins.forEach((b,j)=>{b.textContent=roles[j][0];b.style.setProperty('--lit',colors[j]);b.setAttribute('aria-pressed',String(i===j))})
 $('#work39').style.setProperty('--lit',colors[i]);$('#work39 b').textContent=roles[i][0]+'　/　'+roles[i][1];$('#work39 p').textContent=roles[i][2]
 paint(screen,angle,0)
}
function run(t){
 frame=0
 if(document.hidden||(!seen&&!small))return
 if(t-last>=(drag?16:seen?66:95)){
 last=t
 if(seen){angle+=(target-angle)*(reduce.matches?1:.32);paint(screen,angle,t)}
  }
 if(!reduce.matches)frame=requestAnimationFrame(run)
}
function wake(){if(!frame)frame=requestAnimationFrame(run)}
pins.forEach((b,i)=>b.onclick=()=>update(i))
job.addEventListener('change',()=>update(0))
screen.onpointerdown=e=>{drag=[e.clientX,angle];screen.setPointerCapture(e.pointerId)}
screen.onpointermove=e=>{if(drag){target=angle=Math.min(.71,Math.max(.12,drag[1]-(e.clientX-drag[0])*2/screen.clientWidth));paint(screen,angle,performance.now())}}
screen.onpointerup=e=>{
 if(!drag||Math.abs(drag[0]-e.clientX)>6)return
 const r=screen.getBoundingClientRect(),x=(e.clientX-r.left)*1050/r.width,y=(e.clientY-r.top)*750/r.height
 const dist=robots.map(([u,v])=>Math.hypot(x-u,y-v+12)),near=Math.min(...dist)
 if(near<95)update(dist.indexOf(near))
}
screen.onlostpointercapture=()=>drag=null
$('#spin39').onclick=()=>{target=target>.65?.14:target<.32?.48:.71;if(reduce.matches)paint(screen,angle=target,0);wake()}
const watch=new IntersectionObserver(items=>{for(let el of items)if(el.target===screen)seen=el.isIntersecting;else small=el.isIntersecting;wake()})
update(0)
$('.p42floor img').hidden=true;$('#office39').hidden=false
watch.observe(screen)
document.addEventListener('visibilitychange',wake)
})()
