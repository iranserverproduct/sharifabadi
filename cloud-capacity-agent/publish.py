import argparse, datetime as dt, html, json, os, sqlite3
from pathlib import Path
from capacity import calculate
from urllib.parse import quote

def esc(x):
    return html.escape(str(x))
def num(x):
    return 'نامشخص' if x is None else format(x,'.1f').removesuffix('.0').translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))
def table(headers,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in r)+'</tr>' for r in rows)+'</tbody></table></div>'
def page(title,body):
    return f'<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>*{{box-sizing:border-box}}body{{margin:0;background:#f3f6f7;color:#152f39;font:16px/1.9 Tahoma,sans-serif}}main{{max-width:1120px;margin:auto;padding:5vw 4vw}}h1{{font-size:clamp(28px,4vw,48px);margin:0}}h2{{margin:2em 0 .4em}}header{{border-top:5px solid #007b79;padding-top:22px}}a{{color:#006d71}}small{{color:#526a76}}.scroll{{overflow:auto;background:white;border-radius:12px}}table{{border-collapse:collapse;width:100%;text-align:right}}td,th{{padding:14px;border-bottom:1px solid #e4ebee;white-space:nowrap}}th{{background:#dfebec}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-top:18px}}.card{{padding:18px;background:#153e47;color:white;border-radius:12px}}b{{display:block;font-size:30px}}</style><main><header><h1>{title}</h1></header>{body}</main></html>'
def write(path,content):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.tmp')
    temp.write_text(content,encoding='utf-8')
    os.replace(temp,path)
def publish(snap,root):
    code=snap['code']
    if not code.isascii() or not code.isalnum(): raise ValueError('Invalid datacenter code')
    root.mkdir(exist_ok=True,parents=True)
    with sqlite3.connect(root/'history.sqlite3') as db:
        db.execute('create table if not exists snapshots(code text,time text,raw text,result text,primary key(code,time))')
        from events import prepare
        existing=db.execute('select raw from snapshots where code=? and time=?',(code,snap['time'])).fetchone()
        if existing and json.loads(existing[0]).get('original_input')==snap:
            snap=json.loads(existing[0])
        effective=prepare(db,snap)
        if effective is not snap:
            effective['original_input']=snap
        snap=effective
        result=calculate(snap)
        db.execute('insert or ignore into snapshots values(?,?,?,?)',(code,snap['time'],json.dumps(snap),json.dumps(result)))
        saved=db.execute('select raw from snapshots where code=? and time=?',(code,snap['time'])).fetchone()[0]
        if json.loads(saved)!=snap:
            raise ValueError('Conflicting snapshot for the same observation time')
        from history import record,report
        record(db,snap)
        latest=db.execute('select code,raw,result from snapshots s where time=(select max(time) from snapshots where code=s.code)').fetchall()
    from dashboard import render_dashboard
    render_dashboard(root, latest)
    with sqlite3.connect(root/'history.sqlite3') as db:
        report(db,root)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('snapshot',type=Path)
    p.add_argument('directory',type=Path)
    args=p.parse_args()
    publish(json.loads(args.snapshot.read_text(encoding='utf-8-sig')),args.directory)

