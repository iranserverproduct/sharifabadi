"""flow.md را از model.py می‌سازد: فلوچارت Mermaid + جدول گام‌ها با لینک مستند."""
import pathlib
from model import N, F, L, LINK_TITLES, SLA, LANES, TRACK_FA

lane_name = {lid: name for lid, name, _ in LANES}
SHAPE = {
    "start": ('(["', '"])'), "end": ('(["', '"])'),
    "task": ('["', '"]'), "user": ('["', '"]'),
    "xor": ('{"', '"}'), "and": ('{"', '"}'),
}

# (title, node ids, track)
PHASES = [
    ("۱. ورودی‌ها", ["S_Quarter", "T_Strategy", "T_OKR", "S_Insight", "S_DevNeed", "T_ProDev", "S_TaskNeed", "T_ProTask"], "discovery"),
    ("۲. بررسی و Triage در Pro-Dev", ["T_Review", "T_Clarify", "T_Triage", "G_Decision", "T_Split", "T_Reject", "E_Rejected", "T_Future", "E_Future"], "discovery"),
    ("۳. رودمپ تا Ready for Development", ["T_Backlog", "T_Problem", "G_Value", "T_Discard", "E_Discarded", "T_Concept", "T_UX", "T_StakeApprove", "T_CPO", "G_CPO", "T_Ready"], "discovery"),
    ("۴. Pro-Task: کار Unplanned", ["T_Unplanned"], "delivery"),
    ("۵. بورد توسعه: Refinement تا Production", ["T_Refine", "T_Planning", "T_Develop", "T_CodeReview", "T_PDReview", "T_QA", "G_Bug", "T_Fix", "T_ReadyRel", "T_Deploy", "T_ProdTest", "G_ProdIssue", "T_ProdFix"], "delivery"),
    ("۶. Release Note، دمو و مستندسازی", ["G_Split", "T_ReleaseNote", "T_Demo", "T_Docs", "G_Join"], "delivery"),
    ("۷. سنجش اثر و OKR", ["T_Measure", "E_Done"], "discovery"),
]


def label(n):
    name = n[2] or ("موازی" if n[1] == "and" else "")
    return name.replace('"', "'")


def mermaid():
    by_id = {n[0]: n for n in N}
    lines = ["```mermaid", "flowchart TD"]
    groups = [("DISC", "DISCOVERY TRACK — مسئولیت محصول", [0, 1, 2]),
              ("DELV", "DELIVERY TRACK — مسئولیت تیم توسعه", [3, 4, 5]),
              ("LEARN", "DISCOVERY — سنجش اثر و یادگیری", [6])]
    for gid, gtitle, idxs in groups:
        lines.append(f'  subgraph {gid}["{gtitle}"]')
        for k in idxs:
            title, ids, _ = PHASES[k]
            lines.append(f'    subgraph P{k + 1}["{title}"]')
            for i in ids:
                n = by_id[i]
                a, b = SHAPE[n[1]]
                lines.append(f"      {i}{a}{label(n)}{b}")
            lines.append("    end")
        lines.append("  end")
    for s, t, lab, _ in F:
        lines.append(f"  {s} -->|{lab}| {t}" if lab else f"  {s} --> {t}")
    for n in N:
        if n[6]:
            lines.append(f'  click {n[0]} href "{L[n[6][0]]}" _blank')
    lines += [
        "  classDef ev fill:#eef6ff,stroke:#1e5aa8;",
        "  classDef gw fill:#fff7e0,stroke:#b07a00;",
        "  classDef rel fill:#e8f7ee,stroke:#1f7a45;",
        "  class " + ",".join(n[0] for n in N if n[1] in ("start", "end")) + " ev;",
        "  class " + ",".join(n[0] for n in N if n[1] in ("xor", "and")) + " gw;",
        "  class T_ReleaseNote,T_Demo,T_Docs,T_Measure rel;",
        "  style DISC fill:#eef4fb,stroke:#1e5aa8,stroke-width:2px;",
        "  style LEARN fill:#eef4fb,stroke:#1e5aa8,stroke-width:2px;",
        "  style DELV fill:#fbeef0,stroke:#b23a48,stroke-width:2px;",
        "```",
    ]
    return "\n".join(lines)


