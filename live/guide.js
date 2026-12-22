// Classroom atlas. Coordinates, sheet IDs and route lines come from the same
// source as the nine printable tiles; only the rendering scale changes.
export function atlas(model,visit,standalone=false,table=null){
  const data={...model.study,sites:[...model.study.sites]};
  const add=site=>{if(!data.sites.some(s=>s.id===site.id))data.sites.push(site)};
  if(model.riverfront){
    add({id:'T5',x:-78,y:-318,cn:'南双层桥',en:'South double-deck bridge',kind:'travel'});
    for(const f of model.riverfront.farms){
      const mid=i=>f.points.reduce((n,p)=>n+p[i],0)/f.points.length;
      add({id:f.id,x:mid(0),y:mid(1),cn:'上游农田',en:'Upstream farm',kind:'nature'});
    }
  }
  const counts=data.stats;
  const groups=[
    ['home','住宅','600 户住宅','独栋每户可住 2–8 人，联排每户 1–4 人。每栋公寓 10 层，每层 5 套。白灰色楼块表示周围街区。'],
    ['services','社区','基本服务和学校','法院、市政厅和监狱共用市政广场。小学和初中分设两栋校舍，高中与运动场相邻。'],
    ['energy','能源','四种能源与配电','风电、光伏、微型核电和天然气接入 G1 变电站。南端下游的 E3 沿东岸接线，西岸线路经北拱桥过河。E3 仅为概念选址，需与供水部门和下游社区协调。供电量尚未测算。'],
    ['travel','交通','公交和步行','两桥上下各 4 车道，四端接地。两条公交线各有 5 对站点。按地块中心沿模型路网到最近公交站计算，'+counts.access400+' 户在 400 m 内，500 m 内为 '+counts.access500+' 户。'],
    ['nature','生态','河岸与公园','银溪自北向南。上游分布 F1、F2 两块农田，南端下游为 E3。两岸保留公共步道、草甸和湿地。']
  ];
  const $=id=>document.getElementById(id);
  const atlas=$('atlas'),map=$('guideMap'),label=$('guideTags'),list=$('guideList');
  let category=standalone?3:0,focus=null,hover=null,metric=false;
  const colors={F:'#805d15',D:'#dd8e35',R:'#b74c46',A:'#415eaa',S:'#986012',C:'#205476',P:'#18664e',E:'#ac500d',G:'#9d431b',B:'#8b5128',T:'#72518e'};
  // Match the merged viewer's directory while retaining standalone colours.
  const ids=new Map(table?.blocks.map(b=>[b.id,b.key]));
  const palette=new Map(table?.categories.map(c=>[c.key,c.color]));
  const colorFor=id=>palette.get(ids.get(id)||id)||colors[id[0]];
  function labelStyle(id){
    const hex=colorFor(id);
    const [r,g,b]=hex.match(/[0-9a-f]{2}/ig).map(v=>{
      const x=parseInt(v,16)/255;
      return x<.04045?x/12.92:((x+.055)/1.055)**2.4;
    });
    return 'background:'+hex+';color:'+(.2126*r+.7152*g+.0722*b>.18?'#071116':'#ffffff');
  }
  function draw(){
    if(!atlas.open)return;
    const w=map.clientWidth,h=map.clientHeight;
    map.width=w*2;map.height=h*2;
    const g=map.getContext('2d'),k=w/1500;
    g.scale(2*k,2*k);g.translate(750,615);g.scale(1,-1);
    g.fillStyle='#e5eddb';g.fillRect(-750,-510,1500,1125);
    const line=(array,c,width,dash=[])=>{
      g.beginPath();for(const p of array)g.lineTo(p[0],p[1]);
      g.setLineDash(dash);g.lineWidth=width;g.strokeStyle=c;g.stroke();g.setLineDash([])
    };
    const area=(strip,c)=>{
      g.beginPath();
      for(const [x,y] of strip)g.lineTo(x,y);
      for(let i=strip.length-1;i>=0;i--)g.lineTo(strip[i][2],strip[i][1]);
      g.fillStyle=c;g.fill()
    };
    area(model.river,'#64b6ce');area(model.island,'#8aba65');
    for(const r of model.roads)line(r.points,'#fffefa',r.w+2*r.sw);
    for(const r of model.roads)line(r.points,'#b0bbba',r.w);
    const lot=(l,c,stroke)=>{
      g.save();g.translate(l.x,l.y);g.rotate(l.a);
      g.fillStyle=c;g.fillRect(-l.w/2,-l.d/2,l.w,l.d);
      if(stroke){g.lineWidth=1.3;g.strokeStyle=stroke;g.strokeRect(-l.w/2,-l.d/2,l.w,l.d)}
      g.restore()
    };
    for(const [i,l]of model.lots.entries())lot(l,i<8?['#c58d64','#cd9168','#6fa6c2','#709ebb','#eec372','#eec372','#eda443','#e39e4a'][i]:'#c6cfc7');
    if(model.riverfront){
      if(category===2||category===4)lot(model.riverfront.nuclear,'#eda443','#ac500d');
      for(const f of model.riverfront.farms){
        g.fillStyle='#d5ba73';g.strokeStyle='#876724';g.lineWidth=1.6;
        g.beginPath();for(const [x,y]of f.points)g.lineTo(x,y);g.closePath();g.fill();g.stroke();
      }
      if(category===3)for(const arm of Object.values(model.riverfront.approaches?.arms||{})){
        line(arm.line.map(r=>r.slice(1,3)),'#58707e',11);
        line(arm.line.map(r=>r.slice(1,3)),'#ffffff',1.7,[9,6]);
      }
    }
    for(const [j,key]of ['site','pitch','court'].entries()){
      const [x,y,w,d,a]=data.park[key];lot({x,y,w,d,a},['#6aa670','#417f54','#288987'][j])
    }
    if(category===0||category===3)for(const o of data.homes){
      const c=metric&&category===3?(o.access>400?'#b65547':'#167458'):colorFor(o.id);
      const selected=focus&&focus.length===1;
      lot(model.lots[o.index],selected&&o.id[0]!==focus?'#b9c9c4':c,category===0?'#fcf7ef':null)
    }
    line(model.rail,'#344755',5);line(model.rail,'#eaf3fa',2,[7,5]);
    line(model.walkEnds,'#cc9657',7);
    line(model.walkway,'#fff5bf',4);
    if(category===4||category===3)for(const p of model.riverside)line(p,'#167459',5,[8,3]);
    if(category===3){
      for(const i of [2,4])line(model.roads[i].points,'#8852a9',7);
      for(const [x,y] of model.motion.stops){
        g.fillStyle='white';g.beginPath();g.arc(x,y,6,0,Math.PI*2);g.fill();
        g.lineWidth=3;g.strokeStyle='#572789';g.stroke()
      }
    }
    if(category===2){
      for(const l of data.grid.lines){line(l.pts,'#fffaf3',9);line(l.pts,'#d0561b',4.7)}
      for(const p of data.grid.nodes){
        g.fillStyle='#ab3d0e';g.beginPath();g.arc(p.x,p.y,8,0,Math.PI*2);g.fill()
      }
    }
    // Sheet boundaries occupy the exact same extent as the clipping window.
    for(const x of [-250,250])line([[x,-510],[x,615]],'#0d374841',1.5,[7,9]);
    for(const y of [-135,240])line([[-750,y],[750,y]],'#0d374841',1.5,[7,9]);
    g.setTransform(2,0,0,2,0,0);
    label.replaceChildren();
    const labels=data.sites.filter(m=>m.kind===groups[category][0]);
    if(category===0){
      for(const item of data.homes.filter(o=>o.id[0]==='A')){
        labels.push({...model.lots[item.index],id:item.id,en:'50 apartments'})
      }
    }
    labels.forEach(m=>{
      const btn=document.createElement('button');
      const x=k*(m.x+750),y=k*(615-m.y);
      const delta={E1:[-33,6],E2:[-12,-28],F1:[-14,-22],F2:[27,18],E3:[20,15],E4:[36,-18],G1:[-60,31],C1:[38,0],C2:[22,-25],C3:[14,26],C4:[19,4],S1:[22,7],S2:[-23,-14],B3:[6,14],P2:[14,6]}[m.id]||[0,0];
      const X=Math.max(17,Math.min(w-17,x+delta[0])),Y=Math.max(15,Math.min(h-14,y+delta[1]));
      const c=colorFor(m.id);
      g.beginPath();g.moveTo(X,Y);g.lineTo(x,y);g.strokeStyle=c;g.lineWidth=1.8;g.stroke();
      g.fillStyle=c;g.beginPath();g.arc(x,y,3,0,Math.PI*2);g.fill();
      btn.style.cssText='left:'+X+'px;top:'+Y+'px;'+labelStyle(m.id);
      btn.textContent=m.id;btn.title=m.en;btn.setAttribute('aria-label',m.en);
      btn.className=(hover||focus)===m.id?'lit':'';
      btn.onclick=()=>jump(m);label.appendChild(btn);
    });
    if(standalone)atlas.dataset.section=groups[category][0];
  }
  function jump(m){
    if(standalone){
      focus=m.id;draw();visit(m);return
    }
    atlas.close();visit(m.x,m.y,m.cn||m.en,m.kind==='energy'||m.id.startsWith('A')?124:180)
  }
  function panel(n){
    category=n;hover=focus=null;if(standalone)visit(null);
    const [id,name,hint,body]=groups[n];
    $('guideHeading').textContent=hint;$('guideBody').textContent=body;
    list.replaceChildren();
    for(const b of $('guideChoices').children)b.setAttribute('aria-pressed',b.dataset.id===id);
    const rows=data.sites.filter(m=>m.kind===id);
    if(!n)for(const [type,title,en] of [['D','200 栋独栋','200 households'],['R','100 户联排','100 households'],['A','6 栋公寓','300 households']]){
      const row=type==='A'?data.homes.find(o=>o.id==='A01'):data.homes.filter(o=>o.id[0]===type).sort((a,b)=>{const l=model.lots[a.index],m=model.lots[b.index];return Math.hypot(l.x,l.y)-Math.hypot(m.x,m.y)})[0];
      rows.push({...model.lots[row.index],id:type,cn:title,en})
    }
    for(const m of rows){
      const b=document.createElement('button');
      b.innerHTML='<b style="'+labelStyle(m.id)+'">'+m.id+'</b><span>'+m.cn+'<small>'+m.en+'</small></span><em>'+(m.tile?m.tile+' ':'')+'↗</em>';
      b.onmouseenter=()=>{hover=m.id;draw()};b.onmouseleave=()=>{hover=null;draw()};
      b.onclick=()=>jump(m);list.appendChild(b)
    }
    if(n===3){
      const b=document.createElement('button');
      b.textContent=metric?'恢复住宅分类':'按 400 m 分组显示';
      b.onclick=()=>{metric=!metric;panel(3)};list.appendChild(b);
      if(metric){const p=document.createElement('p');p.innerHTML='绿色为 400 m 以内，砖红为超过 400 m。仅统计 600 户，阈值为比较假设。';list.appendChild(p)}
    }
    draw();
  }
  for(const [n,v] of groups.entries()){
    const button=document.createElement('button');button.textContent=v[1];button.dataset.id=v[0];
    button.onclick=()=>panel(n);$('guideChoices').appendChild(button)
  }
  if(!standalone)$('guideClose').onclick=()=>atlas.close();
  const observer=new ResizeObserver(()=>draw());observer.observe(map);
  return ()=>{if(!standalone)atlas.showModal();panel(category)}
}
