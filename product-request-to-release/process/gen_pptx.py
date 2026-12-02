"""همان ارائه gen_slides.py را به PPTX راست‌به‌چپ تبدیل می‌کند (برای آپلود و تبدیل به Google Slides).

اجرا:  python3 gen_pptx.py out.pptx
"""
import sys
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.oxml.ns import qn
import gen_slides as G

prs = Presentation()
prs.slide_width, prs.slide_height = Emu(9144000), Emu(5143500)
BLANK = prs.slide_layouts[6]


def col(h):
    return RGBColor.from_string(h.lstrip("#").upper())


def new_slide(bg=G.WHITE):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = col(bg)
    return s


def box(page, x, y, w, h, fill, shape="RECTANGLE", outline=None):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if shape == "ROUND_RECTANGLE" else MSO_SHAPE.RECTANGLE
    sh = page.shapes.add_shape(kind, Pt(x), Pt(y), Pt(w), Pt(h))
    if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = 0.12
    sh.fill.solid()
    sh.fill.fore_color.rgb = col(fill)
    if outline:
        sh.line.color.rgb = col(outline)
        sh.line.width = Pt(1)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    sh.text_frame.text = ""
    return sh


ALIGN = {"START": "r", "CENTER": "ctr", "END": "l"}
ANCHOR = {"TOP": MSO_ANCHOR.TOP, "MIDDLE": MSO_ANCHOR.MIDDLE, "BOTTOM": MSO_ANCHOR.BOTTOM}


def _fill_tf(tf, paras, align="START"):
    tf.word_wrap = True
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        pPr.set("rtl", "1")
        pPr.set("algn", ALIGN[align])
        p.line_spacing = 1.15
        p.space_after = Pt(3)
        for (t, size, color, bold, link) in para:
            r = p.add_run()
            r.text = t
            f = r.font
            f.size = Pt(size)
            f.bold = bool(bold)
            f.name = G.FONT
            f.color.rgb = col(color)
            rPr = r._r.get_or_add_rPr()
            rPr.set("lang", "fa-IR")
            for tag in ("a:ea", "a:cs"):
                el = rPr.find(qn(tag))
                if el is None:
                    el = rPr.makeelement(qn(tag), {})
                    rPr.append(el)
                el.set("typeface", G.FONT)
            if link:
                r.hyperlink.address = link
                f.underline = True
                f.color.rgb = col(color)


def text(page, x, y, w, h, paras, align="START", oid=None, anchor="TOP"):
    sh = oid if oid is not None else page.shapes.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h))
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = Pt(4)
    tf.margin_top = tf.margin_bottom = Pt(2)
    tf.vertical_anchor = ANCHOR[anchor]
    _fill_tf(tf, paras, align)
    return sh


def table(page, x, y, w, h, data, col_w):
    rows, cols = len(data), len(data[0])
    gt = page.shapes.add_table(rows, cols, Pt(x), Pt(y), Pt(w), Pt(h))
    tbl = gt.table
    for i, cw in enumerate(col_w):
        tbl.columns[i].width = Pt(cw)
    for r in range(rows):
        for c in range(cols):
            cell = tbl.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = col(G.NAVY if r == 0 else (G.BG if r % 2 == 0 else G.WHITE))
            cell.text_frame.text = ""
            cell.margin_left = cell.margin_right = Pt(6)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            _fill_tf(cell.text_frame, [[(data[r][c], 11.5 if r == 0 else 10.5, G.WHITE if r == 0 else G.INK, r == 0, None)]])


G.new_slide, G.box, G.text, G.table = new_slide, box, text, table

if __name__ == "__main__":
    G.build()
    prs.save(sys.argv[1])
    print("saved", len(prs.slides), "slides")
