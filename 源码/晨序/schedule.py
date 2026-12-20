import csv
import datetime as dt
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAVED = HERE / 'current.json'
HEAD = ('日期', '开始', '结束', '课程', '地点', '类型')
TYPES = ('课程', '考试', '待定')

def clock(v):
    if isinstance(v, dt.datetime):
        v = v.time()
    if isinstance(v, dt.time):
        return v.strftime('%H:%M')
    m = re.fullmatch(r'(\d{1,2})[:：](\d{2})(?::00)?', str(v).strip())
    if not m:
        raise ValueError('时间请填 08:30 这样的格式')
    try:
        return dt.time(*map(int, m.groups())).strftime('%H:%M')
    except ValueError:
        raise ValueError('请填写 00:00 到 23:59 之间的时间') from None

def event(day, start, end, name, room='', kind=''):
    if isinstance(day, dt.datetime):
        day = day.date()
    try:
        day = dt.datetime.strptime(str(day).strip().replace('/', '-'), '%Y-%m-%d').date()
        if not 2000 <= day.year < 2200:
            raise ValueError
    except ValueError:
        raise ValueError('请填写有效日期，例如 2027-03-01') from None
    start, end = clock(start), clock(end)
    if start >= end:
        raise ValueError('结束时间应晚于开始时间')
    name, room, kind = (' '.join(str(x or '').split()) for x in (name,room,kind))
    if not name:
        raise ValueError('课程名不能为空')
    if len(name)>100 or len(room)>100:
        raise ValueError('课程名和地点请各控制在 100 字以内')
    if room in ('地点未注明','—'):
        room = ''
    kind = {'': '课程', '上课': '课程', '期末考试': '考试'}.get(kind, kind)
    if kind not in TYPES:
        raise ValueError('类型请填课程、考试或待定')
    return (day.isoformat(), start, end, name, room, kind)

def original():
    return load_file(HERE.parents[1]/'示例/课表.csv')

def parse(rows, sheet='课表'):
    columns = None
    aliases = {'上课日期':'日期','考试日期':'日期','课程名称':'课程','课程名':'课程','科目':'课程',
               '教室':'地点','上课地点':'地点','考场':'地点','开始时间':'开始','结束时间':'结束',
               '上课时间':'时间','考试时间':'时间','时间段':'时间'}
    result = []
    for i, row in enumerate(rows, 1):
        if not any(str(x or '').strip() for x in row):
            continue
        if columns is None:
            labels = [str(x or '').strip() for x in row]
            cols = {aliases.get(k,k):j for j,k in enumerate(labels)}
            if {'日期','课程'} <= cols.keys() and ('时间' in cols or {'开始','结束'} <= cols.keys()):
                columns = cols
                continue
            if sheet=='后续课表' and i==3:
                columns = dict(zip(HEAD[:5], (0,4,5,7,8)))
            elif sheet=='期末考试' and i==2:
                columns = dict(日期=0, 时间=2, 课程=3, 地点=4)
            continue
        values = {k:row[j] for k,j in columns.items() if j<len(row)}
        try:
            if not {'开始','结束'} <= columns.keys():
                parts = re.split(r'\s*[-–—~～至]\s*', str(values.get('时间','')))
                if len(parts)!=2:
                    raise ValueError('时间段请填 08:30-10:05')
                values['开始'], values['结束'] = parts
            if sheet=='期末考试':
                values['类型']='考试'
            elif '待通知' in str(values.get('备注','')):
                values['类型']='待定'
            result.append(event(*(values.get(k) for k in HEAD)))
        except ValueError as exc:
            raise ValueError(f'{sheet} 第 {i} 行 · {exc}') from None
    return result

def load_file(path):
    if path.suffix.lower()=='.xlsx':
        from openpyxl import load_workbook
        wb=load_workbook(path, read_only=True, data_only=True)
        try:
            names=[n for n in ('后续课表','期末考试') if n in wb.sheetnames]
            if '后续课表' not in names:
                names=list(dict.fromkeys([('课表' if '课表' in wb.sheetnames else wb.active.title), *names]))
            rows=[r for name in names for r in parse(wb[name].values, name)]
        finally:
            wb.close()
    elif path.suffix.lower()=='.csv':
        try:
            text=path.read_text(encoding='utf-8-sig')
        except UnicodeDecodeError:
            text=path.read_text(encoding='gb18030')
        rows=parse(csv.reader(text.splitlines()))
    else:
        raise ValueError('请选择 .xlsx 或 .csv 文件')
    if not rows:
        raise ValueError('没有读到课程。请在第一张表中每行填写一节课。\n表头依次为日期、开始、结束、课程、地点、类型。')
    return sorted(set(rows))
