"""درخواست‌های batchUpdate گوگل اسلاید را برای ارائه «درخواست تا ریلیز» می‌سازد.

خروجی: slides_batch_<n>.json در پوشه‌ای که به‌عنوان آرگومان داده شود.
"""
import json
import sys
import pathlib
from model import L, LINK_TITLES, SLA

REPO = "https://github.com/iranserverproduct/sharifabadi/blob/claude/keen-knuth-19ffp1/product-request-to-release/process/"
FONT = "Vazirmatn"


def rgb(h):
    h = h.lstrip("#")
    return {"red": int(h[0:2], 16) / 255, "green": int(h[2:4], 16) / 255, "blue": int(h[4:6], 16) / 255}


NAVY, INK, MUTED, BG, WHITE = "#1B2A4A", "#22303C", "#5B6B7A", "#F4F6F9", "#FFFFFF"
C = {1: "#1E5AA8", 2: "#6A4C93", 3: "#C77700", 4: "#0F7B6C", 5: "#B23A48", 6: "#1F7A45"}

R = []          # all requests
SLIDES = []     # slide ids in order
_n = [0]


def nid(p):
    _n[0] += 1
    return f"{p}{_n[0]:03d}"


def pt(v):
    return {"magnitude": v, "unit": "PT"}


def el(page, x, y, w, h):
    return {"pageObjectId": page, "size": {"width": pt(w), "height": pt(h)},
            "transform": {"scaleX": 1, "scaleY": 1, "translateX": x, "translateY": y, "unit": "PT"}}


def new_slide(bg=WHITE):
    sid = nid("s")
    R.append({"createSlide": {"objectId": sid, "slideLayoutReference": {"predefinedLayout": "BLANK"}}})
    R.append({"updatePageProperties": {"objectId": sid, "pageProperties": {"pageBackgroundFill": {"solidFill": {"color": {"rgbColor": rgb(bg)}}}}, "fields": "pageBackgroundFill"}})
    SLIDES.append(sid)
    return sid


def box(page, x, y, w, h, fill, shape="RECTANGLE", outline=None):
    oid = nid("b")
    R.append({"createShape": {"objectId": oid, "shapeType": shape, "elementProperties": el(page, x, y, w, h)}})
    props = {"shapeBackgroundFill": {"solidFill": {"color": {"rgbColor": rgb(fill)}}}}
    fields = ["shapeBackgroundFill"]
    if outline:
        props["outline"] = {"outlineFill": {"solidFill": {"color": {"rgbColor": rgb(outline)}}}, "weight": pt(1)}
    else:
        props["outline"] = {"propertyState": "NOT_RENDERED"}
    fields.append("outline")
    R.append({"updateShapeProperties": {"objectId": oid, "shapeProperties": props, "fields": ",".join(fields)}})
    return oid


def text(page, x, y, w, h, paras, align="START", oid=None, anchor="TOP"):
    """paras: list of paragraphs; paragraph = list of runs (text, size, color, bold, link)."""
    if oid is None:
        oid = nid("t")
        R.append({"createShape": {"objectId": oid, "shapeType": "TEXT_BOX", "elementProperties": el(page, x, y, w, h)}})
    full, runs = "", []
    for i, para in enumerate(paras):
        for (t, size, color, bold, link) in para:
            runs.append((len(full), len(full) + len(t), size, color, bold, link))
            full += t
        if i < len(paras) - 1:
            full += "\n"
    R.append({"insertText": {"objectId": oid, "text": full}})
    for s, e, size, color, bold, link in runs:
        if s == e:
            continue
        st = {"fontFamily": FONT, "fontSize": pt(size), "bold": bool(bold),
              "foregroundColor": {"opaqueColor": {"rgbColor": rgb(color)}}}
        f = "fontFamily,fontSize,bold,foregroundColor"
        if link:
            st["link"] = {"url": link}
            st["underline"] = True
            f += ",link,underline"
        R.append({"updateTextStyle": {"objectId": oid, "textRange": {"type": "FIXED_RANGE", "startIndex": s, "endIndex": e}, "style": st, "fields": f}})
    R.append({"updateParagraphStyle": {"objectId": oid, "textRange": {"type": "ALL"},
                                       "style": {"direction": "RIGHT_TO_LEFT", "alignment": align, "lineSpacing": 125, "spaceBelow": pt(3)},
                                       "fields": "direction,alignment,lineSpacing,spaceBelow"}})
    if anchor != "TOP":
        R.append({"updateShapeProperties": {"objectId": oid, "shapeProperties": {"contentAlignment": anchor}, "fields": "contentAlignment"}})
    return oid


