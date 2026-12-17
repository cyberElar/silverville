import * as THREE from 'three';
import { terrain } from './materials.js';
import { buildings } from './replica.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { unpack, readModels } from '../webmotion.js';

// All interactions use the same orthographic transform as the rendered model.
// Board mm run east and south. Height is Three's Y and is measured from the print.
export function projection(view, width, height) {
  const c = Math.cos(view.yaw), s = Math.sin(view.yaw);
  const v = Math.cos(view.tilt), r = Math.sin(view.tilt);
  const a = Math.abs(c), b = Math.abs(s);
  const pad = width < 600 ? 22 : 60;
  const fit = Math.min((width - pad) / (800 * a + 600 * b),
                       (height - 26) / ((600 * a + 800 * b) * v + 44 * r));
  const k = Math.max(.04, fit) * view.zoom;
  const project = (x, y, z = 0) => [
    width / 2 + k * ((x - view.x) * c - (y - view.y) * s),
    height / 2 + k * (((x - view.x) * s + (y - view.y) * c) * v - z * r)
  ];
  const delta = (dx, dy) => [(dx * c + dy * s / v) / k, (dy * c / v - dx * s) / k];
  const origin = project(0, 0);
  return { k, project, delta, width, height, v, r, c, s,
    ground: [k * c, k * s * v, -k * s, k * c * v, ...origin] };
}

export function corners(b, margin = 0) {
  const c = Math.cos(b.a), s = Math.sin(b.a);
  const w = b.w / 2 + margin, d = b.d / 2 + margin;
  return [[-w, -d], [w, -d], [w, d], [-w, d]].map(([x, y]) =>
    [b.x + c*x + s*y, b.y - s*x + c*y]);
}

export function makeScene(canvas, data, images, redraw, craft) {
  const gl = canvas.getContext('webgl2', { antialias: true, alpha: true });
  if (!gl) return null;
  const renderer = new THREE.WebGLRenderer({ canvas, context: gl, antialias: true, alpha: true });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-380, 380, 285, -285, 1, 3600);
  const sky = new THREE.HemisphereLight(0xfffdf7, 0xeee8d7, 2.05);
  const sun = new THREE.DirectionalLight(0xfffaf1, 1.66);
  sun.position.set(-440, 640, 245);
  const bounds = sun.shadow.camera;
  Object.assign(bounds, { left: -530, right: 530, top: 530, bottom: -530, near: 50, far: 1500 });
  bounds.updateProjectionMatrix();
  const shadowSize=renderer.capabilities.maxTextureSize>=4096 && window.innerWidth>900?4096:2048;
  sun.shadow.mapSize.set(shadowSize,shadowSize);
  sun.shadow.bias = -.00018;
  sun.shadow.normalBias = .18;
  sun.castShadow = true;
  scene.add(sun, sky, sun.target);
  function texture(image) {
    const map = new THREE.Texture(image);
    map.colorSpace = THREE.SRGBColorSpace;
    map.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    map.needsUpdate = true;
    return map;
  }
  const physical=terrain(data,craft.art,texture);
  scene.add(physical.assembly);
  for (const x of [-200,200]) {
    let level=-data.kit.bank-.02;
    for (const [h,color] of [[.26,0xf4f0df],[4.8,0xf4efde],[.82,0xaf9673]]) {
      const edge=new THREE.Mesh(new THREE.BoxGeometry(399.78,h,600),new THREE.MeshLambertMaterial({color}));
      edge.position.set(x,level-h/2,0);
      scene.add(edge);
      level-=h;
    }
  }
  const plain = new Map(), finished = new Map();
  const ghost = new THREE.MeshLambertMaterial({ color:0xd9dedb, side:THREE.DoubleSide, flatShading:true });
  const grouped = new Map();
  for (const b of data.blocks) {
    if (!grouped.has(b.key)) grouped.set(b.key, []);
    grouped.get(b.key).push(b);
  }
  function attach(map, key, mesh) {
    mesh.name = key;
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.visible = false;
    map.set(key, { mesh, normal:mesh.material });
    scene.add(mesh);
  }
  for(const [key,mesh] of buildings(craft,texture))attach(plain,key,mesh);
  // The overlay fades the rest of the board. Retain the paper grain and
  // paper markings instead of replacing unselected pieces with white boxes.
  const mutedCraft=plain.get('D').normal.clone();
  mutedCraft.color.setHex(0xc5c8c2);
  async function loadFinish() {
    const geometry = readModels(await unpack('models'));
    const models = new Map(geometry.filter(piece => !piece.name.startsWith('@'))
      .map(piece => [piece.name.split(' ')[0], piece.geo]));
    const material = new THREE.MeshLambertMaterial({ vertexColors:true, flatShading:true, side:THREE.DoubleSide });
    for (const [key, entries] of grouped) {
      const group = mergeGeometries(entries.map(b => models.get(b.id)));
      group.computeBoundingSphere();
      attach(finished, key, new THREE.Mesh(group, material));
    }
    for (const piece of geometry) piece.geo.dispose();
    redraw();
  }
  let detailTask, lastFrame = '', size = '';
  return {
    load() {
      detailTask ??= loadFinish();
      return detailTask;
    },
    draw(view, p, active) {
      const dpr = Math.min(2, devicePixelRatio || 1);
      const newSize = [p.width, p.height, dpr].join('/');
      if (size !== newSize) {
        renderer.setPixelRatio(dpr);
        renderer.setSize(p.width, p.height, false);
        size = newSize;
      }
      const mode = view.finish && finished.size > 0;
      const frame = [mode, active].join('/');
      if (frame !== lastFrame) {
        lastFrame = frame;
        for (const map of [plain, finished]) {
          for (const [key, entry] of map) {
            entry.mesh.visible = map === (mode ? finished : plain);
            const muted = active && key !== active && grouped.has(key);
            entry.mesh.material = muted ? (map===plain ? mutedCraft : ghost) : entry.normal;
          }
        }
        physical.contact.material.opacity=active ? .15 : .32;
        renderer.shadowMap.needsUpdate = true;
      }
      camera.left = -p.width / (2 * p.k);
      camera.right = -camera.left;
      camera.top = p.height / (2 * p.k);
      camera.bottom = -camera.top;
      camera.updateProjectionMatrix();
      const target = new THREE.Vector3(view.x - 380, 0, view.y - 285);
      camera.position.set(p.s * p.r, p.v, p.c * p.r).multiplyScalar(1600).add(target);
      camera.up.set(-p.s * p.v, p.r, -p.c * p.v);
      camera.lookAt(target);
      renderer.render(scene, camera);
    }
  };
}
