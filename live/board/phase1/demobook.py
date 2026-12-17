"""A4 desk companion for the bilingual Silverville classroom tour."""
import json
import math
from pathlib import Path

from drawing import Book, INK, LINE, MUTE, ORANGE, RUST, SAND, TEAL, WASH, WHITE, fit
from plan import ROOT, TEMP, DATA


def controls(p):
    p.head("同看一台电脑   /   Sharing one laptop",
           "两人一起研究、搭建和讲解。   We share the research, model building and presentation.",
           "CLASSROOM TOUR", "操作指南   /   Controls")
    p.rect(12,43,186,30,INK)
    p.rect(12,43,1.6,30,ORANGE)
    p.text(17,51.5,"Silverville-A2.html",5.6,"num",WHITE)
    p.text(193,51,"离线打开   /   Open offline",3.35,"bold",WHITE,"right")
    p.text(17,60,"把屏幕转向老师。按 L 切到英文，按 T 开始。一个人指图，另一个人讲解，下一站交换。",3.55,"cn",WHITE)
    p.text(17,67,"Face the screen toward the teacher. Press L for English, then T. Take turns pointing and speaking.",3.7,"en",WHITE)

    p.section(84,"边看边讲   /   Tour controls","在沙盘上操作   /   Use these on the map")
    rows = [
        ("T", "进入或退出讲解", "Start or leave the tour."),
        ("P   /   N", "上一站 / 下一站。第八站按 N 回起点", "Go back or forward. N at stop 8 restarts the tour."),
        ("L", "切换中文和英文", "Switch between Chinese and English."),
        ("Esc", "从承载力返回本站，再按一次退出讲解", "Return from Capacity. Press again to leave the tour."),
        ("Home", "显示全图，也可点「全图」", "Show the whole model, or click Fit."),
        ("/", "退出讲解并搜索。试输 A03，按回车", "Leave the tour and search. Try A03, then Enter."),
        ("1   /   2", "手工沙盘 / 打印件预览", "Switch between Handmade and 3D prints."),
        ("Drag", "按住左键拖动，平移地图", "Drag with the left button to pan."),
        ("Shift + drag", "按住 Shift 拖动或右拖，旋转和俯仰", "Hold Shift and drag, or right-drag, to rotate and tilt."),
        ("+   /   -", "放大 / 缩小，也可滚动滚轮", "Zoom in or out. The scroll wheel works too."),
    ]
    for i,(key,zh,en) in enumerate(rows):
        y = 89 + i*10
        if i%2 == 0:
            p.rect(12,y,186,10,"#F2F6F3")
        p.rect(14,y+1.55,26,6.9,WHITE,LINE,.3,r=1)
        p.text(27,y+6.25,key,3.5,"num",TEAL,"center")
        fit(p,44,y+6.25,zh,64,3.36,"cn",INK,min_ratio=.96)
        fit(p,110,y+6.25,en,87,3.58,"en",INK,min_ratio=.94)
    p.line([(12,189),(198,189)],LINE,.25)
    p.section(200,"找回画面   /   Getting back on track")
    tips = [
        ("镜头偏了？点「恢复本站视角」。跳站时，直接在下拉菜单选站名。",
         "Click Recenter this stop to reset the camera. Use the stop menu to jump to any scene."),
        ("按键没反应？先关弹窗，按 Esc 离开搜索框，再点地图空白处。",
         "Close any dialog, press Esc to leave search, then click an empty spot on the map."),
        ("页面卡住？刷新后按 T，选回原站。仍打不开就用第 2 页接着讲。",
         "Reload, press T and select your stop. If the page still fails, continue with page 2."),
    ]
    for i,(zh,en) in enumerate(tips):
        y = 208 + i*13
        p.text(12,y,f"0{i+1}",3.6,"num",TEAL)
        p.text(21,y,zh,3.5,"cn",INK)
        p.text(21,y+5.8,en,3.58,"en",MUTE)
    p.rect(12,244,186,31,SAND)
    fit(p,16,250,"按 Silverville-Ramps.pdf 直裁 4 条 125.2 × 15 mm 纸条。距桥端 15 mm 折一次，每条加 1 垫。",178,3.41,"bold",RUST,min_ratio=.96)
    fit(p,16,256,"Cut four 125.2 × 15 mm strips. Fold each once, 15 mm from the bridge end. Add one pad per strip.",178,3.65,"en",INK,min_ratio=.96)
    fit(p,16,264,"T6 住宅侧的五段紫线代表声屏障。可直接留线，或选印 Silverville-NoiseScreen.pdf 一张 A4。",178,3.41,"bold",RUST)
    fit(p,16,270,"Five purple lines mark T6 noise barriers near homes. Keep them flat or fold the optional A4 strips.",178,3.65,"en",INK)
    p.foot("课堂核对   /   Classroom check-in      •      02  八站路线   /   Tour      •      03  老师反馈   /   Feedback")


