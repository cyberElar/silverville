"""东岸 C3 低层羁押所。深色屋面、朝西门廊与窗带对应迁址后的 Ultra。"""
from forms import box, union, recess


def build(b):
    w,d,h=b['w'],b['d'],b['h']
    # The park and the perimeter wall are printed on the ground drawing.
    # Thicken the portal so the miniature can be glued down independently.
    base=box(0,0,0,w,d,.42)
    core=box(.25,1.07,.36,w-.5,d-1.31,h-.92)
    front=box(w/2-1.34,.23,.36,2.68,1.27,1.55)
    roof=box(0,.82,h-.62,w,d-.82,.62)
    entry=box(w/2-1.53,0,1.9,3.06,1.29,.5)
    openings=[recess(w/2-.63,.43,1.26,1.29,.42,y=.23)]
    for j in range(6):
        openings.append(recess(.49+j*1.06,2.50,.65,.56,.36,y=1.07))
    for x in (-.14,w-.61):
        for y in (2.14,4.56):openings.append(box(x,y,1.14,.76,1.22,.73))
    return union([base,core,front,roof,entry])-union(openings)
