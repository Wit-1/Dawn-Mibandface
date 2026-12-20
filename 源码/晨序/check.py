"""Run on Windows after preparing dependencies. All test files are temporary."""
import datetime as dt
from pathlib import Path
from tempfile import TemporaryDirectory
from openpyxl import Workbook
from schedule import HEAD, HERE, original, load_file
from face import build, simulate, script

with TemporaryDirectory(dir=HERE) as folder:
    folder=Path(folder)
    book=Workbook()
    sheet=book.active
    sheet.append(HEAD)
    for row in reversed(original()):
        day,start,end,*other=row
        sheet.append([dt.date.fromisoformat(day),dt.time.fromisoformat(start),dt.time.fromisoformat(end),*other])
    sheet.append(original()[0])
    book.save(folder/'test.xlsx')
    rows=load_file(folder/'test.xlsx')
    assert rows==original() and len(rows)==6
    old=Workbook()
    s=old.active
    s.title='后续课表'
    s.append(['课表'])
    s.append(['说明'])
    s.append('日期 星期 周次 节次 开始 结束 时间 课程 地点 任课 备注'.split())
    s.append(['2027-03-01','一',1,1,'08:30','10:05','08:30–10:05','高等数学','A101',None,None])
    s=old.create_sheet('期末考试')
    s.append(['期末考试'])
    s.append('日期 星期 时间 课程 地点 备注'.split())
    s.append(['2027-03-15','一','09:00–11:00','高等数学','A102',''])
    old.save(folder/'old.xlsx')
    assert load_file(folder/'old.xlsx')==[rows[0],rows[-1]]
    face=folder/'test.face'
    assert build(rows,face)==366281219
    lua,cards=script(rows)
    assert len(cards)<len(rows)
    g=simulate(lua)
    def lit(n):
        return any(o.src==n+'.png' and not o.hidden for o in g.nodes.values())
    for k,v in dict(dateYear=2027,dateMonth=3,dateDay=1,timeHour=8,timeMinute=10).items():
        g.send(k,v)
    assert lit('t0') and lit('c1')
    for r in rows:
        assert lit('c'+str(cards[r[1],*r[3:]]))
        g.tap(None,2)
    assert lit('c1')
    g.send('timeMinute',30)
    assert lit('t1')
    for k,v in dict(dateDay=15,timeHour=9,timeMinute=0).items():
        g.send(k,v)
    assert lit('t2')
    g.send('dateDay',16)
    assert lit('c0')
    g.tap(None,2)
    assert lit('c1')
    source=folder/'test.csv'
    source.write_text('日期,开始,结束,课程,地点,类型\n2028/2/29,8:00,09:30,电路分析,一教,考试',encoding='utf-8-sig')
    single=load_file(source)
    assert len(single)==1 and single[0][1]=='08:00'
    assert build(single,face)==366281220
    packed=face.read_bytes()
    assert b'20280229' in packed and b'20270301' not in packed and b'c2.png' not in packed
    source.write_text('日期,开始,结束,课程\n2028/2/29,10:00,09:00,测试',encoding='utf8')
    try: load_file(source)
    except ValueError as exc: assert '第 2 行' in str(exc)
    else: raise AssertionError('invalid interval accepted')
    assert packed==face.read_bytes()
    print('XLSX, legacy sheets, CSV, Lua rollover, 6 -> 1, new IDs and validation OK')
