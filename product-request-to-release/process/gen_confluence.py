"""صفحه آماده Confluence (Storage Format / HTML) را از model.py می‌سازد: confluence-page.html

در ویرایشگر Confluence: Insert → Markup → Confluence storage format، یا کپی و پیست HTML رندرشده.
تصویر flowchart.png را جداگانه پیوست کنید؛ نام فایل در ac:image ثبت شده است.
"""
import pathlib
from xml.sax.saxutils import escape as e
from model import N, L, LINK_TITLES, SLA, LANES
from gen_flow import PHASES, label

lane_name = {lid: name for lid, name, _ in LANES}
by_id = {n[0]: n for n in N}


def a(k):
    return f'<a href="{e(L[k])}">{e(LINK_TITLES[k])}</a>'


def build():
    h = ['<div dir="rtl" style="text-align: right;">']
    h.append("<p>این صفحه مسیر یک درخواست را از ثبت در Pro-Dev یا Pro-Task تا ریلیز، اعلام در Release Notes، دمو و سنجش اثر در OKR نشان می‌دهد. "
             "کنار هر گام لینک مستند مربوط آمده است.</p>")
    h.append("<h2>قواعد</h2><ul>")
    h.append(f"<li><strong>SLA:</strong> کمترین مقدار ذکرشده در منابع: در انتظار بررسی {SLA['review']}، شفاف‌سازی {SLA['clarify']}، "
             f"Triage {SLA['triage']}، آماده‌سازی PRD {SLA['prd']}، تأیید PRD {SLA['prd_approve']}.</li>")
    h.append("<li><strong>Pro-Task:</strong> یا در خود بورد تا Done انجام می‌شود، یا اگر توسعه لازم دارد مستقیم وارد Sprint Planning بورد اسکرام می‌شود.</li>")
    h.append(f"<li><strong>پس از ریلیز:</strong> انتشار در {a('release_notes')}، دمو برای ذی‌نفعان در Sprint Review، و مستندسازی و آموزش به‌صورت موازی؛ "
             "سپس سنجش اثر با معیار BRD/PRD و KR و بستن درخواست.</li></ul>")
    h.append("<h2>فلوچارت</h2>")
    h.append('<p><ac:image ac:width="900"><ri:attachment ri:filename="flowchart.png" /></ac:image></p>')
    h.append('<p>BPMN کامل: <ac:image ac:width="900"><ri:attachment ri:filename="request-to-release.png" /></ac:image></p>')
    h.append("<h2>گام‌ها و مستندات</h2>")
    for title, ids in PHASES:
        h.append(f"<h3>{e(title)}</h3>")
        h.append("<table><tbody><tr><th>گام</th><th>نقش</th><th>SLA</th><th>مستند</th></tr>")
        for i in ids:
            n = by_id[i]
            if n[1] == "and" or (n[1] in ("start", "end") and not n[6]):
                continue
            docs = " · ".join(a(k) for k in n[6]) or "—"
            sla = SLA[n[7]] if n[7] else "—"
            h.append(f"<tr><td>{e(label(n))}</td><td>{e(lane_name[n[3]])}</td><td>{e(sla)}</td><td>{docs}</td></tr>")
        h.append("</tbody></table>")
    h.append("<h2>Triage چیست؟</h2>")
    h.append("<p>Triage مرحله غربال و تصمیم‌گیری اولیه روی درخواست است: مدیر محصول تعیین می‌کند درخواست برای شفاف‌سازی برگردد، تقسیم شود، "
             "برای آینده نگه داشته شود، پذیرفته شود یا با دلیل رد شود؛ و اولویت آن را با RICE، Kano، بتل و OKR مشخص می‌کند.</p>")
    h.append("<h2>منابع</h2><ul>")
    for k in L:
        h.append(f"<li>{a(k)}</li>")
    h.append("</ul></div>")
    out = pathlib.Path(__file__).parent / "confluence-page.html"
    out.write_text("\n".join(h), encoding="utf-8")


if __name__ == "__main__":
    build()
    print("ok")
