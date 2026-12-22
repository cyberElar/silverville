import test from 'node:test';
import assert from 'node:assert/strict';
import {PerspectiveCamera,Scene,MathUtils} from 'three';
import {visibility} from './visibility.js';

test('Flight stays clear across day, evening and night and regains street precision after landing',()=>{
  const camera=new PerspectiveCamera(43,1,.22,6200);
  const scene=new Scene();
  let dirty=0;
  const haze=visibility(scene,camera,()=>dirty++);
  for(const [color,density] of [[0xaac9dc,.00057],[0xd4b7ae,.00067],[0x294358,.00082]]){
    haze.light(color,density);
    for(const altitude of [1.6,22,85,400,900,1420,20]){
      camera.position.y=altitude;
      haze.update();
      assert.ok(scene.fog.isFog);
      assert.equal(scene.fog.color.getHex(),color);
      assert.ok(MathUtils.smoothstep(1500,scene.fog.near,scene.fog.far)<.025);
      if(altitude<100)assert.equal(camera.near,.22);
      if(altitude===1420)assert.ok(camera.near>25);
      assert.equal(camera.far,6200);
    }
    haze.select('haze');
    haze.update();
    assert.equal(scene.fog.density,density);
    assert.equal(scene.fog.color.getHex(),color);
    haze.select('off');
    haze.update();
    assert.equal(scene.fog,null);
    haze.select('clear');
    haze.select('clear');
  }
  assert.equal(dirty,9);
});

test('Changing map or lighting does not cancel the selected haze or the atlas clipping plane',()=>{
  const c=new PerspectiveCamera(43,1,.22,6200),scene=new Scene();
  const vis=visibility(scene,c,()=>{});
  vis.select('haze');
  c.setViewOffset(1366,768,164,0,1366,768);
  c.near=75;
  vis.light(0xaac9dc,.00057);
  vis.update();
  assert.equal(scene.fog,null);
  assert.equal(c.near,75);
  c.clearViewOffset();
  vis.light(0x294358,.00082);
  vis.update();
  assert.equal(scene.fog.density,.00082);
  assert.equal(c.near,.22);
});