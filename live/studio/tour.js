import {icon} from '../icons.js';

const $=id=>document.getElementById(id);

// This is a live camera list. The photo gallery and the animated shots stay
// independently accessible. None of these actions reset simulation time.
export function detailTour(details,spots,rig,light,changed,canTour,resetFocus){
  $('hud').insertAdjacentHTML('beforeend',`
    <nav class="glass" id="detailNav" aria-label="建筑特写">
      <button id="detailStart" title="下一处特写 (K)">${icon('fit',16)}<span>精修巡览</span><kbd>K</kbd></button>
      <div id="detailShots" hidden>
        <button id="prevDetail" title="上一处特写 (Shift + K)" aria-label="上一处特写">${icon('arrow',15)}</button>
        <label><b id="detailNumber"></b><select id="detailList" aria-label="选择特写"></select></label>
        <button id="nextDetail" title="下一处特写 (K)" aria-label="下一处特写">${icon('arrow',15)}</button>
      </div>
      <button id="detailToggle" aria-pressed="true" title="切换精修层 (U)">${icon('blocks',16)}<span>精修</span><kbd>U</kbd></button>
    </nav>`);
  $('options').querySelector('label').insertAdjacentHTML('beforebegin',
    '<label for="showDetails"><span>建筑与场景精修</span><kbd>U</kbd><input id="showDetails" type="checkbox" checked></label>');
  $('instructions').querySelector('dl').insertAdjacentHTML('beforeend',
    '<dt>建筑与场景精修</dt><dd>U</dd><dt>下一处特写</dt><dd>K</dd><dt>上一处特写</dt><dd>Shift + K</dd>');
  const list=$('detailList');
  spots.forEach((shot,i)=>list.add(new Option(shot.title,String(i))));
  let current=-1;
  function toggle(){
    details.setEnabled(!details.enabled);
    $('showDetails').checked=details.enabled;
    $('detailToggle').setAttribute('aria-pressed',String(details.enabled));
    $('detailToggle').querySelector('span').textContent=details.enabled?'精修':'原景';
    changed();
  }
  function visit(i){
    current=(i+spots.length)%spots.length;
    const shot=spots[current];
    resetFocus();
    $('tips').style.opacity=0;
    $('options').hidden=true;
    $('detailStart').hidden=true;
    $('detailShots').hidden=false;
    $('detailNumber').textContent=shot.id;
    list.selectedIndex=current;
    rig.photo(shot);
    light(0);
    $('scene').focus({preventScroll:true});
    changed();
  }
  function step(by){visit(current<0?(by>0?0:-1):current+by)}
  $('detailToggle').onclick=$('showDetails').onchange=toggle;
  $('detailStart').onclick=$('nextDetail').onclick=()=>step(1);
  $('prevDetail').onclick=()=>step(-1);
  list.onchange=()=>visit(list.selectedIndex);
  document.addEventListener('keydown',e=>{
    if(!['KeyK','KeyU'].includes(e.code)||e.ctrlKey||e.altKey||e.metaKey||e.repeat||e.isComposing||
        e.target.matches?.('input,textarea,select,[contenteditable="true"]')||document.querySelector('dialog[open]'))return;
    if(e.code==='KeyK'&&!canTour())return;
    e.preventDefault();
    if(e.code==='KeyU')toggle();else step(e.shiftKey?-1:1);
  });
  function leave(){
    current=-1;
    $('detailStart').hidden=false;
    $('detailShots').hidden=true;
  }
  for(const node of document.querySelectorAll('[data-go],#onFoot,#visitShot,#mapButton'))
    node.addEventListener('click',leave);
  return {leave};
}
