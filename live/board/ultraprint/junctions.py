"""Ground-level junctions on the Ultra print, in drawing mm (y down).

plan(PATHS) leaves the surveyed lines untouched. Its mask removes both edge
and lane paint. At each visible arm, rotate the artwork to atan2(dy, dx).
The zebra is centred at (x, y), the incoming stop bar at (stop_x, stop_y).
Ramps are recorded by ID on the node, never painted as a fifth road.
"""
from collections import Counter, defaultdict
from math import atan2

import shapely as sh
from shapely import LineString, Point, Polygon, box
from shapely.ops import substring

from layout import ARMS, ISLAND, RAIL, SCALE, SHAPES, WATER, ZONES, arm_polygon, points


SNAP = .12              # .073 mm line simplification plus archive rounding
SETBACK = 1.22          # from the actual edge of the overlapping asphalt
STOP = 1.08             # from zebra centre, away from the junction
CLEAR = 1.42            # allow for the bar, ink width and a little whitespace
PAIR_GAP = 2*(SETBACK + CLEAR) + .55
SHARED_GAP = 2*CLEAR + .15


def _hits(a, b):
    """All intersections, plus an endpoint cut short by simplification."""
    hits = []
    for g in sh.get_parts(a.intersection(b)):
        if g.is_empty:
            continue
        hits.extend([g] if g.geom_type == 'Point' else [Point(g.coords[0]), Point(g.coords[-1])])
    for p in hits:
        yield p, 0.
    for line, other in ((a, b), (b, a)):
        for xy in (line.coords[0], line.coords[-1]):
            end = Point(xy)
            gap = end.distance(other)
            if gap <= SNAP and all(end.distance(q) > SNAP for q in hits):
                q = other.interpolate(other.project(end))
                hits.append(q)
                yield q, gap


def _span(line, polygon):
    # A skew junction occupies very different lengths on the two streets.
    stations = sh.line_locate_point(line, sh.points(sh.get_coordinates(polygon)))
    return float(stations.min()), float(stations.max())


def _events(paths, asphalt, water, stats, cuts):
    """Incidences with a measured interval along each of the involved roads."""
    for i, (a, w, _, road) in enumerate(paths):
        for j, (b, v, _, other) in enumerate(paths[:i]):
            if road == other or a.distance(b) > (w+v)/2:
                continue
            overlaps = [g for g in sh.get_parts(asphalt[i].intersection(asphalt[j])) if g.area]
            # Also suppress paint on overlapping road margins at a clipped
            # edge. These are not centreline connections.
            cuts.extend(overlaps)
            for p, gap in _hits(a, b):
                stats['snapped' if gap else 'exact'] += 1
                if water.intersects(p):
                    stats['waterSkipped'] += 1
                    continue
                shared = min(overlaps, key=p.distance)
                yield p, {i: _span(a, shared), j: _span(b, shared)}, None

    # Only the terminal of a ramp connects to another surface street.
    # Its centre is on the host lane, so extend its half-mouth across the
    # lane for the purpose of reserving room for turning vehicles.
    for code, ramp in ARMS.items():
        last = ramp['sections'][-1]
        p = Point(points([last])[0])
        for i, (line, w, _, road) in enumerate(paths):
            if line.distance(p) > SNAP:
                continue
            half = last[5]*SCALE
            s = line.project(p)
            stats['landings'] += 1
            yield p, {i: (max(0., s-half), min(line.length, s+half))}, code
            break


