"""Keep tree trunks and crowns clear of the two stacked crossings and their approaches."""
from collections import defaultdict
from math import cos, sin, floor, hypot

def tree_clearance(data):
    segments=defaultdict(list)
    def reserve(a,b,width):
        x,y=a
        u,v=b
        dx,dy=u-x,v-y
        gap=width+12
        for i in range(floor((min(x,u)-gap)/30),floor((max(x,u)+gap)/30)+1):
            for j in range(floor((min(y,v)-gap)/30),floor((max(y,v)+gap)/30)+1):
                segments[i,j].append((x,y,dx,dy,max(dx*dx+dy*dy,1e-7),width))
    for arm in data['riverfront']['approaches']['arms'].values():
        path=[p[1:3] for p in arm['line']]
        for a,b in zip(path,path[1:]):
            reserve(a,b,7.8)
        for sup in arm['supports']:
            for pad in sup['pads']:reserve(pad,pad,1.35)
    for road in data['roads']:
        if road['name'] not in ('arch','south bridge'):continue
        for a,b in zip(road['points'],road['points'][1:]):
            if min(abs(a[0]),abs(b[0]))<170:reserve(a,b,road['w']*.5+road['sw']+1.7)
    plots=defaultdict(list)
    for lot in data['lots']+[data['riverfront']['nuclear']]:
        x,y,a,w,d=(lot[k] for k in ('x','y','a','w','d'))
        r=hypot(w,d)*.5+2
        for i in range(floor((x-r)/30),floor((x+r)/30)+1):
            for j in range(floor((y-r)/30),floor((y+r)/30)+1):
                plots[i,j].append((x,y,cos(a),sin(a),w/2,d/2))
    def clear(x,y,h):
        key=floor(x/30),floor(y/30)
        for u,v,dx,dy,den,w in segments.get(key,()):
            t=min(1.,max(0.,((x-u)*dx+(y-v)*dy)/den))
            if hypot(x-u-t*dx,y-v-t*dy)<w+.405*h:return False
        for u,v,c,s,w,d in plots.get(key,()):
            if (abs((x-u)*c+(y-v)*s)<w+.35 and abs((y-v)*c-(x-u)*s)<d+.35):
                return False
        return True
    return clear
