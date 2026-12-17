"""Shared inspection cameras for Studio and the standalone Ultra project."""
import json
from math import atan2, hypot
from compile import Kit, ROOT, config
import numpy as np

# All measurements are in the same local frames as the component builders.
# Infrastructure sites without a lot already use the city's metre grid.
VIEWS = [
    ('C1', '市政厅钟塔', 'Town Hall clock', (5.4,-7.3,24.5), (0,6.7,22), 32),
    ('B1', '河湾市集果摊', 'Market fruit stall', (-16.2,-28.6,2.95), (-18.20,-21.7,2.78), 29),
    ('M02', '北岸书店', 'Quayside bookshop', (2.44,-2.24,1.41), (2.55,.51,1.19), 45),
    ('M04', '河畔咖啡吧', 'Riverside coffee bar', (-3.42,-1.13,1.31), (-3.54,.54,1.11), 44),
    ('T1', '银溪站台', 'Silverville platform', (-186.2,242.4,19.29), (-174,240.65,20.12), 22),
    ('T2', '双拱桥钢构', 'Twin arch bracing', (-1.5,74.5,23), (47,108,20), 25),
    ('P1', '河心岛音乐亭', 'Island bandstand', (1.9,-11.7,2.3), (-13.4,-4,3.56), 26),
    ('T3', '步行桥栏杆', 'Footbridge railings', (-70,-45.6,1.66), (-91,-45.8,1.1), 34),
    ('A06', '公寓阳台绿植', 'Balcony planting', (-.06,-9.3,18.15), (2.55,-8.98,17.51), 23),
    ('R002', '联排住宅入口', 'Townhouse doors', (4.8,-12.5,2.2), (.35,-5.1,2.7), 29),
    ('D033', '独栋住宅门廊', 'Detached house porch', (-6.3,-14,2.5), (0,-5.4,3.05), 29),
    ('C4', '医院落客雨棚', 'Hospital drop-off', (-10.8,-25.2,1.84), (-4.65,-16.4,2.88), 28),
    ('C1', '市政厅门廊', 'Town Hall portico', (-1.55,-14.7,2.52), (0,5.6,5.91), 27),
    ('O01', '商务塔楼冠部', 'Tower crown', (34,-34,183), (0,0,159), 30),
    ('E2', '光伏支架', 'Solar racking', (-1,-33,8.7), (-12.4,-22.4,3.35), 27),
    ('E1', '风机测风装置', 'Turbine anemometer', (8.5,31.1,46.1), (0,22.4,42.65), 31),
    ('E1', '风机检修平台', 'Turbine service deck', (6.1,13.2,2.6), (0,21.55,1.75), 29),
    ('Q330', '活版印刷铺', 'Letterpress window', (2.51,-1.52,1.44), (2.26,.54,1.17), 43),
    ('A06', '公寓门牌', 'Apartment entrance', (3.1,-14.85,1.72), (.32,-8.75,2), 26),
    ('C4', '医院楼顶风机', 'Rooftop air handling', (31,10,20.4), (26,15.75,16.45), 32),
    ('E2', '支架检修箱', 'PV service cabinet', (-10.95,-19.2,1.6), (-7.65,-22.15,2.06), 23),
    ('Stops', '无障碍候车亭', 'Accessible bus stop', (-115.6,79.64,1.7), (-110.4,78.23,1.78), 24),
    ('Island', '岛岸石隙草甸', 'Island shoreline', (17.7,-35,.65), (9.8,-29,-.95), 27),
    ('Quay', '上游木码头', 'Upper quay', (53,180,2.4), (44,186,-.2), 30),
]

def generate():
    plan,specs,_=config()
    result=[]
    for i,(code,title,en,a,b,lens) in enumerate(VIEWS,1):
        kit=Kit(plan,code,*specs[code],{})
        eye,target=(np.array(q)@kit.rot+kit.origin for q in (a,b))
        dx,dy,dz=target-eye
        x,y,z=eye.round(6)
        result.append(dict(id=f'U{i:02d}',site=code,title=title,en=en,
                           x=x,y=y,z=z,target=target.round(6).tolist(),
                           yaw=round(atan2(-dx,dy),9),pitch=round(atan2(dz,hypot(dx,dy)),9),lens=lens))
    path=ROOT/'assets/closeup/detail-views.json'
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Detail viewpoints',len(result))

if __name__=='__main__':
    generate()
