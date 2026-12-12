// Each of the two 86 × 69 mm plots uses its own centre as the origin.
export function buildEnergy(api) {
  const { box, cyl, ball, beam, tree, gable } = api
  const ivory = '#fffaf0', steel = '#728c96', metal = '#afbfbe'
  const glass = '#387188', ink = '#345268', rust = '#c16642', paint = '#ef6642'
  const paving = '#d8d8ca', teal = '#287f7a', yellow = '#f7ba4a'

  function turbine(x, height, phase) {
    const z = -22
    cyl(x, .55, z, 4.1, 4.5, .8, paving, 20)
    cyl(x, 1.2, z, 2.05, 2.3, .8, steel)
    cyl(x, (height + 1.5) / 2, z, .71, 1.67, height - 1.5, ivory, 16)
    cyl(x, 3, z, 1.63, 1.69, 1.8, teal, 16)
    box(x, height, z - .95, 2.65, 2.36, 4.9, ivory)
    box(x, height, z - 3.04, 2.68, 2.4, .48, paint)
    cyl(x, height, z + 1.68, .68, .68, .88, steel, 12, 0, Math.PI / 2)
    api.rotor(x, height, z + 2.45, () => {
      for (let i = 0; i < 3; ++i) {
        const angle = phase + i * 2 * Math.PI / 3
        const blade = (from, to, r1, r2, color) => {
          const mid = (from + to) / 2
          cyl(-mid * Math.sin(angle), mid * Math.cos(angle), 0,
            r2, r1, to - from, color, 7, angle)
        }
        blade(.7, 3.4, .36, .89, ivory)
        blade(3.4, 11.45, .89, .31, ivory)
        blade(11.45, 12.4, .31, .17, paint)
      }
      ball(0, 0, .18, 1.27, 1.27, 1.36, ivory)
      ball(0, 0, 1.21, .52, .52, .42, paint)
    })
  }

  function pvRack(x, z, alternating) {
    // All frame edges and printed cell lines share the panel's tilt.
    const tilt = .4, c = Math.cos(tilt), s = Math.sin(tilt)
    const strip = (dx, dz, w, d, h, normal, color) =>
      box(x + dx, 3.35 + normal * c - dz * s, z + normal * s + dz * c,
          w, h, d, color, 0, tilt)
    for (const dx of [-5.4, 5.4]) {
      box(x + dx, .44, z, 1.8, .44, 4.6, paving)
      box(x + dx, 1.93, z, .52, 2.8, .77, steel)
    }
    strip(0, 0, 16.4, 9.25, .55, 0, metal)
    strip(0, 0, 15.94, 8.75, .16, .34, alternating ? '#27567e' : '#336690')
    for (let i = -2; i <= 2; ++i) strip(i * 2.66, 0, .12, 8.75, .055, .44, '#a4cfd7')
    strip(0, 0, 15.97, .15, .06, .46, '#a4cfd7')
  }

  function transformer(x, z) {
    box(x, .86, z, 13, .95, 8.3, steel)
    box(x, 4, z, 9.5, 5.5, 5.5, '#8da3a3')
    for (const dx of [-5.48, 5.48]) {
      for (let i = -3; i <= 3; ++i) box(x + dx, 3.86, z + i * .88, 1.6, 4.3, .44, steel)
    }
    box(x, 6.85, z, 10, .55, 6, metal)
    for (const dx of [-3, 0, 3]) {
      cyl(x + dx, 8.39, z, .36, .46, 2.7, ink, 8)
      for (let i = 0; i < 3; ++i) cyl(x + dx, 7.58 + i * .67, z, .47, .76, .42, rust, 8)
    }
  }

  api.plot('utility', () => {
    box(0, .1, 0, 83, .2, 66, '#acc990')
    box(0, .25, -12.5, 74, .15, 3.5, paving)
    box(17.5, .25, 11, 3.7, .15, 44, paving)
    for (const x of [-26.5, 0, 26.5]) {
      box(x, .245, -16.5, 3.25, .14, 5.3, paving)
      turbine(x, x === 0 ? 42 : 38, .32 + x * .024)
    }
    for (const x of [-38, -34, -18, -11, 11, 18, 34, 38]) {
      tree(x, -28.6 + 1.2 * Math.cos(x), 6 + Math.abs(x) % 3, .2, 1)
    }
    for (const x of [-31, -12.4, 6.2]) {
      for (const z of [-3, 9.7, 22.4]) pvRack(x, z, z > 9 && z < 20)
    }
    box(30, .33, 10.55, 20, .32, 38, paving)
    transformer(30, 3.7)
    transformer(30, 15.2)
    // Switchyard busbars, cable gantry and inverter cabinets.
    for (const x of [23, 37]) cyl(x, 6.4, -4, .24, .36, 12, steel, 8)
    box(30, 12.52, -4, 15.5, .59, .58, steel)
    for (const x of [27, 30, 33]) {
      cyl(x, 11.75, -4, .5, .4, 1.56, ivory, 8)
      beam([x, 11, -4], [x, 9.7, 3.7], .1, ink)
    }
    for (const x of [24, 30, 36]) {
      box(x, 2.6, 24.7, 4.6, 4.3, 4, ivory)
      box(x, 4.9, 24.7, 4.95, .4, 4.3, teal)
      box(x, 3.45, 26.73, 2.75, .68, .1, ink)
    }
    for (const x of [-37, -24, -10, 3, 12, 23, 37]) tree(x, 30.8, 4.7, .2)
  })

  function digester(x, z, r) {
    cyl(x, .9, z, r + .7, r + 1.1, .92, paving, 24)
    cyl(x, 5.06, z, r, r, 7.5, '#ecdfbf', 24)
    for (const y of [2, 7.75]) cyl(x, y, z, r + .15, r + .15, .55, teal, 24)
    ball(x, 8.2, z, r, r * .68, r, '#67a45e')
    cyl(x, 8.7, z, r + .23, r + .23, .5, '#357861', 24)
    cyl(x, 8.4 + r * .68, z, .9, 1.24, .76, teal)
    for (const dx of [-.6,.6]) box(x + dx, 5.35, z + r + .35, .13, 9.6, .16, steel)
    for (let j = 0; j < 9; ++j) box(x, 1.5 + j, z + r + .35, 1.26, .12, .15, steel)
  }

  function stack(x, z, h) {
    cyl(x, 1.5, z, 3.3, 3.7, 2.3, steel)
    const radius = y => 2.57 - y / h
    const bands = [2.5, h - 10, h - 8, h - 6, h - 4, h - 2, h]
    for (let i = 1; i < bands.length; ++i) {
      const a = bands[i - 1], b = bands[i]
      cyl(x, (a + b) / 2, z, radius(b), radius(a), b - a, i % 2 ? ivory : paint, 16)
    }
    cyl(x, h + .2, z, 1.75, 1.75, .4, steel, 16)
    cyl(x, h + .45, z, 1.26, 1.26, .14, ink)
  }

  function container(x, z, y, color) {
    box(x, y + 2.05, z, 12.5, 4.1, 4.7, color)
    for (let i = -5; i <= 5; ++i) box(x + i, y + 2.05, z, .2, 4.1, 4.89, color)
    for (const dz of [-1, 1]) box(x + 6.32, y + 2.05, z + dz, .17, 3.7, .2, ivory)
  }

  api.plot('industry', () => {
    box(0, .11, 0, 83, .22, 66, '#abc78f')
    box(0, .29, .45, 79.6, .24, 6.7, paving)
    box(-19.5, .31, -17, 40, .22, 25, '#d0d6bf')
    digester(-29, -18.5, 8.6)
    digester(-9, -16, 7.6)
    // Gas collection main joins the two digester yards to the CHP hall.
    for (const x of [-29, -9, 6]) {
      const z = x === -29 ? -10.4 : x === -9 ? -8.8 : -8.7
      beam([x, 5.1, z], [x, 5.1, -5], .46, yellow)
      cyl(x, 2.76, -5, .24, .24, 4.7, steel, 8)
    }
    beam([-29, 5.1, -5], [6, 5.1, -5], .47, yellow)
    box(21.5, .35, -17.6, 36, .36, 26.4, paving)
    for (const x of [13, 27]) {
      stack(x, -25, x === 13 ? 33 : 29)
      beam([x, 4.1, -25], [x, 4.1, -18], 1.22, metal)
    }
    box(20, 5.53, -13.35, 31, 10.1, 12, rust)
    box(20, 10.67, -13.35, 32, .8, 13, ivory)
    box(20, 11.16, -13.35, 30.6, .32, 11.6, steel)
    for (const x of [9, 16.3, 23.6, 30.9]) {
      box(x, 6.6, -7.29, 5.7, 4.68, .28, glass)
      box(x, 6.6, -7.06, .26, 4.7, .21, ivory)
      box(x, 11.9, -13.35, 5.18, 1.4, 6.3, metal)
      cyl(x, 12.7, -13.35, 1.93, 1.93, .34, ink, 16)
      for (const angle of [0, Math.PI / 2]) box(x, 12.93, -13.35, 3.5, .2, .45, steel, angle)
    }
    box(0, .31, 17.8, 79, .26, 26.6, '#b8c4c1')
    // Two parallel workshop bays with rooflights and recessed roller doors.
    for (const x of [-27.7, -10.2]) {
      box(x, 5, 13.5, 17.4, 9.15, 16, ivory)
      gable(x, 9.53, 13.5, 17.5, 3.8, 17.2, teal)
      box(x, 13.36, 13.5, 2.7, .6, 15.7, '#a8dce1')
      box(x, 4.2, 21.55, 8.4, 7.52, .28, ink)
      for (let r = 0; r < 5; ++r) box(x, 7.6 - r * .86, 21.75, 7.92, .73, .18, steel)
      box(x, 8.28, 22.25, 10.6, .4, 2.41, rust)
      box(x, .82, 22.33, 9.7, .9, 1.7, metal)
      for (const dx of [-5, 5]) box(x + dx, .49, 26.6, .22, .1, 7.6, ivory)
    }
    for (const z of [8.1, 13.4, 18.7]) box(-1.42, 6.57, z, .33, 2.95, 4.36, glass)
    container(11, 9, .44, '#ae5536')
    container(11, 9, 4.54, '#e7a34f')
    container(26, 9, .44, '#40848f')
    container(26, 15, .44, '#bb6745')
    for (const x of [12, 24, 35]) {
      box(x, .34, 32, 6, .24, 2.5, paving)
      for (const dx of [-1.8, 1.8]) box(x + dx, .51, 29.2, .17, .14, 4, ivory)
    }
    for (const x of [-37, -34, -21, -17, -4, 3, 18, 29]) tree(x, 31, 4.4, .28)
    for (const x of [-36, -23, -14, -4, 2]) tree(x, -30, 6.3, .23, 1)
  })
}
