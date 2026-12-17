"""T2 双拱桥。所有坐标均为原城区世界米。"""

import math as _m
from bisect import bisect_right as _right


# 供基础桥体和精修共用。里程从下层桥面西端算起，横距从道路中心算起。
SPRING = 5.35
BRACES = (.205, .34, .49, .64, .80)


def station(length, t):
    return SPRING + (length - 2*SPRING)*t


def crown(point, length, half, t, side):
    f = 4*t*(1-t)
    z = 1.02 + (36.8 if side > 0 else 25.8)*f*(1-side*.43*(2*t-1))
    return point(station(length, t), side*(half+.16-2.86*f*f), z)


def _add(a, b, scale=1):
    return tuple(x + y * scale for x, y in zip(a, b))


def _unit(a, b):
    length = _m.dist(a, b)
    return tuple((y - x) / length for x, y in zip(a, b))


def _cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w - z*v, z*u - x*w, x*v - y*u


def _plate(k, outline, thickness, mat, tier=1):
    """Extrude a convex outline, including mirrored plates on the other bank."""
    a, b, c = outline[:3]
    normal = _cross(_unit(a, b), _unit(a, c))
    if sum(x*y for x, y in zip(normal, thickness)) < 0:
        outline = outline[::-1]
    n = len(outline)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, j+n, i+n))
    k.mesh(outline + [_add(p, thickness) for p in outline], faces, mat, tier=tier)


def _alignment(plan):
    # crossings._span clips each segment to the piecewise-linear banks, then
    # continues six metres inland. Retain the bend at (84.4083, 113.2566).
    road = plan['roads'][2]
    if road['name'] != 'arch':
        raise ValueError('T2 requires the original arch road')
    pts, river = road['points'], plan['river']
    stations, banks = [0.0], []
    for a, b in zip(pts, pts[1:]):
        length = _m.dist(a, b)
        stations.append(stations[-1] + length)
        if min(a[0], b[0]) > 260 or max(a[0], b[0]) < -260:
            continue
        dx, dy = b[0]-a[0], b[1]-a[1]
        for lo, hi in zip(river, river[1:]):
            if lo[1] > max(a[1], b[1]) or hi[1] < min(a[1], b[1]):
                continue
            for col in (0, 2):
                slope = (hi[col]-lo[col]) / (hi[1]-lo[1])
                if abs(dx-slope*dy) < 1e-9:
                    continue
                t = (lo[col]-a[0]+slope*(a[1]-lo[1])) / (dx-slope*dy)
                if 0 <= t <= 1 and lo[1]-1e-7 <= a[1]+dy*t <= hi[1]+1e-7:
                    banks.append(stations[-2] + t*length)
    if len(banks) < 2:
        raise ValueError('No T2 river span')
    start, end = min(banks)-6, max(banks)+6
    knots = [0.] + [s-start for s in stations if start < s < end] + [end-start]

    def xy(s):
        i = _right(stations, start+s)-1
        t = (start+s-stations[i]) / (stations[i+1]-stations[i])
        return tuple(a+(b-a)*t for a, b in zip(pts[i], pts[i+1]))

    def point(s, v, z):
        x, y = xy(s)
        u, w = _unit(xy(s-.001), xy(s+.001))
        return x-w*v, y+u*v, z

    return point, knots, road['w']/2 + road['sw']


def _flange(k, origin, axis):
    # Turned, through-bored splice on the existing 404 mm OD cross tube.
    # The shoulders, parting groove and two tapered weld necks form one skin.
    u = _unit((0, 0, 0), _cross(axis, (0, 0, 1)))
    v = _cross(axis, u)

    def radial(angle):
        return _add(tuple(x*_m.cos(angle) for x in u), v, _m.sin(angle))

    profile = [(-.26, .211), (-.084, .246), (-.084, .333), (-.012, .333),
               (-.012, .303), (.012, .303), (.012, .333), (.084, .333),
               (.084, .246), (.26, .211), (.26, .185), (-.26, .185)]
    n = 16
    vertices, faces = [], []
    for i, (s, r) in enumerate(profile):
        base = _add(origin, axis, s)
        nxt = (i+1) % len(profile)
        for j in range(n):
            vertices.append(_add(base, radial(_m.tau*j/n), r))
            h = (j+1) % n
            faces.append((i*n+j, i*n+h, nxt*n+h, nxt*n+j))
    k.mesh(vertices, faces, 'steel', tier=0)
    for j in range(8):
        p = _add(origin, radial(_m.tau*j/8), .286)
        for sign in (-1, 1):
            k.beam(_add(p, axis, sign*.082), _add(p, axis, sign*.119),
                   .029, 'iron', n=6, tier=2)


