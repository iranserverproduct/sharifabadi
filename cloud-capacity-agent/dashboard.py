import datetime as dt
import json
from collections import Counter
from capacity import calculate
from publish import esc, num, page, table, write

def filename(days):
    return 'index.html' if days==30 else 'week.html'

def controls(days):
    return '<nav style="margin:18px 0">بازهٔ پیش‌بینی　'+ '　'.join(('<strong>'+num(n)+' روز</strong>') if n==days else '<a href="'+filename(n)+'">'+num(n)+' روز</a>' for n in (7,30))+'</nav>'

def basis(days):
    return '<p>ظرفیت فروش با جاگذاری ترکیب سفارش‌های '+num(days)+' روز کامل گذشته روی منابع آزاد فعلی برآورد شده است. در هر دو برآورد، همهٔ کانفیگ‌های خرید همین بازه با وزن سهم سفارششان وارد ۱۶۰ شبیه‌سازی می‌شوند. ظرفیت معمول میانه و ظرفیت محافظه‌کارانه صدک دهم همان نتایج است؛ واحد هر دو VM است. جدول لغوها ترکیب منابع آزادشده برای پیش‌بینی روزهای پوشش را نشان می‌دهد. روزهای پوشش از تقسیم منابع آزاد بر میانگین مصرف روزانهٔ سفارش‌ها پس از کسر منابع آزادشده از لغوها در همین بازه به دست می‌آید.</p>'

def select_window(s,days):
    end=dt.datetime.fromisoformat(s['time']).astimezone(dt.timezone(dt.timedelta(hours=3,minutes=30))).date()
    if any('day' not in row for row in s['flows']):
        return s if days==30 else None
    start=end-dt.timedelta(days=days)
    return dict(s,flows=[row for row in s['flows'] if start<=dt.date.fromisoformat(row['day'])<end])

def configs(s):
    out=''
    for direction,title in [('in','کانفیگ سفارش‌ها'),('out','کانفیگ لغوها')]:
        counts=Counter()
        for row in s['flows']:
            if row['direction']==direction:
                counts[(row['cpu'],row['ram'],row['disk'])]+=row['count']
        total=sum(counts.values())
        rows=[[num(c),num(m),num(d),num(m/c),num(n),num(n*100/total)+'٪'] for (c,m,d),n in counts.most_common() if n]
        out+='<h2>'+title+' در بازهٔ انتخابی</h2>'+ (table(['vCPU','RAM (GiB)','دیسک (GiB)','GiB RAM به‌ازای هر vCPU','تعداد VM','سهم از این گروه'],rows) if rows else '<p>رویدادی ثبت نشده است.</p>')
    return out

