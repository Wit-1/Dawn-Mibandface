import datetime as dt
import json
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
from PIL import ImageTk, Image, ImageDraw
from schedule import SAVED, HEAD, TYPES, original, load_file, event
from face import preview, build, OUTPUT

root=tk.Tk()
root.title('晨序   /   小米手环 9')
root.configure(bg='white')
root.option_add('*Font',('Microsoft YaHei UI',10))
root.resizable(False,False)
style=ttk.Style()
style.theme_use('clam')
ink='#172638'
blue='#185EC8'
muted='#586D83'
style.configure('Treeview',font=('Microsoft YaHei UI',10),rowheight=29,foreground=ink,
                background='white',borderwidth=0,fieldbackground='white')
style.configure('Treeview.Heading',font=('Microsoft YaHei UI',9),background='#EFF4F9',
                foreground=muted,relief='flat',padding=5)
style.map('Treeview',background=[('selected','#DCEBFF')],foreground=[('selected',blue)])
dirty=False

def button(parent,title,cmd,primary=False):
    return tk.Button(parent,text=title,command=cmd,relief='flat',bd=0,padx=14,pady=7,
                     cursor='hand2',bg=blue if primary else '#EFF4FA',fg='white' if primary else ink)

def selected():
    return int(table.selection()[0]) if table.selection() else None

def show(_=None):
    i=selected()
    if i is None: return
    screen=preview(rows[i]).convert('RGBA')
    mask=Image.new('L',screen.size,0)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,191,489),96,fill=255)
    screen.putalpha(mask)
    watch.image=ImageTk.PhotoImage(screen)
    watch.configure(image=watch.image)

def refresh(data,focus=None,modified=True):
    global rows,dirty
    rows=sorted(set(data))
    dirty=modified
    table.delete(*table.get_children())
    for i,r in enumerate(rows):
        table.insert('','end',iid=str(i),values=r,tags=('alt',) if i%2 else ())
    count.config(text=f'{len(rows)} 项  ·  含 {sum(r[-1]=="考试" for r in rows)} 场考试')
    generate.config(state='normal' if rows else 'disabled')
    if rows:
        now=dt.datetime.now()
        i=rows.index(focus) if focus else next((j for j,r in enumerate(rows)
            if (r[0],r[2])>(now.date().isoformat(),now.strftime('%H:%M'))),0)
        table.selection_set(str(i))
        table.see(str(i))
    else:
        watch.configure(image='')

def can_replace():
    return not dirty or messagebox.askyesno('课表尚未生成','要放弃这次修改吗？已生成的表盘不受影响。')

def choose(path=None):
    if not can_replace(): return
    file=path or filedialog.askopenfilename(title='选择个人课表',filetypes=[('课表','*.xlsx *.csv')])
    if not file: return
    try:
        data=load_file(Path(file))
    except Exception as exc:
        messagebox.showerror('没有导入，当前课表已保留',str(exc))
        return
    refresh(data)

def edit(new=False):
    i=selected()
    if i is None and not new: return
    initial=(rows[i][0] if i is not None else dt.date.today().isoformat(),'08:30','10:05','','','课程') if new else rows[i]
    win=tk.Toplevel(root)
    win.title('添加课程' if new else '编辑课程')
    win.resizable(False,False)
    win.transient(root)
    win.configure(bg='white',padx=18,pady=14)
    fields=[]
    for n,(key,value) in enumerate(zip(HEAD,initial)):
        tk.Label(win,text=key,bg='white',fg=ink).grid(row=n,column=0,padx=10,pady=6)
        e=ttk.Combobox(win,values=TYPES,state='readonly',width=24) if n==5 else ttk.Entry(win,width=26)
        e.set(value) if n==5 else e.insert(0,value)
        e.grid(row=n,column=1,sticky='ew')
        fields.append(e)
    def save(_=None):
        try:
            item=event(*(e.get() for e in fields))
        except ValueError as exc:
            messagebox.showwarning('请检查课程信息',str(exc),parent=win)
            return
        rest=rows.copy()
        if not new: rest.pop(i)
        refresh(rest+[item],item)
        win.destroy()
    button(win,'保存',save,True).grid(row=6,column=1,pady=(12,0),sticky='e')
    win.bind('<Return>',save)
    win.bind('<Escape>',lambda _:win.destroy())
    win.geometry(f'+{root.winfo_rootx()+280}+{root.winfo_rooty()+95}')
    win.grab_set()
    fields[3].focus_set()

