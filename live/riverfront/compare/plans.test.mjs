import test from 'node:test';
import assert from 'node:assert/strict';
import { gzipSync } from 'node:zlib';
import {readFileSync} from 'node:fs';
import { addresses, frame, nearest, prepare, summary } from './plans.mjs';

test('投影到有限线段，比较两岸，排除河口封边', () => {
  const banks = [[[0,0],[10,10]], [[20,0],[30,10]]];
  assert.deepEqual(nearest(0,10,banks,1), {foot:[5,5],distance:Math.sqrt(50)});
  assert.deepEqual(nearest(19,0,banks,1.2), {foot:[20,0],distance:1.2});
  assert.equal(nearest(10,0,banks,1).distance,Math.sqrt(50));
});

test('按户计算中位数、均值和占比，边界归入外围，办公子集不重复计数', () => {
  const buildings = [
    {family:'homes', key:'D',weight:1,distance:200},
    {family:'homes', key:'A',weight:50,distance:100},
    {family:'offices', key:'office',weight:1,distance:200,numbered:true},
    {family:'offices', key:'tower',weight:1,distance:90},
    {family:'offices', key:'spire',weight:1,distance:400,numbered:true}
  ];
  const s = summary({buildings},200);
  assert.deepEqual(s.homes,{count:51,hit:50,median:100,mean:5200/51});
  assert.deepEqual(s.offices,{count:3,hit:2,median:200,mean:230});
  assert.deepEqual(s.numbered,{count:2,hit:2,median:300,mean:300});
  assert.equal(s.tower.hit,0);
});

test('实物按 P3 两岸换算为米，不计岛岸、联排下料段或商业设施', () => {
  const site = {x:180,y:50,a:0,w:10,d:10};
  const p = {
    scale:1200,streets:[],island:[[110,45],[114,45],[110,55]],
    zones:[{id:'P3',lines:[[[100,0],[100,100],[120,100],[120,0],[100,0]]]}],
    blocks:['R','B2','B1'].map(key => ({...site,id:key,key,units:1})),
    strips:[{...site,key:'R',units:5}]
  };
  const s = summary(prepare(p),200);
  assert.deepEqual(s.homes,{count:1,hit:1,median:72,mean:72});
  assert.equal(s.offices.count,1);
  assert.deepEqual(s.B2,s.offices);
});

test('识别原始压缩网页和 data JSON，B2 为 0，拒绝来源索引冲突', () => {
  const blocks = [{id:'B2',key:'B2'},{id:'A01',key:'A',source:2,units:50}];
  const raw = JSON.stringify({blocks});
  const labels = addresses(gzipSync('<script id="data">'+raw+'</script>'));
  assert.deepEqual(labels, addresses(Buffer.from(raw)));
  assert.equal(labels.get(0).id,'B2');
  assert.equal(labels.get(2).units,50);
  blocks[1].source=0;
  assert.throws(()=>addresses(Buffer.from(JSON.stringify(blocks))),/重复/);
});

test('前后取景相同且容纳迁到纸样外的办公楼', () => {
  const maps = [0,890].map(x => ({buildings:[{x,y:0,w:20,d:20,family:'offices'}]}));
  const view = frame(maps,[],true);
  assert.ok(view[0]+view[2]>900);
  assert.deepEqual(view,frame(maps.reverse(),[],true));
});

test('R2 纸面、精修和逐件表共用 16 个办公楼落点，住宅全数原位保留',()=>{
  const read=file=>readFileSync(new URL('../../../'+file,import.meta.url),'utf8');
  const {print,live}=JSON.parse(read('output/Silverville-Riverfront.html').match(/id="plans">([^<]+)</)[1]);
  const report=JSON.parse(read('output/Silverville-Ultra-Print/Checks.json')).waterfront;
  const moves=JSON.parse(read('live/board/ultraprint/waterfront.json')).moves.filter(q=>q.id.startsWith('O'));
  const near=(a,b,eps=.001)=>assert(Math.abs(a-b)<eps,a+' vs '+b);
  assert.equal(moves.length,16);
  assert.deepEqual(print.stats.map(k=>k.skyline.hit),[0,12]);
  assert.equal(print.maps[1].buildings.length,348);
  for(const [side,field]of [[0,'before'],[1,'after']]){
    near(print.stats[side].medianGap,report.footprintGapToNearestHomeM[field].median,.006);
    near(print.stats[side].skyline.median,report.byShoreMetres[field].median,.006);
  }
  for(const pair of [print,live]){
    const [a,b]=pair.maps.map(model=>new Map(model.buildings.map(q=>[q.id,q])));
    assert.equal(pair.stats[1].homes.count,600);
    assert.deepEqual([...a.values()].filter(q=>q.family==='homes'),[...b.values()].filter(q=>q.family==='homes'));
    assert.deepEqual(a.get('B2'),b.get('B2'));
    for(const q of moves){
      const before=a.get(q.id),after=b.get(q.id);
      near(before.x,q.old.x);near(before.y,-q.old.y);
      near(after.x,q.new.x);near(after.y,-q.new.y);
      near(after.angle,-q.new.a*180/Math.PI);
      assert(after.distance<before.distance);
      if(pair===print){
        const r=report.office[q.id];
        near(after.housing.distance,r.housingGapM,.051);
        assert.equal(after.housing.to,r.nearest);
        assert(after.housing.distance<before.housing.distance);
      }
    }
  }
});