def _groups(events):
    """Merge along a shared road only, never by proximity across blocks."""
    parent = list(range(len(events)))

    def root(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    by_road = defaultdict(list)
    for i, (_, spans, _) in enumerate(events):
        for road, (a, b) in spans.items():
            by_road[road].append((a, b, i))
    for entries in by_road.values():
        right = -float('inf')
        for a, b, i in sorted(entries):
            if a-right < SHARED_GAP:
                parent[root(i)] = root(previous)
            if b > right:
                right, previous = b, i
    groups = defaultdict(list)
    for i, event in enumerate(events):
        groups[root(i)].append(event)
    return groups.values()


def _rank(road, w):
    # The two bridge axes and two main avenues, followed by the six
    # distributor streets, wider neighbourhood links and local lanes.
    return 3 if 2 <= road <= 5 else 2 if road < 10 else 1 if w >= 4 else 0


def _controls(node):
    arms = node['arms']
    paired = node['continuous']
    primary = max(arms, key=lambda a: (a['road'] in paired, a['rank'], a['w'], -a['road']))
    main = node['primary'] = primary['road']
    signal = bool(node['ramps']) or len({a['road'] for a in arms if a['rank'] >= 2}) >= 2
    for a in arms:
        if signal:
            control = 'signal'
        elif a['road'] == main:
            control = 'through'
        elif primary['rank'] >= 2 or node['kind'] == 'complex':
            control = 'stop'
        else:
            control = 'yield'
        a['control'] = control
        a['crossing'] = not a['bar_only'] and (control != 'through' or node['kind'] != 'tee')
    # One main-road crossing is enough at an unsignalised T. Retain
    # sight distance on the opposite approach.
    if not signal and node['kind'] == 'tee':
        candidates = [a for a in arms if a['road'] == main]
        min(candidates, key=lambda a: (not a['shared'], a['setback']))['crossing'] = True


def _position(line, s, direction, w, road, room, obstacles, shared=False):
    """Find the first clear cross section beyond the turning envelope."""
    fallback = None
    for extra in (0., .4, .9, 1.5, 2.25, 3., 4., 5., 6., 8.):
        setback = room if shared else SETBACK + extra
        if not shared and setback + CLEAR > room:
            break
        t = s + direction*setback
        p = line.interpolate(t)
        a, b = (line.interpolate(t + direction*k) for k in (-.72, .72))
        length = a.distance(b)
        dx, dy = (b.x-a.x)/length, (b.y-a.y)/length
        arm = dict(x=p.x, y=p.y, dx=dx, dy=dy, road=road, w=w,
                   stop_x=p.x+STOP*dx, stop_y=p.y+STOP*dy, bar_only=False,
                   setback=setback, rank=_rank(road, w), shared=shared)
        def area(left, top, right, bottom):
            return Polygon([(p.x + dx*u - dy*v, p.y + dy*u + dx*v)
                            for u,v in [(left,top), (right,top), (right,bottom), (left,bottom)]])
        ink = area(-.8,-w/2,1.32,w/2)
        if any(g.intersects(ink) for g in obstacles):
            if shared:
                break
            # A merging minor lane can have space for a stop bar on the
            # incoming half only. Never run stripes into its neighbour.
            if fallback is None and arm['rank'] == 0:
                bar = area(STOP-.23, -w/2+.08, STOP+.65, .16)
                if not any(g.intersects(bar) for g in obstacles):
                    fallback = dict(arm, bar_only=True), setback+CLEAR
            continue
        return arm, setback+CLEAR
    return fallback or (None, min(room, SETBACK+CLEAR))


def plan(paths,*,frame=None,wet=None,occupied=None):
    """Return a paint mask, ordered ground junctions and coverage counts."""
    from landscape import FRAME

    paths = sorted(paths, key=lambda path: (path[3], path[0].bounds))
    stats = Counter(exact=0, snapped=0, waterSkipped=0, landings=0, lower=0)
    water = WATER.difference(ISLAND) if wet is None else wet
    # The four bank-road crossings are real LOWER deck connections. The
    # elevated ramp projection is not a ground road. Reserve only its sockets
    # (including the short registration patches in bearings.print_contacts).
    sockets = []
    for ramp in ARMS.values():
        poly = arm_polygon(ramp)
        rows = ramp['sections']
        for index, half in [(0,3.45), (len(rows)//2,1.66), (-1,5.0)]:
            x,y = points([rows[index]])[0]
            r = half*SCALE
            sockets.append(poly.intersection(box(x-r,y-r,x+r,y+r)))
    ramps = sh.union_all(sockets)
    asphalt = [line.buffer(w/2) for line,w,_,_ in paths]
    cuts = [water, ramps.buffer(.25)]
    events = list(_events(paths, asphalt, water, stats, cuts))
    intervals = defaultdict(list)
    nodes, links = [], []
    for group in _groups(events):
        spans = defaultdict(list)
        for p, sections, code in group:
            for i, section in sections.items():
                spans[i].extend(section)
        # Anchor a compound junction on its highest-priority real crossing.
        anchor = max(group, key=lambda e: (bool(e[2]), sum(paths[i][1] for i in e[1])))[0]
        continuous = []
        for i in spans:
            line, _, _, road = paths[i]
            positions = [line.project(p) for p,sections,_ in group if i in sections]
            if min(positions) > SNAP and max(positions) < line.length-SNAP:
                continuous.append(road)
        node = dict(x=anchor.x, y=anchor.y, arms=[], ramps=[c for _,_,c in group if c],
                    continuous=sorted(continuous), unmarked=[],
                    points=[(p.x,p.y) for p,_,_ in group],
                    roads=sorted(paths[i][3] for i in spans))
        nodes.append(node)
        for bank in (0,1):
            for axis, bridge in ((2,'T2'), (3,'T5')):
                if {bank, axis}.issubset(node['roads']):
                    node['lower'] = bridge + 'WE'[bank]
                    stats['lower'] += 1
        for i, stations in spans.items():
            intervals[i].append((min(stations), max(stations), len(nodes)-1))

    # The railway is a physical viaduct. Streets continue underneath it.
    # Only the actual pier feet block an at-grade crosswalk.
    from elevated import contact_shapes
    walk = LineString(points(ZONES['T3']['lines'][0])).buffer(1.9)
    if occupied is None:
        occupied=[*contact_shapes().values(), *SHAPES.values()]
    keepout = sh.union_all([water, ramps, walk, *occupied]).buffer(.18)
    sh.prepare(keepout)
    border = (FRAME if frame is None else frame).boundary
    for i, entries in intervals.items():
        line, w, _, road = paths[i]
        neighbours = [g for j,g in enumerate(asphalt) if i != j and g.intersects(asphalt[i])]
        obstacles = [keepout, border, *neighbours]
        entries.sort()
        for (_, end, u), (start, _, v) in zip(entries, entries[1:]):
            links.append(dict(road=road, source=u, target=v, free_mm=start-end))
        for j, (a, b, n) in enumerate(entries):
            free = [a if not j else (a-entries[j-1][1])/2,
                    line.length-b if j+1 == len(entries) else (entries[j+1][0]-b)/2]
            ends = []
            for s, direction, room in zip((a,b), (-1,1), free):
                other = j + direction
                shared = 0 <= other < len(entries) and room < PAIR_GAP/2
                arm, run = _position(line, s, direction, w, road, room, obstacles, shared)
                if arm:
                    if shared:
                        arm['neighbour'] = entries[other][2]
                    nodes[n]['arms'].append(arm)
                elif room > SETBACK+CLEAR:
                    stats['obstructed'] += 1
                    nodes[n]['unmarked'].append(road)
                ends.append(s + direction*run)
            segment = substring(line, *ends)
            cuts.append(segment.buffer(w/2 + .10, cap_style='flat').buffer(.36, quad_segs=2))

    for node in nodes:
        arms = node['arms']
        arms.sort(key=lambda a: atan2(a['dy'], a['dx']))
        if node['ramps']:
            kind = 'ramp'
        elif len(node['points']) > 1:
            kind = 'complex'
        else:
            kind = 'cross' if len(node['continuous']) == 2 else 'tee'
        node['kind'] = kind
        if arms:
            _controls(node)
    # Facing approaches on a short link share a single crossing. Retain
    # opposing stop bars where needed, but never paint a zebra twice.
    seen = {}
    for i, node in enumerate(nodes):
        for a in node['arms']:
            if not a['shared']:
                continue
            key = (a['road'], *sorted((i,a['neighbour'])))
            if key in seen:
                seen[key]['crossing'] = True
                a['crossing'] = False
                stats['shared'] += 1
            else:
                seen[key] = a
    stats.update(dict(paths=len(paths), nodes=len(nodes), events=len(events), links=len(links),
                      arms=sum(len(n['arms']) for n in nodes),
                      crossings=sum(a['crossing'] for n in nodes for a in n['arms'])))
    stats.update(n['kind'] for n in nodes)
    stats.update(a['control'] for n in nodes for a in n['arms'])
    return dict(nodes=nodes, links=links, mask=sh.union_all(cuts), stats=dict(stats))
