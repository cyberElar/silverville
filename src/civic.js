// Millimetres. +z faces the main entrance of each removable plot.
export function buildCivic(api) {
  const { box, cyl, ball, beam, tree, gable } = api;
  const ivory = '#fff4da', white = '#fffcf0', sand = '#e8d9b9', paving = '#e5decb';
  const glass = '#427682', deep = '#254f61', slate = '#496572', copper = '#409487';
  const clay = '#c85b3d', red = '#da3936', honey = '#efac42', lawn = '#97bc70';
  const floor = 0.36;

  function tile(x, z, w, d, color = paving) {
    box(x, floor / 2, z, w, floor, d, color);
  }
  function disc(x, bottom, z, radius, h, c, sides = 24) {
    cyl(x, bottom + h / 2, z, radius, radius, h, c, sides);
  }
  function grove(points) {
    for (const [x, z, height = 8, style = 0] of points) tree(x, z, height, floor, style);
  }
  function bench(x, z) {
    box(x, 1.05, z, 5, 0.45, 1.25, '#ae7144');
    for (const dx of [-1.85, 1.85]) box(x + dx, 0.68, z, 0.45, 0.68, 1, slate);
  }
  function pool(x, z, r) {
    disc(x, floor, z, r + 0.65, 0.72, white);
    disc(x, floor + 0.72, z, r, 0.05, '#63c3c7');
    disc(x, 1.13, z, 0.64, 2, ivory, 10);
    cyl(x, 3.25, z, r * 0.43, 0.55, 0.65, white, 16);
    disc(x, 3.58, z, r * 0.35, 0.09, '#63c3c7', 16);
  }
  // Warm/cool codes are reserved for a single piece of glazing. Lit and
  // unlit windows use the same mesh, local transform and reveal.
  const warm = '#ffce83', cool = '#ffdbad', accent = '#e9b668';
  function pane(x,y,z,w,h,yaw,tilt,glassColor,lighting) {
    box(x,y,z,w,h,0.032,lighting || glassColor,yaw,tilt);
  }
  function occupancy(x,b,z,level,bay,side,across) {
    const seed = Math.round(x*229 + b*71 + z*173) + level*389 + bay*131 + side*29 + across*83;
    const n = (Math.imul(seed ^ (seed >>> 16), 0x9e3779b1) >>> 24);
    return n < 26 ? warm : n < 42 ? cool : null;
  }
  // Use exactly the same frame centre lines for the fins and pane edges.
  // 'alongX' describes a facade parallel to x, facing either +z or -z.
  function facade(x,b,z,w,d,n,pitch,panes,gap,style) {
    const {school = false, medical = false, shopfront = false, stepped = false, enclosed} = style;
    for (const alongX of [true,false]) for (const side of [-1,1]) {
      const span = alongX ? w : d, depth = alongX ? d : w;
      const bays = Math.round(span/gap), step = span/bays;
      const face = side * (depth/2 + 0.033);
      const edge = school ? 1.195 : medical ? 1.095 : 0.105;
      const jamb = i => {
        if (i === 0 || i === bays) return edge;
        if (stepped && side === 1 && (i === 1 || i === bays-1)) return 0.265;
        return school ? 0.2 : 0.105;
      };
      for (let level=0;level<n;level++) {
        if (level===0 && alongX && side===1 && (shopfront||school)) continue;
        const bottom=b+level*pitch+(school?pitch*0.3:0.58);
        const top=b+(level+1)*pitch-(medical?(level%2 ? 0.68 : 0.5):0);
        for (let j=0;j<bays;j++) {
          const left=-span/2+j*step+jamb(j), right=-span/2+(j+1)*step-jamb(j+1);
          const offset=(left+right)/2;
          // Do not place glass behind attached wings, air bridges or canopies.
          if (enclosed?.(alongX,side,level,offset)) continue;
          // Keep entrances, signage and covered areas dark.
          const blocked = (medical && alongX && side===1 && Math.abs(offset)<7 && level>2)
            || (shopfront && !alongX && level===0);
          const lit=blocked ? null : occupancy(x,b,z,level,j,side,Number(alongX));
          pane(x+(alongX?offset:face),(bottom+top)/2,z+(alongX?face:offset),
            right-left-0.024,top-bottom-0.024,alongX?0:Math.PI/2,0,panes,lit);
        }
      }
    }
  }

  function ribbon(x, base, z, w, d, levels, pitch, wall, panes, spacing = 0) {
    const h = levels * pitch;
    box(x, base + h / 2, z, w, h, d, panes);
    for (let i = 0; i < levels; i++)
      box(x, base + pitch * (i + 0.15), z, w + 0.52, pitch * 0.3, d + 0.52, wall);
    for (const side of [-1, 1]) {
      for (const sign of [-1, 1])
        box(x + side * (w / 2 - 0.52), base + h / 2, z + sign * (d / 2 - 0.52),
          1.35, h, 1.35, wall);
      if (!spacing) continue;
      for (let i = 1, n = Math.round(w / spacing); i < n; i++)
        box(x - w / 2 + i * w / n, base + h / 2, z + side * d / 2, 0.4, h, 0.38, wall);
      for (let i = 1, n = Math.round(d / spacing); i < n; i++)
        box(x + side * w / 2, base + h / 2, z - d / 2 + i * d / n, 0.38, h, 0.4, wall);
    }
    if (spacing) facade(x,base,z,w,d,levels,pitch,panes,spacing,{school:true});
    box(x, base + h + 0.43, z, w + 1.1, 0.86, d + 1.1, wall);
    return base + h + 0.86;
  }
  function portal(x, face, w, h, color) {
    box(x, floor + h / 2, face, w * 0.63, h, 0.8, deep);
    box(x, floor + h / 2, face + 0.43, 0.24, h, 0.12, ivory);
    box(x, floor + h, face + 1.9, w, 0.7, 4.6, color);
    for (const s of [-1, 1]) box(x + s * (w / 2 - 0.5), floor + h / 2, face + 3.5, 0.55, h, 0.55, white);
  }
  function court(x, z, w, d, h, roof) {
    for (let i = 0; i < 3; i++)
      box(x, floor + 0.25 + 0.5 * i, z - i * 0.5, w + 3 - i, 0.5, d + 5 - i, sand);
    box(x, floor + 1.5 + h / 2, z - 2, w - 1, h, d - 3, ivory);
    const front = z + (d - 7) / 2;
    box(x, floor + 1.5 + h * 0.42, front + 0.05, w * 0.28, h * 0.84, 0.4, deep);
    for (let i = 0; i < 6; i++) {
      const col = x + (i / 5 - 0.5) * (w - 2.2);
      cyl(col, floor + 1.5 + h / 2, z + d / 2 - 0.35, 0.58, 0.75, h, white, 10);
      if (i !== 2 && i !== 3)
        box(col, floor + 1.5 + h * 0.54, front, 1.5, h * 0.54, 0.22, glass);
    }
    box(x, floor + h + 2, z, w + 1.3, 1, d + 1.3, white);
    gable(x, floor + h + 2.5, z, w + 1.5, 3.3, d + 1.5, roof);
  }

  api.plot('city', () => {
    tile(0, 0, 82, 65);
    // City hall, courthouse on the left and a secure low-rise jail on the right.
    court(0, -13, 26, 19, 12, copper);
    court(-29, -6, 18, 16, 9, clay);
    box(0, 21, -12, 10, 12, 10, ivory);
    box(0, 26.6, -12, 11, 1, 11, white);
    for (let side = 0; side < 4; side++) {
      const a = side * Math.PI / 2;
      const pt = (u, y, r) => [r * Math.sin(a) + u * Math.cos(a), y, -12 + r * Math.cos(a) - u * Math.sin(a)];
      beam(pt(0, 22, 5), pt(0, 22, 5.21), 3.32, deep, 20);
      beam(pt(0, 22, 5.2), pt(0, 22, 5.34), 2.84, white, 20);
      beam(pt(0, 22, 5.44), pt(1.2, 22.9, 5.44), 0.22, deep);
      beam(pt(0, 22, 5.44), pt(-0.9, 23.94, 5.44), 0.18, deep);
    }
    ball(0, 27, -12, 5.25, 5.7, 5.25, copper);
    disc(0, 32, -12, 0.22, 6.5, honey, 8);
    box(2.35, 36.6, -12, 4.7, 2.8, 0.26, clay);
    box(29, floor + 4, -11, 18, 8, 17, '#bcbcaf');
    box(29, floor + 8.45, -11, 19, 0.9, 18, slate);
    for (let i = 0; i < 6; i++) {
      box(22 + 2.8 * i, 6.2, -2.43, 1.55, 1.6, 0.2, deep);
      box(22 + 2.8 * i, 6.2, -2.28, 0.24, 1.6, 0.16, ivory);
    }
    portal(29, -2.46, 6.3, 4, slate);
    for (const s of [-1, 1]) {
      box(25 * s, floor + 0.14, 21, 26, 0.28, 16, lawn);
      grove([[17 * s, 17, 8], [34 * s, 17, 10], [34 * s, 26], [36 * s, -27], [18 * s, -27, 10, 1]]);
      bench(10 * s, 12);
      bench(10 * s, 22);
    }
    pool(0, 16, 5.6);
  });

  const graphite = '#30404a', silver = '#c6d2cd', bronze = '#bf9057';
  function plaza() {
    tile(0,0,82,65,'#d6d1c4');
    for (let i=-4;i<=4;i++) box(i*8,0.367,0,0.088,0.014,65,'#a9a8a1');
    for (let i=-3;i<=3;i++) box(0,0.37,i*8,82,0.02,0.088,'#a9a8a1');
  }
  function visitor(x,b,z) {
    const c = [clay,deep,white,honey,copper][Math.round(Math.abs(x*3+z*7))%5];
    const side = x%2 ? 1 : -1;
    for (const s of [-1,1]) {
      beam([x+s*.11,b+.77,z],[x+s*.11,b+.02,z+side*s*.16],.096,graphite,5);
      beam([x+s*.22,b+1.3,z],[x+s*.28,b+.82,z-side*s*.16],.083,c,5);
    }
    cyl(x,b+1.07,z,.25,.194,.74,c,6);
    ball(x,b+1.62,z,.194,.24,.19,'#bc8d67');
    ball(x,b+1.72,z,.21,.155,.21,'#46372f');
  }
  function planter(x,b,z,w,d) {
    box(x,b+0.39,z,w,0.78,d,'#c7bbac');
    box(x,b+0.81,z,w-0.3,0.12,d-0.28,'#638555');
    const n = Math.floor(w/1.8);
    for (let i=0;i<n;i++)
      ball(x-w/2+(i+0.5)*w/n,b+1.04,z,1.07,0.55+0.22*Math.cos(i),Math.min(0.8,d/2),i%2?'#568453':'#6b914c');
  }
  function mech(x,b,z,n) {
    box(x,b+1.08,z,n*3.35,2.16,5.4,graphite);
    for (let i=0;i<n;i++) {
      const dx=x+(i-(n-1)/2)*3.35;
      box(dx,b+2.2,z,3.1,0.23,5.2,silver);
      for (const dz of [-1.25,1.25]) {
        disc(dx,b+2.31,z+dz,1.06,0.15,graphite,10);
        disc(dx,b+2.46,z+dz,0.31,0.08,silver,8);
      }
    }
  }
  function shop(x,z,w,lit) {
    const bw=Math.min(1.5,w/6);
    // A storefront has independent sidelight panels and a transom over
    // the door. The opaque backplate masks the podium fins behind them.
    const face=z+0.83, sill=0.54, head=4.29;
    box(x,2.4,face-0.125,w,3.86,0.25,graphite);
    pane(x,2.065,face+0.04,2*bw-0.16,3.11,0,0,deep,null);
    pane(x,4.05,face+0.04,2*bw-0.16,0.42,0,0,glass,lit?cool:null);
    for (const s of [-1,1]) {
      box(x+s*bw,2.4,face+0.075,0.14,3.86,0.15,bronze);
      box(x+s*0.25,1.93,face+0.115,0.09,0.75,0.1,ivory);
      box(x+s*w*0.35,2.4,face+0.09,0.12,3.86,0.18,graphite);
      for (const [a,b] of [[bw+0.08,w*0.35-0.07],[w*0.35+0.07,w/2-0.1]])
        pane(x+s*(a+b)/2,(sill+head)/2,face+0.04,b-a,head-sill,0,0,'#487f90',lit?warm:null);
    }
    box(x,3.71,face+0.085,bw*2,0.17,0.17,bronze);
  }
  function curtain(x,b,z,w,d,n,pitch,panes,gap,fin=0.25,style={shopfront:true}) {
    const h=n*pitch;
    box(x,b+h/2,z,w,h,d,panes);
    for (let j=0;j<n;j++) {
      const y=b+j*pitch;
      box(x,y+0.23,z,w+0.18,0.46,d+0.18,graphite);
      box(x,y+0.52,z,w+0.21,0.12,d+0.21,silver);
    }
    for (const s of [-1,1]) {
      for (let i=0,count=Math.round(w/gap);i<=count;i++)
        box(x+w*(i/count-0.5),b+h/2,z+s*(d/2+fin*0.44),0.21,h,fin,i%4?silver:bronze);
      for (let i=0,count=Math.round(d/gap);i<=count;i++)
        box(x+s*(w/2+fin*0.44),b+h/2,z+d*(i/count-0.5),fin,h,0.21,i%4?silver:bronze);
    }
    facade(x,b,z,w,d,n,pitch,panes,gap,style);
    box(x,b+h+0.24,z,w+1.45,0.48,d+1.45,silver);
    return b+h+0.48;
  }

  api.plot('market', () => {
    plaza();
    function awning(x, y, z, width, color) {
      for (let i = 0; i < 9; i++) {
        const sx = x - width / 2 + (i + 0.5) * width / 9;
        const c = i % 2 ? ivory : color;
        box(sx,y,z,width/9,0.16,3.6,c,0,0.27);
        box(sx,y-0.72,z+1.73,width/9,0.54,0.19,c);
      }
    }
    function pergola(x,b,z,w,d) {
      for (const s of [-1,1]) {
        for (const j of [-1,1]) box(x+s*(w/2-0.42),b+1.94,z+j*(d/2-0.38),0.27,3.88,0.27,bronze);
        box(x,b+3.84,z+s*(d/2-0.38),w,0.27,0.3,graphite);
      }
      for (let i=0;i<w;i++) box(x-w/2+0.5+i,b+4.07,z,0.48,0.28,d,bronze,0,0,-0.22);
    }
    function table(x,b,z,umbrella) {
      disc(x,b,z,0.11,0.98,graphite,6);
      disc(x,b+0.98,z,1.22,0.16,ivory,12);
      for (const s of [-1,1]) {
        disc(x+s*1.75,b,z,0.13,0.55,graphite,6);
        disc(x+s*1.75,b+0.55,z,0.52,0.18,clay,8);
      }
      if (umbrella) {
        disc(x,b+1.14,z,0.08,2.1,bronze,6);
        cyl(x,b+3.42,z,0.3,2.46,0.77,ivory,8);
      }
    }
    // Linked glass pavilions flank a double-height entrance. The west
    // terrace has a cafe, the east terrace has shade and a planted edge.
    for (const side of [-1,1]) {
      const x=side*23;
      const b=curtain(x,floor,-18,28,18,2,4.9,'#487f90',3.5,0.25,{
        shopfront:true, enclosed:(alongX,s)=>!alongX && s===-side
      });
      for (const s of [-1,1]) {
        shop(x+s*7,-9,13.5,s===side);
        awning(x+s*7,4.85,-7.42,12.9,s===side?copper:clay);
        box(x+s*13.9,b+0.68,-18,0.19,1.36,18,bronze);
        box(x,b+0.68,-18+s*8.9,28,1.36,0.19,bronze);
      }
      planter(x,b,-25.22,24,1.92);
      pergola(x+side*5.3,b,-17.2,13,10);
      table(x+side*8.6,b,-17.2,false);
      table(x+side*2,b,-17.2,false);
      table(x-side*7,b,-16,true);
      visitor(x-side*3,b,-12);
      for (let i=-3;i<=3;i++) box(x+i*3.5,7.9,-8.4,0.21,4.4,0.88,bronze);
    }
    curtain(0,floor,-17.5,16.9,22.6,3,4.86,deep,2.8,0.57,{
      shopfront:true, enclosed:(alongX,s,level)=>!alongX && level<2
    });
    shop(0,-6.2,15.2,true);
    box(0,5.03,-4.2,17.2,0.63,5,graphite);
    box(0,4.94,-1.67,16.9,0.13,0.12,accent);
    for (const s of [-1,1]) {
      box(s*7.6,2.58,-2.3,0.33,4.52,0.33,bronze);
      box(0,16.68,-17.5+s*9,14,2.1,1.18,graphite);
      for (const x of [-5,-2.5,0,2.5,5]) box(x,16.65,-17.5+s*8.37,0.33,2,0.18,bronze);
    }
    // Three nested chevrons on the central entrance.
    for (const x of [-3,0,3]) for (const s of [-1,1])
      beam([x,12,-5.32],[x+s*1.33,9.35,-5.32],0.22,accent,6);
    mech(0,15.42,-17.5,3);
    for (let i=0;i<8;i++) {
      const x=[-30,-17,17,30][i%4], z=i<4?4:19;
      for (const dx of [-4,4]) for (const dz of [-2.6,2.6])
        box(x+dx,2.48,z+dz,0.23,4.24,0.23,graphite);
      box(x,1.13,z+1.9,8.6,1.54,2.25,'#926441');
      for (let j=0;j<6;j++) box(x-3.47+j*1.39,2.08,z+1.85,1.21,0.53,1.91,[honey,'#80aa43',clay][j%3]);
      box(x,4.65,z,10.31,0.36,6.88,bronze);
      box(x,4.91,z,9.84,0.17,6.43,ivory);
      awning(x,4.55,z+2.53,10.24,[clay,copper,graphite,honey][(i+(i>3?1:0))%4]);
      visitor(x+1,floor,z-0.8);
      visitor(x-2,floor,z+5.6);
    }
    pool(0,11,4.55);
    grove([[-37,28],[-8,28,9],[8,28,9],[37,28],[-8,2],[8,2]]);
    for (const x of [-6,6]) bench(x,18);
    for (const x of [-11,0,11]) table(x,floor,23,true);
    for (const [x,z] of [[-4,5],[-2,4],[5,15],[6,6],[-20,13],[27,13],[3,25],[13,9]])
      visitor(x,floor,z);
  });

  api.plot('hospital', () => {
    plaza();
    const top = curtain(-5,floor,-11,39,22,6,4.6,'#548695',2.6,0.61,{
      medical:true, enclosed:(front,s,i,u)=>s===1 && (front ? i<2 : i<3 && Math.abs(u)<6)
    });
    const wing = curtain(26,floor,-9,19,30,3,4.5,'#326071',3,0.52,{
      medical:true, enclosed:(front,s,i,u)=>!front && s===-1 && Math.abs(u+2)<6
    });
    const lobby = curtain(-5,floor,7,32,13,2,4.5,glass,2.71,0.49,{
      medical:true, shopfront:true, enclosed:(front,s)=>front && s===-1
    });
    for (const [x,z,w,d,n,p] of [[-5,-11,39,22,6,4.6],[26,-9,19,30,3,4.5],[-5,7,32,13,2,4.5]]) {
      for (let i=1;i<=n;i++)
        box(x, floor+i*p-0.28, z, w+1.75, i%2?0.44:0.8, d+1.75, white);
      for (const s of [-1,1]) for (const t of [-1,1])
        box(x+s*(w/2-0.53), floor+p*n/2, z+t*(d/2-0.53), 1.13, p*n, 1.13, white);
    }
    // Skylit link, two-storey arrival hall and a continuous drop-off canopy.
    box(15.5,6.5,-11,3.47,12.3,9,deep);
    box(15.5,12.9,-11,3.47,0.56,9.5,white);
    mech(26,wing,-16,3);
    planter(26,wing,2,16,2);
    planter(-5,lobby,12,29,2);
    for (const x of [-16,-11,2,7]) box(x,lobby+0.4,6,3.9,0.8,5.8,'#548695');
    shop(-5,13.5,12,true);
    box(-5,5.1,16,23,0.62,5.5,white);
    box(-5,5.07,18.79,23,0.49,0.12,red);
    for (const x of [-15,-11,1,5])
      box(x,2.56,17.5,0.34,4.52,0.34,silver);
    box(-5,4.73,18.32,20,0.15,0.19,accent);
    // Clear crest on both the entrance wall and the roof.
    box(-5, 20, 0.96, 11.3, 11.3, 0.7, white);
    for (let i = 0; i < 2; i++) {
      box(-5, 20, 1.42 + i * 0.08, i ? 8 : 2.8, i ? 2.8 : 8, 0.35, red);
      box(-16, top + 0.25 + i * 0.04, -11, i ? 11 : 3.7, 0.5, i ? 3.7 : 11, red);
    }
    disc(3, top, -11, 9.9, 0.7, slate, 32);
    disc(3, top + 0.7, -11, 8.55, 0.15, honey, 32);
    disc(3, top + 0.85, -11, 7.92, 0.15, slate, 32);
    for (const x of [0.3, 5.7]) box(x, top + 1.1, -11, 1.35, 0.2, 8.5, white);
    box(3, top + 1.1, -11, 4.1, 0.2, 1.4, white);
    for (let i=0;i<12;i++) {
      const a=i*Math.PI/6;
      disc(3+9.45*Math.sin(a),top+0.7,-11+9.45*Math.cos(a),0.24,0.31,accent,6);
    }
    box(0, floor + 0.05, 22, 81, 0.1, 7.4, '#777a78');
    for (let i=0;i<7;i++) box(-5,0.49,19.1+i*0.94,4.6,0.06,0.42,white);
    for (const z of [18.85,25.15]) box(0,0.51,z,81,0.05,0.12,honey);
    for (const [x,z] of [[-7,15],[-5.6,16],[-23,11],[8,15],[22,9],[12,28]])
      visitor(x,floor,z);
    for (const x of [-18, 14]) {
      box(x, 1.99, 22, 7.5, 3, 3.3, white);
      box(x + 2.59, 2.6, 22, 2.37, 1.2, 3.42, glass);
      box(x, 1.53, 22, 7.7, 0.52, 3.38, red);
      box(x + 0.8, 3.66, 22, 0.83, 0.44, 2.3, red);
    }
    grove([[-35, -23], [-35, -10], [-35, 4], [-29, 13], [21, 13], [33, 13], [-26, 28.8, 7], [26, 28.8, 7]]);
  });

  api.plot('campus', () => {
    tile(0, 0, 82, 65);
    // Primary school on the left, middle school on the right.
    ribbon(-20, floor, -14, 32, 14, 2, 4.2, ivory, glass, 5);
    gable(-20, floor + 9.26, -14, 16, 3.5, 34, clay, Math.PI / 2);
    portal(-20, -7, 12, 4, honey);
    const top = ribbon(21, floor, -16, 31, 20, 4, 4.25, white, deep, 5);
    ribbon(31, floor, 4, 11, 18, 3, 4.25, ivory, glass, 4);
    portal(15, -6, 11, 4, copper);
    for (const z of [-22, -17, -12])
      box(21, top + 0.63, z, 22, 0.32, 3.6, '#43647a', 0, 0.24);
    box(0, floor + 0.1, 15, 76, 0.2, 27, lawn);
    box(0, 0.62, 15, 5, 0.12, 27, paving);
    box(-19, 0.64, 14, 25, 0.16, 15, '#eec483');
    // Pyramidal climbing frame, slide and swings.
    for (const x of [-28, -24]) for (const z of [10, 14])
      box(x, 3.07, z, 0.47, 4.7, 0.47, copper);
    box(-26, 4, 12, 5, 0.5, 5, honey);
    cyl(-26, 6.5, 12, 0, 4, 2.4, red, 4);
    box(-20.75, 2.46, 12, 6.8, 0.44, 2.6, clay, 0, 0, -0.49);
    for (const x of [-15, -9]) for (const z of [13, 19])
      beam([x, 0.72, z], [x, 5.5, 16], 0.25, copper);
    beam([-15, 5.5, 16], [-9, 5.5, 16], 0.26, honey);
    for (const x of [-13, -11]) beam([x, 5.5, 16], [x, 1.7, 16], 0.12, deep);
    box(-12, 1.7, 16, 2.5, 0.35, 1.3, red);
    for (const z of [6, 12, 18]) {
      box(14.5, 1.01, z, 13, 0.9, 3, '#a16e49');
      for (const x of [10, 13, 16, 19]) ball(x, 1.58, z, 1.35, 0.69, 1.1, '#589354');
    }
    grove([[-31, -27], [-8, -27], [0, -10, 9], [0, -22, 9], [-35, 6], [-35, 23],
      [-6, 25], [28, 22], [36, 22], [12, 26]]);
    bench(-21, 25);
    bench(34, 16);
  });

  api.plot('sports', () => {
    tile(0, 0, 82, 65, lawn);
    ribbon(-6, floor, -23, 50, 12, 3, 4.1, ivory, glass, 5);
    portal(-6, -17, 12, 4.25, clay);
    ribbon(25, floor, -23, 11, 12, 4, 4.1, ivory, deep);
    // Capsule-shaped running track. Each lane marker shares a common centre line.
    const fieldZ = 9;
    function oval(r, level, color) {
      box(0, level - 0.07, fieldZ, 37, 0.14, r * 2, color);
      for (const x of [-18.5, 18.5]) disc(x, level - 0.19, fieldZ, r, 0.18, color, 48);
    }
    oval(21.5, 0.56, clay);
    oval(19.8, 0.62, ivory);
    oval(19.55, 0.68, clay);
    oval(18.1, 0.74, ivory);
    oval(17.85, 0.8, clay);
    oval(16.4, 0.86, '#65aa63');
    for (let x = -20; x <= 20; x += 10) box(x, 0.88, fieldZ, 5, 0.07, 24, '#74b666');
    const mark = (x, z, w, d) => box(x, 0.96, z + fieldZ, w, 0.08, d, white);
    mark(0, 0, 0.32, 24);
    disc(0, 0.93, fieldZ, 4.2, 0.09, white);
    disc(0, 1.02, fieldZ, 3.88, 0.05, '#65aa63');
    box(0, 1.09, fieldZ, 0.32, 0.07, 8, white);
    for (const s of [-1, 1]) {
      mark(0, s * 12, 48, 0.32);
      mark(s * 24, 0, 0.32, 24);
      mark(s * 17, 0, 0.32, 12);
      for (const a of [-1, 1]) {
        mark(s * 20.5, a * 6, 7, 0.32);
        box(s * 24, 2.23, fieldZ + a * 3, 0.39, 2.5, 0.39, white);
      }
      box(s * 24, 3.48, fieldZ, 0.45, 0.45, 6.35, white);
      for (const x of [-31, 31]) {
        disc(x, floor, fieldZ + s * 19.5, 0.29, 12.6, slate, 8);
        box(x, 13, fieldZ + s * 19.5, 4.1, 1.75, 0.75, white);
      }
    }
    grove([[-36, -24], [36, -24], [36, -14], [-36, -14]]);
  });

  api.plot('office', () => {
    plaza();
    // Ground-level shops wrap the common podium. A recessed arcade leads
    // to the two lobbies, leaving both riverside corners open to pedestrians.
    curtain(-17, floor, -10, 34, 34, 2, 4.4, '#326071', 3.4,0.25,{
      shopfront:true, enclosed:(front,s,i,u)=>!front && ((s===1 && Math.abs(u-4)<7.5) || (i===0 && u>14))
    });
    curtain(18, floor, -4, 28, 28, 2, 4.4, deep, 3.5,0.25,{
      shopfront:true, enclosed:(front,s,i,u)=>!front && ((s===-1 && Math.abs(u+2)<7.5) || (i===0 && (s===1||u>11)))
    });
    box(2, 6.98, -6, 6, 4.32, 11, glass);
    box(2, 4.83, -6, 6, 0.37, 11.5, bronze);
    box(2, 9.4, -6, 6, 0.48, 11.5, silver);
    for (const [x, z, w] of [[-17, 7, 34], [18, 10, 28]]) {
      for (let i = -1; i <= 1; i++) shop(x + i * w / 3, z, w / 3 - 0.7, i === 0);
      box(x, 4.62, z + 1.43, w + 0.5, 0.45, 3.3, graphite);
      box(x, 4.59, z + 3.1, w, 0.1, 0.08, accent);
      for (const dx of [-1, -1/3, 1/3, 1])
        box(x + dx * (w / 2 - 0.25), 2.39, z + 2.61, 0.33, 4.06, 0.33, bronze);
    }
    box(33.68, 4.62, -4, 3.7, 0.45, 27.8, graphite);
    for (let i = 0; i < 4; i++) {
      for (const sign of [-1,1])
        pane(32.033,2.6675,-14.5+7*i+sign*1.75,3.266,3.43,Math.PI/2,0,'#487f90',i===2?warm:null);
      box(34.64, 2.39, -17.2 + 7 * i, 0.29, 4.05, 0.29, bronze);
    }

    // The main tower's faceted envelope is built in three straight-sided
    // bands. Paired diagonal braces sweep half a bay per two floors.
    const X = -17, Z = -10, sides = 20, pitch = 3.91;
    const step = 2 * Math.PI / sides, start = 9.64;
    const radius = i => i < 6 ? 13.8 + 0.31 * i : i < 14 ? 15.66 - 0.19 * (i - 6) : 14.14 - 0.56 * (i - 14);
    const vertex = (i, u, offset = 0) => [
      X + (radius(i) + offset) * Math.sin(step * u), start + i * pitch, Z + (radius(i) + offset) * Math.cos(step * u)
    ];
    for (const [a, b, c] of [[0, 6, '#326071'], [6, 14, '#427682'], [14, 22, '#487f90']]) {
      cyl(X, start + (a + b) * pitch / 2, Z, radius(b), radius(a), (b - a) * pitch, c, sides);
      for (let j = 0; j < sides; ++j)
        beam(vertex(a, j), vertex(b, j), 0.13, graphite, 5);
    }
    for (let i = 0; i < 22; i++) {
      const belt = i === 6 || i === 14, y = start + i * pitch;
      const r = radius(i), r1 = radius(i+1);
      disc(X, y, Z, r + (belt ? 0.56 : 0.18), belt ? 0.85 : 0.32, belt ? bronze : graphite, sides);
      if (belt) disc(X, y + 0.82, Z, r + 0.38, 0.15, accent, sides);
      // In YXZ order, positive X tilt moves the top OUT on a widening
      // floor. Fit to the narrower edge of each tapered opening.
      const sill = belt ? 0.97 : 0.32;
      const mid = (pitch+sill)/2;
      const atHeight = dy => r+(r1-r)*dy/pitch;
      const ap = Math.cos(step/2), tilt = Math.atan((r1-r)*ap/pitch);
      const d = atHeight(mid)*ap+0.029;
      const paneWidth = 2*(Math.min(atHeight(sill),r1)*Math.sin(step/2)-0.15);
      const paneHeight = (pitch-sill-0.032)/Math.cos(tilt);
      for (let j = 0; j < sides; ++j) {
        const a = step * (j + 0.5);
        const shade = [deep,glass,'#548695','#487f90'][(i*37+j*13+i*j)%4];
        pane(X+d*Math.sin(a),y+mid,Z+d*Math.cos(a),paneWidth,paneHeight,a,tilt,shade,
          occupancy(X,start,Z,i,j,1,0));
      }
    }
    for (let j = 0; j < sides; j += 2) {
      for (let i = 0; i < 22; i += 2) {
        for (const sign of [-1, 1]) {
          const u = j + sign * i / 2;
          beam(vertex(i, u, 0.32), vertex(i + 2, u + sign, 0.32),
            sign === 1 ? 0.26 : 0.155, sign === 1 ? silver : bronze, 6);
        }
      }
    }
    // Sloping crown and screened rooftop machinery.
    const roofY = start + 22 * pitch;
    const tip = j => [X + 9.45*Math.sin(step*j), 103.3 - 4.58*Math.sin(step*j), Z + 9.45*Math.cos(step*j)];
    disc(X, roofY, Z, 9.96, 0.52, silver, sides);
    disc(X, roofY + 0.52, Z, 9.52, 0.18, graphite, sides);
    disc(X, roofY + 0.7, Z, 8.0, 2.19, deep, sides);
    disc(X, roofY + 2.89, Z, 8.16, 0.24, bronze, sides);
    mech(X, roofY + 3.13, Z, 2);
    for (let j = 0; j < sides; j++) {
      const crownFoot=vertex(22,j);
      crownFoot[1]=roofY+0.51;
      beam(crownFoot,tip(j), 0.24, silver);
      beam(tip(j),tip(j+1), 0.27, bronze);
      const [x, y, z] = tip(j + 0.5);
      const h = y - roofY - 0.92;
      box(x, roofY+0.75+h/2, z, 2.51, h, 0.28, '#548695', step*(j+0.5));
    }

    // The lower tower steps away from the river. Small gardens occupy
    // the terraces left by the two setbacks.
    let base = start;
    for (const [x,z,w,d,n] of [[18,-4,24,24,6],[16.8,-5.4,21,20,5],[15.6,-7,17,16,4]]) {
      const roof = curtain(x,base,z,w,d,n,3.88,'#326071',2.28,0.63,{stepped:true});
      box(x, roof + 0.08, z, w + 0.61, 0.16, d + 0.61, bronze);
      for (const side of [-1,1]) {
        box(x + side * (w/2-w/Math.round(w/2.28)), (base+roof)/2, z + d/2+0.69, 0.53, roof-base, 0.44, bronze);
        box(x + w/2+0.69, (base+roof)/2, z+side*(d/2-d/Math.round(d/2.28)), 0.44, roof-base, 0.53, bronze);
      }
      if (n > 4) {
        planter(x,roof + 0.16,z+d/2-0.84,w-2.8,1.52);
        for (const dz of [-6,-2,2,6])
          ball(x+w/2-0.58, roof+0.77, z+dz, 0.85, 0.93, 1.84, '#507c52');
      }
      base=roof+0.16;
    }
    mech(15.6,base,-7,3);
    planter(15.6,base,-1.6,13,2);
    // Public court with elliptical bronze fins standing in a reflecting pool.
    box(-17, 0.58, 20, 23, 0.42, 9, silver);
    box(-17, 0.82, 20, 22.25, 0.13, 8.25, glass);
    for (let i=-4;i<=4;i++) {
      const h=7.1+2.65*Math.cos(i*0.72);
      box(-17+i*1.54, 0.9+h/2, 20, 1.03, h, 0.23, bronze, i*0.5, 0, -0.17);
    }
    for (const x of [8,27]) {
      planter(x, floor, 23, 4.2, 13);
      for (const z of [19,27]) tree(x,z,7,1.18);
    }
    bench(-25,28);
    bench(-9,28);
    for (const x of [-37,37])
      for (const z of [-22,-10,2,14,26]) tree(x,z,8.2,floor,1);
    grove([[2,-24,9],[13,-24,9],[23,-24,9],[0,16],[0,26]]);
    for (const [x,z] of [[-21,12],[-19.8,12.3],[-5,18],[14,22],[16,21],[19,16],[32,12],[-20,29],[25,27]])
      visitor(x,floor,z);
  });
}
