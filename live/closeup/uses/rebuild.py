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
# Optional package directory from live/README.md. Prefer the active environment.
if (ROOT / 'tmp/live-py/numpy').is_dir():
    sys.path.append(str(ROOT / 'tmp/live-py'))
import numpy as np

import baseline
from geometry import batches, digest, encode, inputs, require
from replay import EXTRAS, SHOPS, replay

OUTPUT = ROOT / 'tmp/live/closeup/face-runs.json'
LANDMARKS = {
    'office': ('B2',), 'market': ('B1',), 'city': ('C1','C2','C3'), 'hospital': ('C4',),
    'campus': ('S1','S2'), 'sports': ('S3',), 'utility': ('E1','E2','G1'),
    'industry': ('B3','E3','E4'),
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


def landmark(batch, lot, source, codes):
    # Inverse of live/city.py: the model uses (east, north, up), the web mesh (east, up, -north).
    co, si = math.cos(lot['a']), math.sin(lot['a'])
    p = batch.xyz[batch.faces][:,:,[0,2,1]] * [.001,-.001,.001] - [lot['x'],lot['y'],.145]
    local = p @ np.array([[co,-si,0], [si,co,0], [0,0,1]]) / lot['scale']
    expected = np.asarray(source['points'])
    require(local.shape == expected.shape and np.max(np.abs(local-expected)) <= .002,
            f'{batch.name}: source triangle order or position changed (>2 mm)')
    labels = np.array([codes[s] if s else -1 for s in source['sites']])
    shell = np.isin(batch.finish, [7,8,12])
    if batch.name == 'industry':
        # The green domes and their collars in src/energy.js are exported as grass.
        domes = (labels == codes['E3']) & (batch.finish == 19)
        colors = Counter(bytes(rgb).hex() for rgb in batch.rgba[batch.faces[domes,0],:3])
        require(colors == {'67a45e':40, '357861':192}, 'Digester domes or collars changed')
        shell |= domes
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


def classify(assets, sources):
    require(json.loads(assets['surfaces'])['names'] == FINISHES, 'Finish codes changed')
    model = json.loads(assets['routes'])
    lots = model['lots']
    homes = {h['index'] for h in model['study']['homes']}
    require(len(homes) == 306 and homes == {i for i,l in enumerate(lots)
            if l['type'] in ('row','detached','apartment')}, 'Residential index mismatch')
    require([l['type'] for l in lots[:8]] == list(LANDMARKS), 'Public lot order changed')
    require(all(lots[i]['type'] == ('loft' if i == 330 else 'shop') for i in SHOPS),
            'Quayside lot types changed')
    sites = [site for group in LANDMARKS.values() for site in group]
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
    for b in batches(assets['district']):
        if b.name in LANDMARKS:
            i = list(LANDMARKS).index(b.name)
            labels = landmark(b, lots[i], civic[b.name], codes)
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