def table():
    by_id = {n[0]: n for n in N}
    out = []
    for title, ids, track in PHASES:
        out.append(f"\n### {title} — {TRACK_FA[track]}\n")
        out.append("| گام | نقش | SLA | مستند |")
        out.append("|---|---|---|---|")
        for i in ids:
            n = by_id[i]
            if n[1] in ("and",) or (n[1] in ("start", "end") and not n[6]):
                continue
            docs = " · ".join(f"[{LINK_TITLES[k]}]({L[k]})" for k in n[6]) or "—"
            sla = SLA[n[7]] if n[7] else "—"
            out.append(f"| {label(n)} | {lane_name[n[3]]} | {sla} | {docs} |")
    return "\n".join(out)


def build():
    md = f"""# فلو درخواست محصول تا ریلیز

این فلو از همان مدلی ساخته شده که [فایل BPMN](request-to-release.bpmn) را می‌سازد. برای ویرایش، `model.py` را تغییر دهید و `python3 model.py && python3 gen_flow.py` را اجرا کنید.

- [تصویر کامل BPMN](request-to-release.png) · [نسخه SVG](request-to-release.svg)
- فایل `.bpmn` در [bpmn.io](https://demo.bpmn.io) یا Camunda Modeler باز می‌شود. لینک مستند هر گام در بخش Documentation همان گام ثبت شده است.

## ساختار Dual Track

تیم محصول و توسعه با ساختار **Dual Track** کار می‌کنند ([راهنمای ساختار و شیوه همکاری توسعه محصول]({L['collab']})):

| Track | مالک | از کجا تا کجا | خروجی |
|---|---|---|---|
| **Discovery** | تیم محصول | از ورود درخواست (Pro-Dev، Discovery، بتل) تا **Ready for Development** | مسئله اعتبارسنجی‌شده، اولویت، PRD، طرح Figma و تأیید CPO |
| **Delivery** | تیم توسعه | از **ورود به بورد تیم توسعه** (Refinement، Planning، اسپرینت، QA، استقرار) تا **Release Note**؛ به‌علاوه کارهای Unplanned از Pro-Task | قابلیت منتشرشده روی Production و اعلام‌شده در Release Notes |

- **مرز دو Track:** کارت Ready for Development و ورود به جلسه Refinement. هر گام قبل از ورود به بورد توسعه Discovery است.
- **Pro-Task:** کار Unplanned است: نیاز لحظه‌ای ذی‌نفع یا مشکل مشتری که باید همان لحظه حل شود. مستقیم وارد بورد تیم Delivery مربوط می‌شود و تیم Discovery فقط در جریان قرار می‌گیرد، بدون تمرکز روی پیشبردش.
- **بعد از Release Note:** سنجش اثر با معیار BRD/PRD و KR دوباره کار محصول است و نتیجه‌اش ورودی Discovery بعدی می‌شود.
- دو Track موازی جلو می‌روند: وقتی تیم توسعه اپیک‌های این فصل را Deliver می‌کند، محصول اپیک‌های فصل بعد را Discover می‌کند.

## قواعد این نسخه

- **اولویت‌بندی:** محصول با RICE و Kano اولویت می‌دهد ([شیت اولویت‌بندی]({L['prioritization']})). ترتیب نهایی ممکن است با تجربه مدیر محصول یا فشار ذی‌نفع ارشد تغییر کند.
- **SLA:** هر جا منابع چند عدد گفته‌اند، کمترین مقدار آمده است: در انتظار بررسی ۲ روز، شفاف‌سازی ۱۰ روز، پاسخ اولیه Triage ۷ روز کاری، آماده‌سازی PRD حداقل ۴ روز، تأیید PRD ۲ روز.
- **Pro-Task:** مسیر Unplanned، مستقیم به Delivery؛ بخش Dual Track را ببینید.
- **پس از ریلیز:** بعد از تست موفق Production، سه کار موازی انجام می‌شود: انتشار [Release Note در Confluence]({L['release_notes']})، دمو برای ذی‌نفعان در Sprint Review، و مستندسازی و آموزش. بعد اثر با معیار BRD/PRD و KR سنجیده می‌شود.

## فلوچارت

{mermaid()}

## گام‌ها و لینک مستندات
{table()}
"""
    (pathlib.Path(__file__).parent / "flow.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    build()
    print("ok")
