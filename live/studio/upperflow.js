import * as T from 'three';
import flow from '../riverfront/upperflow.json' with {type:'json'};

// 与 riverfront/upperflow.py 同序检查下层、横街、引道与转向线。
function matches(model,code){
  const {arms,turns}=model.riverfront.approaches;
  const spec=model.riverfront.bridges?.[code];
  if(!arms||!turns||spec?.deckRise!==6.96||spec.laneWidth!==3||spec.lanesPerDeck!==4)return false;
  const sections=[];
  for(const name of [spec.road,arms[code+'W']?.road,arms[code+'E']?.road]){
    const road=model.roads?.find(r=>r.name===name);
    if(!road)return false;
    sections.push([[road.w]],road.points);
  }
  const hand=code==='T2'?'Left':'Right';
  for(const key of [code+'W',code+'E']){
    sections.push(arms[key].line,turns[key]?.['in'+hand]?.xy,turns[key]?.['out'+hand]?.xy);
  }
  if(sections.some(rows=>!rows?.length))return false;
  let hash=2166136261;
  for(const rows of sections)for(const row of rows)for(const value of row){
    hash=Math.imul(hash^Math.round(value*100000),16777619);
  }
  return flow.alignment[code].includes(hash>>>0);
}

function makeCar(clip,geometry,city,actors){
  // Three.clone 不复制项目的着色器钩子。仅在片段两端使用独立的抖动透明材质，
  // 其余时间和原车队共用 city。保留深度写入，不加入静态阴影贴图。
  const fade=city.clone();
  fade.onBeforeCompile=city.onBeforeCompile;
  fade.customProgramCacheKey=city.customProgramCacheKey;
  fade.alphaHash=true;
  const car=new T.Mesh(geometry,city);
  car.name='Upper • '+clip.id;
  car.layers.set(1);
  car.receiveShadow=true;
  car.castShadow=false;
  car.visible=false;
  car.rotation.order='YXZ';
  const checks=clip.pedestrianWindows.map(([route,lo,hi,cut])=>({
    actors:actors.filter(a=>a.route===route&&a.cycle),lo,hi,cut
  }));
  return {car,fade,keys:clip.keys,checks};
}

// 原行人与骑行者的周期长于 120 秒。按整轮起点一次性决定可见区间，
// 不受帧率、暂停和跳时影响。窗口为原路线时刻减去本片时刻。
// 负值表示延后入画，正值表示提前出画。裁点避开弯道和主跨。
function reserve(state,epoch){
  state.start=state.keys[0][0];
  state.end=state.keys.at(-1)[0];
  for(const {actors,lo,hi,cut} of state.checks){
    if(!actors.some(a=>T.MathUtils.euclideanModulo(epoch+a.phase-lo,a.cycle)<=hi-lo))continue;
    if(cut<0)state.start=Math.max(state.start,-cut);
    else state.end=Math.min(state.end,cut);
  }
}

function updateCar({car,fade,keys,start,end},time,city){
  let i=0,j=keys.length-1;
  const remaining=Math.min(time-start,end-time);
  car.visible=remaining>0;
  if(!car.visible)return;
  while(j-i>1){
    const mid=(i+j)>>1;
    if(keys[mid][0]<=time)i=mid;else j=mid;
  }
  const a=keys[i],b=keys[j],u=(time-a[0])/(b[0]-a[0]),v=1-u;
  // 世界米 (东,北,高) → Three (东,高,-北)。先沿局部 +X 抬头，再绕 Y 转向。
  car.position.set(a[1]*v+b[1]*u,a[3]*v+b[3]*u,-a[2]*v-b[2]*u);
  car.rotation.set(0,a[4]*v+b[4]*u,a[5]*v+b[5]*u,'YXZ');
  if(remaining<flow.fade){
    const x=remaining/flow.fade;
    fade.opacity=x*x*(3-2*x);
    car.material=fade;
  }else car.material=city;
}

// 在 renderSystem 中传入完整 data。draw(time,sim) 更新倒影前调用返回的函数。
// 时间为原 UI 的累计秒数，可暂停、跳时、循环。不会写入 sim 的任何数组。
export function installUpperFlow(scene,model,materials){
  if(!model?.riverfront?.approaches?.turns)return ()=>{};
  if(!Object.keys(flow.alignment).every(code=>matches(model,code))){
    console.warn('上层线位与 upperflow.json 不符，跳过四车示意');
    return ()=>{};
  }
  let cars,epoch;
  return seconds=>{
    // main.js 在 renderSystem 返回之后才调用 simulation，首次绘制时取共享网格。
    if(!cars){
      const meshes=flow.clips.map(({asset})=>scene.children.find(
        o=>o.isInstancedMesh&&o.name===asset&&o.material===materials.city));
      if(meshes.some(mesh=>!mesh))return;
      cars=flow.clips.map((clip,i)=>makeCar(clip,meshes[i].geometry,materials.city,model.motion?.actors??[]));
      for(const {car} of cars)scene.add(car);
    }
    const start=Math.floor(seconds/flow.period)*flow.period;
    if(epoch!==start){
      epoch=start;
      for(const state of cars)reserve(state,epoch);
    }
    for(const state of cars)updateCar(state,seconds-start,materials.city);
  };
}
