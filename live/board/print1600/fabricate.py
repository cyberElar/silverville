"""Create 1:1600 solids, remap 348 original addresses and re-pack the P1S jobs."""
from longboard import *
from collections import Counter
from zipfile import ZipFile
import io
import hashlib
import argparse
import manifold3d as mf
import trimesh
from manufacture import GROUPS,layout,plate,stl,csvbytes,packed
from inspect_kit import load,encoded,world,proof_geometry,geometry_digest
import bambu
import traces

bambu.OUT=OUT
bambu.CLI=TMP/'production'
CLI=bambu.CLI
bambu.NAMES[9]='Rail_PV'
bambu.DESC[9]='五段城铁梁、地面光伏和羁押所'
NAMES=bambu.NAMES
EXTRAS=dict(bambu.SPARES)
FINE={1,2,6,7,9,10,11}
assert sum(EXTRAS.values())==28


def jobs():
    groups={n:[]for n in NAMES}
    for b in pieces():
        group=bambu.category(b)
        groups[group].append(b)
        for i in range(EXTRAS.get(b['id'],0)):
            groups[group].append(dict(b,id=f"Spare_{b['id']}_{i+1}",spareOf=b['id']))
    assert sum(map(len,groups.values()))==365
    for number,items in groups.items():
        if number==8:
            # Four long ramps. Keep >4 mm between them, preserving the
            # profile orientation and a clear vertical strip for the tower.
            placed=[];y=6.
            for item in items:
                placed.append((item,6.,round(y,5)))
                y+=item['dims'][1]+4.5
            side=228
            offset=(76,14)
        else:
            placed,=layout(items)
            side=180;offset=(65,38)
        for r,x,y in placed:
            x+=offset[0];y+=offset[1]
            assert x>=65 and y>=12 and x+r['dims'][0]<245 and y+r['dims'][1]<245
        materials=[name for name in PALETTE if any(name in r['colors'] for r in items)]
        assert len(materials)<=4
        yield number,placed,materials,side,offset


def path(nozzle,n):return CLI/nozzle/f'{n:02}_{NAMES[n]}'
def shop_name(n,nozzle):
    tag='_R3' if n==8 else ''
    return f"{n:02}_{NAMES[n]}{tag}_1600_N{nozzle.replace('.','')}.3mf"
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf8')


