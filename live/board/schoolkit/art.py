"""Shared drawing conventions. Sheet space is mm, positive y down the page."""
import math
from functools import lru_cache
import sys
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics

from parts import DATA, CAT, PARTS, ROOT, shape

sys.path.insert(0, str(ROOT / "live/board"))
import paper

paper.use_layout(DATA)

INK="#113C3C"
TEAL="#00766C"
MUTE="#466361"
LINE="#C9D9D2"
WASH="#E8F3ED"
PAPER="#F7F6EE"
RUST="#AE4A25"
ORANGE="#F6AD55"
SAND="#F8EDD9"
BLUE="#1E6287"
WHITE="#FFFFFF"


def mix(a,b,amount=.5):
    return "#"+"".join(f"{round(int(a[j:j+2],16)*(1-amount)+int(b[j:j+2],16)*amount):02x}"
                      for j in [1,3,5])


def tw(t,size,font="cn"):
    return pdfmetrics.stringWidth(str(t),font,size)


def fit(p,x,y,t,w,size=3.4,font="cn",col=INK,align="left",min_ratio=.75):
    use=min(size,w*size/max(.01,tw(t,size,font)))
    assert use>=size*min_ratio-.01, (p.c.getPageNumber(),t,w,round(use,2))
    p.text(x,y,t,use,font,col,align)


def paragraph(p,x,y,t,w,size=3.3,lead=5.2,col=MUTE,limit=3,font="cn"):
    import re
    rows=[]
    s=""
    for token in re.findall(r"[0-9a-zA-Z./%×＋+-]+|.",t):
        if s and tw(s+token,size,font)>w and token not in "，。？！、）】”":
            rows.append(s.rstrip())
            s=token.lstrip()
        else:
            s+=token
    if s:
        rows.append(s)
    assert len(rows)<=limit,(len(rows),t)
    for i,line in enumerate(rows):
        fit(p,x,y+i*lead,line,w,size,font,col,min_ratio=.91)
    return y+(len(rows)-1)*lead


def arrow(p,x1,y1,x2,y2,col=TEAL,weight=.46,head=2.1):
    theta=math.atan2(y2-y1,x2-x1)
    pts=[(x2-head*math.cos(theta+k),y2-head*math.sin(theta+k)) for k in (-.52,.52)]
    p.line([(x1,y1),(x2,y2)],col,weight)
    p.polygon([pts[0],(x2,y2),pts[1]],col)


def ruler(p,x,y):
    for j in range(5):
        p.rect(x+j*10,y,10,1.5,INK if j%2==0 else WHITE,INK,.16)
    p.text(x,y-1.35,"0",2.5,"num")
    p.text(x+50,y-1.35,"50 mm",2.5,"num",INK,"right")


class Book(paper.Sheet):
    def __init__(self,path,title):
        super().__init__(path,210,297,title)
        self.c.setAuthor("Silverville   /   Model workshop")

    def head(self,title,sub,kind="FIELD NOTES",tag=""):
        self.begin()
        # Folded-corner handout mark.
        self.rect(12,9,5,5,TEAL)
        self.polygon([(14,9),(17,9),(17,12)],ORANGE)
        self.text(20,13.3,"SILVERVILLE",3.7,"num",INK)
        self.text(52,13.2,"/    "+kind,2.95,"num",TEAL)
        self.text(198,13.2,tag,3.1,"bold",TEAL,"right")
        self.line([(12,17.6),(198,17.6)],INK,.38)
        self.text(12,28.6,title,7.15,"bold",INK)
        fit(self,12,36.2,sub,186,3.25,"cn",MUTE)
        self.c.bookmarkPage("p"+str(self.c.getPageNumber()))
        self.c.addOutlineEntry(title,"p"+str(self.c.getPageNumber()))

    def foot(self,note="",cal=False):
        self.line([(12,280),(198,280)],LINE,.32)
        if cal:
            ruler(self,12,287)
            fit(self,68,287.6,note,113,2.85,"cn",MUTE)
        else:
            fit(self,12,287.6,note or "SILVERVILLE    /    AP ENVIRONMENTAL SCIENCE",164,2.85,"cn",MUTE)
        self.text(198,287.9,f"{self.c.getPageNumber():02}",4.2,"num",TEAL,"right")
        self.c.showPage()

    def section(self,y,label,aside=""):
        self.rect(12,y-3.75,1.45,4.45,TEAL)
        self.text(16,y,label,4.15,"bold",INK)
        self.text(198,y,aside,2.97,"cn",MUTE,"right")

    def note(self,y,title,text,warning=False,height=20):
        col=RUST if warning else TEAL
        self.rect(12,y,186,height,SAND if warning else WASH,r=1.4)
        self.text(16,y+6.2,title,3.5,"bold",col)
        paragraph(self,16,y+12,text,178,3.12,4.7,INK,limit=2)

    def table(self,y,widths,labels,rows,h=9.2,fs=3.15,colors=None):
        assert abs(sum(widths)-186)<.01
        self.rect(12,y,186,8,INK)
        for j,row in enumerate([labels]+list(rows)):
            if j:
                if j%2:
                    self.rect(12,y,186,h,"#F1F5F1")
                self.line([(12,y+h),(198,y+h)],LINE,.17)
            x=12
            for n,(w,label) in enumerate(zip(widths,row,strict=True)):
                off=2.1
                if colors and j and n==0:
                    self.rect(x+2,y+h/2-1.55,3.1,3.1,colors[j-1],r=.45)
                    off=6.5
                fit(self,x+off,y+((h+fs*.72)/2 if j else 5.36),str(label),w-off-1.2,
                    fs if j else 3.03,"bold" if n==0 or not j else "cn",
                    WHITE if not j else INK if n<3 else MUTE)
                x+=w
            y+=8 if not j else h
        return y