def _bracing(k, point, length, half):
    for t in BRACES:
        a, b, c = (crown(point, length, half, u, side)
                   for u, side in ((t, -1), (t, 1), (t+.071, 1)))
        main, tie = _unit(a, b), _unit(a, c)
        # The two members diverge by as little as 17 degrees. Keep the
        # southern splice past their fork, with a web in the actual V plane.
        normal = _unit((0, 0, 0), _cross(main, tie))
        web = [_add(_add(a, axis, s), normal, -.025)
               for axis, s in ((main, .94), (main, 1.55), (tie, 1.55), (tie, .94))]
        _plate(k, web, tuple(.05*x for x in normal), '#284759', 0)
        _flange(k, _add(a, main, 1.99), main)
        _flange(k, _add(b, main, -1.39), main)
        for end, sign in ((a, 1), (c, -1)):
            p = _add(end, tie, sign*1.72)
            k.beam(p, _add(p, tie, sign*.46), .114, 'zinc', n=12)
            for s in (.06, .40):
                k.beam(_add(p, tie, sign*(s-.025)), _add(p, tie, sign*(s+.025)),
                       .132, '#db7438', n=12, tier=2)


def _pin_heads(k, point, length, half, side):
    # The exposed face of the 1.10 m bearing plate is 830 mm outboard.
    for t in (0, 1):
        x, y, z = crown(point, length, half, t, side)
        s = station(length, t)
        axis = _unit(point(s, 0, 0), point(s, side, 0))
        along = (axis[1], -axis[0], 0)
        for i in range(12):
            angle = _m.tau*i/12
            p = _add((x, y, z+.47*_m.sin(angle)), along, .47*_m.cos(angle))
            k.beam(_add(p, axis, .82), _add(p, axis, .851), .045, 'iron', n=12, tier=1)
            k.beam(_add(p, axis, .845), _add(p, axis, .896), .033, 'steel', n=6, tier=2)


def _scupper(k, point, knots, half, side, s):
    # Follow the chord of the extruded fascia, including its mitred end.
    i = _right(knots, s)-1
    l, r = knots[i:i+2]
    a, b = (point(q, side*half, 0) for q in (l, r))
    u = _unit(a, b)
    v = (-side*u[1], side*u[0], 0)
    root = _add(a, u, _m.dist(a, b)*(s-l)/(r-l))
    angle = _m.atan2(u[1], u[0])

    def p(x, y, z):
        return (*_add(_add(root, u, x), v, y)[:2], root[2]+z)

    # Existing fascia is solid. Dark backing behind the removable strainer,
    # open trough falling 60 mm, and a turned drip clear of the light below.
    k.box(*p(0, .009, .154), .52, .02, .152, 'rubber', rz=angle, tier=0)
    _plate(k, [p(x, y, z) for x, y, z in
               [(-.25, .016, .095), (.25, .016, .095),
                (.17, .376, .035), (-.17, .376, .035)]], (0, 0, -.018), 'zinc', 0)
    k.box(*p(0, .367, .006), .34, .018, .026, 'steel', rz=angle)
    k.box(*p(0, .03, .218), .52, .028, .026, 'steel', rz=angle)
    for sign in (-1, 1):
        wing = [p(sign*x, y, z) for x, y, z in
                [(.25, .016, .093), (.17, .376, .033),
                 (.17, .376, .088), (.25, .016, .213)]]
        _plate(k, wing, tuple(-sign*.02*t for t in u), 'steel', 0)
        x = sign*.201
        k.beam(p(x, .04, .218), p(x, .055, .218), .01, 'iron', n=6, tier=2)
    for i in range(-2, 3):
        k.box(*p(i*.074, .031, .15), .016, .021, .115, 'iron', rz=angle, tier=2)


def _parapet(k, point, length, half, side):
    n = _m.ceil(length/2.32)
    seats = [station(length, j/20) for j in range(1, 20)]
    for j in range(1, n):
        s = length*j/n
        if min(abs(s-t) for t in seats) < .38 or min(abs(s-t) for t in (SPRING, length-SPRING)) < 1.65:
            continue

        def p(x, inward, z):
            return point(s+x, side*(half-.16-inward), z)

        ux, uy, _ = _unit(p(0, 0, 0), p(.1, 0, 0))
        # Inside face of stringer at half-.3345, top at .425. The tapered
        # web bears against the post, clear of the lowest rail at .458.
        k.box(*p(0, .186, .355), .226, .028, .15, 'zinc',
              rz=_m.atan2(uy, ux), bevel=.004)
        _plate(k, [p(-.017, y, z) for y, z in
                   ((.039, .423), (.199, .423), (.199, .464), (.039, .66))],
               (.034*ux, .034*uy, 0), '#284759')
        for x in (-.073, .073):
            k.beam(p(x, .198, .354), p(x, .22, .354), .018, 'steel', n=6, tier=2)

        if j % 4 == 0:
            # Actual handrail segments are straight chords over four bays.
            # Ferrules sit on either side of the existing illuminated cap.
            k.cyl(*p(0, 0, 1.524), .099, .036, 'iron', n=12, top=.045)
            for sign in (-1, 1):
                end = point(length*min(n, j+sign*4)/n, side*(half-.16), 1.398)
                center = p(0, 0, 1.398)
                axis = _unit(center, end)
                k.beam(_add(center, axis, .084), _add(center, axis, .161),
                       .071, 'zinc', n=12, tier=2)
                k.beam(p(0, sign*.071, 1.423), p(0, sign*.071, 1.512),
                       .009, 'iron', n=8, tier=2)


