import {icon} from '../icons.js';
const $=id=>document.getElementById(id);

// Positions are in Live's east / north / up metre grid. A03's view follows
// its actual facade rather than a hand-placed marker next to the building.
export function riverfront({model,rig,light,refresh,story,openWalk,canOpen}){
  const a=model.lots[model.study.homes.find(h=>h.id==='A03').index];
  const balcony=[a.x+10.45*Math.sin(a.a),a.y-10.45*Math.cos(a.a),20.55];
  const e=model.riverfront.nuclear;
  const landmark=model.lots.find(l=>l.waterfrontId==='O01');
  const officeShot=landmark?
    ['滨河办公',[landmark.x-Math.sign(landmark.x)*242,landmark.y-238,190],
      [landmark.x,landmark.y,56],27]:
    ['外围办公',[-210,-115,145],[-480,81,55],27];
  const shots=[
    ['两岸住宅',[-115,-308,232],[-12,28,3],23],
    ['A03 望河',balcony,[-24,-18,3],24],
    officeShot,
    ['上游农田',[-573,290,152],[-661,427,0],26],
    ['北双层桥',[32,8,18],[59,111,15],22],
    ['南双层桥',[-106,-419,19],[-79,-317,5],24],
    ['下游核电',[e.x-100,e.y+80,91],[e.x-37,e.y,4],25],
    ['北桥立交',[75,-7,204],[148,157,1],23],
    ['南桥立交',[-119,-590,276],[-76,-313,0],21.3],
    ['铁路隔音',[287,191,43],[221,245,15],34]
  ];
  const title=icon('map',16)+'<span>规划对照</span>';
  $('detailNav').insertAdjacentHTML('beforeend',
    '<button id="riverCompare" title="布局对照 (V)">'+title+'<kbd>V</kbd></button>');
  $('mapTools').insertAdjacentHTML('afterbegin',
    '<button id="riverPlan" title="布局对照 (V)">'+title+'</button>');
  $('instructions').querySelector('dl').insertAdjacentHTML('beforeend',
    '<dt>规划对照与实景机位</dt><dd>V</dd><dt>桥梁与隔音图解</dt><dd>J</dd>');
  document.body.insertAdjacentHTML('beforeend',`
    <dialog id="riverDialog" aria-label="规划对照与实景机位">
      <div id="riverActions">
        <button id="riverBack">← <span>返回三维城市</span></button>
        <div><span>实景机位</span>${shots.map(([title],i)=>'<button data-river-view="'+i+'">'+title+'</button>').join('')}</div>
      </div>
      <iframe title="住宅与办公调整前后"></iframe>
    </dialog>`);
  const panel=$('riverDialog'),frame=panel.querySelector('iframe');
  function show(){
    if(panel.open||!canOpen()||document.querySelector('dialog[open]'))return;
    rig.unlock();rig.stop();
    $('options').hidden=true;
    panel.showModal();
    if(!frame.hasAttribute('srcdoc'))frame.srcdoc=JSON.parse($('riverfrontData').textContent);
  }
  $('riverCompare').onclick=$('riverPlan').onclick=show;
  $('riverBack').onclick=()=>panel.close();
  function shortcut(e){
    if(e.key==='Escape'&&e.currentTarget===frame.contentDocument&&!frame.contentDocument.querySelector('dialog[open]')){
      e.preventDefault();panel.close();return;
    }
    if(e.code!=='KeyV'||e.repeat||e.isComposing||e.altKey||e.ctrlKey||e.metaKey||
        e.target.matches?.('input,textarea,select,[contenteditable]'))return;
    if(panel.open){
      if(!frame.contentDocument.querySelector('dialog[open]'))panel.close();
    }else show();
  }
  document.addEventListener('keydown',shortcut);
  frame.onload=()=>frame.contentDocument?.addEventListener('keydown',shortcut,true);
  panel.onclose=refresh;
  for(const btn of panel.querySelectorAll('[data-river-view]')){
    btn.onclick=()=>{
      const [title,[x,y,z],[tx,ty,tz],lens]=shots[Number(btn.dataset.riverView)];
      panel.close();openWalk();
      rig.photo({title,x,y,z,lens,yaw:Math.atan2(x-tx,ty-y),pitch:Math.atan2(tz-z,Math.hypot(tx-x,ty-y))});
      light(0);
      story.select(Number(btn.dataset.riverView));
      $('tips').style.opacity=0;
      $('scene').focus({preventScroll:true});refresh();
    };
  }
  return panel;
}
