import * as T from 'three';
import {icon} from '../icons.js';
import {catalog, spot} from './directory.js';
import {research} from './research.js';
import {language} from './language.js';
import {riverfront} from './riverfront.js';
import {transportGuide} from './transport.js';
import {detailTour} from './tour.js';
import {gallery} from './gallery.js';

const $ = id => document.getElementById(id);
const clamp = T.MathUtils.clamp;
const modes = [
  ['walk','walk','城市漫游','City Walk'],
  ['plan','city','三维沙盘','City Atlas'],
  ['transit','bus','规划模拟','Scenarios'],
  ['heat','sun','热岛与遮阴','Urban Heat']
];

export function studio({table,setUses,details,model,scene,camera,rig,light,setSun,timeOfDay,seek,invalidate,refresh}) {
  const {categories,byId,search} = catalog(table);
  const homes = model.study.homes;
  const addresses = new Map(homes.map((h,i)=>[h.id,i]));
  const points = new Map(model.study.sites.map(b=>[b.id,b]));
  function world(b) {
    if (addresses.has(b.id)) return model.lots[homes[addresses.get(b.id)].index];
    if(model.lots[b.source]?.waterfrontId===b.id)return model.lots[b.source];
    return points.get(b.id) || {x:(b.x-420)*1.8,y:(323-b.y)*1.8};
  }
  const name = b => b.cn || categories.get(b.key).cn;
  $('location').insertAdjacentHTML('afterend','<span id="surveyTitle" hidden></span>');
  $('hud').insertAdjacentHTML('beforeend',`
    <canvas id="lens" hidden aria-label="城市分析图层"></canvas>
    <nav id="modes" class="glass" aria-label="选择模式">${modes.map(([id,key,title,en])=>
      `<button data-mode="${id}" aria-pressed="${id==='walk'}">${icon(key)}<span>${title}<small>${en}</small></span></button>`).join('')}</nav>
    <aside id="panel" class="glass" hidden>
      <section id="directory">
        <div class="bar"><h2>城市图层</h2><button id="resetFilter">全部</button></div>
        <div class="stats"><div><b>600</b>户</div><div><b>348</b>编号</div><div><b>4</b>能源</div></div>
        <label id="lookup">${icon('search')}<input id="query" type="search" placeholder="类别或编号 · Apartments / A01" autocomplete="off" aria-label="查找模型"></label>
        <div id="siteInfo"></div>
        <div id="directoryRows"></div>
      </section>
      <section id="transit" hidden></section><section id="heat" hidden></section>
    </aside>
    <div id="mapTools" class="glass" hidden>
      <button id="paintMode" title="建筑分类高亮 (C)" aria-pressed="true"><i aria-hidden="true"></i><span>分类高亮</span></button>
      <button id="cityFit" title="全城">${icon('fit')}全城</button>
      <button id="angle" title="切换俯视或立体">${icon('angle')}俯视</button>
      <button id="smaller" aria-label="缩小">${icon('minus')}</button>
      <button id="bigger" aria-label="放大">${icon('plus')}</button>
    </div>
    <div id="selection" class="glass" hidden></div>
    <div id="mapTip" hidden></div>`);
  document.querySelector('.tools').insertAdjacentHTML('afterbegin',
    `<button id="paperBtn" aria-label="A2 搭建版与打印" title="A2 搭建版与打印">${icon('blocks',17)}A2</button>`);
  document.body.insertAdjacentHTML('beforeend',`<dialog id="paperPanel"><button id="exitPaper">← 返回三维城市</button><iframe title="双 A2 搭建版"></iframe></dialog>`);
  $('instructions').querySelector('dl').insertAdjacentHTML('beforeend',
    '<dt>建筑分类高亮</dt><dd>C</dd>');
  $('options').querySelector('label').insertAdjacentHTML('beforebegin',
    '<label for="paintBuildings"><span>建筑分类高亮</span><kbd>C</kbd><input id="paintBuildings" type="checkbox" checked></label>');
  const lens=$('lens'), g=lens.getContext('2d');
  const panel=$('panel'), query=$('query');
  let tab='walk', original, active, selected, dirty=true, hits=[];
  const map={x:0,y:50,zoom:1,tilt:.37};
  const cursor = new T.Vector3();
  const changed=()=>{dirty=true;invalidate()};
  let highlighted=true;
  function syncHighlights(){
    const show=highlighted&&(tab==='walk'||tab==='plan');
    $('paintMode').setAttribute('aria-pressed',String(highlighted));
    $('paintBuildings').checked=highlighted;
    setUses(show?(tab==='plan'?2:1):0,tab==='plan'?active:selected?.h?'id:'+selected.id:null);
  }
  function toggleHighlights(){
    highlighted=!highlighted;
    syncHighlights();
    changed();
  }
  $('paintMode').onclick=toggleHighlights;
  $('paintBuildings').onchange=toggleHighlights;
  document.addEventListener('keydown',e=>{
    if(e.code!=='KeyC'||e.repeat||e.isComposing||e.metaKey||e.altKey||e.ctrlKey||
       e.target.matches?.('input,textarea,select,[contenteditable="true"]')||
       document.querySelector('dialog[open]')||!['plan','walk'].includes(tab))return;
    e.preventDefault();toggleHighlights();
  });
  syncHighlights();
  const lab=research(table,model,setSun,changed);
  const photos=gallery(table.photos,rig,light);
  const spots=details?JSON.parse($('detailSpots').textContent):[];
  const tour=details?detailTour(details,spots,rig,light,changed,()=>tab==='walk',()=>{
    if(selected){pick(null);syncHighlights()}
  }):null;
  const story=details&&$('riverfrontData')?transportGuide({model,camera,scene,seek,refresh}):null;
  const riverPanel=story?riverfront({model,rig,light,refresh,story,
    canOpen:()=>tab==='walk'||tab==='plan',
    openWalk:()=>{
      enter('walk');tour?.leave();
      if(selected){pick(null);syncHighlights()}
    }
  }):null;
  const translate=language(table,changed,spots);
  function project(x,y,z=0) {
    cursor.set(x,z,-y).project(camera);
    return [(cursor.x+1)*innerWidth/2,(1-cursor.y)*innerHeight/2,cursor.z];
  }
  function fit(){
    map.x=0;map.y=50;map.zoom=1;changed();
  }
  function zoom(factor){
    map.zoom=clamp(map.zoom*factor,.65,14);
    changed();
  }
  function reposition(){
    const bounds=panel.getBoundingClientRect();
    const narrow=bounds.width>innerWidth*.7;
    const left=narrow?0:bounds.right+12;
    const top=$('modes').getBoundingClientRect().bottom+10;
    const bottom=narrow?bounds.top-52:innerHeight-30;
    const width=Math.max(160,innerWidth-left-20);
    const height=Math.max(100,bottom-top);
    const visible=Math.max(1540*innerHeight/width,1160*innerHeight/height);
    camera.fov=38;
    camera.setViewOffset(innerWidth,innerHeight,innerWidth/2-left-width/2,
      innerHeight/2-top-height/2,innerWidth,innerHeight);
    const range=visible/(2*Math.tan(camera.fov*Math.PI/360)*map.zoom);
    // Keep the millimetre offsets between lanes, paint and sidewalks resolvable at altitude.
    camera.near=Math.max(1,range*.03);
    camera.far=Math.max(6200,range+4500);
    camera.updateProjectionMatrix();
    camera.position.set(map.x,range*Math.cos(map.tilt),-map.y+range*Math.sin(map.tilt));
    camera.lookAt(map.x,0,-map.y);
    camera.updateMatrixWorld();
  }
  function enter(next){
    if(next===tab)return;
    story?.clear();
    rig.unlock();rig.stop();
    $('mapTip').hidden=true;
    $('options').hidden=true;
    if(tab==='walk'){
      original={position:camera.position.clone(),rotation:camera.quaternion.clone(),fov:camera.fov,
        near:camera.near,far:camera.far,light:timeOfDay()};
    }
    tab=next;
    syncHighlights();
    const survey=tab!=='walk';
    $('location').hidden=survey;
    $('surveyTitle').hidden=!survey;
    if(survey)$('surveyTitle').textContent=modes.find(m=>m[0]===tab)[2];
    document.body.dataset.mode=tab;
    document.body.classList.toggle('surveying',survey);
    for(const b of $('modes').children)b.setAttribute('aria-pressed',b.dataset.mode===tab);
    panel.hidden=lens.hidden=$('mapTools').hidden=!survey;
    $('directory').hidden=tab!=='plan';
    $('transit').hidden=tab!=='transit';
    $('heat').hidden=tab!=='heat';
    if(survey){
      light(0);
      if(tab==='heat')lab.sun();
      if(tab==='transit')fit();
    }else{
      camera.clearViewOffset();
      camera.position.copy(original.position);
      camera.quaternion.copy(original.rotation);
      camera.fov=original.fov;
      camera.near=original.near;
      camera.far=original.far;
      camera.updateProjectionMatrix();
      light(original.light);
      $('scene').focus({preventScroll:true});
    }
    panel.scrollTop=0;
    info();changed();
  }
  function info(){
    const site=selected;
    $('selection').hidden=!site||tab==='walk';
    if(site){
      const dist=tab==='transit'&&!lab.power&&addresses.has(site.id)?lab.distance(addresses.get(site.id)):null;
      $('selection').innerHTML=`<div><strong>${site.id}　${name(site)}</strong>
        <small>${dist!==null?'到站约 '+dist+' m · '+(dist/78).toFixed(1)+' 分钟 (1.3 m/s)':(site.en||categories.get(site.key).en)+(site.units?' · '+site.units+' 户':'')}</small></div>
        <button id="visit">${icon('walk',16)}到这里</button><button id="removePin" aria-label="关闭地点">${icon('x',15)}</button>`;
      $('visit').onclick=()=>{
        const lot=world(site);
        const roadAngle=lot.a??site.a??0;
        const gate=table.civic&&site.id==='C3';
        const offset=gate?20.8:site.h ? (lot.d||site.d*1.8)/2+4 : 0;
        const along=gate?0:site.h?clamp((lot.w||site.w)*.6,6,13):0;
        const x=lot.x+offset*Math.sin(roadAngle)+along*Math.cos(roadAngle);
        const y=lot.y-offset*Math.cos(roadAngle)+along*Math.sin(roadAngle);
        enter('walk');
        tour?.leave();
        rig.visit(x,y,site.id+' · '+name(site),roadAngle+Math.atan2(along,5));
      };
      $('removePin').onclick=()=>pick(null);
    }
    const c=categories.get(active);
    $('siteInfo').innerHTML=c?`<strong>${spot(c)}${c.cn} · ${c.members.length} 处</strong><p>${c.hint}</p>
      <div>${c.members.length<=8||c.key==='B2'?c.members.map(b=>`<button data-site="${b.id}" aria-pressed="${site?.id===b.id}">${b.id}</button>`).join(''):''}</div>`:'';
    if(c?.key==='C3'&&table.civic){
      const button=document.createElement('button');
      button.textContent='到原址看市政广场';button.id='visitPlaza';
      button.onclick=()=>{
        const {x,y,a}=table.civic.origin;
        enter('walk');tour?.leave();
        rig.visit(x+6.75*Math.sin(a),y-6.75*Math.cos(a),'市政广场',a);
      };
      $('siteInfo').lastElementChild.append(button);
    }
    for(const b of $('directoryRows').children)b.setAttribute('aria-pressed',b.dataset.key===active);
  }
  function pick(b,center=false){
    selected=b;
    active=b?.key;
    if(b&&center){
      const loc=world(b);
      map.x=loc.x;map.y=loc.y;map.zoom=b.h?3.2:1.6;
    }
    info();changed();
  }
  function rows(choices){
    $('directoryRows').innerHTML=choices.map(c=>`<button data-key="${c.key}">${spot(c)}<b>${c.cn}</b><small>${c.en}</small><span>${c.members.length}</span></button>`).join('')||'<p>没有匹配的地点</p>';
  }
  function filter(){
    const result=search(query.value);
    rows(result.choices);
    active=result.choices.length===1?result.choices[0].key:null;
    selected=result.focus?byId.get(result.focus):null;
    if(selected)pick(selected,true);
    else {fit();info()}
  }
  query.oninput=filter;
  $('resetFilter').onclick=()=>{query.value='';filter()};
  $('directoryRows').onclick=e=>{
    const btn=e.target.closest('button');
    if(!btn)return;
    active=btn.dataset.key===active&&query.value===''?null:btn.dataset.key;
    query.value='';rows([...categories.values()]);
    selected=null;info();fit();panel.scrollTop=0;
  };
  $('siteInfo').onclick=e=>{if(e.target.dataset.site)pick(byId.get(e.target.dataset.site),true)};
  rows([...categories.values()]);
  $('modes').onclick=e=>{const b=e.target.closest('button');if(b)enter(b.dataset.mode)};
  $('cityFit').onclick=fit;
  $('angle').onclick=()=>{
    map.tilt=map.tilt?0:.58;
    $('angle').lastChild.textContent=map.tilt?'俯视':'立体';changed();
  };
  $('bigger').onclick=()=>zoom(1.5);
  $('smaller').onclick=()=>zoom(1/1.5);
  const paper=$('paperPanel'), frame=paper.querySelector('iframe');
  $('paperBtn').onclick=()=>{
    rig.unlock();
    paper.showModal();
    if(!frame.hasAttribute('srcdoc'))frame.srcdoc=JSON.parse($('paperData').textContent);
  };
  $('exitPaper').onclick=()=>paper.close();
  paper.onclose=()=>{refresh();changed()};
  document.addEventListener('keydown',e=>{
    if(tab==='walk'||document.querySelector('dialog[open]')||e.defaultPrevented)return;
    if(e.key==='Escape'){
      if(query.value){query.value='';filter()}
      else if(selected||active)pick(null);
      else enter('walk');
    }else if(e.target.tagName!=='INPUT'&&e.key==='Home')fit();
  });
  const pointer=new Map();
  let moved=false;
  function hit(x,y){
    let best, nearest=Infinity;
    for(const h of hits){
      if(h.width && Math.abs(x-h.x)<h.width/2 && Math.abs(y-h.y)<12)return h.b;
      const distance=Math.hypot(h.x-x,h.y-y);
      if(distance<h.r&&distance<nearest){nearest=distance;best=h.b}
    }
    return best;
  }
  lens.onpointerdown=e=>{
    lens.setPointerCapture(e.pointerId);
    moved=pointer.size>0;
    pointer.set(e.pointerId,[e.clientX,e.clientY]);
    $('mapTip').hidden=true;
  };
  lens.onpointermove=e=>{
    const x=e.clientX,y=e.clientY,last=pointer.get(e.pointerId);
    if(!last){
      const b=hit(x,y);
      lens.style.cursor=b?'pointer':'grab';
      $('mapTip').hidden=!b;
      if(b){
        $('mapTip').textContent=b.id+' · '+name(b);
        $('mapTip').style.borderLeft=highlighted&&tab==='plan'&&b.h?'4px solid '+categories.get(b.key).color:'';
        $('mapTip').style.left=Math.min(innerWidth-150,x+14)+'px';
        $('mapTip').style.top=Math.max(6,y-38)+'px';
      }
      return;
    }
    if(!moved&&Math.hypot(x-last[0],y-last[1])<4)return;
    moved=true;
    if(pointer.size===2){
      const [u,v]=[...pointer.values()].find(a=>a!==last);
      const old=Math.hypot(last[0]-u,last[1]-v);
      if(old>5)zoom(Math.hypot(x-u,y-v)/old);
    }else{
      const k=camera.position.y*.69/innerHeight;
      map.x=clamp(map.x-(x-last[0])*k,-950,950);
      map.y=clamp(map.y+(y-last[1])*k,-680,720);
    }
    pointer.set(e.pointerId,[x,y]);changed();
  };
  lens.onpointerup=e=>{
    pointer.delete(e.pointerId);
    if(!moved&&!pointer.size)pick(hit(e.clientX,e.clientY));
  };
  lens.onpointercancel=e=>{pointer.delete(e.pointerId);moved=true};
  lens.onpointerleave=()=>{$('mapTip').hidden=true};
  lens.onwheel=e=>{e.preventDefault();zoom(Math.exp(-clamp(e.deltaY,-150,150)*.002))};
  function tag(b,caption,offset=0){
    caption=translate(caption);
    const {x,y,h}=world(b);
    const [u,v,z]=project(x,y,h||6);
    if(z>1||z< -1)return;
    g.font='600 12px "Segoe UI","Microsoft YaHei",sans-serif';
    const swatch=highlighted&&tab==='plan'&&b.h?categories.get(b.key)?.color:null;
    const width=g.measureText(caption).width+(swatch?32:18);
    const rowY=v-31+offset;
    const top=[rowY,v+30,v-61,v+61].find(y=>
      y>0 && y<innerHeight && !hits.some(hit=>hit.width &&
        Math.abs(hit.x-u)<(hit.width+width)/2+3&&Math.abs(hit.y-y)<26));
    if(top===undefined)return;
    g.strokeStyle=swatch||'#aaffde';g.lineWidth=1.4;
    g.beginPath();g.moveTo(u,v);g.lineTo(u,top);g.stroke();
    g.beginPath();g.arc(u,v,3,0,7);g.fillStyle=swatch||'#99ffd4';g.fill();
    g.beginPath();g.roundRect(u-width/2,top-12,width,24,6);
    g.fillStyle='#09232cf2';g.fill();g.strokeStyle='#85ffe388';g.stroke();
    if(swatch){
      g.fillStyle=swatch;g.beginPath();g.roundRect(u-width/2+8,top-4.5,9,9,2);g.fill();
    }
    g.textAlign='center';g.textBaseline='middle';g.fillStyle='white';g.fillText(caption,u+(swatch?7:0),top);
    hits.unshift({b,x:u,y:top,width,r:14});
  }
  function update(){
    if(!dirty)return;
    dirty=false;
    reposition();
    const scale=Math.min(2,devicePixelRatio||1);
    const w=Math.round(innerWidth*scale),h=Math.round(innerHeight*scale);
    if(lens.width!==w||lens.height!==h){lens.width=w;lens.height=h}
    g.setTransform(scale,0,0,scale,0,0);
    g.clearRect(0,0,innerWidth,innerHeight);
    hits=[];
    const c=tab==='plan'?categories.get(active):null;
    syncHighlights();
    if(c||tab==='transit'){
      g.fillStyle=highlighted&&c?.members[0].h?'#00162440':'#00162465';g.fillRect(0,0,innerWidth,innerHeight);
    }
    for(const b of table.blocks){
      const loc=world(b);
      const [x,y]=project(loc.x,loc.y,tab==='transit'&&addresses.has(b.id)?loc.h:(loc.h||b.h*1.8)*.65);
      hits.push({x,y,b,r:clamp(Math.max(b.w,b.d)*.58*map.zoom,6,23)});
    }
    lab.draw(tab,g,project,c,world,map.zoom,highlighted);
    if(selected)tag(selected,selected.id+' · '+name(selected));
    if(tab==='plan'){
      if(!c){
        for(const key of ['B1','S3','P1','C1','C4','E1','T1','S1']){
          const b=byId.get(key);
          tag(b,name(b));
        }
      }else if(c.members.length<=8){
        for(const b of c.members)if(b!==selected)tag(b,b.id,b.id==='S1'?62:0);
      }
    }else if(tab==='transit'&&lab.power){
      for(const id of ['G1','C4','B3','S3','S1'])if(selected?.id!==id)tag(byId.get(id),id+' · '+name(byId.get(id)));
    }else if(tab==='transit'){
      for(const id of ['A06','D172','R083','C4','T1'])if(selected?.id!==id)tag(byId.get(id),id);
    }else tag(byId.get('T3'),'河心岛步行桥');
    if(tab==='transit'&&selected)info();
  }
  window.addEventListener('resize',changed);
  new ResizeObserver(changed).observe(panel);
  return {drawGuide:()=>story?.draw(),leaveTour:()=>{tour?.leave();story?.clear()},get survey(){return tab!=='walk'},get reading(){return paper.open||photos.open||!!riverPanel?.open},update,overview:()=>enter('plan')};
}
