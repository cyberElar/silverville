import * as T from 'three';
import {movement} from './firstperson.js';
const clamp=T.MathUtils.clamp;
const position=(x,y,z)=>new T.Vector3(x,z,-y);
const point=(p,along,left,height)=>position(p.x+Math.cos(p.a)*along-Math.sin(p.a)*left,
  p.y+Math.sin(p.a)*along+Math.cos(p.a)*left,p.z+height);
const clipNames=['银溪平原','河心公园','6A 路公交','银溪线列车','西汊小艇','城市总图'];
export function cameraRig(camera,canvas,model,ui,data={}){
  let mode=0,follow=-1,anchor=null,lastPinch=0,sensitivity=1,locked=false;
  let localLook=false,awaiting=false,borderX=0,borderY=0;
  const fingers=new Map();
  let yaw=0,pitch=-.1,fov=46;
  const mover=movement(data,camera.position,walking=>{
    ui.onwalk?.(walking);
    if(walking){
      pitch=clamp(pitch,-.12,.22);
      camera.rotation.set(pitch,yaw,0,'YXZ');
      frame(70);
    }
    ui.redraw()
  });
  const orbit={target:new T.Vector3(),radius:0,yaw:0,pitch:0};
  function frame(width=43){
    fov=clamp(width*Math.min(2.1,1.78/camera.aspect)**.44,20,84);
    camera.fov=fov;camera.updateProjectionMatrix();
  }
  function aim(eye,focus){
    camera.position.copy(eye);
    camera.lookAt(focus);
    const rot=new T.Euler().setFromQuaternion(camera.quaternion,'YXZ');
    pitch=rot.x;yaw=rot.y;
    orbit.target.copy(focus);
    orbit.radius=eye.distanceTo(focus);orbit.yaw=yaw;orbit.pitch=pitch;
  }
  function view(n,t){
    unlock();stop();if(mover.foot)mover.walk(false);mode=n;
    if(n===0){frame(47);aim(position(115,-311,105),position(-45,92,31))}
    if(n===1){frame(51);aim(position(-59,-148,10),position(-23,23,12))}
    if(n===2){frame(51);follow=model.actors.findIndex((a,i)=>a.kind==='bus'&&Math.abs((model.pose(i,20)?.x??-500)-22)<6)}
    if(n===3){frame(46);follow=model.actors.findIndex((a,i)=>a.asset==='railLead'&&Math.abs((model.pose(i,18)?.x??-500)-97)<47)}
    if(n===4){frame(57);follow=model.actors.findIndex(a=>a.asset==='skiff')}
    if(n===5){frame(44);aim(position(-14,31,1160),position(-14,31.1,0))}
    // Camera jumps are instantaneous to avoid flying through towers or the ground.
    if(mode===2||mode===3||mode===4)frameChase(t);
    ui.onmode(n,clipNames[n]);ui.redraw()
  }
  function frameChase(time){
    let p=model.pose(follow,time);
    const kind=['','','bus','railLead','skiff'][mode];
    if(!p||Math.abs(p.x)>760||Math.abs(p.y)>730){
      const center=mode===3?[50,247]:mode===2?[40,110]:[-32,-20];
      let score=Infinity,index=-1;
      for(let i=0;i<model.actors.length;i++){
        if(model.actors[i].asset!==kind)continue;
        const t=model.pose(i,time);if(!t)continue;
        const d=Math.hypot(t.x-center[0],t.y-center[1]);
        if(d<score){index=i;score=d}
      }
      if(index<0){view(0,time);return}
      follow=index;p=model.pose(follow,time);
    }
    if(mode===2){
      // The bus travels in its lane; keep the lens just above street furniture.
      const look=model.pose(follow,time+.095)||p;
      const drone=p.x> -18&&p.x<132&&Math.abs(p.y-110)<32;
      const fraction=drone?Math.min(1,(p.x+18)/29,(132-p.x)/29):0;
      const pt=point(p,-17,-.75-fraction*11,7.6+fraction*3.5);
      aim(pt,point(look,8.1,0,2.9));
    }else if(mode===3){
      const look=model.pose(follow,time+.15)||p;
      if(p.x>-75&&p.x<210&&Math.abs(p.y-247)<11){
        const shift=Math.min(1,(p.x+75)/38,(210-p.x)/38);
        aim(position(p.x-27* Math.cos(p.a)+18*shift,247-61*shift,32+5*shift),point(look,-10,0,4));
      }else aim(point(p,-27,0,15.5),point(look,-10,0,4))
    }else{
      const look=model.pose(follow,time+1.2)||p;
      // Rise over decks rather than moving the lens through them.
      aim(point(p,-22,3.7,11.6),point(look,8,0,2.65))
    }
  }
  function zoom(scale){
    fov=clamp(fov*scale,14,96);camera.fov=fov;camera.updateProjectionMatrix();ui.redraw();
  }
  function release(){
    if(mode<0)return;
    mode=-1;ui.onmode(-1,'自由漫游');
  }
  function active(){return mode}
  function go(key,repeat=false,stamp=performance.now()){
    const accepted=mover.press(key,repeat,stamp);
    if(accepted&&!key.startsWith('Control'))release();
    return accepted
  }
  function look(dx,dy){
    if(!Number.isFinite(dx+dy)||!(dx||dy))return;
    release();
    const factor=.00218*sensitivity*clamp(fov/60,.27,1.2);
    yaw-=dx*factor;pitch=clamp(pitch-dy*factor,-Math.PI/2+.003,Math.PI/2-.003);
    camera.rotation.set(pitch,yaw,0,'YXZ');ui.redraw()
  }
  function unlock(){
    awaiting=false;stop();
    if(localLook){localLook=false;ui.onlock?.(false,false)}
    if(document.pointerLockElement===canvas)document.exitPointerLock?.()
  }
  function fallback(){
    if(!awaiting||locked)return;
    awaiting=false;localLook=true;stop();release();ui.onlock?.(true,false);ui.denied?.();ui.redraw()
  }
  function lock(){
    if(locked||awaiting||localLook)return;
    awaiting=true;
    canvas.focus({preventScroll:true});
    if(!canvas.requestPointerLock){fallback();return}
    try{canvas.requestPointerLock()?.catch(fallback)}
    catch(e){fallback()}
  }
  function switchMode(home=false){
    const enter=home||!mover.foot;
    stop();release();
    if(home){yaw=.12;pitch=.015}
    mover.walk(enter,home);
    if(enter&&Math.abs(pitch)>.3){pitch=.018;camera.rotation.set(pitch,yaw,0,'YXZ')}
  }
  document.addEventListener('pointerlockchange',()=>{
    locked=document.pointerLockElement===canvas;
    localLook=false;awaiting=false;stop();ui.onlock?.(locked,locked);
    if(locked){release();canvas.focus({preventScroll:true})}
    ui.redraw()
  });
  document.addEventListener('mousemove',e=>{if(locked)look(e.movementX,e.movementY)});
  document.addEventListener('pointerlockerror',fallback);
  canvas.addEventListener('mousemove',e=>{
    if(!localLook)return;
    look(e.movementX,e.movementY);
    const edge=(p,L)=>Math.sign(p-L*.5)*clamp((18-Math.min(p,L-p))/16,0,1);
    borderX=edge(e.clientX,canvas.clientWidth);
    borderY=edge(e.clientY,canvas.clientHeight);
  });
  canvas.addEventListener('mouseleave',()=>{borderX=borderY=0});
  function scroll(e){e.preventDefault();zoom(Math.exp(clamp(e.deltaY,-125,125)*.00165))}
  canvas.addEventListener('wheel',scroll,{passive:false});
  canvas.addEventListener('contextmenu',e=>e.preventDefault());
  canvas.addEventListener('pointerdown',e=>{
    if(locked||localLook)return;
    canvas.focus({preventScroll:true});canvas.setPointerCapture(e.pointerId);
    fingers.set(e.pointerId,[e.clientX,e.clientY]);
    if(fingers.size===2)lastPinch=0;
    anchor={x:e.clientX,y:e.clientY,x0:e.clientX,y0:e.clientY,pan:!mover.foot&&e.button===2,spin:mode===0||mode===5,canLock:e.pointerType==='mouse'&&e.button===0};
  });
  canvas.addEventListener('pointermove',e=>{
    if(locked||localLook||!fingers.has(e.pointerId)||!anchor)return;
    if(Math.hypot(e.clientX-anchor.x0,e.clientY-anchor.y0)>4)anchor.canLock=false;
    fingers.set(e.pointerId,[e.clientX,e.clientY]);
    const dx=e.clientX-anchor.x,dy=e.clientY-anchor.y;
    anchor.x=e.clientX;anchor.y=e.clientY;
    if(fingers.size===2){
      const [a,b]=fingers.values(),d=Math.hypot(a[0]-b[0],a[1]-b[1]);
      if(lastPinch>0&&d>5)zoom(lastPinch/d);lastPinch=d;return;
    }
    if(!dx&&!dy)return;
    if(anchor.pan){
      release();
      const s=Math.max(5,camera.position.y)*.0014;
      camera.position.x-=s*(dx*Math.cos(yaw)+dy*Math.sin(yaw));
      camera.position.z+=s*(dx*Math.sin(yaw)-dy*Math.cos(yaw));
    }else if(anchor.spin){
      orbit.yaw-=dx*.005;
      orbit.pitch=clamp(orbit.pitch-dy*.004,-1.569,-.074);
      const rel=new T.Vector3().setFromSphericalCoords(orbit.radius,Math.PI/2+orbit.pitch,orbit.yaw);
      if(mode===5)release();
      aim(rel.add(orbit.target),orbit.target);
    }else{
      look(dx*1.45,dy*1.45)
    }
    ui.redraw();
  });
  function up(e){
    const capture=anchor?.canLock&&e.type==='pointerup'&&fingers.size===1&&fingers.has(e.pointerId);
    fingers.delete(e.pointerId);anchor=null;
    if(capture)lock();
  }
  function stop(){mover.reset();fingers.clear();anchor=null;borderX=borderY=0}
  canvas.addEventListener('pointerup',up);canvas.addEventListener('pointercancel',up);
  window.addEventListener('blur',unlock);document.addEventListener('visibilitychange',unlock);
  window.addEventListener('keyup',e=>mover.up(e.code));
  function update(t,dt){
    if(localLook&&(borderX||borderY))look(borderX*dt*910,borderY*dt*610);
    if(mode>=2&&mode<=4)frameChase(t);
    const changed=mover.step(yaw,dt);
    if(mode!==5){
      camera.position.x=clamp(camera.position.x,-1250,1250);
      camera.position.z=clamp(camera.position.z,-1230,1230);
      // Street photography includes low viewpoints such as a seated observer.
      // Walking still controls the eye height, even after visiting a photo.
      camera.position.y=clamp(camera.position.y,mover.foot?1.2:.42,1420)
    }
    camera.updateMatrixWorld();
    return changed
  }
  function inspect(x,y,name,range){
    unlock();stop();if(mover.foot)mover.walk(false);mode=-1;frame(48);
    aim(position(x+range*.19,y-range*.36,range),position(x,y,8));
    ui.onmode(-1,name);ui.redraw()
  }
  function visit(x,y,name,heading=0){
    unlock();stop();release();
    camera.position.set(x,3,-y);
    yaw=heading;pitch=.03;
    mover.walk(true);
    ui.onmode(-1,name);ui.redraw();
  }
  function photo(shot){
    unlock();stop();release();
    if(mover.foot)mover.walk(false);
    camera.position.set(shot.x,shot.z,-shot.y);
    yaw=shot.yaw;
    pitch=shot.pitch;
    frame(2*Math.atan(20.25/(2*shot.lens))*180/Math.PI);
    camera.rotation.set(pitch,yaw,0,'YXZ');
    ui.onmode(-1,shot.title);ui.redraw();
  }
  return {view,active,update,stop,go,zoom,inspect,visit,photo,lock,unlock,switchMode,look,
    setSensitivity(v){sensitivity=clamp(v,.2,2.5)},
    get locked(){return locked||localLook},get walking(){return mover.foot},get yaw(){return yaw},get pitch(){return pitch},get tracking(){return follow}};
}