def _lamp(k, point, s, half, side):
    # Coordinates relative to the foot of the battered mast, y towards road.
    def p(x, y, z):
        return point(s+x, side*(half-1.43-y), z)

    ux, uy, _ = _unit(p(0, 0, 0), p(.1, 0, 0))
    angle = _m.atan2(uy, ux)
    k.box(*p(0, 0, .146), .358, .34, .052, 'iron', rz=angle, bevel=.009)
    k.cyl(*p(0, .007, .275), .142, .21, 'zinc', n=12, top=.102)
    for x in (-.132, .132):
        for y in (-.124, .124):
            k.cyl(*p(x, y, .184), .021, .028, 'steel', n=6, tier=2)

    def pole(z):
        return .24*(z-.125)/(5.246-.125)

    # Flush service cover follows the mast rake, with captive fasteners.
    _plate(k, [p(-.042, pole(z)+d, z) for d, z in
               ((.052, .74), (.083, .74), (.083, 1.06), (.052, 1.06))],
           (.084*ux, .084*uy, 0), 'iron')
    for z in (.77, 1.03):
        k.beam(p(0, pole(z)+.081, z), p(0, pole(z)+.093, z),
               .009, 'steel', n=6, tier=2)

    def arm(x, y, dz=0):
        return p(x, y, 5.246+(y-.24)*.224/1.43+dz)

    # Knee stiffener and a pin with accessible ends under the cantilever.
    _plate(k, [p(-.028, pole(4.71)+.044, 4.71), arm(-.028, .285, -.05),
               arm(-.028, .541, -.116), arm(-.028, .541, -.167)],
           (.056*ux, .056*uy, 0), '#284759', 0)
    k.beam(p(-.098, .24, 5.246), p(.098, .24, 5.246), .057, 'steel', n=12)
    for sign in (-1, 1):
        k.beam(p(sign*.096, .24, 5.246), p(sign*.121, .24, 5.246),
               .036, 'iron', n=6, tier=2)

    # Shield the existing luminous tube from the sides, leaving the bottom
    # open. Keep the roof above the 93 mm radius arm. The knee supports
    # the sill of the slotted end plate before the lamp starts at y=.63.
    _plate(k, [arm(x, y, .108) for x, y in
               ((-.185, .466), (.185, .466), (.185, 1.86), (-.185, 1.86))],
           (0, 0, .043), 'porcelain', 0)
    for sign in (-1, 1):
        skirt = [arm(sign*.184, y, dz) for y, dz in
                 ((.466, .119), (.532, -.191), (1.798, -.191), (1.86, .119))]
        _plate(k, skirt, (-sign*.028*ux, -sign*.028*uy, 0), '#284759', 0)
        for y in (.582, 1.748):
            k.beam(arm(sign*.181, y, -.05), arm(sign*.199, y, -.05),
                   .015, 'steel', n=6, tier=2)
    # A single U-shaped plate, three convex regions on each end. The
    # 216 mm slot stays open through the full 24 mm depth on both banks.
    outline = [(-.159, -.174), (.159, -.174), (.16, .117), (.108, .117),
               (.108, -.108), (-.108, -.108), (-.108, .117), (-.16, .117)]
    vertices = [arm(x, y, dz) for y in (.532, .556) for x, dz in outline]
    regions = [(0, 1, 4, 5), (1, 2, 3, 4), (5, 6, 7, 0)]
    faces = [f[::-1] for f in regions] + [tuple(i+8 for i in f) for f in regions]
    for i in range(8):
        j = (i+1) % 8
        faces.append((i, j, j+8, i+8))
    if side < 0:
        faces = [f[::-1] for f in faces]
    k.mesh(vertices, faces, 'zinc', tier=0)

    # The opposite plate is beyond both the tube and the arm tip (1.67).
    _plate(k, [arm(x, 1.774, dz) for x, dz in
               ((-.16, .117), (.16, .117), (.132, -.174), (-.132, -.174))],
           _add(arm(0, 1.798), arm(0, 1.774), -1), 'zinc')


def build(k):
    if k.code != 'T2':
        return
    base, knots, half = _alignment(k.plan)
    bridge = k.plan.get('riverfront', {}).get('bridges', {}).get('T2', {})
    rise = bridge.get('deckRise', 6.96)

    def point(s, v, z):
        return base(s, v, z+rise)

    length = knots[-1]
    _bracing(k, point, length, half)
    for side in (-1, 1):
        _pin_heads(k, point, length, half, side)
        _parapet(k, point, length, half, side)
        for i in range(4):
            _lamp(k, point, length*(i+.52)/4, half, side)
        # The oblique banks reach well past the centreline intersections.
        # Keep both end outlets over water, away from the quay walks.
        for i in range(6):
            _scupper(k, point, knots, half, side, 14+(length-28)*i/5)