def table(page, x, y, w, h, data, col_w):
    tid = nid("tb")
    nrows, ncols = len(data), len(data[0])
    R.append({"createTable": {"objectId": tid, "elementProperties": el(page, x, y, w, h), "rows": nrows, "columns": ncols}})
    for r, row in enumerate(data):
        for c, val in enumerate(row):
            loc = {"rowIndex": r, "columnIndex": c}
            R.append({"insertText": {"objectId": tid, "cellLocation": loc, "text": val}})
            R.append({"updateTextStyle": {"objectId": tid, "cellLocation": loc, "textRange": {"type": "ALL"},
                                          "style": {"fontFamily": FONT, "fontSize": pt(10.5 if r else 11.5), "bold": r == 0,
                                                    "foregroundColor": {"opaqueColor": {"rgbColor": rgb(WHITE if r == 0 else INK)}}},
                                          "fields": "fontFamily,fontSize,bold,foregroundColor"}})
            R.append({"updateParagraphStyle": {"objectId": tid, "cellLocation": loc, "textRange": {"type": "ALL"},
                                               "style": {"direction": "RIGHT_TO_LEFT", "alignment": "START"}, "fields": "direction,alignment"}})
    R.append({"updateTableCellProperties": {"objectId": tid, "tableRange": {"location": {"rowIndex": 0, "columnIndex": 0}, "rowSpan": 1, "columnSpan": ncols},
                                            "tableCellProperties": {"tableCellBackgroundFill": {"solidFill": {"color": {"rgbColor": rgb(NAVY)}}}}, "fields": "tableCellBackgroundFill"}})
    for i, cw in enumerate(col_w):
        R.append({"updateTableColumnProperties": {"objectId": tid, "columnIndices": [i], "tableColumnProperties": {"columnWidth": pt(cw)}, "fields": "columnWidth"}})


def P(t, size=13, color=INK, bold=False, link=None):
    return [(t, size, color, bold, link)]


def bullets(items, size=13, color=INK):
    return [[("• " + it, size, color, False, None)] for it in items]


def links_para(keys, size=11, extra=None):
    runs = [("مستندات:  ", size, MUTED, True, None)]
    items = [(LINK_TITLES[k], L[k]) for k in keys] + (extra or [])
    for i, (title, url) in enumerate(items):
        if i:
            runs.append(("  ·  ", size, MUTED, False, None))
        runs.append((title, size, C[1], False, url))
    return [runs]


TRACK_TAG = {"discovery": ("DISCOVERY · محصول", "#1E5AA8"), "delivery": ("DELIVERY · تیم توسعه", "#B23A48")}
DEFAULT_TRACK = {1: "discovery", 2: "discovery", 3: "discovery", 4: "delivery", 5: "delivery", 6: "delivery"}


