from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageColor
from fontTools.pens.basePen import BasePen
from fontTools.svgLib.path import parse_path
import os
os.chdir(Path(__file__).parent)
P=Path('assets')
S=4
white='#F6F6F2'
blue='#A1D7FF'
dim='#A4ACBB'
silver='#DAE3EB'
def canvas(w,h):
    global im,g
    im=Image.new('RGBA',(w*S,h*S))
    g=ImageDraw.Draw(im)
def save(n):
    size=(58,76) if n[0] in 'hm' and n[1:].isdigit() else (im.width//S,im.height//S)
    im.resize(size,Image.Resampling.LANCZOS).save(P/(n+'.png'),optimize=True)
def box(*v): return tuple(round(x*S) for x in v)
def label(t,x,y,px,c=white,cn=False,weight=540,width=95):
    f=ImageFont.truetype(str(Path('../../字体/NotoSansSC.ttf').resolve()),px*S)
    f.set_variation_by_axes([weight])
    a,b,r,d=f.getbbox(t)
    g.text((int(x*S-(r+a)/2),int(y*S-(b+d)/2)),t,fill=c,font=f)
# Single-stroke numerals on a shared 64 x 88 grid. Cut terminals, round shoulders.
class Stroke(BasePen):
    def _moveTo(self,p): self.pts=[p]
    def _lineTo(self,p): self.pts.append(p)
    def _curveToOne(self,a,b,c):
        p=self.pts[-1]
        for i in range(1,33):
            t=i/32
            self.pts.append(tuple((1-t)**3*p[k]+3*(1-t)**2*t*a[k]+3*(1-t)*t*t*b[k]+t**3*c[k] for k in [0,1]))
    def _endPath(self):
        pts=[box(x+5,y+5) for x,y in self.pts]
        g.line(pts,fill=white,width=14*S,joint='curve')
    def _closePath(self):
        self.pts.append(self.pts[0])
        self._endPath()
paths=[
'M32 3 C48 3 59 13 59 30 L59 58 C59 75 48 85 32 85 C16 85 5 75 5 58 L5 30 C5 13 16 3 32 3 Z',
'M8 23 L35 4 L41 4 L41 91',
'M6 29 C6 12 17 3 32 3 C50 3 58 13 58 26 C58 39 50 45 38 53 L7 75 L7 84 L64 84',
'M6 4 L57 4 L57 10 L29 40 L29 41 C48 37 59 48 59 62 C59 76 47 85 32 85 C17 85 6 76 5 64',
'M39 0 L5 54 L5 60 L66 60 M49 26 L49 91',
'M60 4 L9 4 L7 41 L11 41 C17 35 25 32 33 32 C50 32 59 43 59 58 C59 75 49 85 32 85 C17 85 7 77 5 65',
'M57 23 C54 10 45 3 32 3 C15 3 5 15 5 32 L5 59 C5 75 16 85 32 85 C48 85 59 74 59 60 C59 45 48 35 33 35 C18 35 6 44 5 57',
'M1 4 L58 4 L58 12 L20 91',
'M32 3 C47 3 56 11 56 23 C56 35 46 43 32 43 C18 43 8 35 8 23 C8 11 17 3 32 3 Z M32 43 C48 43 59 51 59 64 C59 77 47 85 32 85 C17 85 5 77 5 64 C5 51 16 43 32 43 Z',
'M7 65 C9 77 19 85 32 85 C49 85 59 73 59 56 L59 29 C59 13 48 3 32 3 C16 3 5 14 5 28 C5 43 16 53 31 53 C46 53 58 44 59 31']
for i,path in enumerate(paths):
    canvas(74,98)
    parse_path(path,Stroke(None))
    save('h'+str(i))
    alpha=im.getchannel('A')
    for y in range(im.height):
        a=y/im.height
        g.line((0,y,im.width,y),fill=tuple(round(x+(z-x)*a) for x,z in zip((181,224,255),(132,161,251))))
    im.putalpha(alpha)
    save('m'+str(i))
for i in range(0,101,5):
    canvas(134,34)
    for j in range(20):
        g.arc(box(-20,3,154,177),start=228+j*4.2,end=231+j*4.2,fill=blue if j*5<i else '#313B48',width=S*4)
    save('b'+str(i))
for n in '0123456789-':
    canvas(12,25);label(n,6,12,22,silver,weight=500);save('s'+n)
    canvas(10,20);label(n,5,10,18,white,weight=480);save('d'+n)
    canvas(9,18);label(n,4.5,9,16,blue);save('p'+n)
for j in range(7):
    canvas(42,23);label('周'+'日一二三四五六'[j],21,11,17,blue,True);save('w'+str(j))
canvas(192,490)
label('/',74,62,16,dim)
# Small outlined shoe and a crescent moon, aligned over the two readings.
def ln(pts,c,w=2):
    g.line([box(x,y) for x,y in pts],fill=c,width=int(w*S),joint='curve')
g.ellipse(box(21,259,32,270),fill='#FF8A98')
g.ellipse(box(30,259,41,270),fill='#FF8A98')
g.polygon([box(x,y) for x,y in [(21.6,267),(31,277),(40.4,267),(31,263)]],fill='#FF8A98')
ln([(96,256),(96,279)],'#2C343D',1)
ln([(40,391),(44,385),(50,390),(58,394),(60,398),(38,398),(40,391),(45,394),(60,394)],blue,1.7)
ln([(48,390),(50,387)],blue,1.5)
ln([(51,392),(53,389)],blue,1.5)
g.ellipse(box(134,383,150,399),fill=blue)
g.ellipse(box(140,380,153,394),fill='black')
g.ellipse(box(147,384,150,387),fill=blue)
ln([(96,389),(96,423)],'#2C343D',1)
for y in (412,420):
    g.ellipse(box(140.5,y-1.5,143.5,y+1.5),fill=silver)
lower=im.crop(box(0,379,192,458))
im.paste((0,0,0,0),box(0,379,192,458))
im.paste(lower,box(0,399))
save('base')
canvas(9,22)
g.ellipse(box(1,2,7,8),outline=white,width=S*2)
save('degree')
import math
for kind in ('sun','night','cloud','over','rain','storm','snow','mist','temp'):
    canvas(26,26)
    if kind in ('sun','cloud'):
        x,y=(13,13) if kind=='sun' else (16,9)
        g.ellipse(box(x-5,y-5,x+5,y+5),fill='#FFD684')
        for j in range(8):
            t=j*math.pi/4
            ln([(x+r*math.sin(t),y+r*math.cos(t)) for r in (7,10 if kind=='sun' else 9)],'#FFD684',1.8)
    if kind=='night':
        g.ellipse(box(3,3,22,22),fill='#FFE4AC')
        g.ellipse(box(10,0,26,16),fill='black')
    if kind in ('cloud','over','rain','storm','snow'):
        y=17 if kind in ('cloud','over') else 12
        for x,b,r in [(7,y,5),(12,y-3,6),(18,y,5)]:
            g.ellipse(box(x-r,b-r,x+r,b+r),fill='#C5DCF5')
        g.rectangle(box(7,y,18,y+5),fill='#C5DCF5')
        if kind=='rain':
            for x in (8,13,18): ln([(x,19),(x-2,24)],blue)
        if kind=='snow':
            for x in (7,12,17): g.ellipse(box(x,20,x+2.8,22.8),fill=white)
        if kind=='storm':
            ln([(14,15),(11,20),(15,20),(12,25)],'#FFD684',2.5)
    if kind=='mist':
        for y in (7,13,19): ln([(6 if y!=13 else 2,y),(23 if y!=13 else 19,y)],silver,2.4)
    if kind=='temp':
        g.rounded_rectangle(box(10,2,16,21),radius=3*S,outline=blue,width=2*S)
        g.ellipse(box(8,14,18,24),fill=blue)
    save(kind)
canvas(16,18);label('%',8,9,15,blue);save('pct')
for i,t in enumerate(['下一节','上课中','考试中','下次考试','后续安排','课表已结束','暂无课表','已结束']):
    canvas(92,24);label(t,46,12,15,blue,True)
    save('t'+str(i))
canvas(184,90)
label('查看课表',92,49,20,white,True,620);save('c0')
canvas(184,90)
g.rounded_rectangle(box(1,0,183,89),radius=S*23,fill='#111C29')
ln([(163,10),(168,15),(163,20)],blue,1.6)
save('plate')
for i in range(10):
    canvas(9,20);label(str(i),4.5,10,16,blue);save('f'+str(i))
canvas(7,20);label('/',3.5,10,15,blue);save('slash')
