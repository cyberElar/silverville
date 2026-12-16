import {projection} from './scene.js';
import {saveFile} from './catalog.js';
import stops from './tour.json';

const byId=id=>document.getElementById(id);
export function mountTour({data,view,canvas,navigation,render,clear,switchView,openCapacity,isEnglish}) {
  const button=byId('tour'), stage=byId('stage'), side=document.querySelector('main > aside');
  for(const [id,file,ext] of [['downloadGuide','Demo','pdf'],['downloadSchool','School','zip']]){
    byId(id).addEventListener('click',()=>saveFile('Silverville-'+file+'.'+ext,
      Uint8Array.from(atob(byId('download'+file+'Data').textContent),s=>s.charCodeAt(0)),
      ext==='pdf'?'application/pdf':'application/zip'));
  }
  const all=new Map([...data.blocks,...data.zones,...data.bridges,...data.ecology.water].map(p=>[p.id,p]));
  const panel=document.createElement('section'), notes=document.createElement('div');
  panel.id='tourPanel';panel.hidden=true;side.append(panel);
  notes.id='tourNotes';notes.hidden=true;notes.setAttribute('aria-hidden','true');stage.append(notes);
  let index=0,running=false,raf=0,before,last='';
  const t=pair=>pair[isEnglish()?1:0];
  const press=(id,v)=>byId(id).setAttribute('aria-pressed',String(v));
  function setLayers(bus,grid,labels){
    Object.assign(view,{bus,grid,labels});
    press('bus',bus);press('grid',grid);press('labels',labels);
  }
  function pins(){
    if(!running)return;
    const w=canvas.clientWidth,h=canvas.clientHeight;
    const mark=[w,h,view.x,view.y,view.zoom,view.tilt,view.yaw,index].join('/');
    if(last!==mark && w>0&&h>0){
      last=mark;
      const p=projection(view,w,h),placed=[];
      for(const node of notes.children){
        const b=all.get(node.dataset.place);
        const [x,y]=p.project(b.x,b.y,b.h||0);
        const cx=Math.round(x),cy=Math.round(y);
        node.hidden=false;
        const tag=node.querySelector('span'),tw=tag.offsetWidth,th=tag.offsetHeight;
        const offsets=[[0,-34],[0,34],[tw/2+16,-15],[-tw/2-16,-15],[0,-56],[0,56],[tw/2+10,29],[-tw/2-10,29]];
        let ok=false;
        if(x>=0&&x<=w&&y>=0&&y<=h)for(const [dx,dy]of offsets){
          const left=Math.max(5,Math.min(w-5-tw,cx+dx-tw/2));
          const top=cy+dy-th/2;
          if(top<4||top+th>h-4||left+tw>w-58&&top<70)continue;
          if(placed.some(b=>left<b.r+5&&left+tw>b.x-5&&top<b.b+5&&top+th>b.y-5))continue;
          placed.push({x:left,y:top,r:left+tw,b:top+th});
          node.style.transform='translate('+cx+'px,'+cy+'px)';
          tag.style.transform='translate('+(left-cx)+'px,'+(top-cy)+'px)';
          const line=node.querySelector('i'),a=left+tw/2-cx;
          line.style.width=Math.hypot(a,dy)+'px';
          line.style.transform='rotate('+Math.atan2(dy,a)+'rad)';
          ok=true;break;
        }
        node.hidden=!ok;
      }
    }
    raf=requestAnimationFrame(pins);
  }
  function frame(){
    const s=stops[index];
    const [x,y,width,depth,yaw,tilt]=s.camera;
    Object.assign(view,{x,y,yaw,tilt,zoom:1});
    const p=projection(view,canvas.clientWidth,canvas.clientHeight);
    const w=Math.abs(Math.cos(yaw))*width+Math.abs(Math.sin(yaw))*depth;
    const d=Math.abs(Math.sin(yaw))*width+Math.abs(Math.cos(yaw))*depth;
    view.zoom=Math.min(16,Math.max(.7,Math.min((p.width-44)/w,(p.height-68)/(d*p.v+42*p.r))/p.k));
    setLayers(!!s.bus,!!s.grid,false);
    last='';render();
  }
  function panelText(){
    const s=stops[index];
    panel.innerHTML='<div class="tour-top"><b>'+t(['课堂讲解','Classroom tour'])+'</b><button data-step="exit">'+t(['退出','Exit'])+' <small>Esc</small></button></div>'+
      '<div class="tour-buttons"><button data-step="prev" '+(index===0?'disabled':'')+'>'+t(['上一站','Back'])+' <small>P</small></button><strong>'+(index+1)+' / '+stops.length+'</strong><button data-step="next">'+(index===stops.length-1?t(['回起点','Restart']):t(['下一站','Next']))+' <small>N</small></button></div>'+
      '<select id="tourStop" aria-label="'+t(['选择讲解位置','Choose stop'])+'">'+stops.map((q,i)=>'<option value="'+i+'" '+(index===i?'selected':'')+'>'+(i+1)+'. '+t(q.title)+'</option>').join('')+'</select>'+
      '<div aria-live="polite"><h2>'+t(s.title)+'</h2><strong>'+t(s.key)+'</strong><p>'+t(s.body)+'</p></div>'+
      '<div class="tour-ask"><b>'+t(['请老师确认','Ask our teacher'])+'</b><p>'+t(s.ask)+'</p></div>'+
      '<button class="tour-data" data-step="evidence">'+t(s.link)+'</button>'+
      '<button data-step="reset">'+t(['恢复本站视角','Recenter this stop'])+'</button>';
    panel.scrollTop=0;
    notes.innerHTML=s.pins.map(([id,zh,en])=>'<div data-place="'+id+'"><i></i><span><b>'+id+'</b> '+t([zh,en])+'</span></div>').join('');
    last='';
  }
  function move(k){
    clear();
    index=(k+stops.length)%stops.length;
    panelText();frame();
  }
  function enter(){
    if(running)return;
    before={...view};
    running=true;document.body.classList.add('sv-touring');press('tour',true);
    panel.hidden=notes.hidden=false;move(0);pins();
  }
  function exit(){
    if(!running)return;
    running=false;cancelAnimationFrame(raf);
    panel.hidden=notes.hidden=true;
    document.body.classList.remove('sv-touring');press('tour',false);
    clear();Object.assign(view,before);
    setLayers(before.bus,before.grid,before.labels);
    if(!before.finish&&byId('finish').getAttribute('aria-pressed')==='true')switchView(false);
    else if(before.finish)switchView(true);
    render();button.focus({preventScroll:true});
  }
  button.onclick=()=>running?exit():enter();
  panel.onchange=e=>{if(e.target.id==='tourStop')move(Number(e.target.value))};
  panel.onclick=e=>{
    const action=e.target.closest('button')?.dataset.step;
    if(action==='exit')exit();
    else if(action==='prev')move(index-1);
    else if(action==='next')move(index+1);
    else if(action==='reset')move(index);
    else if(action==='evidence'){
      const s=stops[index];openCapacity(s.page,s.home,s.dest);
    }
  };
  document.addEventListener('silverville:language',()=>{if(running)panelText()});
  window.addEventListener('keydown',e=>{
    if(e.isComposing||e.ctrlKey||e.altKey||e.metaKey||document.querySelector('dialog[open]')||e.target.matches?.('input,textarea,[contenteditable="true"]'))return;
    const key=e.key.toLowerCase();
    if(key==='t')button.click();
    else if(running){
      if(key==='n')move(index+1);
      else if(key==='p')move(Math.max(0,index-1));
      else if(key==='escape')exit();
      else if(key==='/'){exit();byId('search').focus();byId('search').select()}
      else return;
    }else return;
    e.preventDefault();e.stopImmediatePropagation();
  },true);
  new ResizeObserver(()=>{if(running)frame()}).observe(canvas);
  if(['#tour','#en-tour'].includes(location.hash))enter();
}
