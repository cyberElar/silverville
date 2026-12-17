"""精细城区四个坡脚的地面铺装，单位为世界米。"""
import shapely as sh
from shapely.geometry import LineString


def turn_paving(approaches, throats, rail_reserve):
    """合并四车道口与转弯扫掠面，包含超出原人行道外边线的部分。"""
    # 平坡按引道全宽接地，包含四条 3 m 车道及两侧路肩，托住过街铺装。
    pieces = [line.buffer(7.5, cap_style='flat') for line in throats]
    for code, arm in approaches['arms'].items():
        turns = approaches['turns'][code]
        for name in ('inLeft', 'inRight', 'outLeft', 'outRight'):
            turn = turns[name]
            if turn['receiver'] != arm['road']:
                raise ValueError(f'{code} {name} 接收道路与引道不符')
            # apronXY 已扣掉理想化的路面。以完整轮迹的 1.42 m 半宽为准，
            # 常规加宽 26 cm。铁路下方沿用既有街道，邻近圆角仅留
            # ground.clean 的 35 mm 轮廓简化余量，避免在预留带边界切出直角。
            path = LineString(turn['xy'])
            width = 1.42 + (.035 if path.distance(rail_reserve) < 1.68 else .26)
            pieces.append(path.buffer(width, cap_style='flat'))
    return sh.union_all(pieces).difference(rail_reserve)
