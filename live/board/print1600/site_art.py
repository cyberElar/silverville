"""Ground graphics of the amended walking and transport plan. No raised decks."""
from connections import *
from math import atan2

BLUE='#377B93';EDGE='#93AAA0';MINT='#B6E3D1';INK='#184C4D'
PAPER='#FFF8E4';ORANGE='#DC702C';BRICK='#A04931'
PAVING='#9BAAAC'
PARK='#74A774'
WIDTH=1.64

def routes():
    parks=greenway()
    return [parks['T4'],parks['T4E'],parks['park'],*parks['links'].values()]

@lru_cache(None)
def frontages():
    from paths import Walking
    walk=Walking()
    assert not walk.failures
    return {k:l for k,l in walk.spurs.items() if k in ADDR and l.length>.53}

@lru_cache(None)
def reserve():
    walking,drive=public_space()
    return sh.union_all([BUS_PAVING,*[t.buffer(.76)for t in frontages().values()],*[t.buffer(1.5)for t in walking.values()],
                         *[t.buffer(2.2)for t in drive.values()],
                         *[Point(v).buffer(4.) for v in PINS.values()],
                         *[l.buffer(1.35)for l in routes()]])

def text(p,x,y,txt,color,w=5.4,height=3.2):
    p.rect(x-w*.5,y-height*.5,w,height,color,'#FEFEED',.13,.7)
    p.label(x,y,txt,1.86,'#FFFFFF','No',limit=w-.42)

def line(p,g,color,w,sty=None):
    for t in sh.get_parts(g):
        if t.geom_type=='LineString'and not t.is_empty:
            p.line(list(t.coords),color,w,sty)

def poly(p,q,c,s=None,t=.12):
    if q.geom_type=='Polygon'and not q.is_empty:p.polygon(list(q.exterior.coords),c,s,t)

def access_streets(p):
    public,drive=public_space()
    # Stops remain readable even in the assembly terrain texture.
    _,curbs,pave=street_art()
    for key,b in BAYS.items():
        ramp=b['board']
        poly(p,ramp,'#F7C676','#99532C',.12)
        line(p,b['kerb'],'#CF7E36',.26)
        poly(p,b['aisle'],MINT)
        line(p,b['line'],'#3B9276',.19,[.77,.43])
        if key.startswith('V'):
            x,y,a=b['pose']
            p.c.saveState();p.c.translate(x,y);p.c.rotate(-degrees(a))
            if cos(a)<0:p.c.rotate(180)
            text(p,0,-.06,key[:2],BLUE,3.63,1.5);p.c.restoreState()
    blocked=sh.union_all([BUILDINGS.buffer(.02),pave.buffer(.04),BUS_PAVING,WET])
    p.c.saveState();p.clip_area(FRAME-blocked)
    for l in frontages().values():line(p,l,PAPER,.87)
    for name,l in drive.items():
        d=2.9 if name in ('C4','W1')else 2.48
        line(p,l,'#E4E7DC',d+.88)
        line(p,l,PAVING,d)
        line(p,l,'#FDF7DE',.13,[1.28,.8])
        for f in [.23,.7] if name[0]=='K'or name in ['C4','W1']else []:
            x,y=l.interpolate(f,normalized=True).coords[0]
            b=l.interpolate(f*l.length+.1)
            p.c.saveState();p.c.translate(x,y);p.c.rotate(degrees(atan2(b.y-y,b.x-x)))
            p.polygon([(-.66,-.51),(.62,0),(-.66,.51),(-.36,0)],'#FAFCF7')
            p.c.restoreState()
    for name,l in public.items():
        line(p,l,'#C4D2BA',2.14)
        line(p,l,PAPER,1.65)
        if name in ['S1','S2','S3','C4','T1','station','E5','W1','P2']or name.endswith('zebra'):
            line(p,l,'#498B79',.23,[1.18,.63])
    for name,l in greenway()['links'].items():
        line(p,l,'#FFF5D7',1.64)
    for name in ('T4','T4E'):
        # Sharpen the curved corners near the marked crossings. Leave the
        # crossing ink and signals at grade, below the modelled bridge.
        l=greenway()[name]
        for arm in (['T2W','T5W']if name=='T4'else['T2E','T5E']):
            segment=l.intersection(ARMS[arm].buffer(17))
            line(p,segment,'#FFFAE7',1.64)
    p.c.restoreState()
    # White arrows are omitted from open water and bridge decks. Both sides
    # keep an accessible approach aligned to the tapped curb.
    for name in ('T3W','T3E'):
        l=greenway()['links'][name+'-ramp']
        x,y=l.coords[0]
        p.circle(x,y,.58,'#E0B46A','#FCF5E4',.15)
    # Entry points and conditional outdoor service sites, all drawn at grade.
    for k,(x,y) in PINS.items():
        if k in ('W1','W2','E5','S+'):
            p.circle(x,y,3.44,'#CAE1B8','#5F9569',.2)
            text(p,x,y,k,BRICK if k=='W1'else'#31694E')
        elif k.startswith('K'):text(p,x,y,k,BLUE,4.6,2.78)
        elif k=='H+':text(p,x,y,'ER',BRICK,4.6,2.68)
        elif k=='AE':text(p,x,y,'SV',INK,4.6,2.68)
        elif k=='B+':text(p,x,y,'B+',INK,4.6,2.68)
        elif k=='R+':text(p,x,y,'M+',INK,4.6,2.68)
        elif k in ('BG','BC'):text(p,x,y,k,'#926229',5.2,3.)
    # The shared party wall is a paper joint between two removable objects.
    a=MAIN['L19'];x,y=a['x'],a['y'];w,d=a['w'],a['d']
    p.c.saveState();p.c.translate(x,y);p.c.rotate(-degrees(a['a']))
    p.rect(-w/2-TERRACE_JOINT,-d/2,TERRACE_JOINT,d,'#AA6743')
    p.c.restoreState()
    for k in ['E1','E2']:
        q=MAIN[k]
        x=q['x']+sin(q['a'])*(q['d']*.5+1.6);y=q['y']+cos(q['a'])*(q['d']*.5+1.6)
        # A small south marker stays visible beyond the final footprint.
        p.c.saveState();p.c.translate(x,y);p.c.rotate(-4.5)
        p.polygon([(-.49,-6.51),(.92,-5.67),(-.49,-4.83)],'#AE602B')
        p.c.restoreState()