# Key the short, spoken prompts by the evidence view and the actual map pins.
# The sequence and both headings come directly from the offline tour.
CUES = {
    "overview": (("P6","P1"), "先看低地和草地，再指北部上游农田，关注面源污染。",
                 "Low ground can flood. Keep P6 open and check if",
                 "rain washes fertilizer from the fields into the river."),
    "living": (("A02","A06","O01","O10"), "六栋公寓临河，四栋有专用小路。九栋办公楼多在外围。",
               "Six riverside blocks hold 300 flats. Four have direct",
               "paths. Most of our nine offices are farther out."),
    "water": (("T3W","BK2","RP7"), "沿步桥到树荫下，再指岛头。",
              "Two footbridges lead to this car-free park. We propose",
              "rocks at the tip and plants along most banks."),
    "transport": (("A03","C1","T5","T2"), "下层转入滨河路。上层直行，沿四条直坡指到板内市政路。",
                  "Walk {walk:.1f} m. By car, {total:.1f} m via {bridge} ({deck} deck).",
                  "U1 and U3 cross above. Local traffic turns below."),
    "water-source": (("W0","F1","F2","W1","E3","W2"), "向北调查供水，查农田径流和工业来水。核电南移仍有风险。",
                     "Study a supply north of the farms. A nuclear site in",
                     "the southeast still poses risks to downstream users."),
    "cases": (("E1B","E2","E2D"), "对比西南共用通道与东南光伏。",
              "Two solar arrays share a road with three turbines.",
              "Three more arrays sit to the east. We must check shade."),
    "power": (("G1","S1","P6"), "先看晚峰缺电，再指小学和预留地。",
              "For {pop:,} people, we model a {gap:.0f} kW gap at 7 pm.",
              "At {growth:,}, we need {places} more primary school places."),
    "trade": (("B1","M03","W2"), "指两岸收货点，提议在南界 W2 与邻城联测 E3 下游水质。",
              "We need {food:,.0f} kg of food a day. Can we",
              "test water together at W2 downstream of E3?"),
}


def route(p):
    stops = json.loads((ROOT/"live/board/tour.json").read_text(encoding="utf8"))
    snapshot = json.loads((TEMP/"snapshot.json").read_text(encoding="utf8"))
    base=snapshot["snapshots"]["base"]
    growth=snapshot["snapshots"]["growth"]["land"]
    primary=next(s for s in growth["seats"] if s["id"]=="S1")
    trip = next(j for j in snapshot["examples"] if (j["a"],j["b"])==("A03","C1"))
    assert trip["ped"][1]=="T3" and trip["car"][1] in ("T2","T5")
    assert sorted(a["id"] for a in DATA["approaches"])==["T2E","T2W","T5E","T5W"]
    for a in DATA["approaches"]:
        (x0,y0,z0),(x1,y1,z1),(x2,y2,z2)=a["points"]
        sign=-1 if a["id"].endswith("W") else 1
        assert a["lanes"]==4 and a["width"]==15 and y0==y1==y2
        assert abs(x1-x0-15*sign)<.001 and abs(x2-x1-110*sign)<.001
        assert z0==z1==6.6 and z2==0 and 0<x2<DATA["width"] and 0<y2<DATA["height"]
    for b in base["roads"]["bridges"]:
        assert b["upperConnected"] and b["upper"]["bus"]>0 and b["lower"]["bus"]==0
    assert [s["page"] for s in stops]==["overview","living","water","transport","water","cases","power","trade"]
    assert (stops[3]["home"],stops[3]["dest"])==("A03","C1")
    assert {a["id"] for a in DATA["approaches"]}<={pin[0] for pin in stops[3]["pins"]}
    assert sorted(f["id"] for f in DATA["farms"])==["F1","F2"]
    assert {b["id"] for b in DATA["bridges"] if b.get("levels")==2 and b["lanesPerDeck"]==4}=={"T2","T5"}
    p.head("八站指图讲解   /   Eight stops",
           "先指编号，再用自己的话讲一句。   Point to the pins in order, then explain the idea in your own words.",
           "CLASSROOM TOUR", "路线   /   Route")
    p.rect(12,43,186,10,INK)
    p.text(16,49.4,"站点   /   Stop",3.6,"bold",WHITE)
    p.text(81,49.4,"指图顺序与英文提示   /   Point and explain",3.6,"bold",WHITE)
    p.line([(18,61),(18,61+7*26)],TEAL,.55)
    used = set()
    for i,stop in enumerate(stops):
        pins = {pin[0] for pin in stop["pins"]}
        key = "water-source" if stop["page"]=="water" and "W0" in pins else stop["page"]
        ids,action,first,second = CUES[key]
        if key=="transport":
            first=first.format(walk=trip["ped"][0],total=trip["car"][0],bridge=trip["car"][1],deck=trip["car"][3])
        elif key=="power":
            first=first.format(pop=base["land"]["pop"],gap=base["electric"]["rows"][19]["missing"])
            second=second.format(growth=growth["pop"],places=max(0,math.ceil(primary["need"])-primary["capacity"]))
        elif key=="trade":
            first=first.format(food=base["goods"]["need"])
        if key in used or not pins.issuperset(ids):
            raise ValueError(f"Check demo cues for {stop['title']}")
        used.add(key)
        y = 53 + i*26
        if i:
            p.line([(25,y),(198,y)],LINE,.22)
        p.dot(18,y+8,4.25,TEAL if i<7 else RUST)
        p.text(18,y+9.38,i+1,4,"num",WHITE,"center")
        zh,en = stop["title"]
        fit(p,25,y+8.7,zh,52,3.8,"bold",INK,min_ratio=.93)
        fit(p,25,y+15.2,en,52,3.58,"num",MUTE,min_ratio=.91)
        separator=" > " if len(ids)>4 else "   >   "
        fit(p,25,y+21.2,separator.join(ids),52,3.45,"num",TEAL,min_ratio=.94)
        fit(p,81,y+6.6,action,116,3.45,"bold",TEAL,min_ratio=.96)
        for j,line in enumerate((first,second)):
            fit(p,81,y+13.3+j*5.8,line,116,3.86,"en",INK,min_ratio=.95)
    if used != CUES.keys():
        raise ValueError("Update the demo booklet to match the eight tour stops")
    p.rect(12,262,186,13,WASH)
    fit(p,16,267.1,"T2、T5 每层双向各 2 车道。U1、U3 走上层。路口仍可能限流，试算不能把通行能力直接翻倍。",178,3.35,"bold",INK,min_ratio=.96)
    fit(p,16,272.6,"T2 and T5 have four lanes per deck. Trace all four ramps to city streets. Junctions can limit flow.",178,3.55,"en",INK,min_ratio=.96)
    p.foot("课堂按地图走八站。正式展示按题号。   Tour order is for discussion. Present Q1-11, then Q12a and Q12b.")


