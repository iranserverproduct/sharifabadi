"""مدل فرایند «درخواست محصول تا ریلیز» — منبع واحد برای BPMN، فلو و ارائه.

اجرا:  python3 model.py   →  request-to-release.bpmn را بازتولید می‌کند.
"""
from xml.sax.saxutils import escape
import json
import pathlib

# ---------------------------------------------------------------- links
L = {
    "pro_task": "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=161",
    "pro_dev": "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=160",
    "brd": "https://doc.greenweb.ir/pages/viewpage.action?pageId=278661365",
    "pro_dev_guide": "https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900",
    "discovery": "https://docs.google.com/document/d/1HBMb3POmQnpb2oRwlSAHup-SbKQlu1lsu-ELrtejWNk/edit?usp=sharing",
    "strategy_sheet": "https://docs.google.com/spreadsheets/d/16SqbvyrkIKHTOpUNkk4y7AXzwf38-tkoV9zW1NnVR0U/edit?usp=sharing",
    "roadmap": "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=393",
    "roadmap_guide": "https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864",
    "collab": "https://doc.greenweb.ir/spaces/pro/pages/361038544/%D8%B3%D8%A7%D8%AE%D8%AA%D8%A7%D8%B1+%D9%88+%D8%B4%DB%8C%D9%88%D9%87+%D9%87%D9%85%DA%A9%D8%A7%D8%B1%DB%8C+%D8%AA%D9%88%D8%B3%D8%B9%D9%87+%D9%85%D8%AD%D8%B5%D9%88%D9%84",
    "scrum": "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355",
    "processes": "https://doc.greenweb.ir/spaces/pro/pages/331417838/Processes+Guidelines",
    "okr": "https://jira.greenweb.ir/plugins/servlet/oboard/main/workspaces/4/objectives/alignment/table?intervalIds=%5B105%5D&assigneeIds=%5B0%5D&groupIds=%5B22%5D&gradeTypes=%5B0%5D&OKRTypeIds=%5B0%5D&dueDates=null&startDates=null&lastGradeUpdateDates=null&lastComment=%5B0%2Cnull%5D&labelIds=%5B0%5D&stakeholderIds=%5B0%5D&sortOrder=%5B%5D&sortChildren=false&cff=%5B%5D&expandedItems=%5B%224699-0%22%2C%224700-0%22%2C%224701-0%22%5D",
    "release_notes": "https://doc.greenweb.ir/spaces/pro/pages/201920591/Release+Notes",
    "brd_1405": "https://doc.greenweb.ir/spaces/pro/pages/343146536/BRD-1405",
    "brd_prd_guide": "https://doc.greenweb.ir/spaces/pro/pages/269944673/%D8%AF%D8%B3%D8%AA%D9%88%D8%B1%D8%A7%D9%84%D8%B9%D9%85%D9%84+%D8%A7%DB%8C%D8%AC%D8%A7%D8%AF+%D9%88+%D9%85%D8%AF%DB%8C%D8%B1%DB%8C%D8%AA+%D8%A7%D8%B3%D9%86%D8%A7%D8%AF+PRD+%D9%88+BRD",
    "customer_insights": "https://doc.greenweb.ir/spaces/pro/pages/223150743/Customer+Insights",
    "release_note_guide": "https://doc.greenweb.ir/spaces/pro/pages/269942895/%D8%AF%D8%B3%D8%AA%D9%88%D8%B1%D8%A7%D9%84%D8%B9%D9%85%D9%84+%D8%AB%D8%A8%D8%AA+%D8%B1%DB%8C%D9%84%DB%8C%D8%B2+%D9%86%D9%88%D8%AA",
    "perf_reports": "https://doc.greenweb.ir/spaces/pro/pages/278661331/Performance+Reports",
    "prioritization": "https://docs.google.com/spreadsheets/d/16SqbvyrkIKHTOpUNkk4y7AXzwf38-tkoV9zW1NnVR0U/edit?gid=1747717596#gid=1747717596",
}

