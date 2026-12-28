const wtCoverage={
  "1146873": {
    "苏联": "Su-27、Su-27SM",
    "中国": "J-11、J-11A、J-11B"
  },
  "1157663": {
    "瑞典": "Strv 121、Strv 121B（Christian II）、Leopard 2A4（芬兰）",
    "法国": "Leopard 2A4NL、Leopard 2A4 OTCo（荷兰）",
    "意大利": "Leopard 2A4（匈牙利）",
    "德国": "Leopard 2A4、Leopard 2A4 PzBtl 123"
  },
  "1168159": {
    "英国": "Spitfire F Mk IX、F Mk IXc、Plagis' Spitfire LF Mk IXc",
    "美国": "Spitfire LF Mk IXc",
    "苏联": "Spitfire Mk IXc",
    "以色列": "Spitfire Mk IXc"
  },
  "1172310": {
    "苏联": "MiG-21S (R-13-300)、MiG-21SMT（有瑕疵）、MiG-21bis、MiG-21PFM（有瑕疵）",
    "德国": "MiG-21 Lazur-M、MiG-21 SPS-K、MiG-21MF、MiG-21bis-SAU",
    "中国": "J-7D",
    "意大利": "MiG-21MF、MiG-21bis-SAU",
    "瑞典": "MiG-21bis",
    "英国": "MiG-21 Bison（野牛）"
  },
  "1182126": {
    "苏联": "MiG-29M"
  },
  "1184927": {
    "苏联": "T-90A",
    "英国": "T-90S Bhishma TWMP（毗湿摩）"
  }
}
function techTrees(id,m){
 return wtCoverage[id]?Object.keys(wtCoverage[id]):[m?.nation]
}
function fitNotes(id,nation,escape){
 return Object.entries(wtCoverage[id]||{}).filter(([k])=>!nation||k===nation).map(([k,v])=>'<div style="margin-bottom:8px"><b>'+k+'</b>　'+escape(v)+'</div>').join('')
}
function displayAtlas({meta,country,series,stamp,names,opts,uniq,main,card,e,onCountry,onSeries}){
 let all=Object.keys(meta).reverse().filter(i=>!series||meta[i].franchise===series),groups={}
 for(let id of all)for(let n of techTrees(id,meta[id]))(groups[names.includes(n)?n:'归属待核']??=[]).push(id)
 let ids=country?groups[country]||[]:all
 let dir='https://www.fmprc.gov.cn/ziliao_674904/zgdt/202607/',source=dir+'t20260722_11989560.shtml',big=dir+'P020260722590998526390.JPG'
 main.innerHTML=`<style>
 .geo{display:grid;grid-template-columns:minmax(0,600px) minmax(235px,1fr);gap:22px;align-items:center}
 .geo figure{margin:0;overflow:auto}.geo img{display:block;width:600px;max-width:100%;height:auto;aspect-ratio:auto;object-fit:contain;border-radius:0}
 .geo figcaption{font-size:13px;color:#acbdcd;padding:10px 0}
 .trees{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.trees button{display:flex;justify-content:space-between;align-items:center;gap:5px;padding:11px 10px}.trees span{font-variant-numeric:tabular-nums;font-weight:bold}
 @media(max-width:1160px){.geo{grid-template-columns:minmax(0,1fr)}.geo figure{margin:auto;max-width:100%}.trees{grid-template-columns:repeat(auto-fit,minmax(115px,1fr))}}
 </style><h1>涂装地图</h1><p>${e(stamp)} · 按游戏科技树统计。同一作品在各适配国家分别展示，合计按原帖去重。</p>
 <div class=row><select aria-label="作品系列" id=series><option value="">全部系列</option>${opts(uniq(Object.values(meta).map(m=>m.franchise)),series)}</select><b>${all.length} 篇作品</b><small>跨国适配 ${all.filter(id=>techTrees(id,meta[id]).length>1).length} 篇</small></div>
 <div class="geo panel"><figure><a href="${big}" target="_blank" rel="noopener"><img alt="中华人民共和国地图 · 横版（点击打开高清原图）" referrerpolicy="no-referrer" src="${dir}W020260722504285998671.jpg"></a><figcaption><a href="${source}" target="_blank" rel="noopener">中华人民共和国外交部 · 中国地图 ↗</a>　2026-07-22　<a href="${big}" target="_blank" rel="noopener">高清原图 ↗</a></figcaption></figure>
 <div><h2>科技树</h2><div class=trees>${['',...names,...(groups['归属待核']?['归属待核']:[])].map(n=>'<button data-n="'+n+'" aria-pressed="'+(country===n)+'" class="'+(country===n?'on':'')+'">'+(n||'全部')+'<span>'+(n?groups[n]?.length||0:all.length)+'</span></button>').join('')}</div><p style="margin-top:15px">选择科技树查看对应型号。原帖注明的适配瑕疵已保留。</p></div></div>
 <h2>${e(country||'全部作品')} · ${ids.length}</h2><div class=grid>${ids.map(card).join('')}</div>`
 main.querySelector('#series').onchange=x=>onSeries(x.target.value)
 main.querySelectorAll('[data-n]').forEach(a=>a.onclick=()=>onCountry(a.dataset.n))
 main.querySelector('figure img').onerror=function(){this.hidden=true;this.style.display='none';this.parentNode.textContent='预览加载失败，查看官方原图 ↗'}
}