def feedback(p):
    p.head("请老师确认   /   Questions for our teacher",
           "请把答复和要改的地方记在横线上。   Write down each decision and what we need to change.",
           "CLASSROOM TOUR", "手写记录   /   Feedback")
    p.rect(12,43,186,20,WASH)
    p.text(16,50.8,"今天按八站核对方案。正式展示带实体模型，按 Q1-11、Q12a、Q12b 的顺序讲，限时 15-20 分钟。",3.38,"bold",INK)
    p.text(16,57.7,"For the 15-20 minute presentation, we will use the physical model and follow Q1-11, Q12a and Q12b.",3.56,"en",INK)
    questions = [
        ("合同与个人题", "Roles and contract",
         "两人能否共同覆盖三个职业视角？合同第三行和签字页怎么填？Q12b 各自答哪些题？",
         "Can we share all three roles? How should we complete the third row and sign the contract?",
         "Which Q12b prompts should each of us answer individually?"),
        ("尺寸冲突", "Model size",
         "合板约 80 × 60 cm，图幅 76 × 57 cm。按哪套尺寸评分？量合板外缘还是单板？能否旋转？",
         "Which range applies, 42 × 62 to 84 × 62 cm or 8.5 × 11 in to 2 × 2 ft? May we rotate it?",
         "Should we measure the joined boards (about 80 × 60 cm), each board or the 76 × 57 cm map?"),
        ("能源限制", "Allowed sources",
         "能用风电替煤吗？是否要求从清单选三种，另加一种替代能源？太阳能可以算在前三种里吗？",
         "May we use wind instead of coal? Do we need three listed sources plus one alternative?",
         "If so, can we count solar alongside natural gas and nuclear, with wind as the alternative?"),
        ("正式展示", "Depth of coverage",
         "Q1-11 每题都要同等深入地讲四种能源，还是主讲一种并比较另外三种？",
         "For Q1-11, should we cover all four sources in equal depth for every question, or focus",
         "on one and compare it with the other three?"),
        ("日期与邻组", "Timing and neighbors",
         "请确认提交日期、截止时间和展示场次。我们用哪版区域图？地块和邻组分别是哪几个？",
         "When exactly is the project due, and when do we present? Which class map and site",
         "should we use, and which groups are our neighbors?"),
    ]
    for i,(zh,en,question,first,second) in enumerate(questions):
        y = 72.5 + i*42
        p.text(12,y,f"0{i+1}",3.9,"num",TEAL)
        p.text(21,y,zh+"   /   "+en,4.05,"bold",INK)
        fit(p,21,y+6.5,question,176,3.46,"cn",MUTE,min_ratio=.96)
        for j,line in enumerate((first,second)):
            fit(p,21,y+12.8+j*5.25,line,176,3.85,"en",INK,min_ratio=.95)
        for dy in (26.8,35.2):
            p.line([(21,y+dy),(198,y+dy)],"#A5BCB5",.22)
    p.foot("只记决定，个人资料和签名留在合同上。   Record decisions here. Keep names and signatures on the contract.")


def generate(dest=None):
    """Write the three-page booklet, accepting a custom PDF path for previews."""
    path = Path(dest) if dest is not None else ROOT/"output/pdf/Silverville-Demo.pdf"
    path.parent.mkdir(parents=True, exist_ok=True)
    p = Book(path,"课堂讲解 / Classroom tour")
    controls(p)
    route(p)
    feedback(p)
    p.c.save()
    return path


if __name__ == "__main__":
    generate()