LINK_TITLES = {
    "pro_task": "بورد Pro-Task",
    "pro_dev": "بورد Pro-Dev",
    "brd": "تحلیل فرایند BRD",
    "pro_dev_guide": "راهنمای Pro-Dev",
    "discovery": "سند Product Discovery",
    "strategy_sheet": "شیت استراتژی سرور",
    "roadmap": "رودمپ Cloud",
    "roadmap_guide": "راهنمای رودمپ",
    "collab": "ساختار همکاری و Dual Track",
    "scrum": "بورد اسکرام Cloud",
    "processes": "Processes & Guidelines",
    "okr": "بورد OKR",
    "release_notes": "Release Notes",
    "brd_1405": "BRDهای ۱۴۰۵",
    "brd_prd_guide": "دستورالعمل BRD و PRD",
    "customer_insights": "Customer Insights و NPS",
    "release_note_guide": "دستورالعمل ثبت ریلیز نوت",
    "perf_reports": "Performance Reports",
    "prioritization": "شیت اولویت‌بندی RICE و Kano",
}

# SLA — کمترین مقدار ذکرشده در منابع
SLA = {
    "review": "حداکثر ۲ روز",
    "clarify": "حداکثر ۱۰ روز",
    "triage": "پاسخ اولیه حداکثر ۷ روز کاری",
    "prd": "حداقل ۴ روز (۴ تا ۶ روز بسته به حجم)",
    "prd_approve": "حداکثر ۲ روز",
}

# ---------------------------------------------------------------- lanes
# (id, name, rows)
LANES = [
    ("Lane_Strategy", "استراتژی، بتل، OKR و Discovery", 2),
    ("Lane_Stakeholder", "ذی‌نفع / درخواست‌دهنده", 2),
    ("Lane_PM", "مدیر محصول", 3),
    ("Lane_CPO", "CPO", 1),
    ("Lane_Dev", "تیم توسعه (Dev، Design، Tech Lead)", 2),
    ("Lane_QA", "QA", 1),
    ("Lane_Ops", "DevOps / انتشار", 1),
]

