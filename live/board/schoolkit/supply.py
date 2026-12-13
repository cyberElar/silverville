"""Allowances for one two-panel model. Prices and stock are left for local quotes."""
import math
import json
from parts import SIZES,PARTS,fmt,face_area,write_csv,TEMP
from terrain import stencils

# Shopping examples used only to verify names/standard packs. Availability varies.
SOURCES=[
    ("京东｜沙盘植绒草皮纸与树粉","https://www.jd.com/brand/1316bb92bb6a739020ca.html"),
    ("京东｜草绒纸、模型草粉","https://item.m.jd.com/product/69305790635.html"),
    ("京东｜白色 KT 模型板","https://www.jd.com/jiage/4938ba75857731b4fdd2.html"),
    ("轻木方条｜3 或 5 mm 截面、30 cm 长度示例",
     "https://www.amazon.com/Petabo-Square-Length200-300mmWooden-3x3x300mm/dp/B0DL4Y7K5J"),
]


def wood(s):
    v=sum(b["w"] for b in PARTS.values() if b["key"] in ("D","R"))*s
    return round(v),math.ceil(v*1.2/300)


def area_cm(kind,s):
    a=face_area()*s*s if kind=="板" else sum(poly.area for poly in stencils(kind,s).values())
    return f"{a/100:.1f}"


# name, specification, unit, count, include, size, map route, purpose / fallback.
def items():
    rows=[
        ["白乳胶","水性手工胶 30–50 mL","瓶",1,True,"","","纸面与木条点粘，先试废料"],
        ["双面胶","薄款 6–9 mm 宽，长 15 m","卷",1,True,"","","贴底图、包装片，避免厚泡棉胶"],
        ["黑色细笔","0.3–0.5 mm 防水针管笔","支",1,True,"","","画分户线、楼层和编号"],
        ["彩色笔","水性 12 色，含橙、青、黄、蓝","套",1,True,"","","有彩印屋顶贴或现成笔可不买"],
        ["白卡纸","A4，约 160–220 g/m²","张",2,True,"","","风机、光伏、标牌，可用包装纸盒"],
        ["草皮纸","短绒植绒纸，A4 或更大","张",1,True,"","","V1–V12，可改绿色卡纸或底图"],
        ["透明薄片","A4，0.1–0.2 mm 透明 PET","张",1,True,"","","大板立体岸用 2 张，其他用 1 张"],
        ["海绵树粉","绿色碎海绵，约 5–10 g 小袋","袋",1,False,"","","36 簇，绿海绵撕碎也行"],
        ["镊子","平头，每组共用一把","把",1,False,"","","小板夹取，已有即可不买"],
        ["黏土","老师若有余料，取约 10–20 g","份",1,False,"","","只点缀外围缓坡，可省略"],
        ["裁切纸样","A4 单面，共 7 页","张",7,True,"","","整套纸样一份，标签和屋顶宜彩印"],
        ["展示图例","A4 单面彩印 1 页","张",1,True,"","","指南中标有展示图例的一页"],
    ]
    for k,s in SIZES.items():
        h=fmt(5*s)
        net,n=wood(s)
        rows += [
            ["轻木方条",f"{h} × {h} × 300 mm","根",n,True,k,"",f"净长 {net} mm，可用同厚板裁条"],
            ["白色模型板",f"厚 {h} mm，30 × 40 cm","张",1,True,k,"",f"100 片净 {area_cm('板',s)} cm²，另有余量"],
            ["定位图整张",("A3" if k=="S" else "A2")+" 单面彩印","张",2,True,k,"整张","两页，同一尺寸按 100% 打印"],
            ["定位图拼贴","A4 横向单面彩印","张",4 if k=="S" else 12,True,k,"拼贴","与整张方案二选一"],
        ]
    for k in SIZES:
        rows.extend([
            ["垫高卡纸","A3 厚 0.4–0.5 mm" if k=="S" else "A2 厚 0.9–1.0 mm",
             "张",2,True,k,"立体岸","每块陆地一张，整片切出河槽"],
            ["河岸纸样","05 号 A4 纸样，单面彩印","张",2 if k=="S" else 3,
             True,k,"立体岸","含水面衬纸与四处桥面"]])
    return rows


def prepare(folder):
    rows=items()
    assert [wood(s) for s in SIZES.values()]==[(660,3),(1100,5)]
    write_csv(folder/"采购清单.csv",
              ["搜索词","规格","单位","建议量","默认纳入","适用底板","适用做法","用途或替代"],
              [[name,spec,unit,qty,"是" if include else "可选",size or "通用",mode or "通用",note]
               for name,spec,unit,qty,include,size,mode,note in rows])
    (TEMP/"items.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    TEMP.mkdir(parents=True,exist_ok=True)
    prepare(TEMP)
    print([(k,*[area_cm(t,s) for t in ("板","草","水")]) for k,s in SIZES.items()])
