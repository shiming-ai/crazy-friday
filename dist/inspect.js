(()=>{
const sample={"short_name": "SHIPCHECK", "manifest_version": 3, "version": "1.1.2", "permissions": ["activeTab", "scripting", "storage", "sidePanel"]}
const get=id=>document.getElementById(id), box=get('check16'), file=get('file16'), res=get('result16')
let ticket=0
function review(m){
 if(!m||Array.isArray(m)||typeof m!=='object')throw Error()
 const name=[m.short_name,m.name].find(v=>typeof v==='string'&&v.trim())||'缺少名称'
 const version=typeof m.version==='string'&&m.version.trim()?'v'+m.version:'缺少版本号'
 let rows=[name+'  ·  '+version, m.manifest_version===3?'Manifest V3':'请核对 manifest_version，示例采用 V3']
 const hint=new Map([['scripting','说明脚本在哪些页面运行'],['storage','列出保存的数据与清理方式'],['activeTab','说明由哪个用户操作触发'],['sidePanel','附侧栏功能的测试记录']])
 for(const key of ['permissions','host_permissions','optional_permissions','optional_host_permissions']){
 const a=m[key]
 if(a===undefined)continue
 if(!Array.isArray(a)||a.some(x=>typeof x!=='string'||!x.trim())){rows.push(key+' 格式需核对');continue}
 rows.push('\n'+key+'  ·  '+a.length+' 项')
 for(const x of a.slice(0,20))rows.push(x+'  /  '+(hint.get(x)||'核对用途与访问范围'))
 if(a.length>20)rows.push('仅展示前 20 项')
 }
 if(!('permissions' in m))rows.push('未声明 permissions 字段')
 res.textContent=rows.join('\n')
}
get('sample16').onclick=()=>{ticket++;review(sample)}
get('pick16').onclick=()=>file.click()
file.onchange=async()=>{
 const f=file.files[0];if(!f)return
 const t=++ticket;file.value=''
 if(f.size>32768){res.textContent='请选择不超过 32 KB 的清单。';return}
 try{const m=JSON.parse(await f.text());if(t===ticket)review(m)}
 catch{if(t===ticket)res.textContent='无法读取，请检查 JSON 对象格式。'}
}
box.onclose=()=>{ticket++;res.textContent='';file.value=''}
get('trycheck').onclick=()=>{review(sample);box.showModal()}

})()