# ---------------------------------------------------------------- nodes
# kind: start | end | task | user | xor | and
# (id, kind, name, lane, row, col, links, sla_key)
N = [
    # --- strategy / top-down
    ("S_Quarter", "start", "شروع فصل", "Lane_Strategy", 0, 0, [], None),
    ("T_Strategy", "task", "استراتژی محصول و مأموریت بتل", "Lane_Strategy", 0, 1, ["discovery", "strategy_sheet"], None),
    ("T_OKR", "task", "تعیین OKR فصل", "Lane_Strategy", 0, 2, ["okr"], None),
    ("S_Insight", "start", "بینش Discovery، مشتری، NPS و رقبا", "Lane_Strategy", 1, 5, ["customer_insights", "discovery"], None),

    # --- stakeholder intake
    ("S_DevNeed", "start", "نیاز توسعه", "Lane_Stakeholder", 0, 0, [], None),
    ("T_ProDev", "user", "ثبت Product Request در Pro-Dev + پیوست BRD", "Lane_Stakeholder", 0, 1, ["pro_dev", "brd_1405", "brd_prd_guide", "brd"], None),
    ("S_TaskNeed", "start", "کار کوچک / پشتیبانی", "Lane_Stakeholder", 1, 0, [], None),
    ("T_ProTask", "user", "ثبت تسک در Pro-Task", "Lane_Stakeholder", 1, 1, ["pro_task"], None),

    # --- Pro-Dev triage (PM)
    ("T_Review", "user", "در انتظار بررسی: کنترل محصول، Assignee و Component — SLA ۲ روز", "Lane_PM", 0, 2, ["pro_dev_guide"], "review"),
    ("T_Clarify", "user", "شفاف‌سازی با ثبت‌کننده — SLA ۱۰ روز", "Lane_PM", 0, 3, ["pro_dev_guide", "brd_1405", "brd_prd_guide"], "clarify"),
    ("T_Triage", "user", "Triage و اولویت‌بندی با RICE، Kano، بتل و OKR — SLA ۷ روز کاری", "Lane_PM", 0, 4, ["prioritization", "discovery"], "triage"),
    ("G_Decision", "xor", "تصمیم Triage", "Lane_PM", 0, 5, [], None),
    ("T_Split", "user", "تقسیم درخواست", "Lane_PM", 1, 4, ["pro_dev_guide"], None),
    ("T_Reject", "user", "لغو و ثبت دلیل در کامنت", "Lane_PM", 1, 6, ["pro_dev_guide"], None),
    ("E_Rejected", "end", "رد شد", "Lane_PM", 1, 7, [], None),
    ("T_Future", "user", "انتقال به «توسعه در آینده»", "Lane_PM", 2, 5, ["pro_dev_guide"], None),
    ("E_Future", "end", "در صف آینده", "Lane_PM", 2, 6, [], None),

    # --- Pro-Task (PM)

    # --- roadmap (PM)
    ("T_Backlog", "user", "Product Backlog رودمپ: ثبت اپیک و اولویت", "Lane_PM", 0, 6, ["roadmap", "roadmap_guide", "prioritization"], None),
    ("T_Problem", "user", "Problem Discovery: اعتبارسنجی، KPI، بخش مسئله PRD", "Lane_PM", 0, 7, ["roadmap_guide", "brd_prd_guide", "discovery"], "prd"),
    ("G_Value", "xor", "ارزش توسعه دارد؟", "Lane_PM", 0, 8, [], None),
    ("T_Discard", "user", "Needs More Data / Discarded", "Lane_PM", 1, 8, ["roadmap_guide"], None),
    ("E_Discarded", "end", "بایگانی", "Lane_PM", 1, 9, [], None),
    ("T_Concept", "user", "Concept & Ideation: راهکار و وایرفریم", "Lane_PM", 0, 9, ["roadmap_guide"], None),
    ("T_UX", "user", "UX & Specification: Figma و تکمیل PRD — حداقل ۴ روز", "Lane_PM", 0, 10, ["roadmap_guide", "brd_prd_guide", "collab"], None),
    ("T_StakeApprove", "user", "تأیید PRD توسط ذی‌نفع — SLA ۲ روز", "Lane_Stakeholder", 0, 11, ["pro_dev_guide", "brd_prd_guide"], "prd_approve"),
    ("T_CPO", "user", "CPO Review & Approval", "Lane_CPO", 0, 12, ["roadmap_guide"], None),
    ("G_CPO", "xor", "تأیید CPO؟", "Lane_CPO", 0, 13, [], None),
    ("T_Ready", "user", "Ready for Development: INVEST، وابستگی، متریک", "Lane_PM", 0, 14, ["roadmap_guide"], None),

    # --- sprint (Dev)
    ("T_Refine", "user", "Refinement: شکستن اپیک به Story، معیار پذیرش، برآورد", "Lane_Dev", 0, 15, ["scrum", "collab"], None),
    ("T_Unplanned", "user", "کار Unplanned: ورود مستقیم به بورد تیم Delivery مربوط", "Lane_Dev", 1, 16, ["pro_task", "scrum"], None),
    ("T_Planning", "user", "Sprint Planning: ورود به Sprint Backlog و تعیین مالک", "Lane_Dev", 0, 16, ["scrum"], None),
    ("T_Develop", "user", "Dev in Progress", "Lane_Dev", 0, 17, ["scrum"], None),
    ("T_CodeReview", "user", "Code Review", "Lane_Dev", 0, 18, ["scrum", "processes"], None),
    ("T_PDReview", "user", "Product / Design Review", "Lane_PM", 0, 19, ["scrum"], None),
    ("T_QA", "user", "Ready for QA / QA in Progress — TestFLO", "Lane_QA", 0, 20, ["scrum", "processes"], None),
    ("G_Bug", "xor", "باگ دارد؟", "Lane_QA", 0, 21, [], None),
    ("T_Fix", "user", "Waiting For Fix: رفع باگ", "Lane_Dev", 1, 21, ["scrum"], None),
    ("T_ReadyRel", "user", "Ready To Release On Production", "Lane_Ops", 0, 22, ["scrum"], None),
    ("T_Deploy", "task", "استقرار روی Production با GitLab CI و ArgoCD", "Lane_Ops", 0, 23, ["processes"], None),
    ("T_ProdTest", "user", "Production Test in Progress", "Lane_QA", 0, 24, ["scrum"], None),
    ("G_ProdIssue", "xor", "مشکل در Production؟", "Lane_QA", 0, 25, [], None),
    ("T_ProdFix", "user", "We Have Issue on Production: رفع", "Lane_Dev", 1, 25, ["scrum"], None),

    # --- post release
    ("G_Split", "and", "", "Lane_PM", 1, 26, [], None),
    ("T_ReleaseNote", "user", "انتشار Release Note در Confluence", "Lane_PM", 0, 27, ["release_notes", "release_note_guide"], None),
    ("T_Demo", "user", "دمو برای ذی‌نفعان در Sprint Review", "Lane_PM", 1, 27, ["scrum"], None),
    ("T_Docs", "user", "مستندسازی، اطلاع‌رسانی و آموزش", "Lane_PM", 2, 27, ["processes", "pro_dev_guide"], None),
    ("G_Join", "and", "", "Lane_PM", 1, 28, [], None),
    ("T_Measure", "user", "سنجش اثر با معیار BRD/PRD و KR؛ بستن درخواست", "Lane_PM", 1, 29, ["perf_reports", "okr", "pro_dev"], None),
    ("E_Done", "end", "Done", "Lane_PM", 1, 30, [], None),
]

