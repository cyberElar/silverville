"""Match loose objects to addresses from geometry, not filenames or unsorted bags."""
from guide import *
from sortkey import master
from inspect_kit import geometry_digest
from manufacture import csvbytes
from reportlab.lib.utils import ImageReader
from collections import defaultdict
from PIL import ImageColor
import io

F=OUT/'Teams/Workcards-A4.pdf'
SETS=defaultdict(list)
LEGAL={}
for key in BY:
    digest=tuple(geometry_digest(master(key)))
    SETS[digest].append(key)
    LEGAL[key]=SETS[digest]
D=['D001','D002','D003']
LOOKED=set()
assert [len(LEGAL[k])for k in D]==[50,100,50]
assert all(LEGAL[k]==LEGAL[D[1 if int(k[1:])%2==0 else 0 if int(k[1:])%4==1 else 2]]for k in BY if k[0]=='D')
assert len(LEGAL['U01'])==19 and LEGAL['U09']==['U09']


@lru_cache(None)
def art(k):
    # Orthographic projection of the native shop material volumes. Pixel depth
    # keeps windows, rooflines and overlapping walls legible in a small card.
    az,el=radians(24),radians(28)
    if k.startswith('U'):az+=pi
    direction=np.array([sin(az)*cos(el),-cos(az)*cos(el),sin(el)])
    right=np.array([cos(az),sin(az),0.])
    down=np.cross(right,direction)
    projection=np.column_stack([right,down,direction])
    light=np.array([-.19,-.51,.839])
    geometry=master(k)
    coords=np.vstack([v@projection for _,v,_ in geometry])
    lo=coords.min(axis=0);hi=coords.max(axis=0)
    s=min(735/(hi[0]-lo[0]),618/(hi[1]-lo[1]))
    w,h=np.ceil((hi-lo)[:2]*s+7).astype(int)
    Z=np.full((h,w),-np.inf)
    image=np.full((h,w,3),255,dtype='u1')
    for shade,v,f in geometry:
        base=np.array(ImageColor.getrgb(PALETTE[shade][1]),dtype=float)
        normals=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
        vertices=(v@projection-lo)*s+3
        visible=normals@direction>1.e-8
        for tri,n in zip(vertices[f[visible]],normals[visible]):
            n=n/max(1e-6,np.linalg.norm(n))
            x0,y0=tri[:,:2].min(0).astype(int)
            x1,y1=np.ceil(tri[:,:2].max(0)).astype(int)+1
            yy,xx=np.ogrid[y0:y1,x0:x1]
            (ax,ay,az),(bx,by,bz),(cx,cy,cz)=tri
            det=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if abs(det)<1.e-6:continue
            u=((by-cy)*(xx-cx)+(cx-bx)*(yy-cy))/det
            t=((cy-ay)*(xx-cx)+(ax-cx)*(yy-cy))/det
            depth=az*u+bz*t+cz*(1-u-t)
            local=Z[y0:y1,x0:x1]
            mask=(u>=-1e-7)&(t>=-1e-7)&(u+t<=1.0000001)&(depth>=local)
            local[mask]=depth[mask]
            val=.61+.42*max(-.20,n@light)+.045*(n@direction)
            image[y0:y1,x0:x1][mask]=np.clip(base*val,0,255).astype('u1')
    assert np.isfinite(Z).sum()>w*h*.065,k
    # Fine edge emphasis on depth discontinuities, useful for white PLA.
    inside=np.isfinite(Z)
    Z[~inside]=-1.e4
    edge=(np.maximum.reduce([np.abs(Z-np.roll(Z,i,axis=a))for i in [1,-1]for a in [0,1]])>4.5)&inside
    image[edge]=(image[edge]*.47).astype('u1')
    img=Image.fromarray(image).resize((int(w//1.8),int(h//1.8)),Image.Resampling.LANCZOS)
    out=io.BytesIO();img.save(out,format='PNG')
    return ImageReader(io.BytesIO(out.getvalue())),w,h


def photo3(p,key,x,y,w,h):
    im,u,v=art(key)
    s=min(w/u,h/v)
    p.c.saveState();p.c.translate(x+(w-s*u)/2,y+(h+s*v)/2);p.c.scale(1,-1)
    p.c.drawImage(im,0,0,u*s,v*s)
    p.c.restoreState()


def end(p,i):
    p.line([(13,277),(197,277)],RULE,.23)
    p.label(13,284,'三维图按格子放大或缩小。标注尺寸均为毫米。只清点正式件，备件另袋收好。',3.1,SUB,'HZ','left')
    p.label(197,284,f'{i:02}  /  08',3.42,TEAL,'No','right')
    p.end()


def houses(p,n):
    side=PANEL_NAMES[n-1]
    rows=[[k for k in LEGAL[key]if BY[k]['side']==side] for key in D]
    count=sum(map(len,rows))
    head(p,n,side+'独栋    /    '+str(count)+' 栋','把门口朝向自己，对照屋脊分成三堆。每格放一栋或打勾，编号与底图一致。同一屋型内可互换。','01 盘    /    分板清点')
    top=52
    for key,ids,label,memo in zip(D,rows,['屋脊纵向','四坡短脊','屋脊横向'],['山墙对门口','四边都有斜坡','山墙朝侧面']):
        height=math.ceil(len(ids)/10)*17+6
        p.rect(13,top,184,height,None,RULE,.23,1.5)
        photo3(p,key,18,top+height/2-23,26,20)
        p.label(31,top+height/2+3.6,label,3.84,INK,'Bold')
        p.label(31,top+height/2+10,memo,2.95,SUB)
        p.label(31,top+height/2+18.4,str(len(ids))+' 栋',4.08,TEAL,'Bold')
        for i,k in enumerate(ids):
            x=57.65+(i%10)*14.2;y=top+10.5+(i//10)*17.
            p.rect(x-6,y-6,12,14.9,'#F2F6F1',r=.72)
            p.rect(x-2.25,y-4.5,4.50,5.625,WHITE,'#89A194',.146)
            p.line([(x-1.4,y+.86),(x+1.4,y+.86)],GOLD,.31)
            p.label(x,y+5.47,k,3.09,INK,'No')
            LOOKED.add(k)
        top+=height+4.2
    assert top<273
    end(p,n)


def terraces(p,n):
    side=PANEL_NAMES[n-3]
    rows=[r for r in ROWS if r['id'].startswith('L')and r['side']==side]
    head(p,n,side+f'联排    /    {len(rows)} 段，{sum(r["units"]for r in rows)} 户',
         '面对入户门，从左往右按门牌顺序对照。橙色编号对应底图圆点。请保留整段，按屋顶形状和门窗排布认件。',f'0{n}    02 盘')
    for i,r in enumerate(rows):
        k=r['id'];x=13+(i%2)*93.5;y=51.5+(i//2)*31.9
        p.rect(x,y,90.5,29.6,WHITE,RULE,.22,1.22)
        photo3(p,k,x+2,y+3.6,37.5,22.4)
        p.rect(x+42,y+4.76,3.45,3.45,None,TEAL,.22,.36)
        line(p,x+48,y+6.52,k,4.03,INK,28,'No')
        p.label(x+87,y+6.52,f"{r['units']} 户",3.5,TEAL,'Bold','right')
        line(p,x+42,y+14.23,' × '.join(f'{v:g}' for v in r['dims']),3.21,SUB,46,'No')
        for j,m in enumerate(r['members']):
            p.label(x+46.35+j*8.96,y+22.97,m,3.13,GOLD if j==0 else INK,'No')
        LOOKED.add(k)
    if len(rows)<14:
        note(p,248,'两组联排共 25 段，对应 100 户','分户顺序按门口实际排列。若两段屋顶相同，再看上层窗槽数量和每户门口偏向，或查第 02 盘取件照片。')
    end(p,n)


def card(p,asset,x,y):
    code=asset[0]if isinstance(asset,tuple)else asset
    row=BY[code];peers=LEGAL[code]
    title=asset[1]if isinstance(asset,tuple)else row['name']
    if code=='C3':title='羁押所'
    shown=' / '.join(peers)if len(peers)<4 else 'U 系列常规款'
    qty=Counter(BY[k]['side'] for k in peers)
    group='  '.join(f'{t} {qty[t]}'for t in ['上游','下游','合板']if qty[t])
    p.rect(x,y,44.7,54.1,WHITE,RULE,.22,1.4)
    p.rect(x+2.5,y+2.6,3,3,None,TEAL,.22,.3)
    line(p,x+7.23,y+4.07,shown,3.28,TEAL,34.93,'No'if len(peers)<4 else'Bold')
    photo3(p,code,x+2.5,y+8,39.5,24.71)
    p.label(x+22.35,y+37.1,f"{row['job']:02}   {title}",3.46,INK,'Bold',limit=41)
    p.label(x+22.35,y+43.12,' × '.join(str(round(v,3)).rstrip('0').rstrip('.')if isinstance(v,float)else str(v)for v in row['dims']),3.02,SUB,'No',limit=40.6)
    p.label(x+22.35,y+49.23,group,3.17,TEAL,'Bold')
    LOOKED.update(peers)


def catalog(p,i):
    if i==5:
        group=[f'O{j:02}'for j in range(1,17)]
        title='滨河办公楼    /    16 栋'
        hint='先量高度，再对比塔顶、退台和裙房。尺寸依次是宽、深、高。O 号建筑和跨缝的 B2 分开放。'
    elif i==6:
        group=['A01','A02','A04','B1','B2','B3','C1','C2','C3','C4','G1','T1','E1','E2','E3','E4']
        title='公寓、公共建筑和能源设施'
        hint='一格有多个件号时，已核实它们的分色及网格完全相同。公寓 A01、A02、A04 三款的退台高度各有不同。'
    elif i==7:
        group=['H01','H02','H03','H06',('M01','商铺，左门'),('M02','商铺，中门'),('M03','商铺，右门'),('M04','中门，宽雨篷'),'S1','S2','S3','Q1',
               ('U01','公交亭，除 U09 外'),('U09','公交亭，窄款'),'P1-B','P1-C']
        title='商铺、学校和滨水小件'
        hint='用盘号、颜色与外形三项一起找。公交亭的开口朝前。岛上音乐亭 P1-A 和桥墩放在下一页。'
    head(p,i,title,hint,f'0{i}    立体认件')
    assert len(group)==16
    for j,asset in enumerate(group):
        card(p,asset,13+(j%4)*46.41,50+(j//4)*56.1)
    end(p,i)


def labels(p):
    head(p,8,'分装袋签    /    下板后保留盘号','虚线框可剪下放入透明袋。先按盘清点，再分板摆放。01 至 11 盘合计 337 件正式件和 28 件备用件。','08    袋签与墩型')
    items=[('P1-A','P1-A   岛上音乐亭'),('T6P01','15 个城铁墩   +   4 备用'),('T2P1','8 个车桥墩   +   4 备用')]
    for i,(key,txt)in enumerate(items):
        x=13+i*62
        photo3(p,key,x+5,53,48,26.5)
        p.label(x+29,85,txt,3.32,INK,'Bold')
        p.label(x+29,92,' × '.join(f'{v:g}'for v in BY[key]['dims'])+' mm',3.22,TEAL,'No')
        LOOKED.update(LEGAL[key])
    for i in range(12):
        x=13+(i%2)*93.3;y=101+(i//2)*28.67
        p.line([(x,y),(x+90.7,y),(x+90.7,y+26.5),(x,y+26.5),(x,y)],'#9BAEA5',.21,[1.1,.63])
        if i<11:
            job=JOBS[i]
            title=f"{job['number']:02}";desc=job['description']
            detail=f"{job['objects']-job['spares']} 正式    +    {job['spares']} 备用    =    {job['objects']} 件"
        else:title='+';desc='备用件收齐后单独装袋';detail='共 28 件   /   不计入上板数量'
        p.rect(x+3.5,y+4.6,16.7,16.7,TEAL if i<11 else GOLD,r=1.12)
        p.label(x+11.82,y+12.8,title,7.21,WHITE,'No')
        line(p,x+24,y+8.85,desc,3.67,INK,63,'Bold')
        line(p,x+24,y+17.16,detail,3.26,SUB,63)
    end(p,8)


def run():
    p=Page(F,(210,297));p.c.setTitle('Silverville 1∶1600  /  两组清点卡与实物图鉴')
    houses(p,1);houses(p,2);terraces(p,3);terraces(p,4)
    for i in [5,6,7]:catalog(p,i)
    labels(p);p.c.save()
    extra=set(BY)-LOOKED
    assert extra=={*RAIL_IDS,'T2_U','T5_U','T2_L','T5_L','T2W','T5W','T2E','T5E','T2_North','T2_South','T3W','T3E'},extra
    doc=PdfReader(str(F))
    assert len(doc.pages)==8
    for page in doc.pages:dim(page,210,297)
    table=[['代表件','商家盘','名称','正式数量','上游','下游','合板','已排备用','相同模型的全部件号']]
    for members in sorted(SETS.values(),key=lambda s:(BY[s[0]]['job'],s[0])):
        k=members[0];r=BY[k];totals=Counter(BY[code]['side']for code in members)
        extras=sum(q['spareOf']in members for j in JOBS for q in j['entries'])
        table.append([k,r['job'],r['name'],len(members),*[totals[t]for t in ('上游','下游','合板')],extras,' '.join(members)])
    assert [sum(r[i]for r in table[1:])for i in [3,4,5,6,7]]==[337,195,138,4,28]
    (OUT/'Teams/Matching.csv').write_bytes(csvbytes(table))
    print('Verified',len(LOOKED),'pieces in field cards +',len(extra),'in bridge diagrams,',len(SETS),'mesh variants.')


if __name__=='__main__':run()
