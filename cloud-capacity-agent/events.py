import datetime as dt
import json
import sqlite3

KINDS=('افزوده‌شدن میزبان','حذف میزبان','خروج فنی از فروش','توضیح مدیر محصول')
UTC=dt.timezone.utc

def schema(db):
    db.execute("""create table if not exists events(
        id integer primary key,code text not null,demo integer not null,host text not null,
        kind text not null,start text not null,end text,reason text not null,
        author text not null,recorded text not null)""")

def utc(stamp):
    value=dt.datetime.fromisoformat(stamp)
    if value.tzinfo is None: raise ValueError('زمان باید منطقهٔ زمانی داشته باشد')
    return value.astimezone(UTC).isoformat(timespec='seconds')

def add(db,code,demo,host,kind,start,end,reason,author):
    start=utc(start)
    end=utc(end) if end else None
    if end and end<=start: raise ValueError('پایان باید بعد از شروع باشد')
    if not all(v.strip() for v in (host,reason,author)) or kind not in KINDS: raise ValueError('مشخصات رویداد کامل نیست')
    db.execute('insert into events(code,demo,host,kind,start,end,reason,author,recorded) values(?,?,?,?,?,?,?,?,?)',
               (code,demo,host.strip(),kind,start,end,reason.strip(),author.strip(),utc(dt.datetime.now(UTC).isoformat())))

def prepare(db,s):
    schema(db)
    if db.execute('select 1 from snapshots where code=? and time=?',(s['code'],s['time'])).fetchone():
        return s
    previous=db.execute('select raw from snapshots where code=? and time<? order by time desc limit 1',(s['code'],s['time'])).fetchone()
    demo=int(bool(s.get('demo')))
    if previous:
        old=json.loads(previous[0])
        if bool(old.get('demo'))==bool(demo):
            before={h['name'] for h in old['hosts']}
            after={h['name'] for h in s['hosts']}
            for hosts,kind in ((after-before,KINDS[0]),(before-after,KINDS[1])):
                for host in sorted(hosts):
                    add(db,s['code'],demo,host,kind,s['time'],None,'تغییر در فهرست دو برداشت متوالی Grafana؛ علت فنی تأیید نشده است.','Grafana')
    now=utc(s['time'])
    unavailable={row[0] for row in db.execute('select host from events where code=? and demo=? and kind=? and start<=? and (end is null or end>?)',(s['code'],demo,KINDS[2],now,now))}
    if not unavailable: return s
    return dict(s,hosts=[dict(h,sellable=False) if h['name'] in unavailable else h for h in s['hosts']])

def relevant(db,code,demo,start,end):
    return [dict(zip(('host','kind','start','end','reason','author','recorded'),r)) for r in db.execute(
        """select host,kind,start,end,reason,author,recorded from events where code=? and demo=? and start<?
        and (start>=? or end>? or (kind=? and end is null)) order by start""",(code,demo,end,start,start,KINDS[2]))]
