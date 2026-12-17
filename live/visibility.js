import {Fog,FogExp2} from 'three';

// Keep the entire valley in the clear part of the curve. Fog depth is eye
// space Z, so even a vertical view through 1.4 km used to hide the town.
export function visibility(scene,camera,redraw){
  const distant=new Fog(0xd4b7ae,1100,5600);
  const atmospheric=new FogExp2(0xd4b7ae,.00067);
  const streetNear=camera.near;
  let mode='clear';
  function light(color,density){
    distant.color.set(color);
    atmospheric.color.set(color);
    atmospheric.density=density;
  }
  function select(next){
    if(!['clear','haze','off'].includes(next)||mode===next)return;
    mode=next;
    redraw();
  }
  function update(){
    const survey=camera.view?.enabled;
    // The atlas computes its own clipping range, including off-centre views.
    // Keep the map legible at all zooms without forgetting the walk setting.
    scene.fog=survey||mode==='off'?null:mode==='haze'?atmospheric:distant;
    if(survey)return;
    // Increase depth precision above the skyline, keeping the original
    // near clip at street level and near the roofs of taller buildings.
    const near=Math.max(streetNear,(camera.position.y-110)*.02);
    if(camera.near!==near){
      camera.near=near;
      camera.updateProjectionMatrix();
    }
  }
  update();
  return {light,select,update};
}