def plan_limits(host,plan,local):
    labels={'cpu':'vCPU','ram':'RAM','disk':'دیسک'}
    limits={key:int(host[key]//plan[key]) for key in labels
            if (key!='disk' or local) and plan[key]>0}
    count=min(limits.values())
    return count,' + '.join(labels[key] for key,n in limits.items() if n==count)

def host_table(s,days,private):
    rows=[]
    for i,h in enumerate(sorted(s['hosts'],key=lambda h:h['name']),1):
        estimate=calculate(dict(s,hosts=[h]),days)
        details=[]
        for plan in estimate['plans'] if h['sellable'] else []:
            count,limiter=plan_limits(h,plan,s['local_disk'])
            config=' / '.join(num(plan[key]) for key in ('cpu','ram','disk'))
            details.append([config,num(count),limiter])
        breakdown='<details><summary>بررسی هر کانفیگ</summary>'+table(['vCPU / RAM / دیسک','تعداد VM','عامل محدودکننده'],details)+'</details>' if details else '—'
        disk=h.get('disk') if s['local_disk'] or s.get('disk_observed') else None
        rows.append([esc(h['name']) if private else 'کامپیوت '+num(i),'عمومی' if h['sellable'] else 'خارج از فروش',num(h['cpu']),num(h['ram']),num(disk),num(estimate['typical'] if h['sellable'] else 0),breakdown])
    return table(['میزبان','وضعیت','vCPU آزاد','RAM آزاد (GiB)','دیسک لوکال آزاد (GiB)','ظرفیت معمول (VM)','گلوگاه میزبان'],rows)

def render_dashboard(root,latest):
    for days in (30,7):
        f=filename(days)
        summary=[]
        for code,raw,_ in latest:
            original=json.loads(raw)
            s=select_window(original,days)
            name=esc(original['name'])
            banner='<p>دادهٔ نمایشی</p>' if original.get('demo') else ''
            intro=banner+controls(days)+basis(days)
            if s is None:
                for scope in ('public','internal'):
                    write(root/scope/code/f,page(name,intro+'برای این بازه دادهٔ روزانه موجود نیست.'))
                summary.append((float('inf'),[f'<a href="{code}/{f}">{name}</a>'+banner]+['نامشخص']*5+[esc(original['time'])]))
                continue
            r=calculate(s,days)
            cards='<div class="cards">'+''.join('<div class="card">'+label+'<b>'+('رشد خالص مثبت ندارد' if k=='days' and r[k] is None else num(r[k]))+'</b></div>' for label,k in [('ظرفیت معمول (VM)','typical'),('ظرفیت محافظه‌کارانه (VM)','conservative'),('روزهای پوشش','days'),('IP عمومی آزاد','ip')])+'</div>'
            resources=table(['منبع','آزاد','مصرف سفارش‌ها','آزادسازی لغوها','رشد خالص روزانه','روز پوشش'],[[{'cpu':'vCPU','ram':'RAM (GiB)','disk':'دیسک (GiB)','ip':'IP عمومی'}[k],num(v['free']),num(v['entered']),num(v['exited']),num(v['growth']),num(v['days']) if v['days'] is not None else 'رشد مثبت ندارد'] for k,v in r['resources'].items()])
            policy='دیسک لوکال هر پلن همراه با RAM و vCPU روی همان میزبان لحاظ می‌شود.' if s['local_disk'] else 'جاگذاری بر اساس RAM و vCPU است. دیسک لوکال آزاد برای اطلاع نمایش داده می‌شود و در جاگذاری VM نقشی ندارد.'
            plans=table(['vCPU','RAM (GiB)','دیسک (GiB)','ظرفیت تک‌پلن (VM)'],[[num(p[k]) for k in ('cpu','ram','disk','capacity')] for p in r['plans']])
            for scope in ('public','internal'):
                private=scope=='internal'
                body=intro+'<small>برداشت منابع '+esc(s['time'])+'</small>'+cards+'<h2>ظرفیت هر کامپیوت</h2><p>'+policy+' ظرفیت هر ردیف برآورد مستقل برای همان میزبان است. ظرفیت کل با شبیه‌سازی مشترک میزبان‌ها محاسبه می‌شود.</p>'+host_table(s,days,private)+'<h2>پوشش منابع</h2>'+resources+configs(s)+'<h2>اگر فقط یک کانفیگ فروخته شود</h2>'+plans
                if private:
                    body+='<p><a href="../history.html">تاریخچه و ارزیابی پیش‌بینی‌ها</a></p>'
                    body+='<h2>IP آزاد هر Pool</h2>'+table(['Pool','تعداد'],[[esc(k),num(n)] for k,n in s['ip_pools'].items()])
                else: body=f'<a href="../{f}">همهٔ دیتاسنترها</a>'+body
                write(root/scope/code/f,page(name,body))
            summary.append((r['days'] if r['days'] is not None else float('inf'),[f'<a href="{code}/{f}">{name}</a>'+banner,num(r['typical']),num(r['conservative']),(num(r['days']) if r['days'] is not None else 'رشد خالص مثبت ندارد'),{'cpu':'vCPU','ram':'RAM','disk':'دیسک','ip':'IP عمومی'}.get(r['bottleneck'],'—'),num(r['ip']),esc(s['time'])]))
        write(root/'public'/f,page('ظرفیت فروش کلود',controls(days)+basis(days)+table(['دیتاسنتر','VM معمول','VM محافظه‌کارانه','روز پوشش','کوتاه‌ترین پوشش تجمیعی','IP عمومی آزاد','آخرین برداشت'],[row for _,row in sorted(summary)])))



