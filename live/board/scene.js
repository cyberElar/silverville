import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { unpack, readModels } from '../webmotion.js';

// All interactions use the same orthographic transform as the rendered model.
// Board mm run east and south. Height is Three's Y and is measured from the print.
export function projection(view, width, height) {
  const c = Math.cos(view.yaw), s = Math.sin(view.yaw);
  const v = Math.cos(view.tilt), r = Math.sin(view.tilt);
  const a = Math.abs(c), b = Math.abs(s);
  const pad = width < 600 ? 22 : 60;
  const fit = Math.min((width - pad) / (840 * a + 594 * b),
                       (height - 26) / ((594 * a + 840 * b) * v + 44 * r));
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

export async function makeScene(canvas, data, images, redraw) {
  await Promise.all(images.map(image => image.decode()));
  const gl = canvas.getContext('webgl2', { antialias: true, alpha: true });
  if (!gl) return null;
  const renderer = new THREE.WebGLRenderer({ canvas, context: gl, antialias: true, alpha: true });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-420, 420, 297, -297, 1, 3600);
  const sky = new THREE.HemisphereLight(0xfffefa, 0xe0e6e7, 1.91);
  const sun = new THREE.DirectionalLight(0xfffdf3, 1.53);
  sun.position.set(-260, 640, -310);
  const bounds = sun.shadow.camera;
  Object.assign(bounds, { left: -530, right: 530, top: 530, bottom: -530, near: 50, far: 1500 });
  bounds.updateProjectionMatrix();
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -.00018;
  sun.shadow.normalBias = .18;
  sun.castShadow = true;
  scene.add(sun, sky, sun.target);
  const sheets = images.map(image => {
    const map = new THREE.Texture(image);
    map.colorSpace = THREE.SRGBColorSpace;
    map.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    map.needsUpdate = true;
    return map;
  });
  const board = new THREE.Mesh(new THREE.PlaneGeometry(840, 594), new THREE.MeshBasicMaterial({ map:sheets[0] }));
  board.rotation.x = -Math.PI / 2;
  scene.add(board);
  const shadows = new THREE.Mesh(board.geometry, new THREE.ShadowMaterial({ color:0x182b38, opacity:.25 }));
  shadows.rotation.x = -Math.PI / 2;
  shadows.position.y = .01;
  shadows.receiveShadow = true;
  scene.add(shadows);
  for (const [y, h, color] of [[-2.8,5.6,0xe9e6d9],[-6.2,1.2,0xb8ad94]]) {
    const edge = new THREE.Mesh(new THREE.BoxGeometry(840, h, 594), new THREE.MeshLambertMaterial({ color }));
    edge.position.y = y - .035;
    scene.add(edge);
  }
  const foam = new RoundedBoxGeometry(1, 1, 1, .042);
  const transform = new THREE.Object3D();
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
  for (const [key, entries] of grouped) {
    const color = data.categories.find(c => c.key === key).color;
    const material = new THREE.MeshLambertMaterial({ color });
    const mesh = new THREE.InstancedMesh(foam, material, entries.length);
    entries.forEach((b, i) => {
      transform.position.set(b.x - 420, b.h / 2, b.y - 297);
      transform.rotation.y = b.a;
      transform.scale.set(b.w, b.h, b.d);
      transform.updateMatrix();
      mesh.setMatrixAt(i, transform.matrix);
    });
    attach(plain, key, mesh);
  }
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
    for (const key of ['park','bridge']) {
      const pieces = geometry.filter(piece => piece.name.startsWith('@' + key + ' '));
      const mesh = new THREE.Mesh(mergeGeometries(pieces.map(piece => piece.geo)), material);
      attach(finished, key, mesh);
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
            entry.mesh.material = muted ? ghost : entry.normal;
          }
        }
        board.material.map = sheets[mode ? 1 : 0];
        shadows.material.opacity = active ? .12 : .26;
        renderer.shadowMap.needsUpdate = true;
      }
      camera.left = -p.width / (2 * p.k);
      camera.right = -camera.left;
      camera.top = p.height / (2 * p.k);
      camera.bottom = -camera.top;
      camera.updateProjectionMatrix();
      const target = new THREE.Vector3(view.x - 420, 0, view.y - 297);
      camera.position.set(p.s * p.r, p.v, p.c * p.r).multiplyScalar(1600).add(target);
      camera.up.set(-p.s * p.v, p.r, -p.c * p.v);
      camera.lookAt(target);
      renderer.render(scene, camera);
    }
  };
}
