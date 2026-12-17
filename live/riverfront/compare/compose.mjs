import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {addresses,frame,prepare,readJSON,summary} from './plans.mjs';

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
  return source('page.html')
    .replace('/*STYLE*/',()=>source('style.css'))
    .replace('/*SCRIPT*/',()=>source('view.js'))
    .replace('/*DATA*/',()=>JSON.stringify(data).replaceAll('<','\\u003c'));
}

// Only the two public plans from 858b7b4 are archived here. All current
// positions come from the active Live routes and the 1:1200 cutting plan.
export function currentComparison(routes,paper){
  const before=readJSON(gunzipSync(readFileSync(new URL('before.json.gz',import.meta.url))));
  const after={live:readJSON(routes),board:readJSON(readFileSync('output/Silverville-Plan.json'))};
  return compose(before,after,paper);
}