# ---------------------------------------------------------------- flows
# (src, tgt, label, route)  route: h | v | hv | top | bottom | vh
F = [
    ("S_Quarter", "T_Strategy", "", "h"),
    ("T_Strategy", "T_OKR", "", "h"),
    ("T_OKR", "T_Backlog", "اپیک‌های فصل", "hv"),
    ("S_Insight", "T_Backlog", "", "hv2"),

    ("S_DevNeed", "T_ProDev", "", "h"),
    ("T_ProDev", "T_Review", "", "h"),
    ("S_TaskNeed", "T_ProTask", "", "h"),
    ("T_ProTask", "T_Unplanned", "Unplanned", "v"),
    ("T_Unplanned", "T_Develop", "", "hv"),

    ("T_Review", "T_Clarify", "", "h"),
    ("T_Clarify", "T_Triage", "", "h"),
    ("T_Triage", "G_Decision", "", "h"),
    ("G_Decision", "T_Backlog", "پذیرش", "h"),
    ("G_Decision", "T_Clarify", "نیاز به شفاف‌سازی", "top"),
    ("G_Decision", "T_Split", "تقسیم", "branch"),
    ("T_Split", "T_Triage", "", "up"),
    ("G_Decision", "T_Reject", "رد", "branch"),
    ("T_Reject", "E_Rejected", "", "h"),
    ("G_Decision", "T_Future", "آینده", "v"),
    ("T_Future", "E_Future", "", "h"),

    ("T_Backlog", "T_Problem", "", "h"),
    ("T_Problem", "G_Value", "", "h"),
    ("G_Value", "T_Concept", "بله", "h"),
    ("G_Value", "T_Discard", "خیر", "down"),
    ("T_Discard", "E_Discarded", "", "h"),
    ("T_Concept", "T_UX", "", "h"),
    ("T_UX", "T_StakeApprove", "", "hv"),
    ("T_StakeApprove", "T_CPO", "", "hv"),
    ("T_CPO", "G_CPO", "", "h"),
    ("G_CPO", "T_Ready", "بله", "hv"),
    ("G_CPO", "T_Concept", "خیر", "cpo_back"),
    ("T_Ready", "T_Refine", "", "hv"),
    ("T_Refine", "T_Planning", "", "h"),
    ("T_Planning", "T_Develop", "", "h"),
    ("T_Develop", "T_CodeReview", "", "h"),
    ("T_CodeReview", "T_PDReview", "", "hv"),
    ("T_PDReview", "T_QA", "", "hv"),
    ("T_QA", "G_Bug", "", "h"),
    ("G_Bug", "T_Fix", "بله", "down"),
    ("T_Fix", "T_QA", "", "fix_back"),
    ("G_Bug", "T_ReadyRel", "خیر", "hv"),
    ("T_ReadyRel", "T_Deploy", "", "h"),
    ("T_Deploy", "T_ProdTest", "", "hv"),
    ("T_ProdTest", "G_ProdIssue", "", "h"),
    ("G_ProdIssue", "T_ProdFix", "بله", "down"),
    ("T_ProdFix", "T_Deploy", "", "prodfix_back"),
    ("G_ProdIssue", "G_Split", "خیر", "hv"),
    ("G_Split", "T_ReleaseNote", "", "vh"),
    ("G_Split", "T_Demo", "", "h"),
    ("G_Split", "T_Docs", "", "vh"),
    ("T_ReleaseNote", "G_Join", "", "hv"),
    ("T_Demo", "G_Join", "", "h"),
    ("T_Docs", "G_Join", "", "hv"),
    ("G_Join", "T_Measure", "", "h"),
    ("T_Measure", "E_Done", "", "h"),
]

