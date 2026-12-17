"""Stagger quay walkers and cyclists at the four lower bridge crossings."""
from collections import defaultdict

import numpy as np
from shapely import LineString

from check_motion import LIMIT, SIZE


def _time(path, line, point):
    # The odometer predates the lane tapers. Use the actual baked XY samples.
    station = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path[:, 1:3], axis=0), axis=1))]
    return np.interp(line.project(point), station, path[:, 0])


def _motion(path, t):
    def at(time):
        return np.array([np.interp(time, path[:, 0], col) for col in path[:, 1:3].T])
    yaw = np.interp(t, path[:, 0], path[:, 4])
    return (at(t+.25)-at(t-.25))/.5, np.array([np.cos(yaw), np.sin(yaw)])


def _gap(person, vehicle, size, asset):
    # Project the two envelopes onto the normal to relative motion. An
    # extra .8 m allows for curvature and sampling near the crossing.
    vp, up = person
    vv, uv = vehicle
    dx, dy = vv-vp
    normal = np.array([-dy, dx])/np.hypot(dx, dy)

    def radius(u, box):
        return (abs(normal@u)*box[0] + abs(normal@[-u[1], u[0]])*box[1])/2

    return (radius(up, size)+radius(uv, SIZE[asset])+.8)/abs(normal@vp)


def stagger(data, quay_routes, motor_routes, bridges):
    """Change only quay clocks and phases, preserving each first-period crossing list."""
    period = data['period']
    groups = defaultdict(list)
    for actor in data['actors']:
        groups[actor['route']].append(actor)
    paths = {r: np.asarray(data['paths'][r]) for r in (*quay_routes, *motor_routes)}
    lines = {r: LineString(p[:, 1:3]) for r, p in paths.items()}
    steps = np.arange(0, 30.01, .1)
    shifts = np.column_stack([steps, -steps]).reshape(-1, 1)

    for r in quay_routes:
        path, line = paths[r], lines[r]
        size = (1.95, .80) if groups[r][0]['kind']=='bike' else (.65, .80)
        # Lock each loop to whole traffic periods. Absorb the difference
        # beyond the city limits so all in-town segment durations survive.
        length = path[-1, 0]
        cycle = period*round(length/period)
        core = np.flatnonzero(abs(path[:, 2]) <= LIMIT)
        lo, hi = path[core[0]-1, 0], path[core[-1]+1, 0]
        stretch = (cycle-length)/(lo+length-hi)

        def clock(t):
            return t + stretch*(np.minimum(t, lo)+np.maximum(0, t-hi))

        centres = np.array([_time(path, line, line.intersection(axis)) for axis in bridges])
        windows = []
        for v in motor_routes:
            point = line.intersection(lines[v])
            tp = _time(path, line, point)
            tv = _time(paths[v], lines[v], point)
            person, vehicle = _motion(path, tp), _motion(paths[v], tv)
            for car in groups[v]:
                # One representative per departure, excluding its wrap copies.
                if 0 <= car['phase'] < period:
                    windows.append((clock(tp), (tv-car['phase'])%period,
                                    _gap(person, vehicle, size, car['asset'])))
        walk, drive, gap = np.asarray(windows).T
        for actor in groups[r]:
            start = actor['phase']
            candidates = clock(start)+shifts
            diff = (walk-candidates-drive+period/2)%period-period/2
            valid = np.all(abs(diff)>gap, axis=1)
            before = (centres-start)%length < period
            after = (clock(centres)-candidates)%cycle < period
            valid &= np.all(before==after, axis=1)
            if not valid.any():
                raise ValueError(f'No crossing slot on quay route {r} at phase {start}')
            phase = candidates[np.argmax(valid), 0]%cycle
            actor.update(phase=round(float(phase), 4), cycle=float(cycle))
        for row, time in zip(data['paths'][r], clock(path[:, 0])):
            row[0] = round(float(time), 4)