def header(page, num, title, sub=None, color=None, track=None):
    color = color or C[num]
    track = track or DEFAULT_TRACK.get(num)
    box(page, 0, 0, 720, 62, color)
    text(page, 180 if track else 20, 8, 450 if track else 610, 46, [P(title, 22, WHITE, True)], anchor="MIDDLE")
    if track:
        lab, tc = TRACK_TAG[track]
        b = box(page, 20, 18, 150, 26, WHITE, "ROUND_RECTANGLE")
        text(page, 20, 18, 150, 26, [P(lab, 10, tc, True, L["collab"])], align="CENTER", anchor="MIDDLE", oid=b)
    if num:
        box(page, 650, 13, 50, 36, WHITE, "ROUND_RECTANGLE")
    if num:
        text(page, 650, 13, 50, 36, [P(str(num).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")), 16, color, True)], align="CENTER", anchor="MIDDLE")
    if sub:
        text(page, 20, 68, 680, 24, [P(sub, 12, MUTED)])


def footer_links(page, keys, extra=None):
    box(page, 0, 368, 720, 37, BG)
    text(page, 20, 370, 680, 32, links_para(keys, extra=extra), anchor="MIDDLE")


def chips(page, labels, y, color, h=34, gap=14, x_right=700, x_left=20, size=10, links=None):
    """Draw status chips right-to-left between x_left and x_right."""
    n = len(labels)
    w = (x_right - x_left - gap * (n - 1)) / n
    for i, lab in enumerate(labels):
        x = x_right - (i + 1) * w - i * gap
        b = box(page, x, y, w, h, WHITE, "ROUND_RECTANGLE", outline=color)
        link = links[i] if links else None
        text(page, x, y, w, h, [P(lab, size, color, True, link)], align="CENTER", anchor="MIDDLE", oid=b)
        if i < n - 1:
            text(page, x - gap, y, gap, h, [P("←", 10, MUTED)], align="CENTER", anchor="MIDDLE")
    return w


def card(page, x, y, w, h, color, title, lines, link_keys=None, size=11):
    box(page, x, y, w, h, BG, "ROUND_RECTANGLE")
    box(page, x + w - 6, y + 10, 4, h - 20, color)
    paras = [P(title, 14, color, True)] + bullets(lines, size)
    if link_keys:
        runs = []
        for i, k in enumerate(link_keys):
            if i:
                runs.append(("  ·  ", 10, MUTED, False, None))
            runs.append((LINK_TITLES[k], 10, C[1], False, L[k]))
        paras.append(runs)
    text(page, x + 8, y + 6, w - 22, h - 12, paras)


# ======================================================================= slides
def s_title():
    s = new_slide(NAVY)
    box(s, 0, 300, 720, 6, C[4])
    text(s, 40, 90, 640, 70, [P("مسیر درخواست محصول تا ریلیز", 34, WHITE, True)])
    text(s, 40, 160, 640, 60, [P("از ثبت درخواست در Pro-Dev و Pro-Task تا Release Note، دمو و سنجش OKR", 16, "#C9D6EA")])
    text(s, 40, 225, 640, 40, [P("تیم محصول ایران‌سرور · آذر ۱۴۰۵", 13, "#9FB3D1")])
    text(s, 40, 320, 640, 60, [[("هر گام در این ارائه لینک مستند مربوط را دارد. فایل BPMN و فلو: ", 11, "#9FB3D1", False, None),
                                ("request-to-release.bpmn", 11, "#8FD3C7", False, REPO + "request-to-release.bpmn"),
                                ("  ·  ", 11, "#9FB3D1", False, None),
                                ("flow.md", 11, "#8FD3C7", False, REPO + "flow.md")]])


def s_overview():
    s = new_slide()
    header(s, 0, "نمای کلی: شش مرحله", "درخواست از دو جهت وارد می‌شود و در بک‌لاگ رودمپ هر تیم به هم می‌رسد", color=NAVY)
    phases = [
        (1, "ورودی‌ها", "Pro-Dev، Pro-Task، Discovery، بتل", "pro_dev", C[1]),
        (2, "بررسی و Triage", "شفاف‌سازی، BRD، RICE و Kano", "pro_dev_guide", C[2]),
        (3, "رودمپ تا آمادگی", "Discovery، PRD، Figma، CPO", "roadmap_guide", C[4]),
        (4, "Pro-Task: Unplanned", "مستقیم به تیم Delivery", "pro_task", C[3]),
        (5, "اسپرینت تا Production", "توسعه، بازبینی، QA، استقرار", "scrum", C[5]),
        (6, "پس از ریلیز", "Release Note، دمو، سنجش OKR", "release_notes", C[6]),
    ]
    w, gap, y = 102, 13.6, 110
    for i, (num, t, d, k, pc) in enumerate(phases):
        x = 700 - (i + 1) * w - i * gap
        box(s, x, y, w, 120, pc, "ROUND_RECTANGLE")
        text(s, x + 4, y + 8, w - 8, 108, [P(str(num).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")), 20, WHITE, True), P(t, 13, WHITE, True), P(d, 10, "#F1F1F1"), P("مستند ↗", 10, WHITE, False, L[k])], align="CENTER")
        if i < 5:
            text(s, x - gap, y + 45, gap, 30, [P("←", 12, MUTED)], align="CENTER", anchor="MIDDLE")
    # track bars under the phase boxes: phases 1-3 discovery, 4-6 delivery (measure returns to discovery)
    x_disc = 700 - 3 * w - 2 * gap
    b1 = box(s, x_disc, 236, 700 - x_disc, 20, "#E3ECF8", "ROUND_RECTANGLE")
    text(s, x_disc, 236, 700 - x_disc, 20, [P("DISCOVERY — محصول: ورودی تا Ready for Development", 10, C[1], True, L["collab"])], align="CENTER", anchor="MIDDLE", oid=b1)
    b2 = box(s, 20, 236, x_disc - 20 - gap, 20, "#F8E3E6", "ROUND_RECTANGLE")
    text(s, 20, 236, x_disc - 20 - gap, 20, [P("DELIVERY — تیم توسعه", 10, C[5], True, L["collab"])], align="CENTER", anchor="MIDDLE", oid=b2)
    card(s, 370, 266, 330, 95, C[1], "بالا به پایین", ["Company Strategy ← Product Strategy", "بتل‌ها ← OKR فصل ← اپیک‌های رودمپ"], ["discovery", "okr"])
    card(s, 20, 266, 330, 95, C[3], "پایین به بالا", ["درخواست ذی‌نفع داخلی در Pro-Dev و Pro-Task", "نیاز مشتری، NPS، تحلیل رقبا و Discovery"], ["pro_dev", "pro_task", "customer_insights"])


def s_dualtrack():
    s = new_slide()
    header(s, 0, "ساختار Dual Track: Discovery و Delivery", "محصول Discovery را پیش می‌برد و تیم توسعه Delivery را؛ مرز دو Track ورود به بورد توسعه است", color=NAVY)
    card(s, 365, 98, 335, 185, C[1], "Discovery — تیم محصول", [
        "از ورود درخواست: Pro-Dev، Discovery و بتل",
        "Triage، اولویت‌بندی، Problem Discovery، Concept و UX",
        "PRD، طرح Figma، تأیید ذی‌نفع و CPO",
        "پایان: Ready for Development",
        "بعد از ریلیز: سنجش اثر با BRD/PRD و KR"], ["collab", "roadmap_guide"], size=12)
    card(s, 20, 98, 335, 185, C[5], "Delivery — تیم توسعه", [
        "شروع: ورود به بورد تیم توسعه؛ به‌علاوه کارهای Unplanned از Pro-Task",
        "Refinement، برآورد، Sprint Planning و Daily",
        "توسعه، Code Review، Product Review و QA",
        "استقرار و Production Test",
        "پایان: Release Note در Confluence و دمو"], ["collab", "scrum", "release_notes"], size=12)
    box(s, 20, 292, 680, 66, BG, "ROUND_RECTANGLE")
    text(s, 30, 296, 660, 58, [P("دو Track موازی جلو می‌روند: وقتی تیم توسعه اپیک‌های این فصل را Deliver می‌کند، محصول اپیک‌های فصل بعد را Discover می‌کند. "
                               "کارهای Pro-Task، Unplanned هستند و مستقیم به تیم Delivery مربوط می‌روند؛ Discovery فقط در جریان قرار می‌گیرد.", 12, INK)], anchor="MIDDLE")
    footer_links(s, ["collab", "roadmap_guide", "scrum", "release_notes"])


def s_inputs():
    s = new_slide()
    header(s, 1, "ورودی‌ها: درخواست از کجا می‌آید؟")
    card(s, 365, 75, 335, 140, C[1], "Pro-Dev: درخواست رسمی توسعه", ["ذی‌نفع داخلی Product Request ثبت می‌کند و BRD پیوست می‌شود", "BRD: مسئله، چرایی الان، کاربر هدف، اثر، محدودیت، معیار موفقیت"], ["pro_dev", "brd_1405", "brd_prd_guide"])
    card(s, 20, 75, 335, 140, C[3], "Pro-Task: کار Unplanned", ["نیاز لحظه‌ای ذی‌نفع یا مشکل مشتری که باید همان لحظه حل شود", "مستقیم به تیم Delivery مربوط؛ Discovery فقط مطلع می‌شود"], ["pro_task"])
    card(s, 365, 225, 335, 135, C[4], "Discovery، مشتری و رقبا", ["نیاز کشف‌شده از گفت‌وگو با مشتری و نتایج NPS", "تحلیل رقبا و فرضیه‌های محصول؛ مستقیم وارد Product Backlog"], ["customer_insights", "discovery", "strategy_sheet"])
    card(s, 20, 225, 335, 135, C[2], "بتل و استراتژی سازمان", ["استراتژی کلان به مأموریت‌ها شکسته می‌شود؛ هر محصول سهمی دارد", "نماینده فروش، مارکتینگ و محصول با یک Battle Owner"], ["discovery", "okr"])
    footer_links(s, ["pro_dev", "brd_1405", "brd_prd_guide", "customer_insights", "discovery"])


def s_prodev():
    s = new_slide()
    header(s, 2, "Pro-Dev: بررسی، شفاف‌سازی و BRD", "ستون‌های بورد Pro-Dev — مجموعه وضعیت‌های ممکن، نه یک مسیر خطی اجباری")
    chips(s, ["در انتظار بررسی", "شفاف‌سازی", "آماده‌سازی BRD", "تقسیم درخواست", "توسعه در آینده", "بک‌لاگ محصول", "آماده‌سازی PRD", "تأیید ذی‌نفع"], 100, C[2], size=9,
          links=[L["pro_dev_guide"]] * 8)
    text(s, 20, 150, 680, 210, bullets([
        f"در انتظار بررسی — SLA {SLA['review']}: مدیر محصول، محصول مرتبط، Assignee و Component را کنترل و اصلاح می‌کند",
        f"شفاف‌سازی — SLA {SLA['clarify']}: هماهنگی با ثبت‌کننده تا مسئله و BRD روشن شود",
        f"آماده‌سازی PRD — {SLA['prd']}؛ تأیید PRD توسط ذی‌نفع — SLA {SLA['prd_approve']}",
        "در صورت لغو، دلیل در کامنت درخواست ثبت می‌شود",
        "درخواست پذیرفته‌شده به بک‌لاگ رودمپ تیم مربوط می‌رسد",
        "SLAها کمترین مقدار ذکرشده در منابع‌اند",
    ], 13))
    footer_links(s, ["pro_dev", "pro_dev_guide", "brd_1405", "brd_prd_guide", "brd"])


def s_triage():
    s = new_slide()
    header(s, 2, "Triage و اولویت‌بندی", f"پاسخ اولیه: {SLA['triage']}")
    card(s, 365, 100, 335, 255, C[2], "پنج تصمیم ممکن", [
        "برگشت برای شفاف‌سازی", "تقسیم به بخش‌های کوچک‌تر", "نگه‌داشتن در «توسعه در آینده»",
        "پذیرش و انتقال به Product Backlog", "رد همراه با دلیل در کامنت"], ["pro_dev_guide"], size=12)
    card(s, 20, 100, 335, 255, C[4], "معیارهای اولویت", [
        "هم‌راستایی با استراتژی، بتل و OKR", "امتیاز RICE: Reach، Impact، Confidence، Effort",
        "دسته Kano: Must-be، Performance، Excitement", "ارزش و فوریت کسب‌وکاری، پیچیدگی و ریسک",
        "ترتیب نهایی ممکن است با تجربه مدیر محصول یا فشار ذی‌نفع ارشد تغییر کند"], ["prioritization", "discovery"], size=12)
    footer_links(s, ["prioritization", "discovery", "pro_dev_guide"])


def s_protask():
    s = new_slide()
    header(s, 4, "Pro-Task: کارهای Unplanned", "نیاز لحظه‌ای ذی‌نفع یا مشکل مشتری که باید همان لحظه حل شود", color=C[3])
    chips(s, ["ثبت در Pro-Task", "ورود مستقیم به بورد Delivery", "توسعه، QA و استقرار", "Done"], 100, C[3], links=[L["pro_task"], L["scrum"], L["scrum"], L["scrum"]], size=10)
    card(s, 365, 155, 335, 200, C[3], "Delivery — مسئول پیشبرد", ["تیم Delivery مربوط کار را مستقیم و خارج از برنامه اسپرینت انجام می‌دهد", "از Triage، رودمپ و تأیید CPO عبور نمی‌کند", "کنار کارهای برنامه‌ریزی‌شده ظرفیت تیم را مصرف می‌کند"], ["pro_task", "scrum"], size=12)
    card(s, 20, 155, 335, 200, C[1], "Discovery — فقط در جریان", ["تیم محصول از این موارد مطلع می‌شود", "تمرکزی روی پیشبرد آن‌ها ندارد", "الگوی تکراری Unplannedها می‌تواند ورودی Discovery بعدی شود"], ["collab"], size=12)
    footer_links(s, ["pro_task", "scrum"])


def s_roadmap():
    s = new_slide()
    header(s, 3, "رودمپ: از ایده تا Ready for Development", "بورد کانبان رودمپ هر تیم؛ ترتیب کارت‌ها از بالا به پایین یعنی اولویت", color=C[4])
    chips(s, ["Product Backlog", "Problem Discovery", "Concept & Ideation", "UX & Specification", "CPO Review", "Ready for Dev"], 100, C[4], size=9,
          links=[L["roadmap_guide"]] * 6)
    text(s, 20, 145, 680, 170, bullets([
        "Product Backlog: ثبت فرصت یا مسئله به شکل اپیک و تصمیم درباره ارزش بررسی",
        "Problem Discovery: اعتبارسنجی نیاز، برآورد ارزش، KPI و بخش مسئله در PRD",
        "Concept & Ideation: مقایسه راه‌حل‌ها، انتخاب جهت، بخش راهکار و وایرفریم",
        "UX & Specification: جریان کاربر، حالت‌های استثنا، Figma و مستند فنی در PRD",
        "Needs More Data / Discarded: توقف یا بایگانی فرصتی که ارزش توسعه ندارد",
        "افق زمانی Now / Next / Later: Now همان کارهای فصل جاری و وابسته به OKR است",
    ], 12))
    footer_links(s, ["roadmap", "roadmap_guide", "prioritization", "brd_prd_guide", "collab"])


def s_ready():
    s = new_slide()
    header(s, 3, "CPO Review و شرایط Ready for Development", color=C[4])
    card(s, 365, 75, 335, 280, C[4], "شرایط خروج به توسعه", [
        "تأیید CPO", "آیتم‌های بک‌لاگ طبق INVEST", "لینک‌شدن طرح‌ها و وضعیت‌ها",
        "آماده‌بودن متریک‌ها و ابزار رصد", "لیست‌شدن وابستگی‌ها", "بازبینی Tech Lead در صورت نیاز",
        "آماده ورود به Sprint Planning یا کانبان توسعه"], ["roadmap_guide"], size=12)
    card(s, 20, 75, 335, 280, NAVY, "نقش‌ها", [
        "مدیر محصول: مالک مسئله، رودمپ و پیگیری نتیجه برای ذی‌نفع",
        "طراحی و توسعه: تعریف راهکار و امکان‌سنجی",
        "مدیر Delivery: ظرفیت و تعهد تحویل",
        "Tech Lead: تصمیم فنی، معماری و استانداردها",
        "CPO: بازبینی و تأیید موارد استراتژیک"], ["collab"], size=12)
    footer_links(s, ["roadmap_guide", "collab"])


def s_sprint():
    s = new_slide()
    header(s, 5, "ورود به اسپرینت", "اپیک به Story شکسته می‌شود و ممکن است در چند اسپرینت اجرا شود — مثال: GPU Product")
    chips(s, ["Refinement", "برآورد", "Sprint Planning", "Daily", "Demo"], 100, C[5], links=[L["scrum"]] * 5, size=11)
    text(s, 20, 150, 680, 200, bullets([
        "Refinement: محصول و توسعه دامنه، وابستگی‌ها و معیار پذیرش را روی Jira روشن می‌کنند؛ QA از منظر تست مرور می‌کند",
        "برآورد پیش از Planning؛ در Planning آیتم با توجه به ظرفیت وارد اسپرینت می‌شود و مالک می‌گیرد",
        "ورودی‌های بورد توسعه: Storyهای اپیک‌های Ready for Development (برنامه‌ریزی‌شده) و کارهای Unplanned از Pro-Task (ورود مستقیم)",
        "تیم‌های کانبانی کارهای شکسته‌شده را در بورد کانبان اجرا پیگیری می‌کنند",
        "بازخورد دمو می‌تواند به بک‌لاگ بعدی برگردد",
    ], 13))
    footer_links(s, ["scrum", "collab", "pro_task"])


def s_dev():
    s = new_slide()
    header(s, 5, "توسعه، بازبینی، تست و استقرار", "ستون‌های بورد اسکرام")
    chips(s, ["Committed", "Dev in Progress", "Code Review", "Product Review", "Ready for QA", "QA in Progress"], 95, C[5], size=9, links=[L["scrum"]] * 6)
    chips(s, ["Waiting For Fix", "Ready To Release", "Production Test", "Done", "Issue on Production"], 145, C[5], size=9, links=[L["scrum"]] * 5)
    text(s, 20, 195, 680, 165, bullets([
        "QA سناریو، تست‌کیس و نتیجه را در TestFLO ثبت می‌کند؛ باگ تأییدشده به Waiting For Fix برمی‌گردد",
        "پس از تأیید QA: Ready To Release On Production و استقرار با GitLab CI و ArgoCD",
        "Production Test in Progress: آزمون پس از استقرار",
        "We Have Issue on Production وضعیت مشکل در محیط عملیاتی را از Done جدا می‌کند",
        "پایش فنی نرخ خطا و عملکرد با Grafana و Prometheus",
    ], 13))
    footer_links(s, ["scrum", "processes"])


def s_after():
    s = new_slide()
    header(s, 6, "پس از ریلیز: اعلام، دمو و بستن درخواست", "بعد از تست موفق Production، سه کار به‌صورت موازی انجام می‌شود")
    card(s, 476, 100, 224, 175, C[6], "Release Note", ["ثبت تغییرات نسخه در صفحه Release Notes در Confluence", "اعلام رسمی جدا از جلسه دمو؛ طبق دستورالعمل ثبت"], ["release_notes", "release_note_guide"], size=12)
    card(s, 248, 100, 220, 175, C[6], "دمو برای ذی‌نفعان", ["نمایش قابلیت در Sprint Review", "جمع‌آوری بازخورد برای بک‌لاگ بعدی"], ["scrum"], size=12)
    card(s, 20, 100, 220, 175, C[6], "مستندسازی و آموزش", ["صحت‌سنجی در Production", "اطلاع‌رسانی، آموزش لازم و ثبت داده اولیه"], ["pro_dev_guide", "processes"], size=12)
    box(s, 20, 290, 680, 66, BG, "ROUND_RECTANGLE")
    text(s, 30, 294, 660, 58, [P("سپس: محصول اثر قابلیت را با معیار BRD یا PRD و KR مربوط می‌سنجد، در Performance Reports فصلی ثبت می‌کند و درخواست Pro-Dev را به Done می‌برد. داده استفاده و بازخورد تیکت‌ها ورودی اصلاحات بعدی‌اند.", 12, INK)], anchor="MIDDLE")
    footer_links(s, ["release_notes", "release_note_guide", "scrum", "perf_reports", "okr"])


def s_okr():
    s = new_slide()
    header(s, 6, "OKR: جهت‌دهی و سنجش اثر", track="discovery")
    card(s, 365, 75, 335, 200, C[1], "اول فصل: جهت‌دهی", ["Company Strategy ← Product Strategy ← بتل", "هر محصول سهم خود را برمی‌دارد و به Objective و KR تبدیل می‌کند", "اپیک‌های Now رودمپ برای رسیدن به همین KRها چیده می‌شوند"], ["okr", "strategy_sheet"], size=12)
    card(s, 20, 75, 335, 200, C[6], "بعد از ریلیز: سنجش", ["KR خروجی: تحویل قابلیت ثبت می‌شود", "KR نتیجه: تغییر شاخص سنجیده می‌شود", "تحویل کار لزوماً به معنای رسیدن به هدف نیست", "گزارش فصلی در Performance Reports"], ["okr", "perf_reports"], size=12)
    box(s, 20, 290, 680, 66, BG, "ROUND_RECTANGLE")
    text(s, 30, 294, 660, 58, [P("نمونه Cloud در Q3 1405: KR خروجی «پیاده‌سازی فرایند GPU ساعتی و ماهانه» و KR نتیجه «کاهش ۴۰ درصدی تیکت‌های مرتبط»", 12, INK)], anchor="MIDDLE")
    footer_links(s, ["okr", "perf_reports", "strategy_sheet", "discovery"])


def table_slide(num, title, sub, header_row, rows, keys, col_w):
    s = new_slide()
    header(s, num, title, sub, color=NAVY if num == 0 else None)
    table(s, 20, 98, 680, 260, [list(header_row)] + [list(r) for r in rows], col_w)
    footer_links(s, keys)


def s_handoff():
    # RTL reading: first column is rightmost visually only if table is mirrored; keep the key column last (right side)
    rows = [
        ("شماره Product Request، شرح مسئله، کاربر هدف، دلیل فوریت، BRD و معیار موفقیت", "ذی‌نفع ← محصول"),
        ("تصمیم بررسی، شواهد ارزش و اولویت، اپیک مرتبط، فصل پیشنهادی و ارتباط با KR", "محصول ← رودمپ"),
        ("دامنه توافق‌شده، PRD و طرح، Storyها یا تسک‌ها، معیار پذیرش، وابستگی، برآورد و مالک", "رودمپ ← اسپرینت"),
        ("نتیجه بازبینی، تست‌کیس و نتیجه تست، باگ‌های نیازمند اصلاح، آمادگی برای Production", "توسعه ← QA و انتشار"),
        ("نتیجه تست Production، Release Note، مستندات و آموزش، داده اولیه معیار موفقیت، وضعیت نهایی", "انتشار ← محصول و ذی‌نفع"),
    ]
    table_slide(0, "Handoff: چه چیزی باید قابل ردیابی باشد؟", "اطلاعات و مدرک لازم در هر تحویل بین تیم‌ها",
                ("اطلاعات و مدرک", "تحویل"), [list(r) for r in rows], ["pro_dev_guide", "roadmap_guide", "release_notes"], [520, 160])


def s_sla():
    rows = [
        ("در انتظار بررسی", SLA["review"], "جدول خلاصه راهنما ۴ روز گفته؛ کمترین مقدار انتخاب شد"),
        ("شفاف‌سازی", SLA["clarify"], "جدول خلاصه راهنما ۱۵ روز گفته؛ کمترین مقدار انتخاب شد"),
        ("پاسخ اولیه Triage", SLA["triage"], "سند Product Discovery"),
        ("آماده‌سازی PRD", SLA["prd"], "راهنمای Pro-Dev"),
        ("تأیید PRD پس از ارائه راهکار", SLA["prd_approve"], "راهنمای Pro-Dev"),
    ]
    table_slide(0, "خلاصه SLAها", "قاعده: هر جا منابع چند عدد گفته‌اند، کمترین مقدار ملاک است",
                ("توضیح و منبع", "SLA", "مرحله"), [[r[2], r[1], r[0]] for r in rows], ["pro_dev_guide", "discovery"], [330, 200, 150])


def s_resources():
    s = new_slide()
    header(s, 0, "همه لینک‌ها و فایل‌ها", color=NAVY)
    groups = [
        ("ورودی و Triage", ["pro_dev", "pro_task", "pro_dev_guide", "brd", "brd_1405", "brd_prd_guide", "customer_insights"]),
        ("استراتژی و رودمپ", ["discovery", "strategy_sheet", "prioritization", "roadmap", "roadmap_guide", "collab"]),
        ("اجرا، ریلیز و سنجش", ["scrum", "processes", "release_notes", "release_note_guide", "okr", "perf_reports"]),
    ]
    xs = [476, 248, 20]
    for (title, keys), x in zip(groups, xs):
        box(s, x, 80, 224, 215, BG, "ROUND_RECTANGLE")
        paras = [P(title, 14, NAVY, True)] + [[("• ", 12, INK, False, None), (LINK_TITLES[k], 12, C[1], False, L[k])] for k in keys]
        text(s, x + 8, 86, 208, 203, paras)
    text(s, 20, 310, 680, 50, [[("فایل‌های این فرایند در گیت‌هاب:  ", 12, MUTED, True, None),
                                ("BPMN", 12, C[1], False, REPO + "request-to-release.bpmn"), ("  ·  ", 12, MUTED, False, None),
                                ("تصویر BPMN", 12, C[1], False, REPO + "request-to-release.png"), ("  ·  ", 12, MUTED, False, None),
                                ("فلو و جدول گام‌ها", 12, C[1], False, REPO + "flow.md")]])


def build():
    for f in [s_title, s_overview, s_dualtrack, s_inputs, s_prodev, s_triage, s_roadmap, s_ready, s_protask,
              s_sprint, s_dev, s_after, s_okr, s_handoff, s_sla, s_resources]:
        f()
    return R


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    reqs = build()
    # split on slide boundaries into batches of ~3 slides
    batches, cur, count = [], [], 0
    for r in reqs:
        if "createSlide" in r and cur and count % 3 == 0:
            batches.append(cur)
            cur = []
        if "createSlide" in r:
            count += 1
        cur.append(r)
    batches.append(cur)
    for i, b in enumerate(batches):
        (out / f"slides_batch_{i}.json").write_text(json.dumps(b, ensure_ascii=False, separators=(",", ":")))
    print(len(reqs), "requests in", len(batches), "batches", [len(b) for b in batches])
