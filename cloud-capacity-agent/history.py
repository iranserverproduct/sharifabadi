"""Immutable issued forecasts and forward-only validation on seven full calendar days."""
import datetime as dt
import json
from dashboard import select_window
from capacity import calculate
from publish import page, table, write, esc, num

MODEL = 'placement-160-seed42-net-growth-ip-v2'
TEHRAN = dt.timezone(dt.timedelta(hours=3,minutes=30))

def local_day(stamp):
    return dt.datetime.fromisoformat(stamp).astimezone(TEHRAN).date()

def record(db,s):
    db.execute("""create table if not exists forecasts(
        code text, issued text, window integer, model text, demo integer,
        estimate text not null, primary key(code,issued,window,model))""")
    db.execute("""create table if not exists evaluations(
        code text, issued text, window integer, model text, observed text,
        scores text not null, primary key(code,issued,window,model))""")
    code,stamp=s['code'],s['time']
    for window in (7,30):
        inputs=select_window(s,window)
        if inputs is not None:
            estimate=calculate(inputs,window)
            db.execute('insert or ignore into forecasts values(?,?,?,?,?,?)',
                       (code,stamp,window,MODEL,int(bool(s.get('demo'))),json.dumps(estimate)))
    day=local_day(stamp)
    # collect.py records covered days even when the reports return zero rows.
    covered=set(s.get('covered_days',[]))
    pending=db.execute("""select f.issued,f.window,f.model,f.estimate from forecasts f
        left join evaluations e using(code,issued,window,model)
        where f.code=? and f.demo=? and e.issued is null""",(code,int(bool(s.get('demo'))))).fetchall()
    for issued,window,model,estimate in pending:
        origin=local_day(issued)
        dates={(origin+dt.timedelta(days=i)).isoformat() for i in range(1,8)}
        if day<=origin+dt.timedelta(days=7) or not dates.issubset(covered):
            continue
        scores={}
        for resource,v in json.loads(estimate)['resources'].items():
            actual=sum(row['count']*(1 if resource=='ip' else row[resource])*(1 if row['direction']=='in' else -1)
                       for row in s['flows'] if row.get('day') in dates)
            predicted=v['growth']*7
            scores[resource]=dict(predicted=predicted,actual=actual,absolute_error=abs(predicted-actual))
        db.execute('insert or ignore into evaluations values(?,?,?,?,?,?)',
                   (code,issued,window,model,stamp,json.dumps(scores)))

def report(db,root):
    from events import schema,relevant,utc
    schema(db)
    rows=[]
    export=[]
    aggregates={}
    for code,issued,window,model,demo,estimate,raw,observed,scores in db.execute("""
        select f.code,f.issued,f.window,f.model,f.demo,f.estimate,s.raw,e.observed,e.scores
        from forecasts f join snapshots s on s.code=f.code and s.time=f.issued
        left join evaluations e on e.code=f.code and e.issued=f.issued and e.window=f.window and e.model=f.model
        order by f.issued desc,f.code,f.window"""):
        result=json.loads(estimate)
        metrics=json.loads(scores) if scores else {}
        errors=[]
        deadline=dt.datetime.combine(local_day(issued)+dt.timedelta(days=8),dt.time(),TEHRAN)
        events=relevant(db,code,demo,utc(issued),utc(deadline.isoformat()))
        notes='<br>'.join(esc(e['host']+' · '+e['kind']+' · '+e['reason']+' · '+e['start']+(' تا '+e['end'] if e['end'] else '')) for e in events)
        for key,val in metrics.items():
            errors.append(esc(key)+' '+num(val['absolute_error']))
            aggregates.setdefault((code,model,window,demo,key),[]).append(val['absolute_error'])
        rows.append([esc(code)+(' · نمایشی' if demo else ''),esc(issued),num(window),esc(model),num(result['typical']),num(result['days']),' / '.join(errors) or 'در انتظار دادهٔ واقعی'])
        rows[-1].append(notes or '—')
        export.append(json.dumps(dict(code=code,issued=issued,lookback_days=window,model=model,demo=bool(demo),inputs=json.loads(raw),forecast=result,validation_horizon_days=7,observed_at=observed,validation=metrics or None,operational_events=events),ensure_ascii=False))
    body='<p>خطای مطلق رشد خالص منابع در هفت روز کامل بعد از روز پیش‌بینی. واحد CPU هستهٔ مجازی و واحد RAM و دیسک GiB است.</p>'
    body+=table(['دیتاسنتر','زمان پیش‌بینی','بازه','نسخه','ظرفیت VM','روز پوشش','خطای مطلق','رویدادهای هم‌زمان برای بررسی اختلاف'],rows)
    if aggregates:
        body+='<h2>میانگین خطای مطلق</h2>'+table(['مرکز','نسخه','بازه','نوع داده','منبع','تعداد','MAE'],[[esc(c),esc(m),num(w),'نمایشی' if d else 'واقعی',esc(k),num(len(v)),num(sum(v)/len(v))] for (c,m,w,d,k),v in aggregates.items()])
    body+='<p><a href="forecasts.jsonl">دریافت تاریخچهٔ ورودی‌ها، پیش‌بینی‌ها و نتایج ارزیابی</a></p>'
    write(root/'internal'/'history.html',page('تاریخچه و ارزیابی پیش‌بینی',body))
    write(root/'internal'/'forecasts.jsonl','\n'.join(export)+'\n')

