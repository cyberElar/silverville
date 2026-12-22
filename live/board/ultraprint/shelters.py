"""Print the 20 solar shelters from Closeup, with the seat facing the bus.

The source shelter's broad canopy is 8.55 × 2.095 m, centred at local
Y = −.257 m. The placement origin in motion.stops is not the roof centre.
All board values here are in mm, from the upper left, with north at the top.
"""
from functools import lru_cache
from math import atan2, cos, hypot, pi, sin

from shapely import Point

from buildings import item
from forms import box, union
from layout import RAIL, SEAM_LINE, WATER, rect

WIDTH = 8.55 / 2
DEPTH = 2.095 / 2
HEIGHT = 2.976 / 2
ROOF_OFFSET = .257 / 2
# Signed distances along the recorded road, not along the direction of travel.
# U04 / U09 clear the T2E soffit and footings. The two Market Street pairs
# clear signal heads, stop lines and the joint turning area at the ramp mouth.
SHIFTS = {4: 8.4, 9: -2.5, 14: 1.6, 19: 1.6, 15: -.9, 20: -.9}


def _fit(n, stop):
    from landscape import PATHS, project

    east, north, a, road, _ = stop
    x, y = project(east, north)
    x += ROOF_OFFSET * sin(a)
    y += ROOF_OFFSET * cos(a)
    x0, y0 = x, y
    shift = SHIFTS.get(n, 0.)
    depth = .84 if n == 9 else DEPTH
    if shift:
        line, width, _, _ = min((q for q in PATHS if q[3] == road),
                                 key=lambda q: q[0].distance(Point(x,y)))
        t = line.project(Point(x,y)) + shift
        p, centre, q = (line.interpolate(t + ds) for ds in (-1.95, 0, 1.95))
        tangent = atan2(p.y - q.y, q.x - p.x)
        if cos(tangent - a) < 0:
            tangent += pi
        assert cos(tangent - a) > .99
        a = tangent
        # Only a shallow shelter fits on the north side of the elevated curve.
        # A uniform-depth roof there would leave < .08 mm assembly tolerance.
        retreat = 1.35 if n == 9 else .825 + ROOF_OFFSET
        x = centre.x + (width/2 + retreat) * sin(a)
        y = centre.y + (width/2 + retreat) * cos(a)
    route = '6A' if road == 2 else '6B'
    return dict(id=f'U{n:02}', key='shelter', side='站亭', units=0,
                name='光伏公交亭 ' + route + (' · 窄款' if n == 9 else ''),
                x=x, y=y, w=WIDTH, d=depth, h=HEIGHT, a=a,
                stopIndex=n-1, route=route, sourceXY=[x0,y0],
                alongMm=shift, movedMm=round(hypot(x-x0,y-y0), 4))


@lru_cache(None)
def _positions():
    # Landscape also consumes these positions when it draws the landing pads.
    from landscape import (BUILDINGS, DATA, FRAME, PATH_SPACE, PAVEMENT, RAMPS,
                           rounded, traffic)

    stops = DATA['motion']['stops']
    assert len(stops) == 20 and {s[3] for s in stops} == {2, 4}
    _, kerb, asphalt = rounded()
    mask = traffic()['mask']
    poses = tuple(_fit(n, stop) for n, stop in enumerate(stops, 1))
    previous = []
    for b in poses:
        footprint = rect(b)
        assert all(layer.contains(footprint) for layer in (PAVEMENT, kerb, FRAME)), b
        for obstacle, margin in ((asphalt, .30), (mask, .55), (BUILDINGS, .8),
                                 (RAMPS, .25), (RAIL, 3.5), (WATER, .5),
                                 (SEAM_LINE, 1.), (PATH_SPACE, .5)):
            assert footprint.distance(obstacle) >= margin, b
        assert all(footprint.distance(q) > 1. for q in previous)
        previous.append(footprint)
    return poses


def contact_shapes():
    """Exact full-depth seat pads, including the shortened U09 base."""
    return {b['id']: rect(b) for b in _positions()}


def _model(depth):
    # Replace three hairline columns, glazing and bench legs by a continuous
    # bench and a back wall. The two recesses open toward local +Y.
    seat = box(0, 0, 0, WIDTH, depth, .96)
    cut = min(.44, depth - .54)
    seat -= union(box(x, depth - cut, .40, 1.375, cut + .1, .66)
                  for x in (.50, WIDTH - .50 - 1.375))
    # Three readable PV bands instead of the 12 sub-nozzle source cells.
    roof = box(0, 0, .96, WIDTH, depth, HEIGHT - .96)
    roof -= union(box(WIDTH*i/3 - .15, -.1, HEIGHT - .16, .30, depth + .2, .25)
                  for i in (1, 2))
    return seat + roof, {'Ivory': seat, 'Solar': roof}


def shelters():
    moulds = {d: _model(d) for d in {b['d'] for b in _positions()}}
    for b in _positions():
        solid, colors = moulds[b['d']]
        yield item(b, solid, colors, 'Shelters', angle=b['a'], elevation=0, span='BUS')
