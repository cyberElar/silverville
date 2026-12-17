"""Export the household screening table for the digital district, in metres."""
import argparse
import csv
import json
from pathlib import Path

if __package__:
    from .noise import measure, web_screens
else:
    from noise import measure, web_screens

ROOT = Path(__file__).resolve().parents[2]
HEADER = ('门牌 / ID', '户数 / Homes', '侧别 / Rail side',
          '外墙至最近轨道中心线 m / Nearest track to footprint (m)',
          '住宅中心至最近轨道中心线 m / Nearest track to centre (m)',
          '纳入100米筛查 / Within 100 m',
          '同侧中心投影屏段 / Screen ID at centre projection',
          '支承位置 / Mount')
MOUNTS = {'deck': '站端翼板 / Deck', 'parapet': '轨旁边墙 / Parapet',
          'platform': '站台外侧 / Platform edge'}


def export(plan, dest):
    report = measure(plan)
    if web_screens(report) != plan['railScreens'] or report['setback_m'] != 100:
        raise ValueError('请用同一版本生成轨道与屏障')
    rows = []
    for home in sorted(report['homes'], key=lambda row: row['address']):
        matches = [(i, s) for i, s in enumerate(report['intervals'], 1)
                   if home['side'] == s['side'] and s['start_m'] <= home['s_m'] <= s['end_m']]
        if bool(matches) != home['screen_at_projection']:
            raise ValueError(home['address'])
        rows.append([home['address'], home['weight'],
                     '轨北 / North' if home['side'] > 0 else '轨南 / South',
                     f"{home['distance_m']:.2f}", f"{home['center_m']:.2f}",
                     '是 / Yes' if home['selected'] else '否 / No',
                     ' + '.join(f'S{i:02d}' for i, _ in matches),
                     ' + '.join(MOUNTS[s['mount']] for _, s in matches)])
    if len({r[0] for r in rows}) != 306 or sum(r[1] for r in rows) != 600:
        raise ValueError('门牌或户数发生变化')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open('w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f)
        out.writerow(HEADER)
        out.writerows(rows)
    print(dest, len(rows), 'addresses,', report['selected_households'], 'homes within 100 m')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, default=ROOT/'tmp/live/plan.json')
    parser.add_argument('--out', type=Path, default=ROOT/'output/live/Silverville-Rail.csv')
    args = parser.parse_args()
    export(json.loads(args.plan.read_bytes()), args.out)