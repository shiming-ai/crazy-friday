;(()=>{
const el=id=>document.getElementById(id),box=el('notes42');
var PP_EMOJI_RE = /[\uD800-\uDBFF][\uDC00-\uDFFF]|[\u2600-\u27BF]|\uFE0F/g;
var PP_NUM_RE   = /[0-9０-９]|[一二三四五六七八九十百]|\d+\s*(个|招|步|条|款|种|款|天|岁|块|元|斤|次)/g;
var PP_Q_RE     = /[?？]|为什么|为啥|原来|居然|竟然|难道|到底|真的吗/;
var PP_ABS_RE   = /(最[好佳强便宜大新高]|第一(?!次|天|步|张|篇|杯|周|年|期)|唯一|绝对|100%|百分百|永久|彻底|根治| guaranteed|顶级|国家级|全网最低)/g;
var PP_CROWD    = ['学生党','打工人','上班族','新手','小白','宝妈','孕妈','小个子','微胖','黄皮','油皮','干皮','敏感肌','男生','女生','南方人','北方人','手残党','懒人','租房党','考研党','宝妈','中老年人','零基础'];
var PP_EMO_WORDS= ['绝了','哭死','救命','谁懂','真的会','太香','封神','暴哭','爱惨','yyds','闭眼入','后悔','吹爆','上头','绝绝子','破防','离谱','狠狠','拿捏','真香','心态崩','我哭了','给我冲'];
var PP_HOOK     = ['原来','居然','竟然','秘密','真相','技巧','攻略','方法','清单','合集','避坑','踩坑','亲测','实测','复盘','保姆级','手把手','建议收藏','抄作业','宝藏','干货','避坑指南'];
var PP_STOP     = ['的','了','是','在','我','有','和','就','不','人','都','一','一个','上','也','很','到','说','要','去','你','会','着','没有','看','好','自己','这'];

function ppCount(str, re){ var m = String(str||'').match(re); return m ? m.length : 0; }
function ppHitList(str, arr){ return arr.filter(function(w){ return String(str||'').indexOf(w) >= 0; }); }

/* ---------- 标题评分（100 分制，逐项可解释） ---------- */
function scoreTitle(t){
  t = String(t||'').trim();
  var dims = [], score = 0;
  var len = t.length;
  var emojiN = ppCount(t, PP_EMOJI_RE);
  var nums = ppCount(t, PP_NUM_RE);
  var crowd = ppHitList(t, PP_CROWD);
  var emo = ppHitList(t, PP_EMO_WORDS);
  var hook = ppHitList(t, PP_HOOK);
  var abs = (t.match(PP_ABS_RE) || []);

  // 1) 长度 20 分：12-20 字最佳（小红书标题曝光完整、信息量足）
  var lenScore = len >= 12 && len <= 20 ? 20 : (len >= 8 && len < 12 ? 14 : (len > 20 && len <= 26 ? 15 : (len > 0 ? 7 : 0)));
  dims.push({k:'标题长度', s:lenScore, m:20, tip: len===0 ? '还没有标题' : (lenScore===20 ? len+' 字，正好在最佳区间' : len+' 字，建议控制在 12-20 字（信息量足且不被折叠）')});

  // 2) 数字/清单感 15 分
  var numScore = nums > 0 ? 15 : 6;
  dims.push({k:'数字锚点', s:numScore, m:15, tip: nums>0 ? '含数字，读者一眼知道能获得几条信息' : '加个数字（如「3 个」「5 招」）会显著提升点击'});

  // 3) 情绪词 15 分
  var emoScore = emo.length >= 1 ? 15 : (emo.length === 0 && /[!！]/.test(t) ? 9 : 5);
  dims.push({k:'情绪张力', s:emoScore, m:15, tip: emo.length>=1 ? '用了「'+emo.slice(0,2).join('、')+'」，有情绪钩子' : '试试「绝了/谁懂/亲测」这类真实口语，比平铺直叙更容易被点'});

  // 4) 人群指向 15 分
  var crowdScore = crowd.length >= 1 ? 15 : 5;
  dims.push({k:'人群指向', s:crowdScore, m:15, tip: crowd.length>=1 ? '锁定「'+crowd.slice(0,2).join('、')+'」，精准人群更容易爆' : '点名人群（学生党/打工人/黄皮/小个子…），算法更好推、读者更有代入'});

  // 5) 悬念/疑问 10 分
  var qScore = PP_Q_RE.test(t) ? 10 : 4;
  dims.push({k:'悬念钩子', s:qScore, m:10, tip: qScore===10 ? '带疑问或反转，勾起好奇' : '加一点悬念（原来…/居然…/为什么…）能拉开点击差'});

  // 6) 关键词/结构化表达 15 分
  var hookScore = hook.length >= 1 ? 15 : (len >= 6 ? 8 : 3);
  dims.push({k:'关键词结构', s:hookScore, m:15, tip: hook.length>=1 ? '含「'+hook.slice(0,2).join('、')+'」，搜索友好' : '带上「攻略/清单/避坑/实测」这类高频搜索词，长尾流量更好'});

  // 7) 表情符号 10 分：1-3 个最佳
  var emoScore2 = emojiN >= 1 && emojiN <= 3 ? 10 : (emojiN === 0 ? 5 : 4);
  dims.push({k:'表情符号', s:emoScore2, m:10, tip: emojiN>=1&&emojiN<=3 ? emojiN+' 个，恰到好处' : (emojiN===0 ? '标题里加 1-2 个表情，视觉更抓眼' : emojiN+' 个偏多，建议留 1-3 个')});

  // 8) 极限词/违规词：直接扣分
  var absPenalty = abs.length ? Math.min(30, abs.length * 15) : 0;
  if(abs.length) dims.push({k:'极限词风险', s:-absPenalty, m:0, tip:'命中「'+abs.slice(0,3).join('、')+'」，属于广告法高危词，大概率被限流，必须替换'});

  dims.forEach(function(d){ score += d.s; });
  score = Math.max(0, Math.min(100, score));
  return {score:score, dims:dims, len:len, abs:abs};
}

/* ---------- 正文评分（100 分制） ---------- */
function scoreBody(b){
  b = String(b||'');
  var dims = [], score = 0;
  var text = b.replace(/#\S+/g,'').replace(PP_EMOJI_RE,'');
  var chars = text.replace(/\s/g,'').length;
  var paras = b.split(/\n+/).filter(function(x){ return x.trim(); }).length;
  var emojiN = ppCount(b, PP_EMOJI_RE);
  var tags = (b.match(/#[^\s#]+/g) || []);
  var lines = b.split(/\n/).filter(function(x){ return x.trim(); }).length;

  // 1) 字数 20：300-800 最佳
  var lenScore = chars >= 300 && chars <= 800 ? 20 : (chars >= 150 && chars < 300 ? 14 : (chars > 800 && chars <= 1200 ? 15 : (chars > 0 ? 7 : 0)));
  dims.push({k:'正文字数', s:lenScore, m:20, tip: lenScore===20 ? chars+' 字，完读率与信息量平衡' : chars+' 字，建议 300-800 字（太短没干货，太长掉完读）'});

  // 2) 分段结构 15
  var paraScore = paras >= 3 && paras <= 12 ? 15 : (paras >= 2 ? 10 : 4);
  dims.push({k:'分段结构', s:paraScore, m:15, tip: paraScore===15 ? paras+' 段，手机阅读友好' : '多分几段（每段 2-3 行），手机端阅读体验会好很多'});

  // 3) 表情/视觉节奏 10
  var emoScore = emojiN >= 3 && emojiN <= 15 ? 10 : (emojiN > 0 ? 6 : 2);
  dims.push({k:'视觉节奏', s:emoScore, m:10, tip: emoScore===10 ? emojiN+' 个表情，节奏轻快' : (emojiN===0 ? '适当加些表情做分隔，视觉不累' : '表情 '+emojiN+' 个，建议 3-15 个区间')});

  // 4) 话题标签 15：3-8 个最佳
  var tagScore = tags.length >= 3 && tags.length <= 8 ? 15 : (tags.length > 0 ? 8 : 0);
  dims.push({k:'话题标签', s:tagScore, m:15, tip: tagScore===15 ? tags.length+' 个标签，覆盖合理' : (tags.length===0 ? '至少加 3 个话题标签，才有标签流量入口' : tags.length+' 个，建议 3-8 个（大小标签搭配）')});

  // 5) 首行钩子 15：前 30 字要点明价值
  var head = b.trim().slice(0, 40);
  var headScore = /[?？!！]|你|我|这|为什么|原来|居然|亲测|实测|分享|总结|建议/.test(head) && chars > 0 ? 15 : (chars > 0 ? 7 : 0);
  dims.push({k:'开头钩子', s:headScore, m:15, tip: headScore===15 ? '开头有钩子，能留住人' : '第一句就要给结论或抛问题，否则前 3 秒就划走了'});

  // 6) 重复词检测 15：同一个词出现过多，读感差
  var words = text.replace(/[，。！？、,.!?\s]/g,' ').split(/\s+/).filter(function(w){ return w.length >= 2 && PP_STOP.indexOf(w) < 0; });
  var freq = {}; words.forEach(function(w){ freq[w] = (freq[w]||0)+1; });
  var dup = Object.keys(freq).filter(function(w){ return freq[w] >= 5; }).sort(function(a,c){ return freq[c]-freq[a]; });
  var dupScore = dup.length === 0 ? 15 : (dup.length <= 2 ? 9 : 4);
  dims.push({k:'用词丰富度', s:dupScore, m:15, tip: dup.length===0 ? '用词自然，没有明显堆砌' : '「'+dup.slice(0,3).join('、')+'」重复较多，换点说法会更自然'});

  // 7) 互动引导 10
  var ctaScore = /评论|留言|私信|收藏|点赞|关注|告诉我|你们|评论区|一起|聊聊/.test(b) ? 10 : 3;
  dims.push({k:'互动引导', s:ctaScore, m:10, tip: ctaScore===10 ? '结尾有互动引导，利于评论量' : '结尾加一句互动（「你们踩过哪些坑？」）能显著拉评论'});

  // 空正文：所有维度归 0，避免「还没写」因兜底项拿到虚高基础分（26 分那种假象）
  if(chars === 0){
    dims.forEach(function(d){ d.s = 0; d.tip = '还没有正文，先写点内容再看分'; });
    return {score:0, dims:dims, chars:0, paras:0, tags:0, dup:[], empty:true};
  }

  dims.forEach(function(d){ score += d.s; });
  score = Math.max(0, Math.min(100, score));
  return {score:score, dims:dims, chars:chars, paras:paras, tags:tags.length, dup:dup};
}

/* ---------- 综合分：标题 45% + 正文 40% + 违规 15% ---------- */

const pairs=[['第一次拍咖啡，怎么拍出奶泡的纹理？','窗边的光太亮，拉花反而看不清。\n\n把杯子挪到窗边半米处，关掉顶灯，再从斜上方拍一张。对比一下，奶泡的边缘清楚了吗？\n\n#咖啡摄影 #手机拍照'],['周末探店','想找安静的位置看书，进店先看看插座和桌距。带电脑的话，午后记得避开西晒的窗边。'],['租房党收纳清单：3个角落别浪费','门后挂包，床下放换季衣物，柜门内侧收小件。\n\n先量好尺寸，再决定买什么。你家最难收拾的是哪个角落？\n#出租屋 #小户型收纳']];
const title=el('title5'),body=el('body5');let n=0;
function run(){
 const t=title.value.trim(),b=body.value.trim(),a=scoreTitle(t),c=scoreBody(b);
 el('result5').replaceChildren();el('tips5').replaceChildren();
 for(const [name,v,r] of [['标题',t,a],['正文',b,c]]){
 const row=document.createElement('div');row.className='metric5';row.innerHTML='<span>'+name+'</span><progress max="100" value="'+(v?r.score:0)+'"></progress><b>'+(v?r.score+' / 100':'待填写')+'</b>';el('result5').append(row);
 if(v)for(const d of r.dims){let p=document.createElement('p');p.textContent=d.k+'　'+d.tip;el('tips5').append(p)}
 }
 let p=document.createElement('p');p.textContent=!t?'先写一个标题。':a.abs.length?'检查绝对化表述，改成可核实的具体描述。':!b?'补上正文，再看分段和开头。':t.length<9?'标题再具体一点，写出地点、对象或读者能学到的做法。':c.paras<2?'把经历和建议分成两段，方便手机阅读。':t.length>20?'试着精简标题，把补充信息放到正文。':'结构清楚。发布前再核对图片授权和文中的事实。';el('result5').append(p)
}
function fill(){[title.value,body.value]=pairs[n];run()}
title.oninput=body.oninput=run;el('swap5').onclick=()=>{n=(n+1)%pairs.length;fill()};el('clear5').onclick=()=>{title.value=body.value='';run();title.focus()};fill();
el('copy5').onclick=async function(){const str=[title.value,body.value].join('\n\n').trim();if(!str)return;
try{await navigator.clipboard.writeText(str);this.textContent='已复制'}catch{const tmp=document.createElement('textarea');tmp.value=str;box.append(tmp);tmp.select();if(document.execCommand('copy')){tmp.remove();this.textContent='已复制'}else this.textContent='请长按下方文字复制'}setTimeout(()=>this.textContent='复制笔记',2000)};
const bind=(id,render)=>{
 const items=Array.from(el(id).children)
 function set(i){items.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));render(i)}
 items.forEach((b,i)=>b.onclick=()=>set(i));set(0);return set
}
bind('shots42',i=>{const img=document.querySelector('#red figure img');img.src=['create','schedule','analytics'][i]+'.webp';img.alt='小红书工作台 · '+['笔记创作','发布排期','数据复盘'][i]+'，点击放大'})
const jobs=[
 [['周末上新，先定一篇笔记','店主想推广桂花拿铁。接待员整理产品照片、供应时段和门店地址，把未确认的价格留空。'],['文案写开头，设计挑主图','文案从“桂花香是怎么留住的”切入。设计对比成品近景与制作过程，运营排好周五预告。'],['交付一篇笔记和两张封面','店主确认原料、供应门店和时间，选定封面。未核实的价格和折扣不写入发布稿。']],
 [['为展位约一次产品演示','销售需要一封给参会采购的邀约。先确认展位号、演示主题和可预约时段。'],['销售定对象，编辑写邀约','销售列出采购最关注的交付问题，编辑分别写给新客户和老客户，助理检查档期。'],['交付两版邀约和一张排期表','逐一核对展位、日期和时区。负责人确认后自行发送，重叠预约先改期。']],
 [['给一盏台灯拍 15 秒短片','品牌方提供授权素材。接待员核对使用场景、画幅和产品参数，标出缺少的镜头。'],['策划拆镜头，剪辑配字幕','前 3 秒展示开灯瞬间，中间 9 秒演示调光，最后 3 秒展示桌面全景。剪辑逐镜匹配素材。'],['交付分镜表和字幕稿','把时间码合计到 15 秒，逐句核对参数。缺少授权的片段列进补拍清单。']]]
let step=0
const move=bind('stations42',i=>{step=i;const pair=jobs[el('job42').selectedIndex][i];el('title42').textContent=pair[0];el('copy42').textContent=pair[1];el('next42').textContent=['看分工 →','看交付 →','重新演示 ↻'][i]})
el('job42').onchange=()=>move(0);el('next42').onclick=()=>move((step+1)%3)
})()
