import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {addresses,frame,prepare,readJSON,summary,nearest} from './plans.mjs';

const source=name=>readFileSync(new URL(name,import.meta.url),'utf8');

export function compose(before,after,paper,limit=200){
  const labels=addresses(paper);
  const data={limit};
  for(const mode of ['live','board']){
    const live=mode==='live';
    const plans=[before[mode],after[mode]];
    const maps=plans.map(p=>prepare(p,live?labels:null));
    const view=frame(maps,plans,live);
    const stats=maps.map(map=>summary(map,limit));
    data[mode]={maps,view,stats,scale:live?1:1.2};
    console.log(mode,stats.map(s=>[s.homes,s.offices].map(t=>
      t.hit+'/'+t.count+' ('+t.median.toFixed(1)+' m)').join(', ')).join(' -> '));
  }
  return render(data);
}

function render(data){
  return source('page.html')
    .replace('/*STYLE*/',()=>source('style.css'))
    .replace('/*SCRIPT*/',()=>source('view.js'))
    .replace('/*DATA*/',()=>JSON.stringify(data).replaceAll('<','\\u003c'));
}

// Use the same annotated buildings and the true 1:2000 footprints from
// the A2 viewer. Only the 16 distinct O sites move between these two maps.
function printMap(live,atlas,moves,before){
  const xy=([x,y])=>[(x-420)*1.8,(y-323)*1.8];
  const areas=code=>atlas.zones.filter(z=>z.key===code&&z.id!=='P1')
    .flatMap(z=>z.lines.map(r=>r.map(xy)));
  const ring=atlas.zones.find(z=>z.id==='P3').lines[0].map(xy);
  if(ring.at(-1).every((v,i)=>v===ring[0][i]))ring.pop();
  const banks=[ring.slice(0,ring.length/2),ring.slice(ring.length/2).reverse()];
  const buildings=atlas.blocks.map(b=>{
    const moved=moves.get(b.id);
    const [x,y]=before&&moved?[moved.old.x,-moved.old.y]:xy([b.x,b.y]);
    const a=before&&moved?moved.old.a:b.a;
    const home=['A','R','D'].includes(b.key);
    const office=b.key==='B2';
    const key=home?b.key:moved?'O':office?'B2':/^(C[1-4]|S|T1|B[13]|E[1-4]|G1)$/.test(b.key)?'civic':'other';
    const item={id:b.id,x,y,w:b.w*1.8,d:b.d*1.8,angle:-a*180/Math.PI,key};
    if(home||office)Object.assign(item,{family:home?'homes':'offices',weight:b.units||1,
      numbered:office},nearest(x,y,banks,1));
    if(key==='civic'){
      item.name=(b.cn||atlas.categories.find(q=>q.key===b.key)?.cn||'')+' '+(b.en||'');
      item.icon=({C1:'city',C4:'hospital',S:'campus',T1:'station',E2:'solar',E3:'utility'})[b.key];
    }
    return item;
  });
  const island=atlas.zones.find(z=>z.id==='P1').lines[0].map(xy);
  // For disjoint rectangles the nearest pair lies on a corner and the
  // opposite edge. Work in the same metric plane as the bank measurement.
  function footprint(b){
    const a=b.angle*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
    const ring=[[-1,-1],[1,-1],[1,1],[-1,1],[-1,-1]].map(([u,v])=>[
      b.x+(c*u*b.w-s*v*b.d)/2,b.y+(s*u*b.w+c*v*b.d)/2]);
    return {id:b.id,ring};
  }
  const homes=buildings.filter(b=>b.family==='homes').map(footprint);
  for(const b of buildings.filter(t=>t.key==='O')){
    const office=footprint(b);
    let best;
    for(const home of homes){
      for(const [a,z]of [[office,home],[home,office]])for(const from of a.ring.slice(0,4)){
        const {distance,foot}=nearest(...from,[z.ring],1);
        if(!best||distance<best.distance)best={to:home.id,distance,line:[from,foot]};
      }
    }
    b.housing=best;
  }
  return {...live,banks,buildings,island,parks:areas('park'),fields:areas('field'),farms:areas('farm')};
}

export function latestMaps(city,atlas,limit=200){
  const moves=new Map(city.waterfront.moves.map(m=>[m.id,m]));
  const before={...city,lots:city.lots.slice()};
  for(const {source,old}of moves.values())before.lots[source]={...city.lots[source],...old};
  const labels=addresses(Buffer.from(JSON.stringify({blocks:atlas.blocks})));
  const live=[before,city].map(plan=>prepare(plan,labels));
  const print=live.map((map,i)=>printMap(map,atlas,moves,i===0));
  const collect=(maps,view)=>{
    const stats=maps.map(map=>{
      const s=summary(map,limit,{waterfront:true});
      const intervals=map.buildings.filter(b=>b.housing).map(b=>b.housing.distance).sort((a,b)=>a-b);
      if(intervals.length===16)s.medianGap=(intervals[7]+intervals[8])/2;
      return s;
    });
    if(stats.some(s=>s.homes.count!==600||s.skyline?.count!==16))throw Error('Review revised waterfront counts');
    return {maps,stats,view,scale:1,waterfront:true};
  };
  return {live:collect(live,frame(live,[],true)),print:collect(print,[-760,-616.8,1520,1140])};
}

// The first-phase 1:1200 plan remains available under its own archive tab.
export function currentComparison(routes,paper){
  const before=readJSON(gunzipSync(readFileSync(new URL('before.json.gz',import.meta.url))));
  const after={live:readJSON(routes),board:readJSON(readFileSync('output/Silverville-Plan.json'))};
  if(after.live.waterfront){
    const limit=200;
    const atlas=JSON.parse(paper.toString('utf8').match(/<script id="data"[^>]*>([^<]+)/)[1]);
    const plans=[before.board,after.board],maps=plans.map(p=>prepare(p));
    const board={maps,view:frame(maps,plans,false),stats:maps.map(m=>summary(m,limit)),scale:1.2};
    const current=latestMaps(after.live,atlas,limit);
    console.log('R2 median distance to river, O01–O16',current.print.stats.map(s=>s.skyline.median.toFixed(1)));
    return render({limit,board,...current});
  }
  return compose(before,after,paper);
}
