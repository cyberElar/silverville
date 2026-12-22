"""Draw 11 actual Bambu Studio bed layouts from the checked 1:1600 3MF faces."""
from paper import Page,INK,TEAL,CREAM,GOLD,MAP,OUT,TMP,BY,PALETTE,read,sh,np,lru_cache,mm,PdfReader
from orders import getjobs,master,ship

RULES={
 1:('上游 106 栋，下游 94 栋。暖白墙面、陶瓦红顶，门口对准白框里的橙色短线。','共 12 栋备用，分三种屋型。按件号先分两批，避免拿一栋就找一次位置。'),
 2:('25 段联排共 100 户。R073 为 L18，紧邻 L19，保留 0.45 mm 胶缝。','橙色圆点是每段的第一户。在装配网页搜索 R 门牌，可找到对应的 L 号。'),
 3:('城铁墩高 9 mm，共 15 个和 4 个备用。车桥层间墩高 3.75 mm，共 8 个和 4 个备用。请把两种墩分袋。','同种墩可以互换。B2 是合板后安装的办公园区，其他 O 号写字楼按图纸逐件放置。'),
 4:('T2 高低双拱各一件，另各有一件备用。拱肋平放打印，安装时竖起 90°。','E1 是同底座上的三台风机，只握底座。C4 医院屋顶有红十字和直升机停机坪。'),
 5:('T3W 是较短的西岸段，图上在岛的下方。T3E 是较长的东岸段，在岛的上方。','H 是酒店，M 是商铺，B1 是社区商场。S2 初中的屋顶有深蓝色光伏。'),
 6:('仅一件 T1。站房长边与铁路平行，放在左板靠下方。','站房两端的平托与 09 盘的 T6C、T6D 衔接。不要把整段压进站内。'),
 7:('T2 较短且更宽，T5 较长且更窄。两个编号各有上层 U 和下层 L。','白色短矩形是接触点。T2 下层白块比上层大，T5 上层没有白色定位块。黄色中线与白色虚线都朝上。'),
 8:('08 盘仅用文件名带 R3 的新版四件。高端接桥头，低端接横街。','清理桥洞临时支撑，保留侧墙和 T2E 顶板下的纵向加劲肋。J001 等路口的横道不能被底座或胶水盖住。'),
 9:('5 段轨道按 T6C、T1 车站、T6D、T6、T6F、T6G 的顺序由图下向图上排列。','蓝色长条是隔音屏。E2 为九组光伏板。C3 低层羁押所靠近医院，深灰屋面朝上。'),
 10:('20 座公交站亭，另外备 4 座。U09 是 1.05 mm 宽的窄款，加号标出的两座同款留作备用。','站亭深蓝顶向上，座椅开口对准橙边。钟塔 C1 属于市政厅。'),
 11:('P1-A 是音乐亭。P1-B 为红顶售卖亭，P1-C 为暖白顶售卖亭，各有一件备用。','三件装在河心岛纸面上。Q1 木码头的窄端接岸，宽平台向河中伸出。')
}


@lru_cache(None)
def profiles(key):
    result=[]
    for shade,v,f in master(key):
        faces=v[f]
        view=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])[:,2]>1.e-8
        g=sh.union_all(sh.polygons(faces[view,:,:2]),grid_size=.0001).simplify(.014)
        result.append((shade,g))
    return result


def silhouette(p,k,x,y,scale=1.):
    for shade,shape in profiles(k):
        path=p.c.beginPath()
        for g in sh.get_parts(shape):
            if g.geom_type!='Polygon':continue
            for loop in [g.exterior,*g.interiors]:
                for i,(u,v)in enumerate(loop.coords):
                    (path.lineTo if i else path.moveTo)(x+scale*u,y-scale*v)
                path.close()
        p.shape(PALETTE[shade][1],'#354F52'if shade not in ('Ivory','Sand','Stone')else'#6A7977',.133)
        p.c.drawPath(path,fillMode=0,stroke=1,fill=1)


def sheet(p,job):
    n=job['number']
    p.begin();p.rect(0,0,297,210,'#FBFAF5');p.rect(0,0,297,2.6,TEAL)
    p.label(12,12,'SILVERVILLE   /   LONG RIVER    R3    1 : 1 600      /      SORTING KEY',3.16,TEAL,'No','left')
    p.label(12,23,f"{n:02}    {job['description']}",6.8,INK,'Bold','left',172)
    p.label(285,12,f"{job['objects']-job['spares']} 正式件   +   {job['spares']} 备用件",4.07,INK,'Bold','right')
    p.label(285,22,'热床俯视    /    加号为备件    /    图形仅供辨认',3.12,TEAL,'HZ','right')
    p.rect(11,31,275,127,'#EDF2EB','#CBDAD2',.18,2.2)
    items=job['entries']
    a=min(q['x'] for q in items);b=min(q['y']for q in items)
    c=max(q['x']+q['dims'][0]for q in items);d=max(q['y']+q['dims'][1]for q in items)
    s=min(262/(c-a),112/(d-b)) if n!=8 else 112/(d-b)
    dx=(148.5 if n!=8 else 83)-s*(a+c)/2
    dy=92+s*(b+d)/2
    for i,q in enumerate(items):
        x,y=dx+s*q['x'],dy-s*q['y'];w,h,z=q['dims']
        assert 11<x and x+s*w<286 and 31<y-s*h and y<154
        key=q['spareOf']or q['id']
        silhouette(p,key,x,y,s)
        label=('+'if q['spareOf']else '')+key
        if n!=8:
            p.label(x+w*s/2,y+min(2.59,1.94*s),label,min(3.68,2.13*s),GOLD if q['spareOf']else INK,
                    'No',limit=(w+2.54)*s)
        else:
            m=y-h*s*.5
            p.line([(x+s*w+3,m),(129,m)],'#9AAFA2',.2)
            p.label(134,m,key,4.11,TEAL,'No','left')
            p.label(157,m,q['name'],3.64,INK,'Bold','left')
            p.label(248,m,f'{w:.1f} × {h:.1f} mm',3.25,INK,'No','right')
    p.label(13,165,'热床前缘    /    FRONT',3.06,TEAL,'Bold','left')
    for j,t in enumerate(job['colors']):
        txt,color=PALETTE[t]
        x=75+j*26
        p.rect(x,162.2,5,4.35,color,'#657673',.12,.75)
        p.label(x+7.2,164.6,txt,3.04,INK,'HZ','left')
    p.label(284,165,'如商家重排，按取件前的俯拍照片核对',3.02,TEAL,'HZ','right')
    for j,text in enumerate(RULES[n]):p.label(12,177+j*7.1,text,3.51,INK,'Bold'if j==0 else 'HZ','left',271)
    p.line([(12,192),(285,192)],'#A7C6B8',.21)
    p.label(12,199,job['filename'],3.1,TEAL,'No','left')
    p.label(285,199,f'{n:02}   /   11',3.37,TEAL,'No','right')
    p.end()


def run():
    f=OUT/'Sorting-1600.pdf'
    p=Page(f,(297,210));q=getjobs()
    for r in q:sheet(p,r)
    p.c.save()
    doc=PdfReader(str(f));assert len(doc.pages)==11
    for page,job in zip(doc.pages,q):
        assert abs(float(page.mediabox.width)/mm-297)<.001 and abs(float(page.mediabox.height)/mm-210)<.001
        text=page.extract_text()
        assert all((r['spareOf']or r['id'])in text for r in job['entries']),job['name']
    print('Sorting guide OK',sum(r['objects']for r in q))


if __name__=='__main__':run()
