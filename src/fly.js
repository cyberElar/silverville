import * as T from 'three';
const codes=['KeyW','KeyA','KeyS','KeyD','ShiftLeft','ShiftRight','Space'];
const clamp=T.MathUtils.clamp;
export function travel(pos,keys,yaw,dt){
  const forward=Number(keys.has('KeyW'))-Number(keys.has('KeyS'));
  const right=Number(keys.has('KeyD'))-Number(keys.has('KeyA'));
  const up=Number(keys.has('Space'))-Number(keys.has('ShiftLeft')||keys.has('ShiftRight'));
  const len=Math.hypot(forward,right,up);
  if(!len)return false;
  const step=dt*clamp(43+pos.y*.8,43,395)/len;
  pos.x+=step*(right*Math.cos(yaw)-forward*Math.sin(yaw));
  pos.z-=step*(right*Math.sin(yaw)+forward*Math.cos(yaw));
  pos.y=clamp(pos.y+step*up,1.7,1900);
  return true;
}
export function freeLook(canvas,ortho,controls,callbacks){
  const eye=new T.PerspectiveCamera(41,1,.24,7500),keys=new Set();
  let active=false,grab=null,yaw=0,pitch=0,lastTick=0;
  function turn(){
    eye.rotation.set(pitch,yaw,0,'YXZ');eye.updateMatrixWorld();
    callbacks.redraw();
  }
  function stop(){keys.clear();grab=null}
  function leave(){stop();active=false;controls.enabled=true;callbacks.redraw()}
  function resize(){
    eye.aspect=canvas.clientWidth/canvas.clientHeight;
    eye.updateProjectionMatrix();callbacks.redraw();
  }
  function start(street=false){
    callbacks.enter();active=true;controls.enabled=false;resize();
    if(street){
      const [x,h,z,tx,th,tz,fov]=({
        1:[11,10,162,-51,30,-35,48],
        2:[98,52,-141,-111,61,-350,35],
        3:[112,131,471,-71,58,-183,35],
        4:[-85,9,130,-153,43,-27,48]
      })[street]||[11,10,162,-51,30,-35,48];
      eye.fov=Math.min(82,fov*Math.max(.92,1.76/eye.aspect));
      eye.position.set(x,h,z);
      yaw=Math.atan2(x-tx,z-tz);pitch=Math.atan2(th-h,Math.hypot(x-tx,z-tz));
    }else{
      eye.fov=41;
      const distance=canvas.clientHeight/(2*ortho.zoom*Math.tan(eye.fov*Math.PI/360));
      eye.position.copy(ortho.position).sub(controls.target).setLength(distance).add(controls.target);
      eye.position.y=clamp(eye.position.y,1.7,1900);
      yaw=controls.getAzimuthalAngle();pitch=controls.getPolarAngle()-Math.PI/2;
    }
    eye.updateProjectionMatrix();turn();lastTick=performance.now();
  }
  function frame(now){
    if(!active)return false;
    const delta=clamp((now-lastTick)/1000,0,.09);lastTick=now;
    if(travel(eye.position,keys,yaw,delta)){eye.updateMatrixWorld();callbacks.redraw();return true}
    return false;
  }
  function zoom(s){
    eye.fov=clamp(eye.fov/s,15,85);eye.updateProjectionMatrix();callbacks.redraw();
  }
  window.addEventListener('keydown',e=>{
    if(!codes.includes(e.code)||e.metaKey||e.ctrlKey||e.altKey||e.isComposing||callbacks.blocked())return;
    if(e.target.closest?.('input,textarea,select,[contenteditable=true]'))return;
    e.preventDefault();if(keys.has(e.code)||e.repeat)return;
    if(!active)start();
    frame(performance.now());keys.add(e.code)
  });
  window.addEventListener('keyup',e=>{
    if(!keys.has(e.code))return;
    frame(performance.now());keys.delete(e.code);
  });
  window.addEventListener('blur',stop);
  document.addEventListener('visibilitychange',stop);
  canvas.addEventListener('pointerdown',e=>{
    if(!active||!e.isPrimary)return;
    grab={x:e.clientX,y:e.clientY,id:e.pointerId};canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove',e=>{
    if(!active||grab?.id!==e.pointerId)return;
    const sensitivity=.0036*eye.fov/55;
    yaw-=(e.clientX-grab.x)*sensitivity;
    pitch=clamp(pitch-(e.clientY-grab.y)*sensitivity,-1.569,1.547);
    grab.x=e.clientX;grab.y=e.clientY;turn();
  });
  canvas.addEventListener('pointerup',()=>grab=null);
  canvas.addEventListener('pointercancel',()=>grab=null);
  canvas.addEventListener('wheel',e=>{
    if(!active)return;
    e.preventDefault();zoom(Math.exp(-clamp(e.deltaY,-160,160)*.0015));
  },{passive:false});
  return {start,leave,frame,zoom,resize,stop,eye,get active(){return active},get yaw(){return yaw},
    north(){yaw=0;turn()}};
}

