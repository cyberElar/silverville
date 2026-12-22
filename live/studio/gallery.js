import {icon} from '../icons.js';

export function gallery(shots,rig,light){
  const names={Q1:'北岸书店',Q2:'蓝调时刻',Q3:'北桥拱廊',Q4:'雨棚下',Q5:'街对面',Q6:'河岸散步',
    Q7:'联排小街',Q8:'北桥入口',Q9:'河心公园',Q10:'晚班城铁',Q11:'银溪暮色',Q12:'版画橱窗',
    D1:'沿街长椅',D2:'街角单车',D3:'露台早餐',D4:'橱窗里的藏书',D5:'河漫滩湿地',D6:'平原上的城市',
    D7:'橱窗前',D8:'咖啡时间',D9:'分类回收',D10:'河畔小憩',D11:'等候 6A 路',D12:'窗边暖光'};
  const views=document.getElementById('views');
  views.insertAdjacentHTML('beforeend','<button id="film">'+icon('camera')+'摄影集</button>');
  const dialog=document.createElement('dialog');
  dialog.id='photos';
  dialog.innerHTML=`<div class="bar"><h2>雨后街景</h2><span id="shotNumber"></span>
    <button id="allShots" aria-label="全部机位" title="全部机位" aria-controls="contactSheet" aria-expanded="false">${icon('tiles')}<span>全部机位</span></button>
    <button id="zoomShot" aria-label="查看原尺寸" title="查看原尺寸" aria-pressed="false">${icon('search')}</button>
    <button id="saveShot" aria-label="下载原图" title="下载原图">${icon('download')}</button>
    <button id="closeShots" aria-label="关闭">${icon('x')}</button></div>
    <div id="photoView"><img draggable="false" alt="Silverville"></div>
    <div id="contactSheet" hidden></div>
    <footer><button aria-label="上一张">←</button><div><strong></strong><small></small></div>
    <button aria-label="下一张">→</button><button id="visitShot">${icon('walk')}进入这个机位</button></footer>`;
  document.body.append(dialog);
  const [prev,next,go]=dialog.querySelectorAll('footer button');
  const photo=dialog.querySelector('img'),view=dialog.querySelector('#photoView');
  const zoom=dialog.querySelector('#zoomShot');
  const all=dialog.querySelector('#allShots'),grid=dialog.querySelector('#contactSheet');
  const sheet=document.getElementById('contactImage');
  grid.style.setProperty('--album','url("data:image/jpeg;base64,'+sheet.textContent+'")');
  sheet.remove();
  let index=0;
  for(const [i,shot] of shots.entries()){
    const card=document.createElement('button');
    card.dataset.shot=shot.id;
    card.innerHTML='<span></span><b></b><em></em>';
    card.firstChild.style.backgroundPosition=(i%6)*20+'% '+Math.floor(i/6)*100/3+'%';
    card.querySelector('b').textContent=shot.id;
    card.querySelector('em').textContent=names[shot.id];
    card.onclick=()=>{show(i);all.focus()};
    grid.append(card);
  }
  function overview(open){
    all.setAttribute('aria-expanded',String(open));
    grid.hidden=!open;
    view.hidden=open;
    dialog.querySelector('footer').hidden=open;
    for(const control of [zoom,dialog.querySelector('#saveShot')])control.disabled=open;
    if(open){
      const selected=grid.children[index];
      selected.scrollIntoView({block:'nearest'});
      selected.focus({preventScroll:true});
    }
  }
  all.onclick=()=>overview(grid.hidden);
  function magnify(enabled,x=.5,y=.5){
    view.classList.toggle('actual',enabled);
    zoom.setAttribute('aria-pressed',String(enabled));
    const label=enabled?'适应窗口':'查看原尺寸';
    zoom.title=label;
    zoom.setAttribute('aria-label',label);
    if(enabled){
      view.scrollTo(x*photo.naturalWidth-view.clientWidth/2,y*photo.naturalHeight-view.clientHeight/2);
    }
  }
  zoom.onclick=()=>magnify(!view.classList.contains('actual'));
  let start;
  photo.onpointerdown=e=>{
    if(e.button!==0)return;
    start={x:e.clientX,y:e.clientY,left:view.scrollLeft,top:view.scrollTop,drag:false};
    photo.setPointerCapture(e.pointerId);
  };
  photo.onpointermove=e=>{
    if(!start||!view.classList.contains('actual'))return;
    const dx=e.clientX-start.x,dy=e.clientY-start.y;
    if(Math.hypot(dx,dy)>4)start.drag=true;
    if(start.drag)view.scrollTo(start.left-dx,start.top-dy);
  };
  photo.onpointerup=e=>{
    if(start&&!start.drag){
      const r=photo.getBoundingClientRect();
      magnify(!view.classList.contains('actual'),(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height);
    }
    start=null;
  };
  photo.onpointercancel=()=>start=null;
  dialog.querySelector('#saveShot').onclick=()=>{
    const a=document.createElement('a');
    a.download='Silverville-'+shots[index].id+'.jpg';a.href=photo.src;a.click();
  };
  function show(i){
    start=null;
    index=(i+shots.length)%shots.length;
    const shot=shots[index];
    overview(false);
    for(const card of grid.children)card.setAttribute('aria-current',String(card.dataset.shot===shot.id));
    magnify(false);
    dialog.querySelector('#shotNumber').textContent=(index+1)+' / '+shots.length;
    photo.src='data:image/jpeg;base64,'+shot.image;
    photo.alt=shot.title;
    dialog.querySelector('strong').textContent=names[shot.id];
    dialog.querySelector('small').textContent=shot.id+'　'+shot.lens+' mm　Cycles';
  }
  document.getElementById('film').onclick=()=>{
    rig.unlock();show(index);dialog.showModal();
  };
  dialog.querySelector('#closeShots').onclick=()=>dialog.close();
  prev.onclick=()=>show(index-1);
  next.onclick=()=>show(index+1);
  dialog.onkeydown=e=>{
    if(!grid.hidden){
      if(e.key==='Escape'){e.preventDefault();overview(false);all.focus()}
      if(e.key.startsWith('Arrow')){
        const step=getComputedStyle(grid).gridTemplateColumns.split(' ').length;
        const offset={ArrowLeft:-1,ArrowRight:1,ArrowUp:-step,ArrowDown:step}[e.key];
        const i=Array.from(grid.children).indexOf(document.activeElement);
        if(offset!==undefined){
          e.preventDefault();
          grid.children[(i+offset+shots.length)%shots.length].focus();
        }
      }
      return;
    }
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
      e.preventDefault();
      (e.key==='ArrowLeft'?prev:next).click();
    }
  };
  go.onclick=()=>{
    dialog.close();
    document.getElementById('tips').style.opacity=0;
    light(1);
    rig.photo({...shots[index],title:names[shots[index].id]});
    document.getElementById('scene').focus({preventScroll:true});
  };
  return dialog;
}