@lru_cache(None)
def thumbnail(style):
    """Axonometric view of the actual STL, with per-face flat shading and a z-buffer."""
    import numpy as np
    from PIL import Image
    from miniatures import template
    from parts import GROUPS
    pts,tri=template(style)
    code=GROUPS[style][0]
    base=CAT[PARTS[code]["key"]]["color"]
    if style=="D_hip": base="#D97840"
    if style.endswith("shed"): base="#1D978D"
    col=np.array([int(base[n:n+2],16) for n in (1,3,5)],float)
    def unit(q):
        return np.array(q)/np.linalg.norm(q)
    view=unit([.61,-1,.69])
    a=unit([1,.61,0])
    b=np.cross(a,view)
    coords=pts@np.column_stack([a,b,view])
    coords[:,:2]-=coords[:,:2].min(axis=0)
    coords[:,:2]*=620/coords[:,:2].max()
    coords[:,:2]+=3
    w,h=np.ceil(coords[:,:2].max(axis=0)).astype(int)+4
    rgba=np.zeros((h,w,4),dtype=np.uint8)
    depth=np.full((h,w),-np.inf)
    for face in tri:
        A,B,C=pts[face]
        normal=unit(np.cross(B-A,C-A))
        if normal@view<=1e-7:
            continue
        t=coords[face]
        x0,y0,z0=t[0]
        da,db=t[1:]-t[0]
        l,u=t[:,:2].min(axis=0).astype(int)
        r,v=np.ceil(t[:,:2].max(axis=0)).astype(int)+1
        Y,X=np.mgrid[u:v,l:r]
        det=da[0]*db[1]-da[1]*db[0]
        if abs(det)<1e-7:
            continue
        p=((X-x0)*db[1]-(Y-y0)*db[0])/det
        q=((Y-y0)*da[0]-(X-x0)*da[1])/det
        z=z0+da[2]*p+db[2]*q
        region=depth[u:v,l:r]
        selected=(p>=-1e-6)&(q>=-1e-6)&(p+q<=1+1e-6)&(z>region)
        region[selected]=z[selected]
        light=np.clip(.59+.59*normal@unit([-.36,-.55,.91]),.45,1.2)
        color=np.clip(col*light+np.array([6,11,12])+max(0,light-.87)*64,0,255).astype(int)
        rgba[u:v,l:r][selected]=[*color,255]
    img=Image.fromarray(rgba)
    return img.resize((max(1,w//2),max(1,h//2)),Image.Resampling.LANCZOS)


def mini(p,code,x,y,w,h):
    from reportlab.lib.utils import ImageReader
    img=thumbnail(shape(PARTS[code]))
    f=min(w/img.width,h/img.height)
    dw,dh=f*img.width,f*img.height
    p.c.saveState()
    p.c.translate(x+(w-dw)/2,y+(h+dh)/2)
    p.c.scale(1,-1)
    p.c.drawImage(ImageReader(img),0,0,dw,dh,mask="auto")
    p.c.restoreState()
