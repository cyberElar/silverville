import * as THREE from 'three';
import { drawGuides, drawShadow } from './drawing.js';

function geometry({ vertices, faces }) {
  const positions = new Float32Array(faces.length * 9);
  let cursor = 0;
  for (const face of faces) {
    for (const i of face) {
      positions.set(vertices[i], cursor);
      cursor += 3;
    }
  }
  // Keep the shared deck coordinate system, including the inlaid lane markings.
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.computeVertexNormals();
  return geo;
}

export function createScene(canvas, shade, labels, meshes, mono, arches) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 1200);
  camera.up.set(0, 0, 1);
  const scene = new THREE.Scene();
  const sky = new THREE.HemisphereLight(0xf5faff, 0xc3d4ed, 1.45);
  sky.position.set(0, 0, 1);
  const sun = new THREE.DirectionalLight(0xfffbf6, 2.15);
  sun.position.set(-41, -40, 120);
  sun.target.position.set(39, 7.5, 0);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  Object.assign(sun.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 1, far: 240 });
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.normalBias = .04;
  sun.shadow.bias = -.00018;
  sun.shadow.radius = 3;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const rim = new THREE.DirectionalLight(0xe3f1ff, 1.05);
  rim.position.set(4, 5, 2);
  scene.add(sky, sun, sun.target, rim);

  const colors = { gray: 0x677688, white: 0xffffff, yellow: 0xffbe00 };
  const upper = new THREE.Group();
  const lower = new THREE.Group();
  scene.add(lower, upper);
  const paint = {};
  for (const key in colors) {
    const material = new THREE.MeshStandardMaterial({
      color: colors[key], roughness: .8, side: THREE.DoubleSide,
      polygonOffset: key !== 'gray', polygonOffsetFactor: -1, polygonOffsetUnits: -1,
    });
    paint[key] = material;
    lower.add(new THREE.Mesh(geometry(meshes[key + 'Lower']), material));
    upper.add(new THREE.Mesh(geometry(meshes[key + 'Upper']), material));
  }
  const coloredParts=[...lower.children,...upper.children];
  const monoParts = [new THREE.Mesh(geometry(mono.Lower), paint.gray),
    new THREE.Mesh(geometry(mono.Upper), paint.gray)];
  lower.add(monoParts[0]);upper.add(monoParts[1]);
  for(const piece of monoParts) piece.visible=false;
  for (const piece of [...lower.children, ...upper.children]) {
    piece.castShadow = piece.receiveShadow = true;
  }
  function setColor(enabled) {
    for(const piece of coloredParts)piece.visible=enabled;
    for(const piece of monoParts)piece.visible=!enabled;
  }
  const rampMaterial = new THREE.MeshStandardMaterial({
    color: colors.gray, roughness: .8, side: THREE.DoubleSide,
  });
  const east = new THREE.Mesh(geometry(meshes.ramp), rampMaterial);
  const west = east.clone();
  east.position.x = 78;
  west.rotation.z = Math.PI;
  west.position.y = 15;
  scene.add(east, west);

  // archkit supplies installed coordinates, including the 6.6 mm deck height.
  const archMaterial = new THREE.MeshStandardMaterial({color: 0x157d85, roughness: .68});
  const flatOffsets = { North: 42, South: 79 };
  const ribs = arches.map(part => {
    const rib = new THREE.Mesh(geometry(part), archMaterial);
    rib.name = part.name;
    rib.geometry.computeBoundingBox();
    rib.castShadow = rib.receiveShadow = true;
    scene.add(rib);
    return rib;
  });

  const point = new THREE.Vector3();
  const target = new THREE.Vector3();
  const background = shade.getContext('2d');
  const guides = labels.getContext('2d');
  let width, height, ratio;
  function resize() {
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    ratio = Math.min(devicePixelRatio || 1, 2);
    renderer.setPixelRatio(ratio);
    renderer.setSize(width, height, false);
    for (const ctx of [background, guides]) {
      ctx.canvas.width = width * ratio;
      ctx.canvas.height = height * ratio;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    }
  }
  function project(x, y, z = 0) {
    point.set(x, y, z).project(camera);
    return [(point.x + 1) * width / 2, (1 - point.y) * height / 2];
  }
  function render(state, mode, annotated, showArches, english) {
    if (!canvas.clientWidth || !canvas.clientHeight) return;
    if (width !== canvas.clientWidth || height !== canvas.clientHeight || ratio !== Math.min(devicePixelRatio, 2)) resize();
    const { yaw, pitch, y, z, ramp, zoom } = state;
    upper.position.set(0, y, z);
    // Switch between the fitted parts and their true print orientation while
    // the decks are moving apart. Never sweep a rib through the road surface.
    const flat = THREE.MathUtils.clamp(y / 21, 0, 1);
    const lift = Math.max(0, z - 5.8) * .7;
    archMaterial.opacity = Math.max(0, 1 - 6 * Math.min(flat, 1 - flat));
    if (archMaterial.transparent !== (archMaterial.opacity < 1)) {
      archMaterial.transparent = archMaterial.opacity < 1;
      archMaterial.needsUpdate = true;
    }
    for (const rib of ribs) {
      rib.visible = showArches && archMaterial.opacity > 0;
      rib.castShadow = archMaterial.opacity === 1;
      const { min, max } = rib.geometry.boundingBox;
      if (flat > .5) {
        rib.rotation.x = -Math.PI / 2;
        rib.position.set(0, flatOffsets[rib.name] - min.z, max.y);
      } else {
        rib.rotation.x = 0;
        rib.position.set(0, y, z - 5.8 + lift);
      }
    }
    east.visible = west.visible = ramp > 0;
    rampMaterial.opacity = ramp;
    if (rampMaterial.transparent !== (ramp < 1)) {
      rampMaterial.transparent = ramp < 1;
      rampMaterial.needsUpdate = true;
    }

    // Fit in screen space, preserving true millimetre proportions for every part.
    const az = THREE.MathUtils.degToRad(yaw);
    const el = THREE.MathUtils.degToRad(pitch);
    const sin = Math.abs(Math.sin(az)), cos = Math.abs(Math.cos(az));
    const length = 78 + 250 * ramp;
    const span = 15 + y + (showArches ? 65 * flat : 0);
    const top = Math.max(5.8, z + .8 + (showArches ? (30 + lift) * (1 - flat) : 0));
    const w = length * cos + span * sin;
    const h = (length * sin + span * cos) * Math.sin(el) + top * Math.cos(el);
    const mobile = width <= 640;
    const usable = Math.max(160, height - (mobile ? 205 : 201));
    const scale = zoom * Math.min(width * (mobile ? .81 : .8) / w, usable / h, width / 68);
    const shift = mobile ? 26 : Math.min(y / 2, 10) - (1 - Math.min(1, y / 15)) * 5;
    camera.right = width / (2 * scale);
    camera.left = -camera.right;
    camera.top = (height / 2 + shift) / scale;
    camera.bottom = (-height / 2 + shift) / scale;
    camera.updateProjectionMatrix();
    target.set(39, span / 2, top / 2);
    camera.position.set(Math.sin(az) * Math.cos(el), -Math.cos(az) * Math.cos(el), Math.sin(el));
    camera.position.multiplyScalar(500).add(target);
    camera.lookAt(target);
    camera.updateMatrixWorld();

    background.clearRect(0, 0, width, height);
    guides.clearRect(0, 0, width, height);
    drawShadow(background, project, scale, state, ratio);
    renderer.render(scene, camera);
    if (annotated) drawGuides(guides, project, state, mode, width, height, showArches, lift, english);
  }
  return { render, setColor };
}