# ---------------------------------------------------------------- dual track
# (id, name, first_col, last_col, track)
TRACKS = [
    ("Grp_Discovery", "DISCOVERY — محصول", 0, 14, "discovery"),
    ("Grp_Delivery", "DELIVERY — تیم توسعه", 15, 28, "delivery"),
    ("Grp_Learn", "DISCOVERY — سنجش اثر", 29, 30, "discovery"),
]
TRACK_FA = {"discovery": "Discovery (محصول)", "delivery": "Delivery (تیم توسعه)"}


def track_of(n):
    if n[0] in ("T_ProTask", "S_TaskNeed"):
        return "delivery"
    for _, _, c0, c1, t in TRACKS:
        if c0 <= n[5] <= c1:
            return t


ANNOTATIONS = [
    ("A_Priority", "اولویت با RICE و Kano؛ ترتیب نهایی ممکن است با تجربه مدیر محصول یا فشار ذی‌نفع ارشد تغییر کند", "T_Backlog"),
    ("A_Unplanned", "Pro-Task: نیاز لحظه‌ای ذی‌نفع یا مشکل مشتری؛ مستقیم به تیم Delivery. Discovery فقط مطلع می‌شود", "T_ProTask"),
    ("A_Feedback", "بازخورد دمو، داده استفاده و تیکت‌ها ← ورودی Product Backlog بعدی", "T_Measure"),
]

# ---------------------------------------------------------------- layout
COL_W, ROW_H = 180, 130
X0, Y0 = 160, 110
LANE_LABEL = 30
TASK_W, TASK_H = 130, 84
EV, GW = 36, 50


def lane_geometry():
    geo, y = {}, Y0
    for lid, _, rows in LANES:
        h = rows * ROW_H
        geo[lid] = (y, h)
        y += h
    return geo, y


def node_box(n, lane_geo):
    nid, kind, _, lane, row, col, *_ = n
    ly, _ = lane_geo[lane]
    cx = X0 + LANE_LABEL + 40 + col * COL_W + TASK_W / 2
    cy = ly + row * ROW_H + ROW_H / 2
    if kind in ("start", "end"):
        w = h = EV
    elif kind in ("xor", "and"):
        w = h = GW
    else:
        w, h = TASK_W, TASK_H
    return dict(x=cx - w / 2, y=cy - h / 2, w=w, h=h, cx=cx, cy=cy)


