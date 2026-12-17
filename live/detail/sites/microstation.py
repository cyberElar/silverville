"""E3 概念外装。局部 -Y 是入口，机位和基座使用同一场址变换。"""
from riverfront.nuclear import HALL_FRONT, HALL_BACK, LOBBY_FRONT, ROOF


def build(k):
    # 两侧折线肋随主厅转折，窗带与檐口之间留出金属收边。
    for side in (-1, 1):
        for bay in range(10):
            y = HALL_FRONT + 1.5 + 3*bay
            k.box(side*12.3,y,5.59,.34,.32,10.82,'porcelain',bevel=.04,tier=0)
            k.bar((side*12.29,y,11),(side*9.32,y,13.97),.32,.26,'steel',tier=0)
            k.box(side*12.49,y,2.12,.05,.19,3.7,'brass',tier=2)
            k.box(side*12.105,y,9.355,.05,.34,1.64,'iron')
        for z in (8.49,10.22):
            k.box(side*12.105,3,z,.05,HALL_BACK-HALL_FRONT,.085,'steel')
        # 折边屋面两侧的立缝和纵向压条，中央留给标识。
        for i in range(21):
            k.box(side*8.31,HALL_FRONT+.5+1.45*i,ROOF+.04,1.16,.045,.08,'zinc',tier=2)
        k.box(side*8.96,3,ROOF+.055,.075,30.8,.11,'steel',tier=0)
        for end in (HALL_FRONT,HALL_BACK):
            facing = -1 if end == HALL_FRONT else 1
            for bay in range(6):
                k.box(side*(1+2*bay),end+facing*.12,9.35,.115,.08,1.88,'steel')
        for j in range(4):
            k.box(side*(1.5+j*2),HALL_BACK+.16,4.08,.13,.32,7.79,'zinc',tier=2)

    # 入口侧廊柱、分格窗、黄铜拉手和檐底灯带。
    front = LOBBY_FRONT
    for side in (-1,1):
        for x in (4.5,9.45):
            k.box(side*x,front-.82,2.34,.25,.25,4.32,'steel',bevel=.035,tier=0)
            k.box(side*x,front-.82,.385,.39,.39,.41,'concrete',bevel=.035)
        for x in (1.5,3,4.5,6,7.5):
            k.box(side*x,front-.14,2.028,.095,.1,3.696,'steel')
        k.box(side*.22,front-.31,1.38,.055,.06,.96,'brass',bevel=.012,tier=2)
        for z in (1.,1.76):
            k.box(side*.22,front-.185,z,.05,.19,.05,'brass',tier=2)
        k.box(side*4,front-.43,4.465,6.8,.095,.07,'light',tier=2)
        for i in range(5):
            k.box(side*(7.84+.39*i),front-.08,2.27,.12,.16,4.16,'porcelain')
    k.box(0,front-.14,1.51,.095,.1,2.66,'steel')
    k.box(0,front-.231,2.92,15.1,.08,.125,'zinc')
    k.box(0,front-.2,3.94,15.25,.22,.12,'steel',tier=0)
