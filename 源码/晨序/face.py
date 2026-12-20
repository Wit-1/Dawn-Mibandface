import datetime as dt
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from schedule import HERE
sys.path.insert(0,str(HERE/'lib'))
from lupa.lua53 import LuaRuntime

OUTPUT=HERE.parents[1]/'表盘'/'晨序-个人课表.face'
ASSETS=HERE/'assets'

def card(row):
    _,start,_,name,room,kind=row
    img=Image.new('RGBA',(736,360))
    draw=ImageDraw.Draw(img)
    def line(text,y,size,bold=False,suffix=''):
        path=str(HERE.parents[1]/'字体/NotoSansSC.ttf')
        for px in range(size,13,-1):
            f=ImageFont.truetype(path,px*4)
            f.set_variation_by_axes([600 if bold else 400])
            if f.getlength(text+suffix)<=688:
                break
        if f.getlength(text+suffix)>688:
            text=text[:32]
            while f.getlength(text+'…'+suffix)>688:
                text=text[:-1]
            text+='…'
        a,b,r,d=f.getbbox(text+suffix)
        draw.text((368-(r+a)//2,y*4-(b+d)//2),text+suffix,font=f,fill='#F6F6F2' if bold else '#DAE3EB')
    line(name,43,20,True,'' if kind=='课程' else ' · '+kind)
    line(start+'   '+(room or '地点待定'),70,17)
    return img.resize((184,90),Image.Resampling.LANCZOS)

def script(rows):
    cards={}
    entries=[]
    for row in rows:
        day,start,end,name,room,kind=row
        num=cards.setdefault((start,name,room,kind),len(cards)+1)
        entries.append('{%s,%d,%d,%s,%d}'%(day.replace('-',''),int(start.replace(':','')),
                       int(end.replace(':','')),str(kind=='考试').lower(),num))
    return (HERE/'dial.lua').read_text(encoding='utf8').replace('EVENTS',','.join(entries)),cards

def simulate(lua):
    runtime=LuaRuntime()
    runtime.execute((HERE/'simulate.lua').read_text(encoding='utf8'))
    runtime.execute(lua)
    return runtime.globals()

def preview(row):
    g=simulate(script([row])[0])
    day=dt.date.fromisoformat(row[0])
    hour,minute=map(int,row[1].split(':'))
    for k,v in dict(dateYear=day.year,dateMonth=day.month,dateDay=day.day,dateWeek=day.isoweekday(),
                    timeHour=hour,timeMinute=minute,healthStepCount=1286,healthSleepDuration=7.4,
                    systemStatusBattery=86,healthHeartRate=72,weatherCurrentWeather=1,
                    weatherCurrentTemperature=22).items():
        g.send(k,v)
    img=Image.new('RGBA',(192,490),'black')
    for i in range(1,len(g.nodes)+1):
        node=g.nodes[i]
        if node.hidden: continue
        pic=card(row) if node.src=='c1.png' else Image.open(ASSETS/node.src)
        img.alpha_composite(pic,(node.x,node.y))
    return img.convert('RGB')

def build(rows,output=OUTPUT):
    if not rows: raise ValueError('请先添加课程')
    if not (HERE/'ef/Compiler.exe').is_file() or not (HERE/'ef/DeviceInfo.db').is_file():
        raise ValueError('请先双击项目根目录的「准备环境.cmd」，下载编译工具。')
    rows=sorted(set(rows))
    lua,cards=script(rows)
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        root=Path(folder)
        assets=root/'app/lua'
        shutil.copytree(ASSETS,assets)
        (root/'images').mkdir()
        (root/'output').mkdir()
        project=shutil.copy(HERE/'Dawn.fprj',root)
        preview(rows[0]).save(root/'images/preview.png')
        for (start,name,room,kind),num in cards.items():
            card((None,start,None,name,room,kind)).save(assets/f'c{num}.png',optimize=True)
        (assets/'main.lua').write_text(lua,encoding='utf8')
        ef=HERE/'ef'
        face_id=366281219
        if output.exists():
            prev=output.read_bytes()
            if prev[104:114]!=b'Dawn Class':
                raise ValueError('目标文件已被其他表盘占用，请先把它移走。')
            face_id=int(prev[40:49])+1
        run=subprocess.run([ef/'Compiler.exe','-b',project,root/'output','Dawn.face',str(face_id)],
                           cwd=ef,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=90)
        packed=root/'output/Dawn.face'
        if run.returncode or not packed.exists():
            raise RuntimeError('编译失败\n'+(run.stderr+run.stdout).decode(errors='replace')[-320:])
        data=bytearray(packed.read_bytes())
        if (data[:4]!=bytes.fromhex('5aa53412') or data[104:114]!=b'Dawn Class' or
            (assets/'main.lua').read_bytes() not in data or
            any(p.name.encode() not in data or p.read_bytes() not in data for p in assets.glob('*.png'))):
            raise ValueError('表盘内容校验失败，已保留原文件。')
        data[40:49]=str(face_id).encode()
        output.parent.mkdir(parents=True,exist_ok=True)
        staged=output.with_suffix('.face.new')
        staged.write_bytes(data)
        staged.replace(output)
    return face_id
