function line(ctx, points) {
  ctx.beginPath();
  for (const p of points) ctx.lineTo(...p);
  ctx.stroke();
}

// Draw soft contact shadows under the footprint without adding printable geometry.
export function drawShadow(ctx, project, scale, { y, z, ramp }, ratio) {
  function footprint(x, y, length, opacity, blur, offset) {
    ctx.save();
    ctx.fillStyle = `rgba(30, 52, 82, ${opacity})`;
    ctx.filter = `blur(${Math.min(42, scale * blur * ratio)}px)`;
    ctx.translate(scale * offset * .5, scale * offset);
    ctx.beginPath();
    for (const [dx, dy] of [[0, 0], [length, 0], [length, 15], [0, 15]]) {
      ctx.lineTo(...project(x + dx, y + dy));
    }
    ctx.fill();
    ctx.restore();
  }
  footprint(0, 0, 78, .23, 1.35, 1.1);
  footprint(0, 0, 78, .34, .28, .24);
  if (y > 0) footprint(0, y, 78, .3 * (1 - Math.min(z / 6, 1)), .5, .35);
  if (ramp > 0) {
    footprint(-125, 0, 125, .25 * ramp, 1.5, 1.2);
    footprint(78, 0, 125, .25 * ramp, 1.5, 1.2);
  }
}

export function drawGuides(ctx, project, { yaw, pitch, y, z }, mode, width, height, arches, lift, english) {
  const angle = yaw * Math.PI / 180;
  const near = Math.cos(angle) >= 0 ? 0 : 15;
  const side = Math.sin(angle) >= 0 ? 78 : 0;
  const mobile = width <= 640;
  ctx.font = `600 ${mobile ? 12 : 14}px "Segoe UI", "Microsoft YaHei UI", sans-serif`;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.strokeStyle = '#396da9';
  ctx.lineWidth = 1.15;
  const center = project(39, 7.5, 0);
  const placed = [];
  function label(text, x, y) {
    const half = ctx.measureText(text).width / 2 + 9;
    if (x < half + 5 || x > width - half - 5 || y < (mobile ? 134 : 90) || y > height - 73 ||
        placed.some(([a, b, r]) => Math.abs(x - a) < half + r && Math.abs(y - b) < 30)) return false;
    placed.push([x, y, half]);
    ctx.fillStyle = '#f7fbff';
    ctx.beginPath();
    ctx.roundRect(x - half, y - 13, half * 2, 26, 6);
    ctx.fill();
    ctx.fillStyle = '#20579a';
    ctx.fillText(text, x, y);
    return true;
  }
  function dimension(p, q, text) {
    const d = Math.hypot(q[0] - p[0], q[1] - p[1]);
    if (d < ctx.measureText(text).width + 40) return;
    let nx = (q[1] - p[1]) / d, ny = (p[0] - q[0]) / d;
    if ((p[0] - center[0]) * nx + (p[1] - center[1]) * ny < 0) { nx *= -1; ny *= -1; }
    const at = (v, m) => [v[0] + m * nx, v[1] + m * ny];
    const gap = (mobile ? 21 : 25) + Math.abs(nx) * 15;
    const a = at(p, gap), b = at(q, gap);
    const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    if (Math.max(a[1], b[1]) > height - 65 || !label(text, ...mid)) return;
    const span = ctx.measureText(text).width / 2 + 12;
    for (const [base, tip, sign] of [[p, a, -1], [q, b, 1]]) {
      line(ctx, [at(base, 7), at(base, gap + 6)]);
      line(ctx, [tip, [mid[0] + sign * span * (b[0] - a[0]) / d, mid[1] + sign * span * (b[1] - a[1]) / d]]);
      ctx.beginPath();
      ctx.arc(...tip, 2.25, 0, 2 * Math.PI);
      ctx.fill();
    }
  }
  if (arches && (mode === 'assembled' || mode === 'exploded')) {
    const [u, v] = project(32, 14.25, z + .8 + lift + 30);
    label(english ? 'North · 30 mm' : '北拱 30 mm', u, v - 19);
  }
  if (mode === 'assembled') {
    dimension(project(0, near), project(78, near), '78 mm');
    if (!mobile && pitch > 10) dimension(project(side, 0), project(side, 15), '15 mm');
    return;
  }
  if (mode === 'exploded') {
    ctx.setLineDash([4, 4]);
    for (const x of [2.5, 75.5]) {
      for (const edge of [.75, 14.25]) {
        line(ctx, [project(x, edge, 5.8), project(x, edge, z)]);
        if (arches) line(ctx, [project(x, edge, z + .8), project(x, edge, z + .8 + lift)]);
      }
    }
    ctx.setLineDash([]);
  }
  if (mode === 'ramps') {
    if (mobile) dimension(project(-125, near), project(203, near), '328 mm');
    else {
      dimension(project(-125, near), project(0, near), english ? 'West 125 mm' : '西引道  125 mm');
      dimension(project(0, near), project(78, near), english ? 'Deck 78 mm' : '桥面  78 mm');
      dimension(project(78, near), project(203, near), english ? 'East 125 mm' : '东引道  125 mm');
    }
    return;
  }
  // Attach part names to the right-hand ends in either viewing direction.
  const end = Math.cos(angle) > 0 ? 78 : 0;
  const tags = [
    [english ? 'Upper' : '上层', project(end, y + 7.5, z + .8)],
    [english ? 'Lower' : '下层', project(end, 7.5, .8)],
  ];
  if (arches && mode === 'flat') {
    tags.push([english ? 'North · 30 mm' : '北拱 30 mm', project(end, 43.2, 1.2)],
              [english ? 'South · 22 mm' : '南拱 22 mm', project(end, 80.2, 1.2)]);
  }
  for (const [text, [x, v]] of tags) {
    const gap = mobile ? 10 : 28;
    if (label(text, x + gap + ctx.measureText(text).width / 2 + 9, v)) {
      line(ctx, [[x + 2, v], [x + gap, v]]);
    }
  }
}
