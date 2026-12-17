"""Station furniture is independent of the transit route and classroom geometry."""
from math import pi, sin, cos, tau

import bpy
from parts import Kit, material
from urban_utils import mat
from quayside import replace_collection
from park import add_park


def clear_screen():
    m=mat('Stop screen','82aaba',.18,.25)
    t=m.node_tree
    mix=t.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value=.175
    clear=t.nodes.new('ShaderNodeBsdfTransparent')
    t.links.new(clear.outputs[0],mix.inputs[1])
    t.links.new(t.nodes['Principled BSDF'].outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],t.nodes['Material Output'].inputs[0])
    return m


def shelter(city,line,pane):
    k=Kit(city,'Shelter '+line)
    teal=mat('Transit enamel / green','156266',.32,.47)
    white=mat('Stop letters','ebf5d4',.36,0,.75)
    lamp=material('Stops • light')
    solar=material('Riverside · Solar cells')
    # The bus pulls in on +Y. Keep the front of the shelter open.
    for x in (-3.96,0,3.96):
        k.box(x,-.907,1.385,.118,.175,2.77,k.steel)
        k.box(x,-.907,.031,.26,.317,.062,k.steel)
        for side in (-1,1):
            for y in (-1.011,-.803):
                k.bolt((x+.09*side,y,.063),r=.012)
        k.beam((x,-.91,2.161),(x,.59,2.758),.047,k.steel,16)
        k.beam((x,-1.227,2.744),(x,.713,2.744),.063,teal,14)
    for j in range(4):
        x=(j-1.5)*1.98
        k.face([(x+u,-.922,z)for u,z in ((-.93,.25),(.93,.25),(.93,2.62),(-.93,2.62))],pane)
        for z in (.246,2.623):
            k.box(x,-.923,z,1.936,.043,.039,k.silver)
        for dx in (-.845,.845):
            for z in (.364,2.498):
                k.bolt((x+dx,-.917,z),(0,1,0),.022)
        for a in range(17):
            k.box(x+(a-8)*.104,-.923,1.296,.065,.005,.021,white)
        k.box(x,-.384,2.727,1.85,.076,.044,lamp)
    for s in (-1,1):
        k.include('Quay bench',(1.85*s,-.469,0),pi)
    k.box(0,-.257,2.843,8.55,2.095,.134,teal)
    for x in (-4.254,4.254):
        k.box(x,-.244,2.939,.054,2.072,.074,k.silver)
    for j in range(12):
        x=(j-5.5)*.697
        k.box(x,-.258,2.927,.672,1.901,.035,solar)
        for i in range(5):
            k.box(x,-.252+.37*(i-2),2.948,.663,.009,.006,k.silver)
        k.box(x,-.26,2.948,.009,1.89,.006,k.silver)
    k.box(0,.795,2.787,8.48,.044,.241,teal)
    k.inscription('S I L V E R V I L L E   /   T R A N S I T',(0,.824,2.788),.127,white,pi)
    k.cyl(4.665,-.09,1.586,.061,.047,3.17,k.steel,24)
    k.cyl(4.665,-.09,.062,.123,.09,.124,k.silver,24)
    k.box(4.665,-.09,3.034,.901,.147,.718,teal)
    k.box(4.665,-.09,2.249,.744,.11,.641,k.paper)
    for s in (-1,1):
        k.inscription(line,(4.665,-.09+s*.078,3.053),.386,white,pi if s==1 else 0)
        k.inscription('SILVERVILLE',(4.665,-.09+s*.061,2.458),.07,teal,pi if s==1 else 0)
        for i in range(6):
            k.box(4.665,-.09+s*.06,2.362-.059*i,.57,.007,.013,teal)
    k.finish(.002)


def install(city,data):
    replace_collection('06   Local transit   •   公交站')
    pane=clear_screen()
    for line in ('6A','6B'):
        shelter(city,line,pane)
    for i,(x,y,a,road,station) in enumerate(data['motion']['stops']):
        city.add('Shelter '+('6A' if road==2 else '6B'),(x,y,.12),a,layer='Public transport')
        if i%3==0:
            city.add('woman-with-shopping-bags' if i%2 else 'man-in-raincoat',
                     (x+3.41*cos(a),y+3.41*sin(a),.12),a+1.334,layer='Waiting passengers')
    replace_collection('East bank • Community playing fields')
    def seat(p,angle):
        city.add('Quay bench',p,angle,layer='Playing fields')
    return add_park(data,[],bench=seat)
