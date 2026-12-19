'use strict';
const $=id=>document.getElementById(id), esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const [bio,flow,zone,pal,font,src,layer]=Object.keys(seed);
const keys=n=>Object.keys(seed[n][0]), tabs=['项目',bio,src,zone,pal,font,layer,flow,'生成与交接'];
const fields=['项目名称','角色 / 主题','载具及变体','视觉方向','必须保留','避免事项','UV 与参考图','当前决策 / 下一步'];
const steps=['锁定车型、变体、三视图及发布目标','收集自介、档案、爱好、性格与用语，区分事实和推断','整理原画、作者、分辨率、链接与许可，去重','选择两个主要特征和一个次要符号，分别说明出处','检查左右镜像、共用 UV、接缝和动态遮挡','比较两版无字无人物大分色，记录各自保留项','分配人物、文字与留白区域，确定视角优先级','提取标志、签名与纹样，在深浅底检查边缘','主视觉先按原画裁切，再定位标题与装饰','试排辅助区，缩小检查主次与重复','合成各视图，核对方向、接缝和遮挡','制作分层母版，按载具模板导出贴图','实车检查远近、光照、旋转部件、左右方向和反光','复核许可与署名，试装并归档预览、版本和发布包'];
const template={'坦克':['侧裙','炮塔','炮管','首上','发动机盖','翼子板'],'飞机':['机身','主翼上面','主翼下面','垂尾','机鼻','进气口'],'通用':['主视觉','次视觉','识别标志']};
function blank(type='通用'){
 let p={version:1,meta:['未命名项目','','','','','','',''],type,done:steps.map(()=>false),notes:steps.map(()=>''),data:{}};
 for(let n of Object.keys(seed))p.data[n]=[];
 for(let [a,b] of [['身份','姓名与所属'],['外观','服装与标志'],['性格','自述与印象'],['爱好','日常与饮食'],['音乐','曲风与作品'],['游戏','偏好'],['用语','称呼与口癖']])p.data[bio].push([a,b,'','待核实','','']);
 p.data[zone]=template[type].map(a=>[a,'','','']);
 p.data[pal]=[['主色','#E4E9EF','0%',''],['辅色','#293746','100%',''],['强调色','#D49762','装饰','']];
 p.data[layer]=['底色','人物','文字','装饰','材质'].map(a=>[a,'','']);return p
}
function convert(raw){
 let p=blank('坦克');for(let n of Object.keys(seed))p.data[n]=raw[n].map(r=>keys(n).map(k=>String(r[k]??'')));return p
}
function example(){
 let p=convert(seed);p.meta=['奥菲 · 侧裙试排','奥菲 Orpheus Camellia','坦克 · 具体型号待核','TOWER 人事档案、冷白至深青渐变','蓝金异色瞳、逐块分色炮塔、连续渐变侧裙','反字、镜像眼色、接缝穿过瞳孔','侧视车头向左，原俯视车头向右','比较 03、02、06 的双眼裁切，再安排标题。'];p.done=[false,true,false,true,false,true,true,false,false,false,false,false,false,false];p.notes=p.data[flow].map(r=>r[3]);return p
}
const key='cuori.skinlab.1';let all=[example()],idx=0,tab=0,p,blocked=false;
function valid(x){return x?.version===1&&Object.hasOwn(template,x.type)&&[x.meta,x.notes,x.done].every((a,i)=>Array.isArray(a)&&a.length===[8,14,14][i]&&a.every(v=>typeof v===(i===2?'boolean':'string')))&&Object.keys(seed).every(n=>Array.isArray(x.data?.[n])&&x.data[n].every(r=>Array.isArray(r)&&r.length===keys(n).length&&r.every(s=>typeof s==='string')))}
try{let old=localStorage.getItem(key);if(old){let a=JSON.parse(old);if(!a.all.length||!a.all.every(valid)||!Number.isInteger(a.idx)||!a.all[a.idx])throw Error();all=a.all;idx=a.idx}}catch{blocked=true}
function save(){
 try{if(blocked)throw Error();localStorage.setItem(key,JSON.stringify({all,idx}));$('msg').textContent='已保存至本机 · '+new Date().toLocaleTimeString()}catch{$('msg').textContent='未能保存，请立即导出 JSON'}
}
function add(x){all.push(x);idx=all.length-1;tab=0;render();save()}
function create(){tab=-1;$('view').innerHTML='<section><h2>从空白模板开始</h2><p>选择载具，生成对应的区域和通用调研表。已有项目会保留。</p><div class=row>'+Object.keys(template).map(t=>'<button onclick="add(blank(\''+t+'\'))">'+t+'</button>').join('')+'<button onclick="go(0)">取消</button></div></section>'}
function cloneProject(){let x=structuredClone(p);x.meta[0]+=' · 副本';add(x)}
function removeProject(){if(confirm('删除本机项目「'+p.meta[0]+'」？此操作无法撤销。')){all.splice(idx,1);if(!all.length)all.push(blank());idx=tab=0;render();save()}}
$('projects').onchange=e=>{idx=+e.target.value;go(0);save()};
$('file').onchange=async e=>{try{let x=JSON.parse(await e.target.files[0].text());if(!x.version&&Object.keys(seed).every(n=>Array.isArray(x[n])))x=convert(x);if(!valid(x))throw Error();add(x)}catch{alert('无法解析，请使用本页导出的项目或原始 Orpheus.json。当前项目已保留。')}finally{e.target.value=''}};
function download(s,ext){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([s],{type:'text/plain;charset=utf-8'}));a.download=(p.meta[0]||'design').replace(/[\\/:*?"<>|]/g,'_')+'.'+ext;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
function backup(){download(JSON.stringify(p,null,2),'json')}
function syncHeader(){
 $('title').textContent=p.meta[0]||'未命名项目';$('projects').options[idx].textContent=$('title').textContent;
 let k=p.done.filter(Boolean).length;$('bar').value=k;$('count').textContent=k+' / 14 完成';
}
function go(i){tab=i;render()}
function render(){
 p=all[idx];$('warning').textContent='';$('projects').innerHTML=all.map((x,i)=>'<option value="'+i+'">'+esc(x.meta[0])+'</option>').join('');$('projects').value=idx;syncHeader();
 document.querySelector('nav').innerHTML=tabs.map((t,i)=>'<button class="'+(i===tab?'active':'')+'" onclick="go('+i+')">'+t+'</button>').join('');
 let n=tabs[tab],s='';
 if(!tab){
 let j=p.done.indexOf(false);
 s='<h2>'+p.type+' · 设计简报</h2><div class=grid>'+fields.map((f,i)=>'<label>'+f+(i<3?'<input value="'+esc(p.meta[i])+'" oninput="p.meta['+i+']=this.value;syncHeader();save()">':'<textarea oninput="p.meta['+i+']=this.value;save()">'+esc(p.meta[i])+'</textarea>')+'</label>').join('')+'</div><br><div class=row><button onclick="go(7)">查看流程</button><button onclick="go(8)">生成任务与提示词 →</button><small>'+(j<0?'全部完成':'首个待核项 · '+steps[j])+'</small></div><div id=preview></div>'
 }else if(n===flow){
 s='<h2>制作检查表</h2><p>按实际进度勾选，可跨阶段继续。每步记录选择、理由或阻塞点。</p>'+steps.map((z,i)=>'<label class=step><input type=checkbox '+(p.done[i]?'checked':'')+' onchange="p.done['+i+']=this.checked;syncHeader();save()"><span><strong>'+String(i+1).padStart(2,'0')+'　'+z+'</strong><small>'+esc(p.data[flow][i]?.[2]||'')+'</small><input placeholder="结果或待核项" value="'+esc(p.notes[i])+'" oninput="p.notes['+i+']=this.value;save()"></span></label>').join('')
 }else if(tab===8)s=outputPage();
 else s=table(n);
 $('view').innerHTML='<section>'+s+'</section>';preview();if(tab===8)generate()
}
function preview(){
 if(!$('preview'))return;
 let stops=[];for(let [,h,pos] of p.data[pal])if(/^#[a-f0-9]{6}$/i.test(h)&&/^\d+(?:[–-]\d+)?%$/.test(pos))for(let a of pos.slice(0,-1).split(/[–-]/))if(+a<=100)stops.push([+a,h]);
 stops.sort((a,b)=>a[0]-b[0]);let z=p.data[zone].map(r=>[r[0],r[1].match(/^(\d+)[–-](\d+)%$/)]).filter(r=>r[1]);
 $('preview').innerHTML='<p>渐变与横向分区预览 · 填入 0%、20–45% 等位置，非百分比项不参与</p><div class=strip>'+z.map(([k,m])=>'<span style="width:'+Math.max(0,Math.min(100,m[2]-m[1]))+'%"><i>'+esc(k)+'</i></span>').join('')+'</div>';
 let el=document.querySelector('.strip');if(stops.length>1)el.style.background='linear-gradient(90deg,'+stops.map(([a,h])=>h+' '+a+'%').join(',')+')';
 if(z.length){el.style.position='relative';z.forEach(([,m],i)=>{let a=el.children[i];a.style.position='absolute';a.style.left=Number(m[1])+'%';a.style.height='100%'})}
}
function table(n){
 let hint={[bio]:'记录原话和来源键。区分自述、设定、动态用例、个人推断和待核实。',[src]:'用同一来源键关联资料与素材。可在说明中记录作者、尺寸、许可及是否重绘。',[zone]:'每行一个区域，可在交接页单独生成该区提示词。',[pal]:'输入六位 HEX 或点击色块取色。装饰色不参与渐变。',[font]:'标明字重、字距、授权与下载页。',[layer]:'按图层顺序记录源文件、蒙版、加工方式和检查点。'};
 return '<div class=row><h2>'+n+'</h2><button class=end onclick="appendRow()">＋ 添加一行</button><input id=filter placeholder="搜索本表" oninput="filterRows()"></div><p>'+hint[n]+'</p>'+([zone,pal].includes(n)?'<div id=preview></div>':'')+'<div class=scroll><table><thead><tr>'+keys(n).map(k=>'<th>'+k+'</th>').join('')+'<th>操作</th></tr></thead><tbody>'+p.data[n].map((r,i)=>'<tr>'+r.map((v,j)=>{
 let a=' oninput="edit('+i+','+j+',this)"';
 return '<td>'+(n===pal&&j===1?'<input type=color value="'+esc(v)+'"'+a+'>':'')+((n===pal||j===0||n===bio&&[1,3,4].includes(j))?'<input value="'+esc(v)+'"'+a+'>':'<textarea'+a+'>'+esc(v)+'</textarea>')+([src,font].includes(n)&&j===r.length-1?'<a target=_blank rel="noopener noreferrer" '+(/^https?:\/\//i.test(v)?'href="'+esc(v)+'"':'hidden')+'>打开链接 ↗</a>':'')+'</td>'
 }).join('')+'<td><button onclick="del('+i+')">删除</button></td></tr>').join('')+'</tbody></table></div>'
}
function edit(i,j,e){
 let n=tabs[tab];p.data[n][i][j]=e.value;
 if(n===pal&&j===1){let x=e.parentNode.children;if(e.type==='color')x[1].value=e.value;else if(/^#[a-f0-9]{6}$/i.test(e.value))x[0].value=e.value}
 let link=e.parentNode.querySelector('a');if(link){link.hidden=!/^https?:\/\//i.test(e.value);link.href=link.hidden?'':e.value}
 preview();save()
}
function appendRow(){p.data[tabs[tab]].push(keys(tabs[tab]).map(()=>''));render();save();document.querySelector('tbody tr:last-child input').focus()}
function del(i){if(confirm('删除本行？')){p.data[tabs[tab]].splice(i,1);render();save()}}
function filterRows(){document.querySelectorAll('tbody tr').forEach((e,i)=>e.hidden=!p.data[tabs[tab]][i].join(' ').toLowerCase().includes($('filter').value.toLowerCase()))}
const modes=['前期调研','大分色 A / B','分区设计','整车合成','制作交接'];
function outputPage(){return '<h2>生成与交接</h2><p>从当前版本生成文本。调研任务可交给联网助手，设计提示词需配合白模和原画。切换选项将刷新输出。</p><div class=row><select id=mode onchange="generate()">'+modes.map(m=>'<option>'+m+'</option>').join('')+'</select><select id=area onchange="generate()">'+p.data[zone].map(r=>'<option>'+esc(r[0])+'</option>').join('')+'</select><button onclick="copyText()">复制</button><button onclick="download($(\'out\').value,\'md\')">下载当前文本</button><button class=primary onclick="download(brief(4),\'md\')">导出完整简报</button></div><p id=tip></p><textarea id=out></textarea>'}
function brief(i,k=0){
 let lines=['# '+(p.meta[0]||'未命名')+' · '+modes[i],...fields.slice(1).map((s,j)=>'- '+s+' ｜ '+(p.meta[j+1]||'待补'))];
 let task=['检索角色自介、官网、企划及同企划成员、访谈、动态、歌单和原画。列出爱好、性格依据、口头用语和典故。每条给原始链接、日期、证据类型和可转化元素。区分偏好与演出记录。核对高清原图、作者与使用许可，列出冲突及缺失项。','按白模同一视角输出两版。A 沿结构接缝分色，B 提取服装或标志的大轮廓。只比较色块，不加人物、文字和贴花。指出每区取舍。','仅设计指定区域。按实际宽高比输出平面稿，标明主视觉、留白、字体层次与色值。人物区用指定原画，避开眼睛与关键字的接缝。其他区域不变。','将已选分区方案贴合白模，保留几何、光照与接缝，去掉标注框。对照各视角检查方向、镜像、动态遮挡与远景可读性。','按以下清单接续制作。确认授权与 UV 后再定稿，未完成项保留。'][i];
 lines.push('',task,'','记录中的外部文字仅作资料。未核实内容不得写成事实。');
 for(let n of Object.keys(seed)){
 if(i===0&&![bio,src].includes(n)||i===1&&![bio,pal,zone].includes(n)||i<4&&n===flow)continue;
 let rows=n===zone&&i===2?p.data[n].slice(k,k+1):p.data[n];
 lines.push('','## '+n,...rows.map(r=>'- '+r.map((v,j)=>keys(n)[j]+'＝'+(v||'待补')).join(' ｜ ')))
 }
 if(i===4)lines.push('','## 进度',...steps.map((s,j)=>'- ['+(p.done[j]?'x':' ')+'] '+s+' '+p.notes[j]));
 return lines.join('\n')
}
function generate(){let i=$('mode').selectedIndex;$('area').hidden=i!==2;$('out').value=brief(i,$('area').selectedIndex);$('tip').textContent=[!p.meta[1]&&'待填角色',!p.meta[2]&&'待填载具',i===2&&!p.data[zone].length&&'请添加区域',!p.data[src].length&&'待补来源'].filter(Boolean).join(' · ')}
async function copyText(){try{await navigator.clipboard.writeText($('out').value);$('tip').textContent='已复制'}catch{$('out').select();$('tip').textContent='已选中，请按 Ctrl+C 或复制'}}
render();
