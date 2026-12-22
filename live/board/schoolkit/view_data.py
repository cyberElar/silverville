"""Derive the browser's physical cutouts from the same board as paper sheets 04/05."""
from pathlib import Path
import hashlib
import json
import math
import random

import shapely as sh

from parts import master_bytes, PARTS, cut, shape, checks
from river import bridge_axes, check_river
from terrain import INLAYS, WATER

TARGET = Path(__file__).resolve().parents[1] / "workshop.json"


def outline(p):
    return [[round(x, 4), round(y, 4)] for x, y in list(p.exterior.coords)[:-1]]


def workshop():
    checks()
    check_river()
    land = []
    for x in (0, 420):
        board = sh.box(x, 0, x+420, 594)
        for p in sh.get_parts(board.difference(WATER)):
            assert not p.interiors
            land.append(outline(p))
    # Positions represent sponge clusters, not individual trees. Keep walks clear.
    rng = random.Random(70)
    lawns = []
    for patch, count in zip([p for p in INLAYS if p.kind == "草"],
                            [10, 6, 1, 1, 2, 2, 2, 2, 3, 2, 2, 3], strict=True):
        area = patch.poly
        l, t, r, b = area.bounds
        trees = []
        for _ in range(1600):
            x, y = round(rng.uniform(l, r), 3), round(rng.uniform(t, b), 3)
            radius = round(rng.uniform(1.7, 2.65), 2)
            if patch.id in ("V1", "V2") and area.boundary.distance(sh.Point(x, y)) > 12:
                continue
            if not area.covers(sh.Point(x, y).buffer(radius*.75)):
                continue
            if any(math.hypot(x-X, y-Y) < radius+R for X, Y, R in trees):
                continue
            trees.append([x, y, radius])
            if len(trees) == count:
                break
        assert len(trees) == count, patch.id
        lawns.append(dict(id=patch.id, points=outline(area), trees=trees))
    stack = {}
    for code, part in PARTS.items():
        detail = cut(part)
        stack[code] = [detail.height, detail.axis, detail.count, shape(part)]
    return dict(
        layout=hashlib.sha256(master_bytes()).hexdigest(),
        panels=land, grass=lawns, bank=1.1,
        bridges=[dict(id=i, **b) for i, _, b in bridge_axes()], stack=stack)


if __name__ == "__main__":
    TARGET.write_text(json.dumps(workshop(), ensure_ascii=False, separators=(",",":"))+"\n", encoding="utf8")
    print(TARGET)