def route(a, b, mode, lane_geo, src_lane):
    R = lambda bx: (bx["x"] + bx["w"], bx["cy"])
    Lf = lambda bx: (bx["x"], bx["cy"])
    T = lambda bx, dx=0: (bx["cx"] + dx, bx["y"])
    B = lambda bx, dx=0: (bx["cx"] + dx, bx["y"] + bx["h"])
    below = b["cy"] > a["cy"]
    out_v = lambda: B(a) if below else T(a)          # leave a vertically toward b
    in_v = lambda dx=0: T(b, dx) if below else B(b, dx)  # enter b vertically
    if mode == "h":
        if abs(a["cy"] - b["cy"]) < 1:
            return [R(a), Lf(b)]
        mx = (a["x"] + a["w"] + b["x"]) / 2
        return [R(a), (mx, a["cy"]), (mx, b["cy"]), Lf(b)]
    if mode == "hv":
        e = in_v()
        return [R(a), (e[0], a["cy"]), e]
    if mode == "hv2":
        e = in_v(30)
        return [R(a), (e[0], a["cy"]), e]
    if mode == "vh":
        st = out_v()
        return [st, (st[0], b["cy"]), Lf(b) if b["cx"] > a["cx"] else R(b)]
    if mode in ("v", "down"):
        st = out_v()
        if abs(a["cx"] - b["cx"]) < 1:
            return [st, in_v()]
        return [st, (st[0], b["cy"]), R(b) if b["cx"] < a["cx"] else Lf(b)]
    if mode == "branch":  # shared bottom exit, then sideways into b
        st = B(a)
        return [st, (st[0], b["cy"]), R(b) if b["cx"] < a["cx"] else Lf(b)]
    if mode == "up":
        return [out_v(), in_v()]
    if mode == "top":
        ly, _ = lane_geo[src_lane]
        y = ly + 12
        return [T(a), (a["cx"], y), (b["cx"], y), T(b)]
    if mode == "cpo_back":
        ly, lh = lane_geo["Lane_CPO"]
        y = ly + lh - 10
        return [B(a), (a["cx"], y), (b["cx"] + 30, y), (b["cx"] + 30, b["y"] + b["h"])]
    if mode in ("fix_back", "prodfix_back"):
        e = in_v(30) if mode == "fix_back" else in_v(-30)
        return [Lf(a), (e[0], a["cy"]), e]
    if mode == "protask":
        ly, lh = lane_geo["Lane_Dev"]
        y = ly + lh - 18
        return [B(a), (a["cx"], y), (b["cx"], y), B(b)]
    raise ValueError(mode)


def docs_text(n):
    links, sla = n[6], n[7]
    parts = [f"Track: {TRACK_FA[track_of(n)]} — {L['collab']}"] if n[1] not in ("start", "end", "and") else []
    if sla:
        parts.append(f"SLA: {SLA[sla]}")
    for k in links:
        parts.append(f"{LINK_TITLES[k]}: {L[k]}")
    return "\n".join(parts)


