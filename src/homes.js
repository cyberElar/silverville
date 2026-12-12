// Plot coordinates and dimensions are in millimetres. All repeatable rows fit
// on a single 82 × 65 mm mat, allowing a border in the 86 × 69 mm block.
const cream = '#f2efe6';
const stone = '#ccc7b9';
const glass = '#427682';
const lawn = '#98b879';
const clay = ['#a75541', '#c5785a', '#ba6b52', '#9e5c4e'];
const slate = ['#536470', '#46535b', '#66737b'];
const walls = [cream, '#d9cab4', '#e6d8c7', '#f3eee5'];
const panes = [glass, '#548695', '#254f61', '#487f90', '#326071'];
const bronze = '#76614d';
const rail = '#413f39';
const ground = 0.22;

// The pane itself carries the room colour. No secondary light mesh or UV grid
// can shift relative to a window when a plot is moved or a storey steps back.
function glazing(id) {
  let k = Math.imul(id ^ 0x4b9d5a21, 0x9e3779b1);
  k = Math.imul(k ^ (k >>> 16), 0x85ebca6b);
  k = (k ^ (k >>> 13)) >>> 0;
  if (k % 4 === 0) return k & 16 ? '#ffce83' : '#ffdbad';
  return panes[k % panes.length];
}

export function buildHomes(api) {
  const { box, gable, tree, cyl } = api;
  const count = { detached: 0, town: 0, flats: 0 };

  function lawnMat() {
    box(0, ground / 2, 0, 82, ground, 65, lawn);
  }

  function lowRise(terrace, variant) {
    lawnMat();
    const pitch = terrace ? 7.2 : 7.6;
    const width = terrace ? pitch : 5.2;
    const depth = terrace ? 6 : 5.4;
    // Pair facing rows around shared lanes, with a garden between rear walls.
    const rows = [-27, -14.4, -0.8, 11.8, 25.4];
    box(0, 0.25, 0, 3.4, 0.10, 65, stone);
    for (const lane of [-20.7, 5.5, 31.7]) {
      box(0, 0.28, lane, 82, 0.12, lane > 30 ? 1.6 : 3.6, '#e4dfd4');
      if (lane < 30) box(0, 0.33, lane, 82, 0.10, 2.4, '#a29e94');
    }
    for (const z of [-7.6, 18.6]) {
      for (const x of [-21, 21]) box(x, 0.66, z, 37, 0.9, 0.95, '#67804c');
    }

    for (const [row, z] of rows.entries()) {
      const face = row % 2 ? -1 : 1;
      for (const side of [-1, 1]) {
        const group = row + variant + (side === 1 ? 2 : 0);
        const slateRow = terrace ? (group % 4 !== 0) : group % 5 === 2;
        for (let col = 0; col < 5; col++) {
          const x = side * (5.8 + col * pitch);
          const key = group * 7 + col * 3;
          const height = terrace ? 7.4 : (key % 5 === 0 ? 4.6 : 5.6);
          const roofHeight = terrace ? 2.1 : 1.85;
          const roof = slateRow ? slate[(col + group) % slate.length] : clay[key % clay.length];
          const front = z + face * depth / 2;
          const back = z - face * depth / 2;
          const doorX = x + 1.28 * side;
          box(x, ground + height / 2, z, width, height, depth, walls[key % walls.length]);
          box(x, ground + height - .08, z, terrace ? width : width + .5,
            .16, depth + .6, '#5a514a');
          const roofWidth = terrace ? width : width + .55;
          gable(x, ground + height, z, roofWidth, roofHeight, depth + .7, roof);
          // The rack sits on the slope opposite the chimney.
          if ((col + variant + row) % 4 === 0) {
            const tilt = -side * Math.atan2(roofHeight, roofWidth/2);
            for (const dz of [-1.12, 1.12]) {
              box(x + side*roofWidth/4, ground + height + roofHeight/2 + .13, z + dz,
                roofWidth*.42, .13, 2.1, '#324c5e', 0, 0, tilt);
            }
          }
          if (terrace || key % 3 === 1) {
            box(x - 1.22 * side, ground + height + 1.55, z - 1.23 * face,
              0.85, 2.3, 0.95, '#875849');
          }

          const room = (terrace ? 2000 : 0) + variant*400 + row*80
            + (side === 1 ? 40 : 0) + col*8;
          box(doorX, ground + 1.05, front, 1.15, 2.1, 0.20, '#5c4940');
          box(x - 1.04*side, ground+1.58, front+.05*face, width*.38, 1.35, .10, glazing(room));
          for (const street of [true, false]) {
            const outer = street ? front : back;
            const dir = street ? face : -face;
            const wy = ground + height - 1.44;
            const paneWidth = (width*(street ? .64 : .61) - .14)/2;
            const paneHeight = street ? 1.35 : 1.32;
            box(x,wy,outer+.09*dir,.14,paneHeight,.18,cream);
            for (const leaf of [-1,1]) {
              const px = x + leaf*(paneWidth + .14)/2;
              const id = room + (street ? 1 : 3) + (leaf === 1 ? 1 : 0);
              box(px,wy,outer+.05*dir,paneWidth,paneHeight,.10,glazing(id));
            }
          }
          box(doorX, 0.26, front + 1.45 * face, 1.36, 0.1, 2.9, '#d6ccbc');
          box(doorX, ground + 2.28, front + .36 * face, 1.76, .15, 1.02, bronze);
          if (terrace) {
            box(x, ground + height - 2.27, front + 0.31 * face, 5.1, 0.29, 0.94, cream);
            box(x, ground + height - 1.53, front + .71 * face, 5.1, .1, .1, rail);
            for (const end of [-2.45, 2.45])
              box(x + end, ground + height - 1.87, front + .71 * face, .11, .65, .1, rail);
            box(x - 2.81 * side, ground + height / 2, front, 0.6, height, 0.35, '#9e6f53');
            count.town++;
          } else {
            for (const dir of [-1,1])
              box(x+dir*(width/2+.05),ground+2.23,z,.10,1.6,1.44,glazing(room+(dir===1 ? 5 : 6)));
            count.detached++;
          }
          if ((col + row + variant) % 3 === 0) {
            tree(x - 2.48 * side, z + 3.9 * face, 4.9 + (key % 4) * 0.62, ground, key % 2);
          }
        }
      }
    }
  }

  function tower(x, z, floorHeight, accent, setback) {
    const floors = 10;
    const bay = 4.8;
    const bays = 5;
    const width = bays * bay;
    const depth = 13;
    const podium = ground + 0.64;
    const height = floors * floorHeight;
    const top = podium + height;
    box(x, ground + 0.32, z, width + 3, 0.64, depth + 3.4, stone);
    // Two volumes share a structural grid. Pull the upper floors back at
    // both ends to give the setback level a continuous planted terrace.
    const recess = 1.5;
    for (const [start, end, half] of [[0, setback, depth/2], [setback, floors, depth/2-recess]]) {
      const mid = podium + (end + start) * floorHeight/2;
      const rise = (end-start)*floorHeight;
      box(x, mid, z, width, rise, 2*half, '#dddbd3');
      for (const side of [-1, 1]) {
        const edge = x + side*width/2;
        const wallZ = z + side*half;
        // Pale concrete piers frame pairs of dark bronze casements.
        for (let j = 0; j <= bays; ++j) {
          const xx = x - width/2 + j*bay;
          box(xx, mid, wallZ, j===0 || j===bays ? .66 : .41, rise, .94, cream);
          if (j < bays) box(xx + bay/2, mid, wallZ + side*.23, .15, rise, .18, bronze);
        }
        box(edge, mid, z+half*.52, .52, rise, 3.5, accent);
        for (let j=0; j<6; ++j)
          box(edge+side*.45, mid, z+half*.52+(j-2.5)*.55, .6, rise, .14, bronze);
        for (const dz of [-3.1,-1,.7])
          box(edge+side*.23,mid,z+dz,.24,rise,.14,cream);
      }
    }

    const style = setback + (x>0 ? 1 : 0);
    const towerId = (setback-7)*2 + (x>0 ? 1 : 0);
    for (let level = 0; level < floors; level++) {
      const y = podium + level * floorHeight;
      const terrace = level === setback;
      const half = depth/2 - (level >= setback ? recess : 0);
      const windowY = y + floorHeight*.5;
      const room = 4000 + (towerId*floors + level)*32;
      for (let unit = 0; unit < bays; unit++) {
        const cx = x + (unit - 2) * bay;
        for (const face of [-1,1]) {
          // Leave the lobby's front opening clear of residential glazing.
          if (level === 0 && face === 1 && unit === 2) continue;
          for (const leaf of [-1,1]) {
            const outside = leaf < 0 ? unit === 0 : unit === bays-1;
            const inner = .15/2;
            const outer = bay/2 - (outside ? .66 : .41)/2;
            const id = room + unit*4 + (face>0 ? 2 : 0) + (leaf>0 ? 1 : 0);
            box(cx+leaf*(inner+outer)/2, windowY, z+face*(half+.095),
              outer-inner, floorHeight*.78, .19, glazing(id));
          }
        }
        count.flats++;
      }
      for (const face of [-1, 1]) {
        const facade = z + face*half;
        // Narrow ends follow the same side mullions even above the setback.
        const openings = [[Math.max(-half+.50,-4.62),-3.17],[-3.03,-1.07],[-.93,.63]];
        for (const [j,[left,right]] of openings.entries()) {
          box(x+face*(width/2+.085),windowY,z+(left+right)/2,.17,
            floorHeight*.78,right-left,glazing(room+20+(face>0 ? 3 : 0)+j));
        }
        box(x, y+.18, facade, width+.84, .38, 1.18, cream);
        if (level===0) continue;
        const sign = ((Math.floor((level+style)/3) % 2) ? 1 : -1) * face;
        const modules = terrace ? bays : 3;
        const span = modules * bay;
        const deck = terrace ? 3.15 : 1.65;
        const bx = terrace ? x : x + sign*bay;
        const lip = facade + face*(deck-.09);
        box(bx,y+.20,facade + face*deck/2,span+.26,.46,deck,cream);
        box(bx,y+.74,lip,span,.55,.12,'#89a7a3');
        box(bx,y+1.56,lip,span+.12,.12,.16,rail);
        for (let post=0;post<=modules*2;++post)
          box(bx-span/2+post*bay/2,y+1.01,lip,.115,1.13,.17,bronze);
        for (const end of [-1,1])
          box(bx + end*span/2,y+1.56,facade + face*deck/2,.12,.12,deck,rail);
        if ((level+style+face)%3===0 || terrace) {
          const px = bx + sign*(span/2 - 2.2);
          box(px, y+1.02, lip-face*.5, 4.1, 1.18, .84, accent);
          box(px, y+1.84, lip-face*.5, 4.15, .53, .9, '#54824c');
          box(px-sign, y+2.17, lip-face*.48, 1.33, .42, .85, '#75a35a');
          if (terrace) {
            box(x-sign*7,y+.97,lip-face*.68,8.74,1.09,1.14,stone);
            box(x-sign*7,y+1.8,lip-face*.68,8.74,.89,1.13,'#508458');
          }
        }
      }
    }
    // A glazed entrance, then a small mechanical penthouse,
    // screened air handlers, planted roof edge and solar panels.
    for (const side of [-1,1])
      box(x+side*.895,podium+1.9,z+7.19,1.66,3.8,.16,panes[2]);
    box(x,podium+1.9,z+7.19,.13,3.8,.28,bronze);
    box(x,podium+4.04,z+7.96,6.3,.4,2.4,accent);
    box(x,podium+3.88,z+9.16,6.0,.14,.14,bronze);
    for (const side of [-1,1]) {
      box(x+side*2.85,podium+1.95,z+8.75,.21,3.9,.21,bronze);
      box(x,top+.96,z+side*5.83,24.8,1.05,.31,cream);
      box(x+side*12.25,top+.96,z,.31,1.05,11.62,cream);
    }
    box(x,top+.26,z,width+1.4,.52,depth-.68,cream);
    box(x,top+.55,z,width+.1,.125,11.5,'#a2a7a1');
    box(x-7.35,top+1.93,z-2.5,6.1,2.84,4.7,'#dfd9cc');
    box(x-7.35,top+3.5,z-2.5,6.6,.44,5.2,accent);
    for(let i=0; i<5; ++i) box(x-7.35,top+1.14+.38*i,z-.08,4.86,.19,.24,rail);
    for(const dx of [-8.8,-5.9]) {
      box(x+dx,top+1.16,z+1.71,2.56,1.17,2.42,'#bec2bb');
      cyl(x+dx,top+1.81,z+1.71,.94,.94,.14,rail,10);
      cyl(x+dx,top+1.92,z+1.71,.27,.27,.1,stone,8);
      for (const rot of [0,1.57]) box(x+dx,top+1.91,z+1.71,1.75,.055,.14,stone,rot);
    }
    box(x-7.13,top+1.01,z+4.32,8.11,.91,1.71,cream);
    box(x-7.13,top+1.68,z+4.32,8.2,.65,1.83,'#62934b');
    for (let col = 0; col < 4; col++) {
      for (const dz of [-2.45, 2.45]) {
        box(x-.9+col*3.21,top+1.10,z+dz,2.92,.27,4.45,'#294354',0,.14);
        box(x-.9+col*3.21,top+.94,z+dz-1.6,2.62,.77,.26,bronze);
      }
    }
  }

  function apartmentCourt(mirror) {
    lawnMat();
    const park = 22 * mirror;
    const entry = -park;
    for (const z of [-4, 29]) box(0, 0.26, z, 82, 0.14, 3.2, '#ded5c5');
    box(0, 0.29, 0, 3.8, 0.16, 65, stone);
    for (const x of [-22, 22]) box(x, 0.27, 9.75, 2.9, 0.14, 41.5, '#ded5c5');
    tower(entry, -17, 5.6, '#98694e', 7);
    tower(park, -17, 5.14, '#597970', 8);
    tower(entry, 14, 4.82, '#a47a50', 9);

    // Shared courtyard and bench ring on the open fourth corner.
    cyl(park, 0.38, 12.5, 10.5, 10.5, 0.16, '#d4ba94', 24);
    cyl(park, 0.48, 12.5, 7.3, 7.3, 0.16, '#89a965', 24);
    tree(park, 12.5, 12, 0.56);
    for (const dx of [-5, 5]) {
      for (const dz of [-5, 5]) tree(park + dx, 12.5 + dz, 7.3, 0.54);
      box(park + dx * 1.83, 0.89, 12.5, 1.2, 0.94, 4.1, '#a5734d');
    }
    for (const x of [-1, 1]) {
      for (const z of [-22, -12, 5, 19, 26]) tree(x * 5.1, z, 8.5, ground, z === 5 ? 1 : 0);
      for (let j = 0; j < 6; j++) tree(x * (5 + 5.9 * j), -29, 7.5, ground, j % 2);
    }
    for (const dx of [-13, 13]) {
      for (const z of [1, 15, 24]) tree(park + dx, z, 8.4, ground);
    }
  }

  for (let i = 1; i <= 4; i++) api.plot('houses' + i, () => lowRise(false, i));
  for (let i = 1; i <= 2; i++) api.plot('town' + i, () => lowRise(true, i));
  api.plot('flats1', () => apartmentCourt(1));
  api.plot('flats2', () => apartmentCourt(-1));
  return count;
}
