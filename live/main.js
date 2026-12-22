import * as T from 'three';
import {unpack,readModels,simulation} from './webmotion.js';
import {renderSystem} from './graphics.js';
import {cameraRig} from './cameras.js';
import {mapLayer} from './minimap.js';
import {soundscape} from './sound.js';
import {icon} from './icons.js';
import {atlas} from './guide.js';
import {studio} from './studio/studio.js';
import {assignBuildingUses} from './studio/uses.js';
import {readDetails} from './studio/detail.js';
import {loadSurfaces} from './studio/surfaces.js';

const $=id=>document.getElementById(id), on=(id,callback)=>$(id).addEventListener('click',callback);
const canvas=$('scene'),progress=document.querySelector('progress');
const forAll=(selector,fn)=>document.querySelectorAll(selector).forEach(fn);
const paint=async(value,label)=>{
  progress.value=value;$('loadingText').textContent=label;
  await new Promise(r=>requestAnimationFrame(r))
};
forAll('[data-icon]',b=>b.insertAdjacentHTML('afterbegin',icon(b.dataset.icon)));
let expired;
function toast(message){
  $('notice').textContent=message;$('notice').hidden=false;
  clearTimeout(expired);expired=setTimeout(()=>$('notice').hidden=true,2300)
}
async function run(){
  const benchmark=location.hash==='#compare';
  const results=[];
  async function frameRate(name,drawFrame){
    let frames=0,start;
    await new Promise(resolve=>{
      function test(now){
        if(start===undefined){start=now}
        else frames++;
        if(now-start>=5000){results.push(name+' '+(1000*frames/(now-start)).toFixed(1)+' FPS');resolve();return}
        if(drawFrame)drawFrame(now-start);
        requestAnimationFrame(test)
      }
      requestAnimationFrame(test)
    })
  }
  if(benchmark)await frameRate('浏览器空载');
  await paint(11,'加载建筑和水系…');
  const [geometry,json,surfaces,faceData,detailData]=await Promise.all([unpack('meshData'),unpack('routes'),loadSurfaces(),
    $('useData')?unpack('useData'):null,$('detailData')?unpack('detailData'):null]);
  const model=JSON.parse(new TextDecoder().decode(json));
  await paint(34,'沿河岸铺设街道…');
  const objects=readModels(geometry);
  const table=$('surveyData')?JSON.parse($('surveyData').textContent):null;
  if(faceData&&surfaces&&table)surfaces.uses=assignBuildingUses(objects,model,table,JSON.parse(new TextDecoder().decode(faceData)).batches);
  if(detailData&&surfaces)surfaces.details=readDetails(detailData);
  const {scene,camera,renderer,materials,setTime,setSun,setFog,quality,resize,draw,setUses,details}=renderSystem(canvas,objects,model,surfaces);
  await paint(66,'放置车辆、列车和行人…');
  const sim=simulation(scene,objects.filter(q=>q.kind===1),model.motion,materials);
  const sound=soundscape(model.railScreens,model.rail);
  const map=mapLayer($('radar'),model);
  let mode=0,t=6,dirty=true,clock=1,paused=false,step=1,volume=false,tier=innerWidth<=650?0:1;
  const rate=[.5,1,2,4],labels=[];
  const names={market:'河湾市集',city:'市政广场',office:'高街商务区',industry:'产业园',campus:'中小学',sports:'高中运动场',hospital:'综合医院',utility:'风光电站'};
  const places=[[-175,247,22,'银溪站'],[-23,-46,5,'河心公园'],[47,105,28,'双拱桥'],[-74,-318,2,'南桥'],...model.lots.slice(0,8).map(o=>[o.x,o.y,o.h*o.scale,names[o.type]])];
  for(const [x,y,h,name] of places){
    const tag=document.createElement('span');tag.textContent=name;
    $('hotspots').appendChild(tag);
    labels.push({tag,p:new T.Vector3(x,h,-y)})
  }
  function onmode(next,name){
    mode=next;$('location').textContent=name;
    forAll('[data-go]',b=>b.setAttribute('aria-pressed',Number(b.dataset.go)===next));
    $('hotspots').hidden=next!==5
  }
  let escapeTime=-Infinity,failedAt=-Infinity;
  function onlock(locked,native){
    if(!locked)escapeTime=performance.now();
    document.body.classList.toggle('pilot',locked);
    document.body.classList.toggle('bounded',locked&&!native);
    $('reticle').hidden=$('releaseTip').hidden=!locked;
    $('tips').style.opacity=0;
    $('options').hidden=true;
    if(locked)$('pilotMode').textContent=rig.walking?'步行':'飞行';
  }
  function onwalk(foot){
    $('pilotMode').textContent=foot?'步行':'飞行';
    $('onFoot').lastChild.textContent=foot?'飞行':'步行';
    $('onFoot').setAttribute('aria-label',foot?'进入飞行模式':'进入步行模式');
    $('onFoot').title=foot?'切换飞行 (F)':'从河心岛步行 (7)';
    if(mode<0)$('location').textContent=foot?'步行漫游':'自由飞行';
  }
  function denied(){
    if(performance.now()-failedAt<900)return;
    failedAt=performance.now();toast('已进入窗口内环视，移到边缘持续转向，Esc 退出')
  }
  const rig=cameraRig(camera,canvas,sim,{onmode,onlock,onwalk,denied,redraw:()=>dirty=true},model);
  function enterWalk(){
    if(!rig.walking)rig.switchMode(true);
    else rig.switchMode();
    if(!matchMedia('(pointer:coarse)').matches)rig.lock()
  }
  on('onFoot',enterWalk);
  const setLook=()=>{
    $('lookValue').textContent=$('lookSpeed').value+'%';
    rig.setSensitivity(Number($('lookSpeed').value)/100);
  };
  $('lookSpeed').oninput=setLook;
  const locate=atlas(model,(x,y,name,range)=>{rig.inspect(x,y,name,range);dirty=true},false,table);
  function guide(){rig.unlock();rig.stop();locate()}
  on('study',guide);
  function choose(n){
    if(hub&&n===5){hub.overview();return}
    hub?.leaveTour();
    if(n>=2&&n<=4)t=[0,0,16.2,16,5][n];
    rig.view(n,t);dirty=true;canvas.focus({preventScroll:true});
    $('tips').style.opacity=0;
  }
  function light(n){
    clock=n;
    setTime(clock);
    forAll('[data-light]',b=>b.setAttribute('aria-pressed',Number(b.dataset.light)===clock));
    dirty=true
  }
  function cycle(){
    paused=!paused;dirty=true;
    $('run').innerHTML=icon(paused?'play':'pause');
    $('run').setAttribute('aria-label',paused?'继续':'暂停');
    $('run').title=(paused?'继续':'暂停')+' (P)';
    document.body.classList.toggle('paused',paused);
  }
  let autoTier=true,slow=0;
  function presets(){
    document.body.classList.toggle('economy',tier===0);
    quality(tier,$('shadow').checked,$('mirror').checked);
    forAll('[data-tier]',b=>b.setAttribute('aria-pressed',Number(b.dataset.tier)===tier));
    dirty=true;
  }
  function drawMap(){
    map(camera,sim,rig.yaw,mode===5);
    if(mode!==5)return;
    let occupied=[];
    for(const {tag,p} of labels){
      const a=p.clone().project(camera);
      const x=(a.x+1)*innerWidth/2,y=(1-a.y)*innerHeight/2;
      let ok=a.z>=-1&&a.z<=1&&x>55&&x<innerWidth-55&&y>113&&y<innerHeight-93;
      if(occupied.some(p=>Math.abs(x-p[0])<96&&Math.abs(y-p[1])<37))ok=false;
      tag.hidden=!ok;
      if(ok){occupied.push([x,y]);tag.style.left=x+'px';tag.style.top=y+'px'}
    }
  }
  function hide(){
    $('hud').hidden=!$('hud').hidden;
    $('reveal').hidden=!$('hud').hidden;
  }
  function full(){
    const result=document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen?.();
    if(result)result.catch(()=>toast('当前窗口不支持全屏'));else toast('当前窗口不支持全屏');
  }
  on('run',cycle);on('speed',()=>{step=(step+1)%rate.length;$('speed').textContent=rate[step]+'×'});
  on('quality',()=>$('options').hidden=!$('options').hidden);
  on('sound',async()=>{
    try{
      await sound.toggle(!volume);volume=!volume;
      $('sound').setAttribute('aria-pressed',volume);$('sound').innerHTML=icon(volume?'volume':'mute');
    }catch{toast('浏览器未能启动环境音')}
  });
  on('help',()=>{rig.stop();$('instructions').showModal()});on('close',()=>$('instructions').close());
  on('mapButton',()=>choose(mode===5?0:5));
  on('hide',hide);on('reveal',hide);on('full',full);
  forAll('[data-go]',b=>b.onclick=()=>choose(Number(b.dataset.go)));
  forAll('[data-light]',b=>b.onclick=()=>light(Number(b.dataset.light)));
  forAll('[data-fog]',b=>b.onclick=()=>{
    setFog(b.dataset.fog);
    forAll('[data-fog]',item=>item.setAttribute('aria-pressed',item===b));
    dirty=true;
  });
  forAll('[data-tier]',b=>b.onclick=()=>{
    autoTier=false;
    tier=Number(b.dataset.tier);
    $('shadow').checked=tier>0;$('mirror').checked=tier>0;presets();
  });
  forAll('#options input[type=checkbox]',b=>b.onchange=()=>{
    if(b.id==='showFPS'){$('fps').hidden=!$('showFPS').checked;return}
    autoTier=false;presets()
  });
  document.addEventListener('pointerdown',e=>{
    if(!e.target.closest('#options,#quality'))$('options').hidden=true
  });
  let hub;
  document.addEventListener('keydown',e=>{
    if(hub?.survey || hub?.reading)return;
    if(e.altKey||e.metaKey||e.isComposing||$('instructions').open||$('atlas').open)return;
    if(e.target.tagName==='INPUT'&&!rig.locked&&e.code!=='Escape')return;
    if(e.ctrlKey&&!rig.locked)return;
    if(rig.go(e.code,e.repeat,e.timeStamp)){e.preventDefault();dirty=true;return}
    if(e.ctrlKey)return;
    if(e.repeat)return;
    if(/^Digit[1-6]$/.test(e.code)){choose(Number(e.code.slice(-1))-1);return}
    switch(e.code){
      case 'KeyP':cycle();break;
      case 'Digit7':hub?.leaveTour();rig.switchMode(true);if(!rig.locked)rig.lock();break;
      case 'KeyF':hub?.leaveTour();rig.switchMode();break;
      case 'KeyG':guide();break;
      case 'KeyT':light((clock+1)%3);break;
      case 'KeyH':hide();break;
      case 'Escape':
        if(rig.locked){rig.unlock();break}
        if(performance.now()-escapeTime<350)break;
        if(!$('options').hidden)$('options').hidden=true;
        else if($('hud').hidden)hide();
        else rig.stop();
        break;
    }
  });
  $( 'instructions' ).addEventListener('close',()=>canvas.focus({preventScroll:true}));
  window.addEventListener('resize',()=>{resize();dirty=true});
  let then=0,lastMap=-1,frames=0,stamp=0,lastDraw=-1,drawMs=0;
  document.addEventListener('visibilitychange',()=>{
    then=0;dirty=true;if(volume)sound.toggle(!document.hidden)
  });
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();toast('图形设备正在恢复')});
  canvas.addEventListener('webglcontextrestored',()=>location.reload());
  if(!tier){$('shadow').checked=false;$('mirror').checked=false}
  presets();
  rig.view(0,t);
  sim.update(t,camera,tier);
  light(1);
  hub = table ? studio({
    table,setUses,details,
    model, scene, camera, rig, light, setSun, timeOfDay:()=>clock,
    seek:seconds=>{t=seconds;then=0;dirty=true},
    invalidate:()=>dirty=true, refresh:()=>{resize();dirty=true}
  }) : null;
  await paint(88,'调整镜头和日落光线…');
  if(benchmark){
    autoTier=false;
    for(const v of [0,1]){
      tier=v;
      $('shadow').checked=$('mirror').checked=!!v;
      presets();
      draw(t,sim,true);draw(t,sim);draw(t,sim);
      await frameRate(v?'均衡':'轻量',ms=>{sim.update(t+ms*.001,camera,tier);draw(t+ms*.001,sim)})
    }
    $('notice').textContent=results.join('　');$('notice').hidden=false;
    tier=results[2].includes('均衡 1.0 ')?0:1;
    autoTier=true;presets()
  }
  function tick(now){
    requestAnimationFrame(tick);
    if(document.hidden||hub?.reading||$('atlas').open||$('instructions').open){stamp=0;then=0;frames=0;drawMs=0;return}
    const dt=then?Math.min((now-then)/1000,1.5):.01;
    const force=dirty;
    if(!dirty&&now-lastDraw<(tier===0?31:15))return;
    then=now;
    if(!paused)t+=dt*rate[step];
    if(hub?.survey){
      if(!dirty && paused)return;
      hub.update();
    }else if(!rig.update(t,Math.min(.1,dt))&&paused&&!dirty){stamp=now;frames=0;drawMs=0;$('fps').textContent='已暂停';return}
    if(!stamp)stamp=now;
    const startDraw=performance.now();
    sim.update(t,camera,tier);
    draw(t,sim,force);hub?.drawGuide();dirty=false;lastDraw=now;
    if(now-lastMap>100||force){
      if(!$('hud').hidden&&!hub?.survey)drawMap();
      lastMap=now;
      if(volume)sound.update(camera,sim.inMotion,model.river,paused);
    }
    drawMs+=performance.now()-startDraw;frames++;
    if(now-stamp>=1100){
      const fps=frames*1000/(now-stamp);
      $('fps').textContent=fps.toFixed(0)+' FPS  ·  '+(drawMs/frames).toFixed(1)+' ms  ·  '+Math.round(renderer.info.render.triangles/1000)+'k △';
      if(autoTier&&tier===1&&document.hasFocus()&&stamp>0&&now-stamp<2400){
        slow=fps<15?slow+1:0;
        if(slow>=3){
          tier=0;$('mirror').checked=false;$('shadow').checked=false;
          presets();toast('已切换轻量画质，可在右上角手动调整')
        }
      }
      frames=0;drawMs=0;stamp=now
    }
  }
  requestAnimationFrame(tick);
  $('loading').hidden=true;
  if(matchMedia('(pointer:coarse)').matches)$('tips').textContent='拖动转向　双指缩放　点下方切换机位';
  setTimeout(()=>$('tips').style.opacity=0,5600)
}
run().catch(e=>{
  console.error(e);
  $('loadingText').textContent='加载失败，请在支持 WebGL 2 的新版 Chrome 或 Edge 中打开。'+e.message;
});