def build():
    lane_geo, y_end = lane_geometry()
    boxes = {n[0]: node_box(n, lane_geo) for n in N}
    lane_of = {n[0]: n[3] for n in N}
    max_col = max(n[5] for n in N)
    pool_w = LANE_LABEL + 40 + (max_col + 1) * COL_W + 40
    pool_x = X0

    out, di = [], []
    incoming = {n[0]: [] for n in N}
    outgoing = {n[0]: [] for n in N}
    for i, (s, t, *_ ) in enumerate(F):
        fid = f"Flow_{i+1:02d}"
        outgoing[s].append(fid)
        incoming[t].append(fid)

    tag = {"start": "startEvent", "end": "endEvent", "task": "serviceTask", "user": "userTask",
           "xor": "exclusiveGateway", "and": "parallelGateway"}

    out.append('<?xml version="1.0" encoding="UTF-8"?>')
    out.append('<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
               'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" '
               'xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" '
               'xmlns:di="http://www.omg.org/spec/DD/20100524/DI" '
               'id="Defs_RequestToRelease" targetNamespace="https://iranserver.com/bpmn/product">')
    out.append('  <bpmn:category id="Cat_Track">')
    for gid, gname, *_ in TRACKS:
        out.append(f'    <bpmn:categoryValue id="CV_{gid}" value="{escape(gname)}" />')
    out.append('  </bpmn:category>')
    out.append('  <bpmn:collaboration id="Collab_1">')
    out.append('    <bpmn:participant id="Pool_Product" name="ایران‌سرور — مسیر درخواست محصول تا ریلیز" processRef="Process_RequestToRelease" />')
    for gid, *_ in TRACKS:
        out.append(f'    <bpmn:group id="{gid}" categoryValueRef="CV_{gid}" />')
    out.append('  </bpmn:collaboration>')
    out.append('  <bpmn:process id="Process_RequestToRelease" name="Product Request to Release" isExecutable="false">')
    out.append('    <bpmn:documentation>' + escape(
        "منبع: product-request-to-release/README.md و ویدیوی ۲ دسامبر ۲۰۲۶. SLAها کمترین مقدار ذکرشده در منابع‌اند. "
        f"راهنماها: {L['processes']}") + '</bpmn:documentation>')
    out.append('    <bpmn:laneSet id="LaneSet_1">')
    for lid, lname, _ in LANES:
        out.append(f'      <bpmn:lane id="{lid}" name="{escape(lname)}">')
        for n in N:
            if n[3] == lid:
                out.append(f'        <bpmn:flowNodeRef>{n[0]}</bpmn:flowNodeRef>')
        out.append('      </bpmn:lane>')
    out.append('    </bpmn:laneSet>')

    for n in N:
        nid, kind, name = n[0], n[1], n[2]
        attrs = f'id="{nid}"' + (f' name="{escape(name)}"' if name else "")
        out.append(f'    <bpmn:{tag[kind]} {attrs}>')
        d = docs_text(n)
        if d:
            out.append(f'      <bpmn:documentation>{escape(d)}</bpmn:documentation>')
        for f in incoming[nid]:
            out.append(f'      <bpmn:incoming>{f}</bpmn:incoming>')
        for f in outgoing[nid]:
            out.append(f'      <bpmn:outgoing>{f}</bpmn:outgoing>')
        out.append(f'    </bpmn:{tag[kind]}>')

    for i, (s, t, label, _) in enumerate(F):
        fid = f"Flow_{i+1:02d}"
        nm = f' name="{escape(label)}"' if label else ""
        out.append(f'    <bpmn:sequenceFlow id="{fid}"{nm} sourceRef="{s}" targetRef="{t}" />')

    for aid, text, ref in ANNOTATIONS:
        out.append(f'    <bpmn:textAnnotation id="{aid}"><bpmn:text>{escape(text)}</bpmn:text></bpmn:textAnnotation>')
        out.append(f'    <bpmn:association id="Assoc_{aid}" sourceRef="{ref}" targetRef="{aid}" />')
    out.append('  </bpmn:process>')

    # ---- DI
    di.append('  <bpmndi:BPMNDiagram id="Diagram_1">')
    di.append('    <bpmndi:BPMNPlane id="Plane_1" bpmnElement="Collab_1">')
    di.append(f'      <bpmndi:BPMNShape id="Pool_Product_di" bpmnElement="Pool_Product" isHorizontal="true">'
              f'<dc:Bounds x="{pool_x}" y="{Y0}" width="{pool_w}" height="{y_end - Y0}" /></bpmndi:BPMNShape>')
    for lid, _, _ in LANES:
        ly, lh = lane_geo[lid]
        di.append(f'      <bpmndi:BPMNShape id="{lid}_di" bpmnElement="{lid}" isHorizontal="true">'
                  f'<dc:Bounds x="{pool_x + LANE_LABEL}" y="{ly}" width="{pool_w - LANE_LABEL}" height="{lh}" /></bpmndi:BPMNShape>')
    for n in N:
        b = boxes[n[0]]
        extra = ' isMarkerVisible="true"' if n[1] == "xor" else ""
        lbl = ""
        if n[1] in ("start", "end", "xor", "and") and n[2]:
            lx, ly_ = b["cx"] - 55, b["y"] + b["h"] + 4
            if n[1] == "xor":
                lx, ly_ = b["cx"] - 55, b["y"] - 32
                if n[0] in ("G_Bug", "G_ProdIssue"):
                    ly_ = b["y"] + b["h"] + 4
                if n[0] == "G_Decision":
                    lx, ly_ = b["cx"] + 18, b["y"] + b["h"] - 2
            lbl = (f'<bpmndi:BPMNLabel><dc:Bounds x="{lx:.0f}" y="{ly_:.0f}" '
                   f'width="110" height="27" /></bpmndi:BPMNLabel>')
        di.append(f'      <bpmndi:BPMNShape id="{n[0]}_di" bpmnElement="{n[0]}"{extra}>'
                  f'<dc:Bounds x="{b["x"]:.0f}" y="{b["y"]:.0f}" width="{b["w"]}" height="{b["h"]}" />{lbl}</bpmndi:BPMNShape>')
    for i, (s, t, label, mode) in enumerate(F):
        fid = f"Flow_{i+1:02d}"
        pts = route(boxes[s], boxes[t], mode, lane_geo, lane_of[s])
        wps = "".join(f'<di:waypoint x="{x:.0f}" y="{y:.0f}" />' for x, y in pts)
        lbl = ""
        if label:
            seg = 1 if mode == "branch" else 0
            (x, y), (x2, y2) = pts[seg], pts[seg + 1]
            lx, ly_ = (x + x2) / 2, (y + y2) / 2
            if abs(x - x2) < 1:   # vertical
                bx_, by_ = lx + 6, (ly_ - 7 if mode != "v" else max(y, y2) - 30)
            else:
                bx_, by_ = lx - 30, ly_ - 18
            lbl = (f'<bpmndi:BPMNLabel><dc:Bounds x="{bx_:.0f}" y="{by_:.0f}" width="60" height="14" />'
                   f'</bpmndi:BPMNLabel>')
        di.append(f'      <bpmndi:BPMNEdge id="{fid}_di" bpmnElement="{fid}">{wps}{lbl}</bpmndi:BPMNEdge>')
    for aid, text, ref in ANNOTATIONS:
        b = boxes[ref]
        ax, ay = b["x"] - 20, b["y"] - 75 if ref != "T_Measure" else b["y"] + b["h"] + 150
        if ref == "T_Measure":
            ax, ay = b["x"] + 40, b["y"] + b["h"] + 70
        if ref == "T_ProTask":
            ax, ay = b["x"] + 190, b["y"] - 10
        if ref == "T_Backlog":
            ax, ay = b["x"] + 160, b["y"] - 100
        di.append(f'      <bpmndi:BPMNShape id="{aid}_di" bpmnElement="{aid}"><dc:Bounds x="{ax:.0f}" y="{ay:.0f}" width="{230 if ref in ('T_ProTask', 'T_Backlog') else 170}" height="50" /></bpmndi:BPMNShape>')
        di.append(f'      <bpmndi:BPMNEdge id="Assoc_{aid}_di" bpmnElement="Assoc_{aid}">'
                  + (f'<di:waypoint x="{b["x"] + b["w"]:.0f}" y="{b["cy"]:.0f}" /><di:waypoint x="{ax:.0f}" y="{ay + 25:.0f}" />'
                     if ref == "T_ProTask" else
                     f'<di:waypoint x="{b["x"] + b["w"]:.0f}" y="{b["y"] + 10:.0f}" /><di:waypoint x="{ax:.0f}" y="{ay + 40:.0f}" />'
                     if ref == "T_Backlog" else
                     f'<di:waypoint x="{b["cx"]:.0f}" y="{b["y"] + (b["h"] if ay > b["y"] else 0):.0f}" />'
                     f'<di:waypoint x="{ax + 40:.0f}" y="{ay + (0 if ay > b["y"] else 50):.0f}" />')
                  + '</bpmndi:BPMNEdge>')
    for gid, gname, c0, c1, _ in TRACKS:
        gx0 = X0 + LANE_LABEL + 40 + c0 * COL_W - 25
        gx1 = X0 + LANE_LABEL + 40 + c1 * COL_W + TASK_W + 25
        di.append(f'      <bpmndi:BPMNShape id="{gid}_di" bpmnElement="{gid}"><dc:Bounds x="{gx0}" y="{Y0 - 50}" width="{gx1 - gx0}" height="{y_end - Y0 + 60}" />'
                  f'<bpmndi:BPMNLabel><dc:Bounds x="{gx0 + 10}" y="{Y0 - 44}" width="{min(gx1 - gx0 - 20, 520)}" height="18" /></bpmndi:BPMNLabel></bpmndi:BPMNShape>')
    di.append('    </bpmndi:BPMNPlane>')
    di.append('  </bpmndi:BPMNDiagram>')

    xml = "\n".join(out + di + ["</bpmn:definitions>", ""])
    here = pathlib.Path(__file__).parent
    (here / "request-to-release.bpmn").write_text(xml, encoding="utf-8")
    return xml


if __name__ == "__main__":
    build()
    print("ok")