def single():
    validate()
    records={q['id']:q for q in pieces()}
    trays=OUT/'Standard_3MF'
    trays.mkdir(exist_ok=True)
    digests={}
    for n,placed,materials,side,off in jobs():
        # Standard plates contain only the unique production pieces. The
        # shop version adds 28 spare copies, explicitly named Spare_*.
        production=[it for it in placed if not it[0].get('spareOf')]
        name=f'{n:02}_{NAMES[n]}_1600.3mf'
        if n==8:
            split=list(layout([q[0]for q in production]))
            real=[(f'08_Ramps_{i+1}_1600.3mf',p)for i,p in enumerate(split)]
        else:real=[(name,production)]
        for label,bed in real:
            z=plate(label,bed,scale=1600)
            (trays/label).write_bytes(z)
            for code,sub in load(z).items():
                assert code not in digests
                digests[code]=geometry_digest(sub)
                records[code]['standard']=label
        for q,x,y in production:
            q.update(job=n,bedX=round(x+off[0],5),bedY=round(y+off[1],5),
                     plate=shop_name(n,'0.2'if n in FINE else'0.4'))
    assert set(digests)==set(records)
    models={};files={}; ledger=[]
    for code,r in records.items():
        group=GROUPS[r['group']]
        r['fileGroup']=group
        mono=stl(r['solid'],code,scale=1600)
        col=plate(code,next(layout([r])),scale=1600)
        comp=load(col)[code]
        assert geometry_digest(comp)==digests[code],code
        proof_geometry(r,comp)
        for folder,suffix,data in [('Single_3MF','3mf',col),('Single_STL','stl',mono)]:
            f=OUT/folder/group/(code+'.'+suffix)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
        row=packed(r)
        ledger.append(row)
        files[code]={'stl':encoded(mono),'3mf':encoded(col)}
        models[code]=[dict(shade=shade,xyz=encoded(np.asarray(v,dtype='<f4').tobytes()),
                           tri=encoded(np.asarray(f,dtype='<u2').tobytes()))for shade,v,f in comp]
    assert len(ledger)==337
    write(TMP/'rows.json',ledger)
    (TMP/'view-base.json').write_text(json.dumps(dict(rows=ledger,meshes=models,files=files,palette=PALETTE),
            ensure_ascii=False,separators=(',',':')),encoding='utf8')
    index=[['件号','用途','分工','商家盘','宽mm','深mm','高mm','分色','整图Xmm','整图Ymm','本板Xmm','逆时针角度','安装底高mm',
            '立起角度','户数','分户号','标准3MF盘','模型体积cm³','注意事项']]
    teams={key:[index[0]]for key in ('上游','下游','合板')}
    for q in ledger:
        key=q['id'];x=q['x'];y=q['y']
        local=''if q['side']=='合板'else x-(380 if q['side']=='下游'else 0)
        detail=('合板后放置，保留可拆' if key=='B2'else '岛面独立成片，随岛拆装'if key.startswith('P1-')
              else '平打，沿长边立起' if q.get('arch')else '对准底图 '+str(q['pier']).zfill(2)if q.get('pier')
              else '跨墩 '+', '.join(str(i).zfill(2)for i in q['supports']) if q.get('railDeck')
              else 'R3 新桥洞，清除支撑后再装'if q.get('ramp')
              else '门口向橙线，和 L19 之间留 0.45 mm 胶缝'if key=='L18'
              else '机头朝南，图右略偏上'if key=='E1'
              else '低边朝南，图右略偏上'if key=='E2'
              else '岸端退出车道，岛端可拆'if key in BRIDGE_SLIDE
              else '开口向车道，留出青色通道'if key.startswith('U') else '')
        values=[key,q['name'],q['side'],f"{q['job']:02}",*q['dims'],' + '.join(PALETTE[c][0]for c in q['shades']),
                round(x,4),round(y,4),round(local,4)if local!=''else'',round(degrees(q['angle']),4),q['elevation'],
                round(degrees(q.get('tilt',0))),q['units'],' '.join(q.get('members',[])),q['standard'],round(q['volume']/1000,5),detail]
        teams[q['side']].append(values);index.append(values)
    (OUT/'Parts.csv').write_bytes(csvbytes(index))
    (OUT/'Teams').mkdir(exist_ok=True)
    for k,v in zip(teams,['01-Upstream','02-Downstream','03-Joint']):
        (OUT/'Teams'/(v+'.csv')).write_bytes(csvbytes(teams[k]))
    address=[['地址号','件号','用途','户数','板面Xmm','板面Ymm','商家盘','分工']]
    for k,b in sorted(ADDR.items()):
        row=records[b.get('row',k)]
        address.append([k,row['id'],row['name'],b.get('units',0),b['x'],b['y'],row['job'],row['side']])
    assert len(address)==349 and sum(r[3]for r in address[1:])==600
    (OUT/'Addresses.csv').write_bytes(csvbytes(address))
    counts=Counter(r['group']for r in ledger)
    print('Verified 337 STL + 337 coloured 3MF',counts,flush=True)
    write(TMP/'manufactured.json',dict(scale=1600,parts=len(ledger),groups=counts,spares=sum(EXTRAS.values()),
          addresses=len(address)-1,homes=600,assemblies={k:len(g)-1 for k,g in teams.items()},
          solidVolumeCC=round(sum(b['volume']for b in ledger)/1000,4),
          primaryByBoard=Counter(q['side']for q in MAIN.values()),seamItems=JOIN_IDS,
          byteIdenticalSingleAndPlateMeshes=True))


def slice_jobs(nozzle,only):
    assert (OUT/'Single_STL/B_Houses/D001.stl').is_file()
    failures=[]
    for n,placed,colors,side,off in jobs():
        if only and n not in only:continue
        try:
            bambu.process(n,placed,colors,nozzle,scale=1600,side=side,offset=off)
            bad=traces.audit(path(nozzle,n))
            assert not bad,bad[:5]
        except Exception:
            import traceback
            traceback.print_exc()
            failures.append(n)
    assert not failures,(nozzle,failures)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--slice',choices=['0.2','0.4'])
    parser.add_argument('--only',nargs='+',type=int)
    args=parser.parse_args()
    if args.slice:slice_jobs(args.slice,args.only)
    else:single()
