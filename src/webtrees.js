import { BufferGeometry, Float32BufferAttribute } from 'three';

// All meshes have a local height of one. The bark, shaded leaves and sunlit
// shoots share a transform, but each can use a different instance colour.
const broadleaf = [
  ['#42784a', '#70a853'], ['#54883f', '#92bc54'], ['#396e4c', '#66a268'],
  ['#648b36', '#a4bf51'], ['#4b813c', '#80ab42'], ['#487645', '#87ae5a'],
];
const evergreen = [
  ['#245544', '#458462'], ['#245d4d', '#429274'], ['#335f42', '#62904c'],
  ['#2f6449', '#5e955c'], ['#2b594b', '#548c70'],
];

function randomStream(seed) {
  return () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
}

// Connect irregular horizontal rings, winding both caps outwards. Keeping this
// indexed lets the renderer reuse vertices across the facets of each whorl.
function meshBuilder() {
  const positions = [], indices = [];
  function point(x, y, z) {
    positions.push(x, y, z);
    return positions.length / 3 - 1;
  }
  function ring(n, angle, at) {
    return Array.from({length: n}, (_, i) => point(...at(angle + 2*Math.PI*i/n, i)));
  }
  function connect(low, high) {
    const n = low.length || high.length;
    for (let i = 0; i < n; ++i) {
      const j = (i + 1) % n;
      if (typeof low === 'number') indices.push(low, high[i], high[j]);
      else if (typeof high === 'number') indices.push(high, low[j], low[i]);
      else indices.push(low[i], high[i], low[j], low[j], high[i], high[j]);
    }
  }
  function finish() {
    const g = new BufferGeometry();
    g.setAttribute('position', new Float32BufferAttribute(positions, 3));
    g.setIndex(indices);
    g.computeVertexNormals();
    return g;
  }
  return { ring, point, connect, finish };
}

function limb(mesh, n, joints) {
  let last;
  for (const [x,y,z,r] of joints) {
    const next = mesh.ring(n, 0, a => [x+r*Math.cos(a), y, z+r*Math.sin(a)]);
    mesh.connect(last ?? mesh.point(x,y,z), next);
    last = next;
  }
  const [x,y,z] = joints.at(-1);
  mesh.connect(last, mesh.point(x,y,z));
}

function leafCluster(mesh, random, x, y, z, radius, height) {
  // A broken silhouette, with the crown broader above the fork. Each tier
  // has its own phase to keep the clusters from reading as stacks of rings.
  let last = mesh.point(x, y-height, z);
  const phase = random()*6.28, lean = (random()-.5)*.42;
  for (const [level, spread] of [[-.54,.76], [.07,1], [.62,.70]]) {
    const next = mesh.ring(6, phase + level*.42, a => {
      const r = radius * spread * (.77 + .43*random());
      return [x + r*Math.cos(a) + level*radius*lean,
        y + height*(level + .3*(random()-.5)), z + r*Math.sin(a)];
    });
    mesh.connect(last, next);
    last = next;
  }
  mesh.connect(last, mesh.point(x + radius*lean, y+height, z));
}

function makeBroadleaf(seed, slender) {
  const random = randomStream(seed);
  const trunk = meshBuilder(), lower = meshBuilder(), upper = meshBuilder();
  limb(trunk, 6, [[0,0,0,.045], [-.012,.13,.01,.029], [.01,.34,-.005,.021],
    [-.016,.60,.018,.008]]);
  const reach = slender ? .124 : .167;
  for (let i = 0; i < 5; i++) {
    const a = (i + .25*random()) * 2*Math.PI/5;
    const x = Math.cos(a)*reach, z = Math.sin(a)*reach;
    const y = .50 + random()*.12 + (slender ? .035 : 0);
    limb(trunk, 4, [[0,.20 + .024*i,0,.016], [x*.70,y-.14,z*.70,.010],
      [x,y,z,.004]]);
    leafCluster(lower,random,x,y,z,.144 + random()*.036,.155 + random()*.075);
  }
  for (let i = 0; i < 3; ++i) {
    const a = i * 2.094 + .37*random();
    leafCluster(upper,random,Math.cos(a)*reach*.77,.698+random()*.05,
      Math.sin(a)*reach*.77, .16+random()*.03, .154+random()*.053);
  }
  leafCluster(upper, random, -.02, .79, .016, .163, .21);
  return [trunk.finish(), lower.finish(), upper.finish()];
}

function makeFir(seed, slender) {
  const random = randomStream(seed);
  const trunk = meshBuilder(), lower = meshBuilder(), upper = meshBuilder();
  limb(trunk, 6, [[0,0,0,.036], [0,.18,0,.022], [.009,.85,0,.007]]);
  // A whorl has alternating drooping tips and recessed notches. Each higher
  // tier turns around the central stem and catches a little more daylight.
  const counts = [16,16,14,12,12,10,8];
  for (let i = 0; i < counts.length; i++) {
    const n = counts[i], f = i/(counts.length-1), phase = 2.4*i + random()*.3;
    const mesh = i < 3 ? lower : upper;
    const y = .255 + .59*f, x = .009*f;
    const radius = (.245 - .165*f) * (slender ? .80 : 1);
    const branches = mesh.ring(n, phase, (a,j) => {
      const r = radius * (j%2 ? .53 : 1) * (.86 + .25*random());
      return [x+r*Math.cos(a), y - r*(.21+.20*random()), r*Math.sin(a)];
    });
    const shoulder = mesh.ring(n, phase+.09, (a,j) => {
      const r = radius * (j%2 ? .35 : .55) * (.85+.23*random());
      return [x+r*Math.cos(a), y + .047 + .026*random(), r*Math.sin(a)];
    });
    mesh.connect(mesh.point(x,y-.028,0), branches);
    mesh.connect(branches, shoulder);
    mesh.connect(shoulder, mesh.point(x, i===counts.length-1 ? 1 : y+.175, 0));
  }
  return [trunk.finish(), lower.finish(), upper.finish()];
}

export function webTreeFactory({add}) {
  const shapes = [
    makeBroadleaf(13854,false), makeBroadleaf(25491,true),
    makeFir(54832,false), makeFir(41985,true),
  ];
  return function tree(x, z, h, g=0, style=0) {
    // Hash the location so planting a tree never re-rolls the surrounding forest.
    const seed = Math.imul(Math.round(x*64), 73856093)
      ^ Math.imul(Math.round(z*64), 19349663) ^ Math.imul(Math.round(h*64), 83492791);
    const random = randomStream(seed);
    const pine = style === 1;
    const mesh = shapes[(pine ? 2 : 0) + (random() < .5 ? 0 : 1)];
    const palette = pine ? evergreen : broadleaf;
    const [shade, light] = palette[Math.floor(random()*palette.length)];
    const angle = random()*2*Math.PI;
    const w = h*(.89 + .18*random()), d = h*(.90 + .18*random());
    add(mesh[0],x,g,z,w,h,d,'#79543a',angle);
    add(mesh[1],x,g,z,w,h,d,shade,angle);
    add(mesh[2],x,g,z,w,h,d,light,angle);
  };
}
