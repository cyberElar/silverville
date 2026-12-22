"""Printable equivalents of the 273 named objects in the Ultra address atlas."""
import importlib
import numpy as np
from forms import M,box,union
from layout import PARTS, DIMS

# Manifold's split uses the same coordinates on both sides of a colour boundary.
# Each decorative part remains registered with its base in the multi-body 3MF.
PALETTE = {
    'Ivory': ('暖白','#F3EFE0'),
    'Clay': ('陶瓦红','#B65B43'),
    'Stone': ('浅灰','#BFC9CF'),
    'Sand': ('浅沙色','#DDBB89'),
    'Slate': ('深灰','#566370'),
    'Solar': ('深蓝','#183C78'),
    'Red': ('红色','#C33D37'),
    'Ochre': ('黄色','#F1BC49'),
}
BUILDERS = {
    'D':'detached','L':'terraces','A':'apartments','H':'hotels','M':'shops','O':'offices',
    'B1':'mall','B2':'district','B3':'factory','C1':'townhall','C2':'court','C3':'prison',
    'C4':'hospital','S':'schools','E1':'wind','E2':'solar','E3':'nuclear','E4':'gas',
    'G1':'substation','T1':'station'
}
ROOF = dict(D=3.2,L=4.6)
TINT = dict(D='Ivory',A='Ivory',L='Ivory',H='Sand',M='Sand',O='Stone',S='Sand',
            B1='Sand',B2='Stone',B3='Stone',C1='Ivory',C2='Ivory',C3='Stone',
            C4='Ivory',E1='Ivory',E2='Stone',E3='Stone',E4='Stone',G1='Stone',T1='Ivory')


def cleaned(obj):
    shape=obj.simplify(1e-5)
    assert shape.status().name=='NoError' and shape.volume()>0
    return shape


def item(b,whole,paints,group,**extra):
    key=b['id']
    solid=cleaned(whole)
    bounds=solid.bounding_box()
    assert np.allclose(bounds[:3],0,atol=1e-5), (key,bounds)
    assert len(solid.decompose())==1,(key,'detached shells')
    if 'h' in b:
        assert np.allclose(bounds[3:],[b[k]for k in DIMS],atol=1e-5),(key,bounds)
    colors={k:cleaned(s)for k,s in paints.items()}
    if len(colors)>1:
        total=sum(sub.volume() for sub in colors.values())
        assert abs(total-solid.volume())<1e-4,(key,total,solid.volume())
        assert (solid-union(colors.values())).volume()<1e-4,key
    return dict(b,group=group,solid=solid,colors=colors,dims=[round(float(n),5)for n in bounds[3:]],
                **extra)


def building(b):
    key=b['id']
    kind=key if key in BUILDERS else key[0]
    module=importlib.import_module(BUILDERS[kind])
    whole=cleaned(module.build(b))
    color=TINT[kind]
    paints={color:whole}
    if kind in ROOF:
        top,base=whole.split_by_plane((0,0,1),ROOF[kind])
        paints={'Ivory':base,'Clay':top}
    elif key=='E2':
        panels=module.panels(b)
        paints={'Stone':whole-panels,'Solar':panels}
    elif key=='S2':
        pv,base=whole.split_by_plane((0,0,1),round(b['h']-.6,5))
        paints={'Sand':base,'Solar':pv}
    elif key=='C4':
        cross=module.cross(b)
        paints={'Ivory':whole-cross,'Red':cross}
    elif key=='C3':
        cap,base=whole.split_by_plane((0,0,1),round(b['h']-.62,5))
        paints={'Stone':base,'Slate':cap}
    elif key=='T1':
        from elevated import PIER,BASE
        panel=module.screen(b)
        cap,base=(whole-panel).split_by_plane((0,0,1),PIER+BASE)
        paints={'Ivory':base,'Slate':cap,'Solar':panel}
    elif key=='C1':
        cap,base=whole.split_by_plane((0,0,1),12.6)
        paints={'Ivory':base,'Slate':cap}
    return item(b,whole,paints,'Houses' if kind=='D' else 'Buildings',
                variant=BUILDERS[kind],angle=b['a'],elevation=0)


def buildings():
    cache={}
    for b in PARTS.values():
        if b['key']=='D':
            num=int(b['id'][1:])
            variant=num%4 if num%2 else 0
            if variant not in cache:
                cache[variant]=building(b)
            yield {**cache[variant],**b,'angle':b['a']}
        else:
            yield building(b)


if __name__=='__main__':
    for r in buildings():
        if not r['id'].startswith('D0'):
            if r['key']=='D':continue
            print(r['id'],r['solid'].num_tri(),list(r['colors']))
