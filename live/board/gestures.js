import {projection} from './scene.js';

export const home = { x:380, y:285, yaw:.075, tilt:.73, zoom:1 };
const clamp = (n, lo, hi) => Math.min(hi, Math.max(lo, n));

export function gestures(canvas, view, render, point, hover) {
  const pointers = new Map();
  let start = null;
  function relative(e) {
    const rect = canvas.getBoundingClientRect();
    return [e.clientX - rect.left, e.clientY - rect.top];
  }
  const transform = () => projection(view, canvas.clientWidth, canvas.clientHeight);
  function change() {
    view.x = clamp(view.x, 0, 760);
    view.y = clamp(view.y, 0, 570);
    hover();
    render();
  }
  function fit() {
    Object.assign(view, home, view.tilt === 0 ? { tilt:0,yaw:0 } : {});
    change();
  }
  function zoom(factor, x = canvas.clientWidth/2, y = canvas.clientHeight/2) {
    const p = transform();
    const [dx,dy] = p.delta(x-p.width/2,y-p.height/2);
    const before = view.zoom;
    view.zoom = clamp(factor * before, .7, 28);
    view.x += dx * (1 - before / view.zoom);
    view.y += dy * (1 - before / view.zoom);
    change();
  }
  function pan(mx, my) {
    const [dx,dy] = transform().delta(mx,my);
    view.x -= dx;
    view.y -= dy;
    change();
  }
  canvas.addEventListener('wheel', e => {
    e.preventDefault();
    const amount = e.deltaY * (e.deltaMode ? 16 : 1);
    zoom(Math.exp(-clamp(amount,-200,200) * .0019), ...relative(e));
  }, {passive:false});
  canvas.oncontextmenu = e => e.preventDefault();
  canvas.ondblclick = e => zoom(1.85, ...relative(e));
  canvas.onpointerdown = e => {
    if (e.button !== 0 && e.button !== 2) return;
    canvas.focus({preventScroll:true});
    canvas.setPointerCapture(e.pointerId);
    canvas.toggleAttribute('data-drag',true);
    const [x,y] = relative(e);
    pointers.set(e.pointerId,[x,y]);
    start = {x,y, rotate:e.button===2 || e.shiftKey, moved:pointers.size>1};
    hover();
  };
  canvas.onpointermove = e => {
    const [x,y] = relative(e);
    const last = pointers.get(e.pointerId);
    if (!last) {
      if (!pointers.size && e.pointerType !== 'touch') hover(x,y);
      return;
    }
    if (!start.moved && Math.hypot(x-start.x, y-start.y) < 4) return;
    start.moved = true;
    const dx = x-last[0], dy = y-last[1];
    pointers.set(e.pointerId,[x,y]);
    if (pointers.size === 2) {
      const [u,v] = [...pointers.values()].find(p => p !== pointers.get(e.pointerId));
      const d = Math.hypot(last[0]-u,last[1]-v);
      if (d > 2) zoom(Math.hypot(x-u,y-v)/d,(x+u)/2,(y+v)/2);
      pan(dx/2,dy/2);
    } else if (start.rotate) {
      view.yaw -= dx * .006;
      view.tilt = clamp(view.tilt + dy*.004, 0, 1.29);
      change();
    } else pan(dx,dy);
  };
  function end(e) {
    if (!pointers.delete(e.pointerId)) return;
    if (pointers.size) return;
    canvas.toggleAttribute('data-drag',false);
    if (e.type === 'pointerup' && !start.rotate && !start.moved) point(...relative(e));
    start = null;
  }
  canvas.onpointerup = canvas.onpointercancel = canvas.onlostpointercapture = end;
  canvas.onpointerleave = () => hover();
  const moves = {ArrowUp:[0,40],ArrowDown:[0,-40],ArrowLeft:[40,0],ArrowRight:[-40,0]};
  canvas.onkeydown = e => {
    if (!moves[e.key]) return;
    e.preventDefault();
    pan(...moves[e.key]);
  };
  function centre(b) {
    view.x = b.x;
    view.y = b.y;
    if (b.h) {
      const p = transform();
      const scale = Math.min(p.width,p.height) / (Math.max(b.w,b.d,b.h)*3 + 75);
      view.zoom = clamp(scale * view.zoom / p.k, 2.2, 14);
      const dy = b.h * Math.tan(view.tilt) * .5;
      view.x -= dy*p.s;
      view.y -= dy*p.c;
    } else view.zoom = b.width ? 1.5 : 2.3;
    change();
  }
  return { fit, zoom, centre };
}
