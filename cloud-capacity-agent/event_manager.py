"""Run beside the internal SQLite database (Windows)."""
import datetime as dt
import sqlite3
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk,messagebox
from events import schema,add,KINDS,utc
from history import report,TEHRAN

def main(root):
    db=sqlite3.connect(root/'history.sqlite3')
    schema(db)
    import json
    centers={}
    for code,raw in db.execute('select code,raw from snapshots order by time'):
        sample=json.loads(raw)
        centers[code+(' (نمایشی)' if sample.get('demo') else '')]=(code,int(bool(sample.get('demo'))))
    win=tk.Tk()
    win.title('دفتر رویدادهای ظرفیت')
    entries=[]
    for i,(label,options) in enumerate([('دیتاسنتر',list(centers)),('میزبان',None),('نوع رویداد',KINDS),('شروع · وقت تهران YYYY-MM-DD HH:MM',None),('پایان · اختیاری',None),('دلیل و اثر عملیاتی',None),('نام گزارش‌دهنده',None)]):
        ttk.Label(win,text=label).grid(row=i,column=1,sticky='e')
        w=ttk.Combobox(win,values=options,state='readonly',width=50) if options else ttk.Entry(win,width=53)
        w.grid(row=i,column=0,padx=10,pady=3)
        if options: w.current(0)
        entries.append(w)
    entries[3].insert(0,dt.datetime.now(TEHRAN).strftime('%Y-%m-%d %H:%M'))
    log=tk.Listbox(win,width=110,height=12)
    log.grid(row=9,columnspan=2)
    ids=[]
    def refresh():
        ids.clear()
        log.delete(0,'end')
        for id,code,host,k,a,b,reason in db.execute('select id,code,host,kind,start,end,reason from events order by start desc'):
            ids.append(id)
            log.insert('end',f'{code} | {host} | {k} | {a} — {b or "…"} | {reason}')
        report(db,root)
    def stamp(value):
        return dt.datetime.strptime(value,'%Y-%m-%d %H:%M').replace(tzinfo=TEHRAN).isoformat()
    def save():
        try:
            dc,h,k,a,b,r,user=[e.get().strip() for e in entries]
            code,demo=centers[dc]
            with db: add(db,code,demo,h,k,stamp(a),stamp(b) if b else None,r,user)
            refresh()
        except Exception as exc: messagebox.showerror('خطا',str(exc))
    def close():
        try:
            id=ids[log.curselection()[0]]
            end=utc(dt.datetime.now(dt.timezone.utc).isoformat())
            with db:
                changed=db.execute('update events set end=? where id=? and kind=? and start<? and (end is null or end>?)',(end,id,KINDS[2],end,end)).rowcount
                if not changed: raise ValueError('یک خروج فنی فعال را انتخاب کنید.')
            refresh()
        except Exception as exc: messagebox.showerror('خطا',str(exc))
    ttk.Button(win,text='ثبت رویداد',command=save).grid(row=8,column=1)
    ttk.Button(win,text='پایان خروج فنی انتخاب‌شده در همین لحظه',command=close).grid(row=8,column=0)
    refresh()
    win.mainloop()
if __name__=='__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'preview')