def remove():
    i=selected()
    if i is not None and messagebox.askyesno('删除课程',f'移除 {rows[i][0]} 的「{rows[i][3]}」吗？'):
        rest=rows[:i]+rows[i+1:]
        refresh(rest,rest[min(i,len(rest)-1)] if rest else None)

def copy_table():
    root.clipboard_clear()
    root.clipboard_append('\r\n'.join('\t'.join("'"+v if v.startswith(('=','+','-','@')) else v
                                                for v in row) for row in [HEAD,*rows]))
    copy.config(text='已复制，请粘贴到 Excel')
    root.after(2500,lambda:copy.config(text='复制到 Excel'))

def export():
    global dirty
    generate.configure(state='disabled',text='正在生成…')
    root.update_idletasks()
    try:
        build(rows)
        temp=SAVED.with_suffix('.new')
        temp.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
        temp.replace(SAVED)
        dirty=False
    except Exception as exc:
        messagebox.showerror('未能完成生成',str(exc))
        return
    finally:
        generate.configure(state='normal',text='生成表盘')
    subprocess.Popen(['explorer.exe','/select,',str(OUTPUT)])

left=tk.Frame(root,bg='#EDF3FA',padx=26,pady=18)
left.pack(side='left',fill='y')
watch=tk.Label(left,bg='#EDF3FA',bd=0)
watch.pack(expand=True)
tk.Label(left,text='上课时预览  ·  读数为示例',bg='#EDF3FA',fg=muted,font=('Microsoft YaHei UI',9)).pack(pady=(8,0))
body=tk.Frame(root,bg='white',padx=22,pady=19)
body.pack(side='left',fill='both')
bar=tk.Frame(body,bg='white')
bar.pack(fill='x')
tk.Label(bar,text='我的课表',bg='white',fg=ink,font=('Microsoft YaHei UI',17,'bold')).pack(side='left')
count=tk.Label(bar,bg='white',fg=muted)
count.pack(side='left',padx=12)
button(bar,'导入 Excel / CSV',choose).pack(side='right')
tk.Label(body,text='每行一节课，按下方表头填写。双击课程即可修改。',bg='white',fg=muted).pack(anchor='w',pady=(8,14))
area=tk.Frame(body)
area.pack(fill='x')
table=ttk.Treeview(area,columns=HEAD,show='headings',height=11,selectmode='browse')
for k,w in zip(HEAD,(103,58,58,176,114,57)):
    table.heading(k,text=k)
    table.column(k,width=w,anchor='center' if k!='课程' else 'w')
table.tag_configure('alt',background='#F7FAFD')
scroll=ttk.Scrollbar(area,command=table.yview)
scroll.pack(side='right',fill='y')
table.config(yscrollcommand=scroll.set)
table.pack(side='left')
table.bind('<<TreeviewSelect>>',show)
table.bind('<Double-1>',lambda e:edit() if table.identify_row(e.y) else None)
table.bind('<Return>',lambda _:edit())
actions=tk.Frame(body,bg='white')
actions.pack(fill='x',pady=(13,10))
button(actions,'添加',lambda:edit(True)).pack(side='left',padx=(0,8))
button(actions,'删除',remove).pack(side='left')
copy=button(actions,'复制到 Excel',copy_table)
copy.pack(side='left',padx=8)
generate=button(actions,'生成表盘',export,True)
generate.pack(side='right')
tk.Label(body,text='生成后会记住这份课表。将选中的 .face 文件拖入 AstroBox 安装。',bg='white',fg=muted,font=('Microsoft YaHei UI',9)).pack(anchor='w')
root.protocol('WM_DELETE_WINDOW',lambda:root.destroy() if can_replace() else None)

if __name__=='__main__':
    refresh([event(*r) for r in json.loads(SAVED.read_text(encoding='utf8'))] if SAVED.exists() else original(),modified=False)
    if len(sys.argv)>1: root.after(10,lambda:choose(sys.argv[1]))
    root.mainloop()
