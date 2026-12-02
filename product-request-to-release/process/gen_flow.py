"""flow.md را از model.py می‌سازد: فلوچارت Mermaid + جدول گام‌ها با لینک مستند."""
import pathlib
from model import N, F, L, LINK_TITLES, SLA, LANES

lane_name = {lid: name for lid, name, _ in LANES}
SHAPE = {
    "start": ('(["', '"])'), "end": ('(["', '"])'),
    "task": ('["', '"]'), "user": ('["', '"]'),
    "xor": ('{"', '"}'), "and": ('{"', '"}'),
}

PHASES = [
    ("۱. ورودی‌ها", ["S_Quarter", "T_Strategy", "T_OKR", "S_Insight", "S_DevNeed", "T_ProDev", "S_TaskNeed", "T_ProTask"]),
    ("۲. بررسی و Triage در Pro-Dev", ["T_Review", "T_Clarify", "T_Triage", "G_Decision", "T_Split", "T_Reject", "E_Rejected", "T_Future", "E_Future"]),
    ("۳. مسیر Pro-Task", ["G_TaskType", "T_TaskDo", "E_TaskDone"]),
    ("۴. رودمپ تا آمادگی توسعه", ["T_Backlog", "T_Problem", "G_Value", "T_Discard", "E_Discarded", "T_Concept", "T_UX", "T_StakeApprove", "T_CPO", "G_CPO", "T_Ready"]),
    ("۵. اسپرینت، تست و ریلیز", ["T_Refine", "T_Planning", "T_Develop", "T_CodeReview", "T_PDReview", "T_QA", "G_Bug", "T_Fix", "T_ReadyRel", "T_Deploy", "T_ProdTest", "G_ProdIssue", "T_ProdFix"]),
    ("۶. پس از ریلیز و OKR", ["G_Split", "T_ReleaseNote", "T_Demo", "T_Docs", "G_Join", "T_Measure", "E_Done"]),
]


def label(n):
    name = n[2] or ("موازی" if n[1] == "and" else "")
    return name.replace('"', "'")


def mermaid():
    by_id = {n[0]: n for n in N}
    lines = ["```mermaid", "flowchart TD"]
    for title, ids in PHASES:
        sid = "P" + str(PHASES.index((title, ids)) + 1)
        lines.append(f'  subgraph {sid}["{title}"]')
        for i in ids:
            n = by_id[i]
            a, b = SHAPE[n[1]]
            lines.append(f"    {i}{a}{label(n)}{b}")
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
        "```",
    ]
    return "\n".join(lines)


def table():
    by_id = {n[0]: n for n in N}
    out = []
    for title, ids in PHASES:
        out.append(f"\n### {title}\n")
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

## قواعد این نسخه

- **SLA:** هر جا منابع چند عدد گفته‌اند، کمترین مقدار آمده است: در انتظار بررسی ۲ روز، شفاف‌سازی ۱۰ روز، پاسخ اولیه Triage ۷ روز کاری، آماده‌سازی PRD حداقل ۴ روز، تأیید PRD ۲ روز.
- **Pro-Task:** کار کوچک یا پشتیبانی یا در خود Pro-Task تا Done انجام می‌شود، یا اگر توسعه لازم دارد مستقیم وارد Sprint Planning بورد اسکرام می‌شود.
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
