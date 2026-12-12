// Silverville, millimetres. One bus line serves both banks via the north bridge.
export const busRoute = [
  [-186, 162.5], [-186, -74.5], [186, -74.5], [186, 162.5]
];
export const busStops = [
  [-186, 123], [-186, 44], [-186, -35], [-138, -74.5],
  [138, -74.5], [186, -35], [186, 44], [186, 123]
];

export function buildRoads(api) {
  const { box, beam, ball } = api;
  const asphalt = '#64676a', pavement = '#d3cdc2', paint = '#fff7db';
  const cream = '#f7f7ef', metal = '#315666', glass = '#243b4c';
  const lamp = '#ffce83', tail = '#ff4535', rubber = '#1b2027', alloy = '#b6c3c8';
  const timber = '#c99159', darkWood = '#8d6144', bus = '#ef6d35';
  const lanes = [-153.5, -74.5, 4.5, 83.5, 162.5];
  const colors = ['#e7ac3c', '#f1f0e8', '#317479', '#b74835', '#748b9d', '#e8ecee',
    '#a9a8a5', '#e9e4dc', '#435166', '#f6f7f3', '#873939', '#939da6', '#2c4144'];
  const top = 0.14;

  // Offset along and across the street. Positive v is the right lane.
  function local(x, z, vertical) {
    return (u, y, v, length, height, width, color) => {
      if (vertical) box(x - v, y, z + u, width, height, length, color);
      else box(x + u, y, z + v, length, height, width, color);
    };
  }

  function vehicle(x, z, vertical, side, color, long = false, base = top) {
    // All cars face local +X. The offset from each lane centre stays fixed.
    const yaw = (vertical ? -Math.PI / 2 : 0) + (side < 0 ? Math.PI : 0);
    const point = (u,h,v) => vertical ? [x-side*v,base+h,z+side*u] : [x+side*u,base+h,z+side*v];
    const draw = (u,h,v,l,t,w,c,pitch=0) => box(...point(u,h,v),l,t,w,c,yaw,0,pitch);
    const len = long ? 10.3 : 4.45, width = long ? 2.45 : 1.87, radius = long ? .49 : .34;
    const suv = !long && Math.abs(Math.floor(3*x + 7*z)) % 3 === 0;
    const sill = long ? 1.17 : suv ? 1.13 : .95;
    draw(0, .36, 0, len-.25, .31, width-.24, rubber);
    draw(0, (.34+sill)/2, 0, len-.17, sill-.34, width, color);
    for (const s of [-1,1]) {
      for (const axle of [-.309*len,.306*len]) {
        const outside = width*.5+.05;
        const rim = (v,r,c,w) => beam(point(axle,radius,v*s),point(axle,radius,(v+w)*s),r,c,12);
        rim(outside-.29,radius,rubber,.29);
        rim(outside,radius*.6,alloy,.024);
        rim(outside+.024,radius*.24,'#4a5662',.012);
      }
      draw(s*(len/2-.08), .46, 0, .16,.2,width-.14,color);
      draw(s*(len/2-.01), .49, 0, .055,.14,.52,cream);
      draw(len/2-.066, sill-.226, s*(width/2-.265),.09,.146,.42,lamp);
      draw(-len/2+.067, sill-.2, s*(width/2-.24),.11,.17,.39,tail);
    }
    draw(len/2-.075,sill-.23,0,.063,.19,width-.99,rubber);
    if (long) {
      draw(0,1.98,0,len-.2,1.66,width-.05,glass);
      draw(0,2.835,0,len-.25,.18,width-.05,cream);
      draw(0,1.19,0,len-.27,.18,width+.015,cream);
      for (let i=-4;i<=4;i++) draw(i*1.23,2,0,.081,1.61,width-.003,rubber);
      for (const u of [-1.09,4.14]) {
        draw(u,1.52,1.229,1.26,2.31,.049,rubber);
        for (const s of [-1,1]) draw(u+s*.3,1.63,1.256,.5,1.82,.027,'#49606a');
      }
      for (const sign of [-1,1]) {
        draw(4.88,2.03,sign*1.36,.16,.36,.15,rubber);
        draw(4.88,2.23,sign*1.28,.09,.07,.31,rubber);
      }
      draw(5.069,2.55,0,.065,.37,2.3,'#19272a');
      for(let i=0;i<7;i++) draw(5.107,2.55,i*.211-.66,.031,i===0 ? .2 : .103,.16,lamp);
      draw(-1.7,3,0,3.5,.24,1.72,'#d3d5d3');
      for (let i=0;i<2;i++) api.cyl(...point(-1-i*1.36,3.144,0),.51,.51,.06,'#70838a',12);
      return;
    }
    // Two overlapping triangular prisms produce raked front and rear glass.
    const rear=suv?-1.54:-.99, front=.48, height=suv?.52:.49;
    const tinted='#324958';
    draw((front+rear)/2,sill+height/2,0,front-rear,height,1.67,tinted);
    for(const [u,w] of [[rear,suv?.36:.79],[front,.77]]) {
      api.gable(...point(u,sill,0),w*2,height,1.65,tinted,yaw);
    }
    draw(-.23,sill+height/2,0,.085,height,1.71,rubber);
    draw((front+rear)/2,sill+height+.027,0,front-rear+.11,.098,1.64,color);
    draw(1.58,sill+.023,0,1.07,.072,1.76,color,-.043);
    for(const s of [-1,1]) draw(.8,sill+.11,s, .235,.13,.195,color);
  }

  // A pose is specified in a person's local frame, with opposite arm and leg swing.
  let crowd=0;
  function person(x,base,z,heading,walking=true) {
    const n=crowd++, h=[.97,1.02,1,.99,1.03][n%5], f=Math.cos(heading), t=Math.sin(heading);
    const p=(u,y,v)=>[x+h*(f*u-t*v),base+y*h,z+h*(t*u+f*v)];
    const coat=['#da7837','#dfddd0','#285356','#dfab33','#7c394b','#527ea2','#c85240'][n%7];
    const jeans=['#3c485a','#344969','#736659','#28282d'][n%4];
    const skin=['#ddac84','#996649','#bd825d','#f2c39c'][n%4];
    const hair=['#43362e','#25242a','#84664c','#241e23','#543629'][n%5];
    const stride=walking ? (n%2?-.23:.23) : .024;
    ball(...p(0,.925,0),.159*h,.169*h,.207*h,jeans);
    ball(...p(.014,1.206,0),.187*h,.368*h,.24*h,coat);
    ball(...p(.027,1.641,0),.133*h,.188*h,.136*h,skin);
    ball(...p(-.008,1.725,0),.147*h,.129*h,.148*h,hair);
    for (const s of [-1,1]) {
      const knee=p(.042+stride*s*.62,.48,.115*s);
      const elbow=p(-.053-stride*s*.55,1.116,s*.258);
      const wrist=p(.109-stride*s*.86,.894+stride*stride,s*.242);
      beam(p(0,.931,s*.1),knee,.092*h,jeans,6);
      beam(knee,p(stride*s,.094,.118*s),.076*h,jeans,6);
      box(...p(stride*s+.055,.057,.118*s),.255*h,.114*h,.147*h,'#34383f',-heading);
      beam(p(.02,1.403,s*.166),elbow,.079*h,coat,6);
      beam(elbow,wrist,.065*h,coat,6);
      ball(...wrist,.07*h,.084*h,.067*h,skin);
    }
    if(n%3===0)box(...p(-.173,1.25,0),.156*h,.415*h,.309*h,'#484452',-heading);
  }

  function stop(x, z, vertical, side) {
    const at = local(x, z, vertical);
    const v = side * 4.25;
    const orient=vertical?Math.PI/2:0;
    at(0,1.63,v+.54*side,6.38,2.27,.11,'#829fa8');
    for (const u of [-3.1,-1.25,1.25,3.1]) at(u,1.54,v+.54*side,.13,2.56,.16,metal);
    at(0,.843,v+.22*side,4.7,.115,.48,timber);
    for(const u of [-1.95,1.95])at(u,.538,v+.235*side,.127,.49,.415,metal);
    at(0,2.804,v,7.12,.16,1.48,metal);
    at(0,2.811,v-.734*side,7.11,.128,.036,bus);
    at(0,2.705,v-.457*side,6.3,.065,.117,lamp);
    at(0,2.893,v,6.6,.036,1.23,'#334e65');
    for(const u of [-1.66,0,1.66])at(u,2.919,v,.024,.014,1.21,alloy);
    at(-1.95,1.88,v+.46*side,1.15,1.12,.064,cream);
    at(-1.95,2.35,v+.419*side,1.13,.162,.04,bus);
    for(let i=0;i<4;i++)at(-1.97,2.09-.19*i,v+.425*side,.86,.055,.032,metal);
    at(side * 4.45, 1.92, v, 0.16, 3.3, 0.16, metal);
    at(side * 4.45, 3.49, v, 1.17, 1.16, 0.24, metal);
    at(side * 4.45, 3.53, v, 0.84, 0.47, 0.32, lamp);
    const offset=side*(2.81+.025*(crowd%3)),platform=v-side*.192;
    person(x+(vertical?-platform:offset),.29,z+(vertical?offset:platform),orient-side*Math.PI*.45,false);
    if(side===1) person(x+(vertical?-v:6),.29,z+(vertical?6:v),orient+Math.PI);
  }

  function crossing(at, u) {
    for (let k = -3; k <= 3; k++) at(u, top + 0.022, k * 0.93, 2.15, 0.044, 0.48, paint);
  }

  let streetIndex = 0;
  function street(x, z, vertical, span, withCrosswalks) {
    const at = local(x, z, vertical);
    const id = streetIndex++;
    at(0, top / 2, 0, span, top, 7, asphalt);
    for (const side of [-1, 1]) {
      at(0, 0.145, side * 4.25, span, 0.29, 1.5, pavement);
      at(0, 0.165, side * 3.62, span, 0.33, 0.24, '#fcf3dc');
      if (withCrosswalks) {
        crossing(at, side * (span / 2 - 1.58));
        at(side*(span/2-3.6),top+.019,side*1.72,.29,.038,3.13,paint);
      }
      at(0,top+.012,side*3.272,span-(withCrosswalks?6.5:0),.024,.077,'#ccc9b8');
      const p = side * (span / 2 - 12);
      at(p, .72, side * 3.97, .24, .89, .24, metal);
      at(p, 3.4, side * 3.97, .13, 6.2, .13, metal);
      at(p, 6.5, side * 3.27, .19, .16, 1.52, metal);
      at(p, 6.49, side * 2.48, .41, .17, .87, metal);
      at(p, 6.374, side * 2.48, .349, .076, .744, lamp);
    }
    const count = Math.floor((span - 6) / 6);
    for (let j = 0; j < count; j++) {
      at((j - (count - 1) / 2) * 6, top + 0.019, 0, 2.8, 0.038, 0.19, paint);
    }
    const stopHere = busStops.some(([bx, bz]) => bx === x && bz === z);
    if (stopHere) {
      stop(x, z, vertical, 1);
      stop(x, z, vertical, -1);
    }
    const hasBus = vertical && ((x === 186 && z === 44) || (x === -186 && z === 123));
    if (hasBus) vehicle(x + 1.76 * Math.sign(x), z, true, -Math.sign(x), bus, true);
    const cars = 1 + Math.floor((id * 13) % 3);
    for (let j = 0; j < cars; j++) {
      const laneSlot = (j + id) % 3, dir = (id + j) % 2 ? 1 : -1;
      if ((hasBus || stopHere) && laneSlot === 2) continue;
      const u = [-18,18,1][laneSlot] + 4.8*Math.sin(id*2.82+j*1.6);
      const v = dir * 1.73;
      vehicle(x + (vertical ? -v : u), z + (vertical ? u : v), vertical, dir, colors[(id + j * 5) % colors.length]);
    }
    // Trimmed street trees fit in the 1.5 mm footway, clear of through traffic.
    for (const side of [-1, 1]) {
      const u = side * 14, v = side * 4.29;
      const px = x + (vertical ? -v : u), pz = z + (vertical ? u : v);
      at(u,.318,v,1.55,.07,1.11,'#534942');
      at(u, 1.63, v, .24, 2.67, .24, darkWood);
      const r=1.2+.31*Math.cos(id*.782);
      ball(px,3.63,pz,vertical ? .68 : r,1.64,vertical ? r : .68,'#52793e');
      ball(px+(vertical ? 0 : .52),4.47,pz+(vertical ? .52 : 0),vertical ? .58 : r*.69,
        1.26,vertical ? r*.69 : .58,'#719448');
    }
  }

  api.plot('roads', () => {
    for (const xs of [[-282, -186, -90], [90, 186, 282]]) {
      for (const [i, x] of xs.entries()) {
        for (const [j, z] of lanes.entries()) {
          // Separate intersections and links avoid overlapping coplanar road faces.
          box(x, top / 2, z, 10, top, 10, asphalt);
          const inlet = z === -74.5 && Math.abs(x) === 90;
          const exit = z === -153.5 && x === 282;
          const outerX = i === 0 ? -1 : i === 2 ? 1 : 0;
          const outerZ = j === 0 ? -1 : j === 4 ? 1 : 0;
          if (outerX && !inlet && !exit) box(x + 4.25 * outerX, 0.145, z, 1.5, 0.29, 10, pavement);
          if (outerZ) {
            const edge = outerX && !exit;
            box(x - (edge ? outerX * 0.75 : 0), 0.145, z + 4.25 * outerZ, edge ? 8.5 : 10, 0.29, 1.5, pavement);
          }
          for (const a of [-1, 1]) for (const b of [-1, 1]) {
            if ((a === outerX && !inlet && !exit) || b === outerZ) continue;
            box(x + 4.25 * a, 0.145, z + 4.25 * b, 1.5, 0.29, 1.5, pavement);
          }
          if (i < 2) street(x + 48, z, false, 86, j === 1 || j === 3);
          if (j < 4) street(x, z + 39.5, true, 69, i === 1 || Math.abs(x) === 90);
        }
      }
    }
    box(293.5, top / 2, -153.5, 13, top, 7, asphalt);
    for (const sign of [-1, 1]) box(293.5, 0.145, -153.5 + 4.25 * sign, 13, 0.29, 1.5, pavement);
    for (const x of [290, 296]) box(x, top + 0.02, -153.5, 2.9, 0.04, 0.18, paint);
    for (const x of [-90, 90]) {
      crossing(local(x, 83.5, true), 0);
      crossing(local(x, -74.5, true), 0);
      crossing(local(x-Math.sign(x)*4.65, -74.5, false), 0);
    }
    // Shopfronts and the school-side crossing keep the outer carriageways clear.
    for(const dx of [-36,-34.8,-28,-21,-20,-17,-7.6,3,4.2,17,20,21.2,30]) {
      person(-138+dx,.29,79.17,dx>0?Math.PI:0);
    }
    for(const dz of [-29,-26,-8,1.2,2.4,18,29]){
      person(-94.31,.29,44+dz,dz<0?Math.PI*.5:-Math.PI*.5);
    }
    for(const x of [-186,186]) for(const z of [-74.5,4.5,83.5]) {
      for(const s of [-1,1]){
        const px=x+s*4.36,pz=z+s*4.32;
        api.cyl(px,2.3,pz,.066,.102,4,metal,8);
        box(px,3.67,pz,.42,1.13,.42,rubber);
        for(let i=0;i<3;i++) {
          ball(px-.21*s,4-.33*i,pz,.067,.12,.12,i===0?tail:'#374046');
          ball(px,4-.33*i,pz+.21*s,.12,.12,.067,i===2?'#3bd8a8':'#374046');
        }
      }
    }
  });

  api.plot('bridge', () => {
    const z = -74.5;
    const rampAngle = Math.atan((1 - top) / 16);
    // The deck is one millimetre above grade with 16 mm approaches.
    box(0, 0.5, z, 140, 0.72, 10, metal);
    box(0, 0.93, z, 140, 0.14, 7, asphalt);
    for (const side of [-1, 1]) {
      const a = -side * rampAngle;
      box(side * 78, 0.485, z, 16.02, 0.17, 7, asphalt, 0, 0, a);
      for (const k of [-1, 1]) {
        box(side * 78, 0.52, z + k * 4.25, 16.02, 0.39, 1.5, pavement, 0, 0, a);
        box(side * 78, 0.19, z + k * 4.65, 16.02, 0.46, 0.68, metal, 0, 0, a);
      }
      for (const x of [73, 79]) box(side * x, 1.023 - (x - 70) * Math.tan(rampAngle), z, 3, 0.042, 0.18, paint, 0, 0, a);
    }
    for (let x = -66; x <= 66; x += 6) box(x, 1.024, z, 3, 0.048, 0.18, paint);
    for (const x of [-36, 62]) {
      box(x, -4.4, z, 6.6, 1.2, 13, '#b4c0b6');
      box(x, -2, z, 3.6, 4, 8.8, '#dbd6bd');
      box(x, -0.2, z, 5, 0.73, 12, cream);
    }
    // Twin bowed ribs with fine vertical hangers and cross ties above the bus.
    function archPoint(t, side) {
      const h = 4 * t * (1 - t);
      return [-36 + 98 * t, 1.35 + h * 25.8, z + side * (5.3 - h * 1.05)];
    }
    for (const side of [-1, 1]) {
      const rail = z + 4.85 * side;
      box(0, 1.005, z + side * 4.25, 140, 0.29, 1.5, pavement);
      box(0, 0.53, z + side * 5.11, 140, 1.23, 0.45, metal);
      box(0, .775, z + side * 5.342, 140, .174, .072, lamp);
      box(0, .174, z + side * 5.17, 140, .158, .48, alloy);
      box(0, 1.22, z + side * 3.54, 140, .14, .18, cream);
      box(0, 2.1, rail, 140, 0.21, 0.24, cream);
      box(0, 1.7, rail, 140, .072, .08, metal);
      box(0, 1.43, rail, 140, .072, .08, metal);
      for (const u of [-61,-45,-19,6,31,54,68]){
        const arm=[u,6.54,z+side*4.21], head=[u,6.72,z+side*2.77];
        beam([u,1.14,rail],arm,.094,metal);
        beam(arm,head,.079,metal);
        box(u,6.68,z+side*2.92,.425,.206,.96,metal);
        box(u,6.55,z+side*2.92,.38,.083,.81,lamp);
      }
      for (let x = -70; x <= 70; x += 5) box(x, 1.61, rail, 0.22, 1.04, 0.22, cream);
      for (let i = 0; i <= 32; i++) {
        const p = archPoint(i / 32, side);
        if (i) {
          const prev=archPoint((i - 1)/32,side);
          beam(prev,p,.94,cream,10);
          const edge=([x,y,v])=>[x,y,v+.899*side];
          beam(edge(prev),edge(p),.112,lamp,6);
        }
        if (i % 2 === 0 && i > 0 && i < 32) beam([p[0], 1.03, rail], p, 0.16, '#e7f1e9', 6);
        if (side === 1 && i >= 8 && i <= 24 && i % 4 === 0) {
          beam(p, archPoint(i / 32, -1), 0.42, cream);
        }
      }
    }
    vehicle(12, z + 1.73, false, 1, bus, true, 1);
    vehicle(40, z - 1.73, false, -1, '#f3bd55', false, 1);
    vehicle(-25, z - 1.73, false, -1, cream, false, 1);
    for(const x of [-48,-27,-25.7,-4,3.2,21,23,46,51]){
      const side=(x===-27 || x===-25.7 || x===3.2 || x===46) ? -1 : 1;
      person(x,1.15,z+side*4.097,side>0?0:Math.PI);
    }
  });

  api.plot('walk', () => {
    const z = 83.5;
    for (const [a, b] of [[-86, -31], [-5, 86]]) {
      const mid = (a + b) / 2, length = b - a;
      const segments = Math.round(length / 1.8);
      const rise = t => 0.12 + 4 * t * (1 - t) * 1.65;
      for (let i = 0; i < segments; i++) {
        const t = (i + 0.5) / segments;
        const pitch = Math.atan(6.6 * (1 - 2 * t) / length);
        box(a + t * length, rise(t) - 0.16, z, length / segments - 0.035, 0.32, 5.5,
          i % 3 ? '#e3b67d' : '#daa671', 0, 0, pitch);
      }
      const count = Math.round(length / 5);
      for (const side of [-1, 1]) {
        const edge = z + 2.56 * side;
        const point = (i, h) => [a + i * length / count, rise(i / count) + h, edge];
        for (let i = 0; i < count; i++) {
          beam(point(i, -0.37), point(i + 1, -0.37), 0.28, darkWood, 6);
          beam(point(i, 1.4), point(i + 1, 1.4), 0.16, timber, 6);
          beam(point(i, 1.21), point(i + 1, 1.21), .05, lamp, 6);
          for(const h of [.45,.83])beam(point(i,h),point(i+1,h),.041,metal,6);
        }
        for (let i = 0; i <= count; i++) beam(point(i, -0.34), point(i, 1.5), 0.13, darkWood, 6);
        for (const t of [0.25, 0.5, 0.75]) {
          const x = mid + (t - 0.5) * length;
          beam([x, -5, edge], [x, rise(t) - 0.24, edge], 0.45, darkWood);
        }
      }
      for (const [t, side] of [[.16,1],[.32,-1],[.45,1],[.57,-1],[.59,-1],[.76,1]]){
        person(a+length*t,rise(t),z+side*.85,side>0?0:Math.PI);
      }
    }
  });
}
