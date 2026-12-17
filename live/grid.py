"""Draw Silverville's conceptual electricity network in plan coordinates (metres).

Run after live/plan.py. The plant locations come from the model. The feeders
and district nodes illustrate service areas without specifying capacities.
"""
import json
from math import cos, sin
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "tmp" / "live"
sys.path.insert(0, str(ROOT / "tmp" / "live-py"))

from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import substring


def site(lot, x, z):
    """src/energy.js uses local +Z south. live/city.py rotates about +up."""
    c, s, k = cos(lot["a"]), sin(lot["a"]), lot["scale"]
    return (lot["x"] + k * (c*x + s*z), lot["y"] + k * (s*x - c*z))


def xy(point):
    return [round(coord, 3) for coord in point]


def marker(code, name, coords):
    x, y = xy(coords)
    return dict(id=code, name=name, x=x, y=y)


def project(road, coords):
    return road.interpolate(road.project(Point(coords))).coords[0]


def along(road, start, end):
    part = substring(road, road.project(Point(start)), road.project(Point(end)))
    return list(part.simplify(.45).coords)


def network(plan):
    sites = {p["type"]: p for p in plan["lots"][:8]}
    roads = {r["name"]: LineString(r["points"]) for r in plan["roads"]}
    power, factory = sites["utility"], sites["industry"]

    def utility(x, z):
        return site(power, x, z)

    def industry(x, z):
        return site(factory, x, z)

    # E3 is a separate downstream site, not a local offset on the CHP plot.
    plant = plan["riverfront"]["nuclear"]
    assert plant["id"] == "E3" and plant["road"] == "east bank"
    nuclear = plant["x"], plant["y"]
    wind, solar = utility(0, -22), utility(-12.4, 9.7)
    gas = industry(20, -13.35)
    sources = [
        marker("E1", "Wind", wind),
        marker("E2", "Solar PV", solar),
        marker("E3", "Nuclear microreactor", nuclear),
        marker("E4", "Natural gas CHP", gas),
    ]

    # Trace underground feeders along existing streets and the arch bridge.
    arch, east, west = (roads[r] for r in ("arch", "university street", "market street"))
    clinic = roads[sites["hospital"]["road"]]
    school = roads[sites["campus"]["road"]]
    sub, gate = utility(30, 15.2), industry(-43, .45)
    entry = utility(30, 34.5)
    main = project(east, entry)
    junction = east.intersection(arch).coords[0]
    clinic_turn = east.intersection(clinic).coords[0]
    hospital = project(clinic, site(sites["hospital"], 0, 0))
    bank = roads[plant["road"]]
    downtown = arch.intersection(bank).coords[0]
    west_turn = arch.intersection(west).coords[0]
    homes = west.intersection(school).coords[0]
    campus = project(school, site(sites["campus"], 0, 0))
    nodes = [
        marker("G1", "Substation", sub),
        marker("G2", "Industrial tie", gate),
        marker("G3", "East junction", junction),
        marker("G4", "Hospital", hospital),
        marker("G5", "Civic centre", downtown),
        marker("G6", "West homes", homes),
        marker("G7", "Schools", campus),
    ]
    lines = []

    def connect(kind, *pts):
        coords = []
        for p in pts:
            if not coords or coords[-1] != xy(p):
                coords.append(xy(p))
        lines.append(dict(kind=kind, pts=coords))

    # E3 joins G5 on the east bank and shares G5–G3–G1 with the existing
    # network. Only the gas plant uses the industrial tie at G2.
    connect("source", wind, utility(0, -12.5), utility(30, -12.5), sub)
    connect("source", solar, utility(-12.4, 16), utility(17.5, 16), sub)
    connect("source", nuclear, *along(bank, nuclear, downtown))
    connect("source", gas, industry(1.5, -13.35), industry(1.5, .45), gate)
    connect("source", gate, utility(41, -34.5), utility(41, 15.2), sub)
    connect("trunk", sub, entry, *along(east, main, junction))
    connect("trunk", *along(east, junction, clinic_turn), *along(clinic, clinic_turn, hospital))
    connect("trunk", *along(arch, junction, downtown))
    connect("trunk", *along(arch, downtown, west_turn), *along(west, west_turn, homes))
    connect("trunk", *along(school, homes, campus))
    return dict(sources=sources, nodes=nodes, lines=lines)


def verify(plan, grid):
    """Test the rounded drawing that both viewers actually load."""
    points = {p["id"]: (p["x"], p["y"]) for p in grid["sources"] + grid["nodes"]}
    graph = {p: set() for p in points.values()}
    assert len(graph) == len(points) == 11
    limits = box(-740, -505, 740, 615)
    water = Polygon([(x, y) for x, y, _ in plan["river"]] +
                    [(x, y) for _, y, x in reversed(plan["river"])])
    roads = {r["name"]: LineString(r["points"]) for r in plan["roads"]}
    plant = plan["riverfront"]["nuclear"]
    assert points["E3"] == tuple(xy((plant["x"], plant["y"])))
    assert points["E3"][1] < 0 < points["G1"][1]
    span = roads["arch"].intersection(water)
    crossings = []
    for line in grid["lines"]:
        route = LineString(line["pts"])
        assert limits.covers(route) and route.is_simple
        a, b = route.coords[0], route.coords[-1]
        graph[a].add(b)
        graph[b].add(a)
        if points["E3"] in (a, b):
            assert line["kind"] == "source" and (a, b) == (points["E3"], points["G5"])
            bank = roads["east bank"]
            street = substring(bank, bank.project(Point(a)), bank.project(Point(b)))
            assert LineString(route.coords[1:]).hausdorff_distance(street) < .5
        if route.intersects(water):
            crossing = water.intersection(route)
            assert line["kind"] == "trunk" and crossing.geom_type == "LineString"
            assert crossing.hausdorff_distance(span) < .5
            crossings.append(crossing)
    assert len(crossings) == 1
    assert points["G3"] in graph[points["G5"]] and points["G1"] in graph[points["G3"]]
    # Lot dimensions already include scale. Check the final polylines against
    # rotated footprints, allowing connections inside the two original yards.
    lines = MultiLineString([line["pts"] for line in grid["lines"]])
    for i, lot in enumerate(plan["lots"]):
        if lot["type"] in ("utility", "industry"):
            continue
        c, s = cos(lot["a"]), sin(lot["a"])
        w, d = lot["w"]/2, lot["d"]/2
        footprint = Polygon([(lot["x"] + u*c - v*s, lot["y"] + u*s + v*c)
                             for u, v in ((-w,-d), (w,-d), (w,d), (-w,d))])
        assert lines.disjoint(footprint), f"Grid crosses lots[{i}]"
    assert all(len(graph[points[p["id"]]]) == 1 for p in grid["sources"])
    visited, todo = set(), [points["G1"]]
    while todo:
        p = todo.pop()
        if p not in visited:
            visited.add(p)
            todo.extend(graph[p] - visited)
    assert visited == set(graph)
    print(f"{len(visited)} connected points, arch bridge crossing {crossings[0].length:.1f} m")


if __name__ == "__main__":
    plan = json.loads((WORK / "plan.json").read_text(encoding="utf-8"))
    grid = network(plan)
    verify(plan, grid)
    (WORK / "grid.json").write_text(json.dumps(grid, separators=(",", ":")), encoding="utf-8")
