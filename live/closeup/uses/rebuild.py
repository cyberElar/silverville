"""Recalculate the city face-use table. See README.md before updating any baseline."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'live'))
# Optional package directory from live/README.md. Prefer the active environment.
if (ROOT / 'tmp/live-py/numpy').is_dir():
    sys.path.append(str(ROOT / 'tmp/live-py'))
import numpy as np

import baseline
from riverfront import nuclear
from geometry import batches, digest, encode, inputs, require
from replay import EXTRAS, SHOPS, replay

OUTPUT = ROOT / 'tmp/live/closeup/face-runs.json'
LANDMARKS = {
    'office': ('B2',), 'market': ('B1',), 'city': ('C1','C2','C3'), 'hospital': ('C4',),
    'campus': ('S1','S2'), 'sports': ('S3',), 'utility': ('E1','E2','G1'),
    'industry': ('B3','E4'),
}
FINISHES = ['', 'road','stripe','pavement','stone','ashlar','granite','stucco','brick',
            'concrete','roof','copper','iron','walnut','joinery','linen','slate','bark',
            'gravel','grass','room','window','glass','ink','glazing']


def checked_sources(root):
    result = {}
    changed = []
    for name, expected in baseline.SOURCES.items():
        text = (root / name).read_text(encoding='utf-8')
        actual = (len(text.splitlines()), digest(text.encode()))
        if actual != expected:
            changed.append(f'{name}: {actual} != {expected}')
        result[name] = text
    require(not changed, 'WARNING: line selectors may be wrong. Review source and selectors '
            'before updating baseline.py.\n' + '\n'.join(changed))
    return result


def check_hashes(assets):
    actual = {key: digest(value) for key, value in assets.items()}
    changed = [f'{k}: {v}' for k,v in actual.items() if v != baseline.ASSETS.get(k)]
    require(actual == baseline.ASSETS, 'Unreviewed asset changes (SHA-256): ' + ', '.join(changed))
    return actual['district']


def check_triangles(batch, lot, expected, scale, base):
    # Inverse of live/city.py: the model uses (east, north, up), the web mesh (east, up, -north).
    co, si = math.cos(lot['a']), math.sin(lot['a'])
    p = batch.xyz[batch.faces][:,:,[0,2,1]] * [.001,-.001,.001] - [lot['x'],lot['y'],base]
    local = p @ np.array([[co,-si,0], [si,co,0], [0,0,1]]) / scale
    require(local.shape == expected.shape and np.max(np.abs(local-expected)) <= .002,
            f'{batch.name}: source triangle order or position changed (>2 mm)')


def station(batch, lot, codes):
    vertices, faces, paints = nuclear.shell()
    check_triangles(batch, lot, np.asarray(vertices)[faces], 1., nuclear.BASE)
    finishes = dict(plaza='pavement', ivory='stucco', blue='iron', gold='iron', pane='glass')
    require(np.array_equal(batch.finish, [FINISHES.index(finishes[k]) for k in paints]),
            'E3: unexpected station finish or face order')
    return np.array([codes['E3'] if nuclear.PALETTE[k][2] else -1 for k in paints])


def landmark(batch, lot, source, codes):
    check_triangles(batch, lot, np.asarray(source['points']), lot['scale'], .145)
    labels = np.array([codes[s] if s else -1 for s in source['sites']])
    shell = np.isin(batch.finish, [7,8,12])
    labels[~shell] = -1
    require(set(labels[labels >= 0]) == {codes[s] for s in LANDMARKS[batch.name]},
            f'{batch.name}: missing or unexpected public site')
    return labels


def neighbourhood(batch, lookup, actual, lots, homes, roof_lookup, roof_counts):
    indices = lookup(batch.xyz)[batch.faces]
    labels = indices[:,0].copy()
    require((indices == labels[:,None]).all(), f'{batch.name}: partially matched triangle')
    selected = labels >= 0
    actual += np.bincount(labels[selected], minlength=len(actual))
    normal = selected & (labels < len(lots))
    ids = set(labels[normal].tolist())
    heights = batch.xyz[batch.faces,1]
    if batch.name.startswith('Riverside | '):
        require(normal.all() and ids <= homes, f'{batch.name}: unrecognised residential geometry')
        # Only walls and roofing. Keep car bodies, paths, vegetation and low shed roofs untouched.
        shell = np.isin(batch.finish, [7,8,9,10])
        shell &= (batch.finish != 10) | (heights.mean(1) >= 2500)
        roof = (roof_lookup(batch.xyz)[batch.faces] == labels[:,None]).all(1)
        require(np.isin(batch.finish[roof], [7,8,9,10,11,12]).all(),
                f'Unexpected roof material in {batch.name}')
        roof_counts += np.bincount(labels[roof], minlength=len(lots))
        shell |= roof
    elif batch.name.startswith('City | '):
        require(ids.isdisjoint(homes), f'{batch.name}: residential geometry in City')
        # No label is granted to unmatched rail, street or landscape geometry.
        shell = np.isin(batch.finish, [5,7,8,9,12,14]) & (heights.mean(1) > 150)
        shell &= ~np.isin(heights, [160,500]).all(1)  # entrance planters
    else:
        require(not ids, 'Unexpected lots on island')
        shell = np.zeros(len(labels), dtype=bool)
    labels[normal & ~shell] = -1
    return labels


def check_layout(model, sources):
    lots = model['lots']
    require(len(lots) == 926, 'Expected the original 926 lots')
    lot = nuclear.site(model)
    sites = json.loads(sources['live/riverfront/sites.json'])
    approaches = json.loads(sources['live/riverfront/approaches/layout.json'])
    require(model['riverfront'] == dict(sites, approaches=approaches),
            'Live riverfront sites differ from the reviewed layout')
    # plan.py keeps the surveyed approaches at full precision but rounds the roads.
    lane = [[round(x, 4), round(y, 4)] for x,y in approaches['sideStreet']]
    require(model['roads'][23]['name'] == 'lane 23' and model['roads'][23]['points'] == lane,
            'Live lane 23 differs from the reviewed realignment')
    power = model['study']['grid']['sources']
    require(sorted(s['id'] for s in power) == ['E1','E2','E3','E4'], 'Expected four energy sources')
    source = next(s for s in power if s['id'] == 'E3')
    require(all(source[k] == round(lot[k], 3) for k in ('x','y')),
            'E3: grid source must match the downstream site')
    markers = [s for s in model['study']['sites'] if s['id'] == 'E3']
    # grid.marker rounds to 1 mm before study rounds to 1 cm.
    require(len(markers) == 1 and markers[0]['kind'] == 'energy' and
            all(markers[0][k] == round(source[k], 2) for k in ('x','y')),
            'E3: study marker must match the independent downstream site')
    frontages = json.loads(sources['live/riverfront/frontages.json'])
    require(len(frontages) == len({row[0] for row in frontages}) == 421 and
            all(8 <= row[0] < len(lots) and row[0] != 327 and row[0] not in SHOPS for row in frontages),
            'Expected 421 distinct relocated lots')
    for i, seed, x, y, angle, road in frontages:
        lot = lots[i]
        require((lot['seed'], lot['x'], lot['y'], lot['a'], lot['road']) == (seed, x, y, angle, road),
                f'Live frontage mismatch at lot {i}')
    from riverfront import noise
    require(model.get('railScreens') == noise.web_screens(noise.measure(model)),
            'Live noise screens do not match surveyed lots')
    # The four upper-deck demo cars are installed separately by the viewer.
    actors = model['motion']['actors']
    require(Counter(a['kind'] for a in actors) ==
            {'road':495, 'foot':410, 'bike':54, 'bus':23, 'rail':20, 'water':3},
            'Unexpected Live actor counts')
    homes = model['study']['homes']
    addresses = json.loads(sources['live/riverfront/addresses.json'])
    require(len(homes) == len(addresses) == 306 and
            {h['id']: h['index'] for h in homes} == addresses, 'Residential address mismatch')
    counts = Counter((h['id'][0], lots[h['index']]['type'], h['units']) for h in homes)
    require(counts == {('D', 'detached', 1): 200, ('R', 'row', 1): 100, ('A', 'apartment', 50): 6},
            'Residential type or unit count mismatch')


def classify(assets, sources):
    require(json.loads(assets['surfaces'])['names'] == FINISHES, 'Finish codes changed')
    model = json.loads(assets['routes'])
    check_layout(model, sources)
    lots = model['lots']
    homes = {h['index'] for h in model['study']['homes']}
    require(len(homes) == 306 and homes == {i for i,l in enumerate(lots)
            if l['type'] in ('row','detached','apartment')}, 'Residential index mismatch')
    require([l['type'] for l in lots[:8]] == list(LANDMARKS), 'Public lot order changed')
    require(all(lots[i]['type'] == ('loft' if i == 330 else 'shop') for i in SHOPS),
            'Quayside lot types changed')
    sites = [site for group in LANDMARKS.values() for site in group] + ['E3']
    require(set(sites + ['T1']) <= {s['id'] for s in model['study']['sites']}, 'Missing site IDs')
    tags = list(range(len(lots))) + list(EXTRAS) + sites
    codes = {tag: i for i,tag in enumerate(tags)}
    shops = {'Quay / Quayside / ' + name: index for index,name in SHOPS.items()}
    (lookup, expected), (roof_lookup, roof_expected) = replay(sources, model, homes)
    roof_counts = np.zeros_like(roof_expected)
    actual = np.zeros_like(expected)
    civic = json.loads(subprocess.check_output(['node', str(HERE/'civic.mjs')], cwd=ROOT))
    require(civic.keys() == LANDMARKS.keys(), 'Source landmark set changed')
    report = {}
    covered = set()
    for b in batches(assets['district'], baseline.PROTECTED):
        if b.name in LANDMARKS:
            i = list(LANDMARKS).index(b.name)
            labels = landmark(b, lots[i], civic[b.name], codes)
        elif b.name == nuclear.NAME:
            labels = station(b, nuclear.site(model), codes)
        elif b.name in shops:
            # Return wall, masonry and roof cap. Exclude paving, counters and flowerpots.
            slate = (b.finish == 16) & (b.xyz[b.faces,1].mean(1) > 4000)
            require(slate.sum() == 12 and (b.finish == 5).sum() == 12,
                    f'{b.name}: missing roof or rear wall')
            labels = np.where(np.isin(b.finish,[4,5]) | slate, shops[b.name], -1)
        elif b.name.startswith(('City | ', 'Riverside | ')) or b.name == 'Island • waterside promenade':
            labels = neighbourhood(b, lookup, actual, lots, homes, roof_lookup, roof_counts)
        else:
            continue
        if (labels >= 0).any():
            report[b.name] = encode(b, labels, tags)
            covered.update(labels[labels >= 0].tolist())
    require(np.array_equal(actual, expected),
            f'Source face count mismatch at {np.flatnonzero(actual != expected).tolist()[:20]}')
    require(np.array_equal(roof_counts, roof_expected) and set(np.flatnonzero(roof_counts)) == homes,
            f'Residential roof mismatch at {np.flatnonzero(roof_counts != roof_expected).tolist()[:20]}')
    require(all(roof_counts[i] == 38 for i in homes if lots[i]['type'] == 'apartment'),
            'Expected 3 slabs and 1 zinc deck per apartment')
    print(f'Residential roof faces: {roof_counts.sum()}/{roof_expected.sum()}')
    missing = set(range(8, len(tags))) - covered
    require(not missing, f'Missing lot/site coverage: {[tags[i] for i in sorted(missing)[:20]]}')
    totals = Counter()
    for batch in report.values():
        for _, count, tag in batch['runs']:
            key = tag if isinstance(tag, str) else ('quay' if tag in SHOPS else lots[tag]['type'])
            totals[key] += count
    print(f'{len(lots)} lots. Faces by use:', json.dumps(totals, sort_keys=True))
    require(not any(name.startswith(('Trackside | Noise screens',
            'Silverville | Silver Creek crossings')) for name in report),
            'Rail screens or bridge geometry selected as buildings')
    return report


def build():
    sources = checked_sources(ROOT)
    assets = inputs(ROOT)
    district_hash = check_hashes(assets)
    mesh = hashlib.sha256(assets['dynamic'])
    mesh.update(assets['district'])
    report = classify(assets, sources)
    payload = dict(sha256=district_hash, sha256Mesh=mesh.hexdigest(), batches=report)
    raw = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode()
    runs = [row for b in report.values() for row in b['runs']]
    print(f'{len(report)} batches, {len(runs)} runs, {sum(r[1] for r in runs)} faces')
    print(f'district={district_hash}\nmesh={mesh.hexdigest()}\noutput={digest(raw)}')
    require(digest(raw) == baseline.OUTPUT, 'Output changed. Review classification before updating OUTPUT.')
    return raw


def write_table(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(dir=path.parent, delete=False)
    tmp = Path(temp.name)
    try:
        with temp:
            temp.write(raw)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--check', action='store_true', help='Rebuild and verify in memory without writing')
    action.add_argument('--publish', action='store_true', help='Write the verified Studio outline archive')
    args = parser.parse_args()
    print('WARNING: line-based rules in civic.mjs and replay.py. Source hash checks are mandatory.')
    raw = build()
    if args.publish:
        target = ROOT / 'assets/closeup/use-faces.json.gz'
        if not target.exists() or gzip.decompress(target.read_bytes()) != raw:
            write_table(target,gzip.compress(raw,compresslevel=9,mtime=0))
        print(f'Checked {target.relative_to(ROOT)}')
    elif not args.check:
        write_table(OUTPUT, raw)
        print(f'Wrote {OUTPUT.relative_to(ROOT)}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f'Face audit failed: {exc}')
