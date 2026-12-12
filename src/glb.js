import { Color, Matrix4, Vector3 } from 'three';

// This model only needs opaque, flat-shaded geometry. Bake a mesh per plot
// so viewers without EXT_mesh_gpu_instancing can still edit each city block.
function bake(group) {
  const sources = [];
  let total = 0;
  group.traverse(mesh => {
    if (!mesh.isMesh || mesh.userData.skipExport) return;
    const { index, attributes } = mesh.geometry;
    const count = index ? index.count : attributes.position.count;
    const instances = mesh.isInstancedMesh ? mesh.count : 1;
    sources.push({mesh, index, positions: attributes.position, count, instances});
    total += count * instances;
  });
  if (!total) return null;

  const origin = new Vector3().setFromMatrixPosition(group.matrixWorld);
  const position = new Float32Array(total * 3);
  const normal = new Float32Array(total * 3);
  const rgba = new Uint8Array(total * 4);
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  const transform = new Matrix4(), color = new Color();
  const a = new Vector3(), b = new Vector3(), c = new Vector3();
  const channel = x => Math.round(Math.max(0, Math.min(1, x)) * 255);
  let cursor = 0;

  // Keep placement as node translation, in metres. Relative positions keep
  // each object's pivot at its original centre when moved to another slot.
  function write(v) {
    v.sub(origin).multiplyScalar(.001).toArray(position, cursor * 3);
    for (let axis = 0; axis < 3; axis++) {
      const f = position[3 * cursor + axis];
      min[axis] = Math.min(min[axis], f);
      max[axis] = Math.max(max[axis], f);
    }
    cursor++;
  }

  for (const {mesh, index, positions, count, instances} of sources) {
    const read = (v, j) => v.fromBufferAttribute(positions, index ? index.getX(j) : j)
      .applyMatrix4(transform);
    for (let i = 0; i < instances; i++) {
      if (mesh.isInstancedMesh) {
        mesh.getMatrixAt(i, transform);
        transform.premultiply(mesh.matrixWorld);
      } else {
        transform.copy(mesh.matrixWorld);
      }
      const flipped = transform.determinant() < 0;
      if (mesh.instanceColor) {
        mesh.getColorAt(i, color);
        color.multiply(mesh.material.color);
      } else {
        color.copy(mesh.material.color);
      }
      const r = channel(color.r), g = channel(color.g), blue = channel(color.b);
      for (let j = 0; j < count; j += 3) {
        read(a, j);
        read(b, j + (flipped ? 2 : 1));
        read(c, j + (flipped ? 1 : 2));
        write(a);
        write(b);
        write(c);
        const n = b.sub(a).cross(c.sub(a)).normalize();
        if (!n.lengthSq()) n.set(0, 1, 0);
        for (let k = cursor - 3; k < cursor; k++) {
          n.toArray(normal, k * 3);
          rgba[4 * k] = r;
          rgba[4 * k + 1] = g;
          rgba[4 * k + 2] = blue;
          rgba[4 * k + 3] = 255;
        }
      }
    }
  }
  return { position, normal, rgba, min, max, translation: origin.multiplyScalar(.001).toArray() };
}

// A minimal glTF 2.0 binary writer, using the same code in Node and file://
// browsers. Every attribute is 4-byte aligned, including normalized RGBA.
export async function exportGLB(world) {
  world.updateWorldMatrix(true, true);
  const doc = {
    asset: { version: '2.0', generator: 'Silverville' },
    scene: 0,
    scenes: [{ name: 'Silverville', nodes: [] }],
    nodes: [], meshes: [], accessors: [], bufferViews: [],
    materials: [{ name: 'Maquette', pbrMetallicRoughness: { metallicFactor: 0, roughnessFactor: .9 } }],
    buffers: [{ byteLength: 0 }]
  };
  const chunks = [];
  function attribute(array, fields = {}) {
    const {byteLength} = array;
    const bytes = array instanceof Uint8Array;
    const bufferView = doc.bufferViews.length;
    doc.bufferViews.push({buffer: 0, byteOffset: doc.buffers[0].byteLength, byteLength, target: 34962});
    doc.buffers[0].byteLength += byteLength;
    chunks.push(new Uint8Array(array.buffer, array.byteOffset, byteLength));
    return doc.accessors.push({
      bufferView,
      componentType: bytes ? 5121 : 5126,
      type: bytes ? 'VEC4' : 'VEC3',
      count: array.length / (bytes ? 4 : 3),
      ...fields
    }) - 1;
  }
  for (const group of world.children) {
    if (!group.isGroup || !group.name || group.userData.skipExport) continue;
    const part = bake(group);
    if (!part) continue;
    const {name} = group;
    const attributes = {
      POSITION: attribute(part.position, {min: part.min, max: part.max}),
      NORMAL: attribute(part.normal),
      COLOR_0: attribute(part.rgba, {normalized: true})
    };
    const mesh = doc.meshes.push({name, primitives: [{attributes, material: 0}]}) - 1;
    const node = doc.nodes.push({name, mesh, translation: part.translation}) - 1;
    doc.scenes[0].nodes.push(node);
  }
  if (!doc.nodes.length) throw new Error('没有可导出的沙盘街区');

  const json = new TextEncoder().encode(JSON.stringify(doc));
  const padded = Math.ceil(json.length / 4) * 4;
  const binLength = doc.buffers[0].byteLength;
  const glb = new ArrayBuffer(28 + padded + binLength);
  const view = new DataView(glb);
  const bytes = new Uint8Array(glb);
  view.setUint32(0, 0x46546c67, true); // glTF
  view.setUint32(4, 2, true);
  view.setUint32(8, glb.byteLength, true);
  view.setUint32(12, padded, true);
  view.setUint32(16, 0x4e4f534a, true); // JSON
  bytes.set(json, 20);
  bytes.fill(32, 20 + json.length, 20 + padded);
  view.setUint32(20 + padded, binLength, true);
  view.setUint32(24 + padded, 0x004e4942, true); // BIN
  let offset = 28 + padded;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.length;
  }
  return glb;
}
