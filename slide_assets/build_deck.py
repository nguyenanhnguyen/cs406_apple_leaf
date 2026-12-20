# -*- coding: utf-8 -*-
"""Dựng slide cuối kỳ (18 slide chính + phụ lục) từ CS406.pptx (giữa kỳ).
Chạy: python build_deck.py <do_an_dir>
Cần: python-pptx, Pillow. Ảnh tiền xử lý tạo trước bằng make_pp_tiles.py."""
import copy, os, re, sys
from decimal import Decimal, ROUND_HALF_UP
from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree
from PIL import Image

ROOT = sys.argv[1]
SRC = os.path.join(ROOT, "CS406.pptx")
OUT = os.path.join(ROOT, "CS406_cuoi_ky.pptx")
REP = os.path.join(ROOT, "results", "report")
EX = os.path.join(ROOT, "results", "final", "examples")
PP = os.path.join(ROOT, "slide_assets", "pp")

# ---------------- bảng màu & font (lấy từ slide giữa kỳ) ----------------
DARK = "1E293B"; NAVY = "17476D"; BLUE = "2F88DF"; MID = "1E527F"
SUB = "597183"; BODY = "475569"; MUTED = "64748B"
CARD = "F1F7FE"; CARD_LN = "D6E6FA"; WHITE = "FFFFFF"
GREEN = "15803D"; GREEN_BG = "E8F5EC"; ORANGE = "C2410C"; ORANGE_BG = "FFF1E6"
GREY_BG = "F1F5F9"; TEAL = "14B8A6"
F_REG, F_MED, F_SEMI, F_BOLD = "Montserrat", "Montserrat Medium", "Montserrat Semi-Bold", "Montserrat Bold"
MATH = "Cambria Math"
LEFT, RIGHT = 68, 1372
CW = RIGHT - LEFT  # 1304


def rgb(h): return RGBColor.from_string(h)


WEIGHTED = (F_BOLD, F_SEMI, F_MED)
def set_font(r, name, size=None, color=None, bold=None):
    """Đặt font giống file Canva: latin/ea/cs/sym cùng một typeface, b=1 cho họ font có độ đậm."""
    f = r.font
    if size is not None: f.size = P(size)
    if color is not None: f.color.rgb = rgb(color)
    f.name = name
    f.bold = True if (bold or name in WEIGHTED) else None
    rPr = r._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs", "a:sym"):
        el = rPr.find(qn(tag))
        if el is None: el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", name)


prs = Presentation(SRC)
BLANK = [l for l in prs.slide_layouts if l.name == "Blank"][0]
old = list(prs.slides)

# ---------- phần trang trí lấy từ slide 12 giữa kỳ ----------
deco_band = deco_ring = None
for sh in old[11].shapes:
    if sh.shape_type == 6 and sh.left == 0 and sh.top == 0: deco_band = copy.deepcopy(sh._element)
    if sh.shape_type == 6 and sh.top < 0: deco_ring = copy.deepcopy(sh._element)
assert deco_band is not None and deco_ring is not None

_uid = [5000]


def _renumber(el):
    for c in el.iter(qn("p:cNvPr")):
        _uid[0] += 1; c.set("id", str(_uid[0]))
    return el


def add_deco(slide, ring=True):
    tree = slide.shapes._spTree
    if ring: tree.append(_renumber(copy.deepcopy(deco_ring)))
    tree.append(_renumber(copy.deepcopy(deco_band)))


# ---------------- helpers ----------------
def P(v): return Pt(v)


NBSP = "\u00a0"
def nb(t):
    """Không cho ngắt dòng giữa ký hiệu và số: '≈ 0,11', 'p = 0,28', '0,933 ± 0,003'."""
    for a in ("≈ ", "± ", "p = ", "p < ", "p ≤ ", "→ "):
        t = t.replace(a, a[:-1] + NBSP)
    return t.replace(" ±", NBSP + "±").replace("p" + NBSP, "p" + NBSP).replace("p =", "p" + NBSP + "=").replace("p <", "p" + NBSP + "<").replace("p ≤", "p" + NBSP + "≤")


def M(s, **o):
    """Chuỗi công thức -> các run Cambria Math; a_{k} là chỉ số dưới, a^{6} là chỉ số trên."""
    runs = []
    for tok in re.split(r"(_\{[^}]*\}|\^\{[^}]*\})", s):
        if not tok: continue
        if tok.startswith("_{"): runs.append((tok[2:-1], dict(o, font=MATH, base=-25000)))
        elif tok.startswith("^{"): runs.append((tok[2:-1], dict(o, font=MATH, base=30000)))
        else: runs.append((tok, dict(o, font=MATH)))
    return runs


def D(s, **o):
    """Câu chữ thường xen công thức đặt trong $...$ -> danh sách run."""
    runs = []
    for i, part in enumerate(s.split("$")):
        if not part: continue
        runs += M(part, **o) if i % 2 else [(part, dict(o))]
    return runs


def text(slide, x, y, w, h, paras, size=16, color=BODY, font=F_REG, align="l", anchor="t",
         spacing=None, wrap=True, line=None):
    """paras: str | list[para]; para: str | list[run] | {"runs": [...], "bullet": bool};
    run: str | (str, {size, font, color, bold, italic, base})"""
    tb = slide.shapes.add_textbox(P(x), P(y), P(w), P(h))
    tf = tb.text_frame; tf.word_wrap = wrap; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    if isinstance(paras, str): paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        popt = {}
        if isinstance(para, dict): popt = para; para = para["runs"]
        if isinstance(para, str): para = [para]
        if spacing and i < len(paras) - 1: p.space_after = P(spacing)
        if line: p.line_spacing = line
        if popt.get("bullet"):
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(Pt(18)))); pPr.set("indent", str(int(-Pt(18))))
            bc = etree.SubElement(pPr, qn("a:buClr")); sc = etree.SubElement(bc, qn("a:srgbClr")); sc.set("val", BLUE)
            bf = etree.SubElement(pPr, qn("a:buFont")); bf.set("typeface", "Arial")
            bu = etree.SubElement(pPr, qn("a:buChar")); bu.set("char", "•")
        for run in para:
            t, o = (run, {}) if isinstance(run, str) else run
            r = p.add_run(); r.text = nb(t) if o.get("font", font) != MATH else t
            r.font.italic = o.get("italic", False)
            set_font(r, o.get("font", font), o.get("size", size), o.get("color", color), o.get("bold"))
            if o.get("base"): r._r.get_or_add_rPr().set("baseline", str(o["base"]))
    return tb


def box(slide, x, y, w, h, fill=CARD, line=CARD_LN, radius=0.06, shape=MSO_SHAPE.ROUNDED_RECTANGLE, lw=1, dash=False):
    s = slide.shapes.add_shape(shape, P(x), P(y), P(w), P(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE: s.adjustments[0] = radius
    if fill: s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    else: s.fill.background()
    if line:
        s.line.color.rgb = rgb(line); s.line.width = P(lw)
        if dash: s.line.dash_style = 4
    else: s.line.fill.background()
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def badge(slide, x, y, d, label, fill=BLUE, color=WHITE, size=16):
    s = box(slide, x, y, d, d, fill=fill, line=None, shape=MSO_SHAPE.OVAL)
    tf = s.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE; tf.word_wrap = False
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = label; set_font(r, F_BOLD, size, color)
    return s


def arrow(slide, x, y, w=26, h=26, color=BLUE, shape=MSO_SHAPE.CHEVRON):
    s = slide.shapes.add_shape(shape, P(x), P(y), P(w), P(h))
    s.fill.solid(); s.fill.fore_color.rgb = rgb(color); s.line.fill.background(); s.shadow.inherit = False
    return s


def image(slide, path, x, y, w=None, h=None):
    iw, ih = Image.open(path).size
    if w and h:  # vừa khung, giữ tỉ lệ, căn giữa
        sc = min(w / iw, h / ih); ww, hh = iw * sc, ih * sc
        return slide.shapes.add_picture(path, P(x + (w - ww) / 2), P(y + (h - hh) / 2), P(ww), P(hh))
    if w: return slide.shapes.add_picture(path, P(x), P(y), P(w), P(w * ih / iw))
    return slide.shapes.add_picture(path, P(x), P(y), P(h * iw / ih), P(h))


def image_fill(slide, path, x, y, w, h, border=None):
    """Lấp đầy khung w×h, cắt bớt phần thừa ở giữa (giữ tỉ lệ ảnh)."""
    iw, ih = Image.open(path).size
    pic = slide.shapes.add_picture(path, P(x), P(y), P(w), P(h))
    r, t = iw / ih, w / h
    if r > t: c = (1 - t / r) / 2; pic.crop_left = pic.crop_right = c
    elif r < t: c = (1 - r / t) / 2; pic.crop_top = pic.crop_bottom = c
    if border:
        pic.line.color.rgb = rgb(border); pic.line.width = P(1)
    return pic


def placeholder(slide, x, y, w, h, msg, size=16):
    box(slide, x, y, w, h, fill=GREY_BG, line="94A3B8", radius=0.04, dash=True)
    text(slide, x + 24, y, w - 48, h, msg, size=size, color=MUTED, font=F_SEMI, align="c", anchor="m")


def table(slide, x, y, w, rows, col_w, row_h=34, size=14, head_fill=NAVY, zebra=True,
          bold_rows=(), color_cells=None, align=None, head_h=None, head_size=None):
    nr, nc = len(rows), len(rows[0])
    hh = head_h or row_h
    gs = slide.shapes.add_table(nr, nc, P(x), P(y), P(w), P(row_h * (nr - 1) + hh))
    tbl = gs.table
    sid = tbl._tbl.tblPr.find(qn("a:tableStyleId"))
    if sid is not None: sid.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # No Style, Table Grid
    tot = sum(col_w)
    for j, cw in enumerate(col_w): tbl.columns[j].width = P(w * cw / tot)
    for i in range(nr):
        tbl.rows[i].height = P(hh if i == 0 else row_h)
        for j in range(nc):
            c = tbl.cell(i, j); c.margin_left = c.margin_right = P(10); c.margin_top = c.margin_bottom = P(2)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            val = rows[i][j]
            fill = head_fill if i == 0 else (("F7FAFE" if i % 2 == 0 else WHITE) if zebra else WHITE)
            col = WHITE if i == 0 else DARK
            fnt = F_BOLD if (i == 0 or i in bold_rows) else F_REG
            if color_cells and (i, j) in color_cells:
                fill, col = color_cells[(i, j)]; fnt = F_BOLD
            c.fill.solid(); c.fill.fore_color.rgb = rgb(fill)
            tf = c.text_frame; tf.word_wrap = True
            p = tf.paragraphs[0]
            a = (align[j] if align and j < len(align) else ("l" if j == 0 else "c"))
            p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[a]
            r = p.add_run(); r.text = nb(str(val))
            set_font(r, fnt, head_size if (i == 0 and head_size) else size, col)
            tcPr = c._tc.get_or_add_tcPr()  # viền mảnh xám nhạt (lnL, lnR, lnT, lnB đứng đầu tcPr)
            for k, tag in enumerate(("a:lnL", "a:lnR", "a:lnT", "a:lnB")):
                ln = etree.Element(qn(tag)); tcPr.insert(k, ln); ln.set("w", str(int(Pt(0.75))))
                sf = etree.SubElement(ln, qn("a:solidFill")); cl = etree.SubElement(sf, qn("a:srgbClr")); cl.set("val", "D9E2EC")
    return gs


def style_chart(ch, legend=True, size=13):
    ch.font.name = F_REG; ch.font.size = P(size); ch.font.color.rgb = rgb(BODY)
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False
        ch.legend.font.size = P(size); ch.legend.font.name = F_REG
    va = ch.value_axis; va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = rgb("E2E8F0"); va.format.line.fill.background()
    va.tick_labels.font.size = P(size - 1); va.tick_labels.font.color.rgb = rgb(MUTED)
    ca = ch.category_axis; ca.format.line.color.rgb = rgb("CBD5E1")
    ca.tick_labels.font.size = P(size); ca.tick_labels.font.color.rgb = rgb(BODY)


def bar_chart(slide, x, y, w, h, cats, series, colors, vmin=None, vmax=None, fmt='0.00', legend=True,
              labels=True, size=13, gap=60, overlap=0, label_size=None):
    cd = CategoryChartData(); cd.categories = cats
    for name, vals in series: cd.add_series(name, vals)
    gf = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, P(x), P(y), P(w), P(h), cd)
    ch = gf.chart; style_chart(ch, legend, size); ch.has_title = False
    va = ch.value_axis
    if vmin is not None: va.minimum_scale = vmin
    if vmax is not None: va.maximum_scale = vmax
    va.tick_labels.number_format = fmt; va.tick_labels.number_format_is_linked = False
    plot = ch.plots[0]; plot.gap_width = gap; plot.overlap = overlap
    for s, col in zip(plot.series, colors):
        s.format.fill.solid(); s.format.fill.fore_color.rgb = rgb(col); s.format.line.fill.background()
    if labels:  # nhãn số viết tay với dấu phẩy thập phân; ẩn số trên trục tung (định dạng trục theo locale máy)
        va.tick_label_position = XL_TICK_LABEL_POSITION.NONE; va.has_major_gridlines = False
        nd = len(fmt.split(".")[1]) if "." in fmt else 0
        for s, (_, vals) in zip(plot.series, series):
            for k, v in enumerate(vals):
                dl = s.points[k].data_label
                dl.position = XL_LABEL_POSITION.OUTSIDE_END
                q = Decimal(str(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
                tf = dl.text_frame; tf.text = f"{q}".replace(".", ",")
                for r in tf.paragraphs[0].runs:
                    set_font(r, F_SEMI, label_size or size - 1, DARK)
    return gf


def new_slide(kicker, title, subtitle=None, ring=False):
    s = prs.slides.add_slide(BLANK)
    add_deco(s, ring)
    if kicker:
        text(s, LEFT, 40, 900, 22, kicker.upper(), size=15, color=BLUE, font=F_BOLD)
    text(s, LEFT, 66, 1150, 60, title, size=40, color=DARK, font=F_BOLD, anchor="m")
    if subtitle:
        text(s, LEFT, 130, 1150, 28, subtitle, size=19, color=SUB, font=F_REG)
    return s


def header(slide, x, y, w, label, color=BLUE, size=16):
    text(slide, x, y, w, 24, label, size=size, color=color, font=F_BOLD)


def page_no(slide, n):
    text(slide, 1300, 752, 72, 26, f"{n:02d}", size=18, color="4A5772", font=F_SEMI, align="r")


def bullets(items, **o):
    out = []
    for it in items:
        if isinstance(it, tuple):  # (phần đậm, phần thường)
            out.append({"runs": [(it[0], {"font": F_BOLD}), it[1]], "bullet": True})
        else:
            out.append({"runs": [it], "bullet": True})
    return out


# =====================================================================
# Dữ liệu kết quả (đã đối chiếu với results/report và results/final)
# =====================================================================
LBL = ["healthy", "scab", "frog_eye", "rust", "complex", "powdery"]
FULL = ["healthy", "scab", "frog_eye_leaf_spot", "rust", "complex", "powdery_mildew"]
F1 = {
    "A3": [0.6897, 0.6139, 0.5428, 0.7113, 0.5525, 0.7107],
    "R18": [0.9751, 0.9030, 0.8691, 0.9156, 0.7119, 0.9490],
    "EB3": [0.9855, 0.9192, 0.9034, 0.9415, 0.7450, 0.9683],
    "CNX": [0.9871, 0.9188, 0.8931, 0.9233, 0.7366, 0.9650],
    "PCNX": [0.9921, 0.9341, 0.9022, 0.9327, 0.7680, 0.9679],
    "PSWIN": [0.9904, 0.9341, 0.9052, 0.9331, 0.7672, 0.9667],
}
def f4(v): return f"{v:.4f}".replace(".", ",")

main = []      # slide chính (sau bìa), theo thứ tự trình bày
appendix = []  # phụ lục (sau slide Cảm ơn)

# =====================================================================
# NGƯỜI 1 · GIỚI THIỆU
# =====================================================================
# ---------- Bài toán ----------
s = new_slide("1. Giới thiệu", "Bài toán: phân loại đa nhãn bệnh lá táo",
              "Mỗi ảnh lá có thể mang một hoặc nhiều nhãn trong 6 nhãn")
y0, ch_ = 186, 340
wa, wb = 400, 400
xa = LEFT; xb = xa + wa + 48; xc = xb + wb + 48; wc = RIGHT - xc
for x, w in ((xa, wa), (xb, wb), (xc, wc)): box(s, x, y0, w, ch_)
arrow(s, xa + wa + 12, y0 + ch_ / 2 - 13, 24, 26); arrow(s, xb + wb + 12, y0 + ch_ / 2 - 13, 24, 26)
# đầu vào
header(s, xa + 24, y0 + 20, wa - 48, "ĐẦU VÀO")
image_fill(s, os.path.join(EX, "ae5535c9ca3c2af0.jpg"), xa + 24, y0 + 56, wa - 48, 208)
text(s, xa + 24, y0 + 278, wa - 48, 50,
     [["Ảnh RGB chụp ngoài vườn táo"], M("x ∈ ℝ^{H×W×3}", size=22)],
     size=15, color=DARK, font=F_MED, align="c")
# mô hình
header(s, xb + 24, y0 + 20, wb - 48, "MÔ HÌNH")
box(s, xb + 24, y0 + 56, wb - 48, 132, fill=WHITE, line=CARD_LN)
text(s, xb + 24, y0 + 56, wb - 48, 132,
     [M("p = σ(g_{θ}(x)) ∈ [0, 1]^{6}"), M("ŷ_{k} = 1[ p_{k} ≥ t_{k} ],  k = 1…6")],
     size=24, color=NAVY, align="c", anchor="m", spacing=10)
text(s, xb + 24, y0 + 206, wb - 48, 120,
     [{"runs": M("g_{θ}", color=DARK, size=21) + [": CNN, 6 đầu ra sigmoid độc lập"], "bullet": True},
      {"runs": M("t_{k}", color=DARK, size=21) + [": ngưỡng riêng từng nhãn, chọn trên validation"], "bullet": True}],
     size=15, color=DARK, spacing=12)
# đầu ra
text(s, xc + 24, y0 + 20, wc - 48, 26,
     [[("ĐẦU RA  ", {"font": F_BOLD, "color": BLUE})] + M("y ∈ {0, 1}^{6}", color=BLUE, size=20)], size=16)
yv = [0, 0, 1, 1, 0, 0]
for i, (lb, v) in enumerate(zip(FULL, yv)):
    yy = y0 + 58 + i * 38
    on = v == 1
    box(s, xc + 24, yy, wc - 48, 32, fill=NAVY if on else WHITE, line=None if on else CARD_LN, radius=0.3)
    text(s, xc + 44, yy, wc - 140, 32, lb, size=15, color=WHITE if on else BODY, font=F_SEMI if on else F_REG, anchor="m")
    text(s, xc + wc - 84, yy, 40, 32, str(v), size=17, color=WHITE if on else MUTED, font=F_BOLD, align="c", anchor="m")
text(s, xc + 24, y0 + 290, wc - 48, 40, [[("Nhãn thật của ảnh: ", {"font": F_SEMI}), "rust + frog_eye_leaf_spot"]],
     size=14, color=MID, align="c", anchor="m")
# mục tiêu
header(s, LEFT, 548, 600, "MỤC TIÊU ĐỒ ÁN", size=17)
goals = [("Xây dựng mô hình phân loại đa nhãn", "EfficientNet-B3, chọn ngưỡng, demo"),
         ("So sánh các phương pháp xử lý ảnh và học sâu", "Đặc trưng thủ công, tiền xử lý ảnh, CNN"),
         ("Đánh giá, phân tích lỗi và đề xuất cải thiện", "Nhãn yếu, ảnh đa nhãn, Grad-CAM")]
gw = (CW - 2 * 24) / 3
for i, (t, d) in enumerate(goals):
    x = LEFT + i * (gw + 24)
    box(s, x, 582, gw, 124)
    badge(s, x + 20, 582 + 20, 44, str(i + 1))
    text(s, x + 80, 582 + 18, gw - 100, 52, t, size=17, color=MID, font=F_BOLD)
    text(s, x + 80, 582 + 76, gw - 100, 40, d, size=14, color=BODY)
main.append(("problem", s))

# ---------- Dữ liệu và độ khó ----------
s = new_slide("1. Giới thiệu", "Bộ dữ liệu Plant Pathology 2021 – FGVC8",
              "18.632 ảnh train có nhãn · 6 nhãn · 12 tổ hợp nhãn · ảnh chụp ngoài vườn táo")
thumbs = [("fca3c5528ed14999.jpg", "healthy"), ("c9f5217c4562af34.jpg", "scab"),
          ("a4a2deec9d6961a1.jpg", "frog_eye_leaf_spot"), ("a8c47d7848ada91f.jpg", "rust"),
          ("801f78399a44e7af.jpg", "complex"), ("8f3a23ed1c27c097.jpg", "powdery_mildew")]
tw = (CW - 5 * 16) / 6
for i, (f, lb) in enumerate(thumbs):
    x = LEFT + i * (tw + 16)
    image_fill(s, os.path.join(EX, f), x, 186, tw, 128)
    text(s, x, 320, tw, 24, lb, size=14, color=MID, font=F_SEMI, align="c", anchor="m")
# phân bố nhãn (vẽ tay để định dạng số kiểu Việt Nam)
lw_ = 640; yb = 366; hb = 340
box(s, LEFT, yb, lw_, hb)
header(s, LEFT + 24, yb + 18, lw_ - 48, "SỐ ẢNH CÓ TỪNG NHÃN")
text(s, LEFT + 24, yb + 44, lw_ - 48, 20, "Một ảnh được tính vào mọi nhãn mà nó mang", size=13, color=MUTED)
counts = [("scab", 5712, "30,7%"), ("healthy", 4624, "24,8%"), ("frog_eye_leaf_spot", 4352, "23,4%"),
          ("complex", 2151, "11,5%"), ("rust", 2077, "11,1%"), ("powdery_mildew", 1271, "6,8%")]
for i, (lb, n, pc) in enumerate(counts):
    yy = yb + 82 + i * 40
    text(s, LEFT + 24, yy, 180, 28, lb, size=14, color=DARK, font=F_SEMI, anchor="m")
    box(s, LEFT + 210, yy + 8, 270, 12, fill="E2ECF8", line=None, radius=0.5)
    box(s, LEFT + 210, yy + 8, 270 * n / 5712, 12, fill=BLUE, line=None, radius=0.5)
    text(s, LEFT + 492, yy, 124, 28, [[(f"{n:,}".replace(",", "."), {"font": F_BOLD}), ("  " + pc, {"color": MUTED})]],
         size=14, color=DARK, align="r", anchor="m")
# 4 thẻ độ khó
xr = LEFT + lw_ + 24; wr = RIGHT - xr; cw2 = (wr - 20) / 2; chh = (hb - 20) / 2
hard = [("4,49×", "Mất cân bằng: scab 5.712 ảnh, powdery_mildew chỉ 1.271 ảnh", "→ macro-F1, ngưỡng riêng từng nhãn"),
        ("7,27%", "ảnh đa nhãn (1.355 ảnh), trong đó 200 ảnh mang 3 nhãn", "→ đánh giá riêng nhóm đa nhãn"),
        ("Nền là lá", "Ảnh ngoài vườn: nắng, bóng đổ, lá phía sau cùng màu xanh", "→ thử tăng cường ảnh, tách lá"),
        ("27 cặp", "ảnh trùng nội dung, nhiều cặp mâu thuẫn nhãn", "→ loại 42 ảnh, chia tập không rò rỉ")]
for i, (v, d, act) in enumerate(hard):
    x = xr + (i % 2) * (cw2 + 20); y = yb + (i // 2) * (chh + 20)
    box(s, x, y, cw2, chh, fill=ORANGE_BG if i >= 2 else CARD, line="F9C9A6" if i >= 2 else CARD_LN)
    text(s, x + 20, y + 14, cw2 - 40, 40, v, size=28, color=ORANGE if i >= 2 else NAVY, font=F_BOLD)
    text(s, x + 20, y + 58, cw2 - 40, 44, d, size=14, color=DARK)
    text(s, x + 20, y + chh - 40, cw2 - 40, 26, act, size=14, color=MID, font=F_SEMI, anchor="b")
main.append(("data", s))

# ---------- Khoảng trống và câu hỏi ----------
s = new_slide("2. Nghiên cứu liên quan", "Khoảng trống và câu hỏi nghiên cứu",
              "Các công trình trên bộ dữ liệu này tập trung vào kiến trúc mô hình")
lw_ = 600
box(s, LEFT, 186, lw_, 340)
header(s, LEFT + 24, 204, lw_ - 48, "NGHIÊN CỨU LIÊN QUAN")
rel = [("Thapa et al. (2020) · Plant Pathology 2020", "Bộ dữ liệu bệnh lá táo ngoài thực địa, CNN baseline"),
       ("FGVC8 (2021) · cuộc thi Kaggle", "18.632 ảnh, 6 nhãn, test ẩn; top Private Mean F1 0,883"),
       ("Vora & Padalia (2022)", "Ensemble 3 CNN; tự chia tập nên khó so sánh trực tiếp"),
       ("Toutounchian et al. (2026) · Sci Rep", "CNN và Transformer, công bố cách chia tập; complex thấp nhất ≈ 0,77")]
for i, (a, b) in enumerate(rel):
    yy = 242 + i * 70
    text(s, LEFT + 24, yy, lw_ - 48, 22, a, size=15, color=MID, font=F_BOLD)
    text(s, LEFT + 24, yy + 24, lw_ - 48, 40, b, size=14, color=BODY)
box(s, LEFT, 546, lw_, 160, fill=ORANGE_BG, line="F9C9A6")
header(s, LEFT + 24, 562, lw_ - 48, "KHOẢNG TRỐNG", color=ORANGE)
text(s, LEFT + 24, 592, lw_ - 48, 108,
     ["Vai trò của xử lý ảnh khi đi cùng CNN, và độ tin cậy thống kê của các chênh lệch, "
      "chưa được đánh giá có đối chứng trên cùng một cách chia tập.",
      [("Đồ án: ", {"font": F_BOLD, "color": ORANGE}), "so sánh có đối chứng trên tập test của Sci Rep, kèm CI và kiểm định cặp."]],
     size=15, color=DARK, spacing=8)
xr = LEFT + lw_ + 24; wr = RIGHT - xr
header(s, xr, 186, wr, "CÂU HỎI NGHIÊN CỨU", size=17)
rqs = [("Q1", "Đặc trưng thủ công (màu + kết cấu, SVM) so với CNN học đặc trưng: chênh bao nhiêu, ở nhãn nào?"),
       ("Q2", "Trong CNN, yếu tố nào đóng góp: kiến trúc, độ phân giải đầu vào hay tăng cường dữ liệu?"),
       ("Q3", "Tiền xử lý ảnh (CLAHE, gamma, gray-world, tách lá) có giúp không, với SVM và với CNN?"),
       ("Q4", "Mô hình yếu ở đâu (complex, ảnh đa nhãn), vì sao, và có giữ được trên tập test ẩn Kaggle?")]
for i, (q, t) in enumerate(rqs):
    y = 220 + i * 104
    box(s, xr, y, wr, 92)
    badge(s, xr + 20, y + 20, 52, q, fill=TEAL, size=18)
    text(s, xr + 92, y, wr - 116, 92, t, size=17, color=DARK, font=F_SEMI, anchor="m")
box(s, xr, 646, wr, 60, fill=GREY_BG, line=None)
text(s, xr + 20, 646, wr - 40, 60,
     [[("Phạm vi: ", {"font": F_BOLD, "color": MID}),
       "một bộ dữ liệu · chỉ phân loại, không định vị vết bệnh · GPU T4, tối đa 15 epoch"]],
     size=14, color=DARK, anchor="m")
main.append(("rq", s))

# =====================================================================
# NGƯỜI 2 · PHƯƠNG PHÁP
# =====================================================================
# ---------- Kiến trúc tổng thể ----------
s = new_slide("3. Phương pháp", "Kiến trúc tổng thể hệ thống",
              "Một chuỗi xử lý dùng chung cho huấn luyện, đánh giá, nộp Kaggle và demo")
steps = [("Ảnh RGB", ["Ảnh lá táo,", "kích thước bất kỳ"], None, 130),
         ("Chuẩn hoá", ["Cạnh dài 640 px,", "JPEG q92"], None, 140),
         ("Xử lý ảnh", ["Augmentation (train)", "Tiền xử lý tuỳ chọn"], "1", 175),
         ("EfficientNet-B3", ["ImageNet, 384 px", "fine-tune toàn bộ"], "2", 190),
         ("6 đầu sigmoid", ["Xác suất 0–1", "cho từng nhãn"], None, 145),
         ("Ngưỡng riêng", ["Từng nhãn, chọn", "trên val + fallback"], "3", 160),
         ("Tập nhãn", ["vd. rust +", "frog_eye_leaf_spot"], None, 160)]
gapw = (CW - sum(st[3] for st in steps)) / 6
by, bh = 200, 146; xs = []
x = LEFT
for i, (t, d, num, w) in enumerate(steps):
    xs.append((x, w))
    mainb = num is not None
    box(s, x, by, w, bh, fill=NAVY if mainb else CARD, line=None if mainb else CARD_LN)
    text(s, x + 8, by + 26, w - 16, 26, t, size=15, color=WHITE if mainb else MID, font=F_BOLD, align="c")
    text(s, x + 8, by + 70, w - 16, 60, d, size=13, color="DCEBFA" if mainb else BODY, align="c")
    if mainb: badge(s, x + w / 2 - 16, by - 16, 32, num, fill=TEAL, size=15)
    if i < len(steps) - 1: arrow(s, x + w + (gapw - 18) / 2, by + bh / 2 - 11, 18, 22)
    x += w + gapw
# nhánh đối chứng
x1, w1 = xs[1]; x4, w4 = xs[4]
arrow(s, x1 + w1 / 2 - 12, by + bh + 8, 24, 30, shape=MSO_SHAPE.DOWN_ARROW, color="94A3B8")
bx, bw_ = x1, x4 + w4 - x1
box(s, bx, 392, bw_, 80, fill=WHITE, line="94A3B8", dash=True)
text(s, bx + 20, 400, bw_ - 40, 22, "ĐỐI CHỨNG · ĐÃ TRÌNH BÀY Ở GIỮA KỲ", size=13, color=MUTED, font=F_BOLD)
text(s, bx + 20, 426, bw_ - 40, 40,
     [[("A3: ", {"font": F_BOLD}), "màu (HSV, Lab) + kết cấu (LBP, GLCM), 122 chiều → LinearSVC     ",
       ("B0: ", {"font": F_BOLD}), "ResNet18, 256 px"]], size=14, color=DARK, anchor="m")
x5, w5 = xs[5]
arrow(s, bx + bw_ + 12, 420, 18, 22, color="94A3B8")
box(s, x5, 392, RIGHT - x5, 80, fill=GREY_BG, line=None)
text(s, x5 + 12, 392, RIGHT - x5 - 24, 80, "So sánh trên cùng tập test", size=14, color=MID, font=F_SEMI, align="c", anchor="m")
# ba cột
cols = [("HUẤN LUYỆN", ["Rà soát ảnh trùng, loại 42 ảnh", "Chia tập theo Sci Rep 2026", "Chọn epoch theo val sample-F1"]),
        ("ĐÁNH GIÁ", ["Ngưỡng chọn trên val rồi khoá", "Test: CI 95% bootstrap, kiểm định cặp", "Grad-CAM và phân tích lỗi"]),
        ("TRIỂN KHAI", ["Notebook 04 nộp Kaggle (Internet tắt)", "Late submission trên test ẩn", "Demo web: ảnh → nhãn + xác suất"])]
cw3 = (CW - 2 * 24) / 3; yy = 496
for i, (h, lines) in enumerate(cols):
    x = LEFT + i * (cw3 + 24)
    box(s, x, yy, cw3, 210)
    header(s, x + 24, yy + 20, cw3 - 48, h)
    text(s, x + 24, yy + 62, cw3 - 48, 140, bullets(lines), size=16, color=DARK, spacing=16)
main.append(("arch", s))

# ---------- Khối 1: xử lý ảnh ----------
s = new_slide("3. Phương pháp · Khối 1", "Khối xử lý ảnh: tăng cường và tách lá",
              "Ảnh tạo bằng chính các hàm trong pp_common.py, trên một ảnh scab của tập dữ liệu")
tw, th, tg = 232, 155, 14
gx = LEFT
rows_ = [("TĂNG CƯỜNG ẢNH · CHƯƠNG 2", 182,
          [("a_0_goc.png", "Ảnh gốc", "640 px, ảnh scab"),
           ("a_1_clahe.png", "CLAHE kênh L (Lab)", "clip 2, lưới 8×8"),
           ("a_2_gamma.png", "Gamma tự động", "ảnh sáng (V = 0,68) → γ = 1,6"),
           ("a_3_grayworld.png", "Gray-world", "cân bằng trung bình R, G, B")]),
         ("TÁCH LÁ BẰNG ẢNH NHỊ PHÂN · CHƯƠNG 3", 420,
          [("m_0_goc.png", "Ảnh gốc", "cùng ảnh scab"),
           ("m_1_nguong_hsv.png", "B1 · Ngưỡng HSV", "giữ 97% điểm ảnh"),
           ("m_2_hinh_thai.png", "B2 · Mở + đóng", "phần tử ellipse 7×7"),
           ("m_3_tplt_lon_nhat.png", "B3 · TP liên thông lớn nhất", "chiếm 97,5% ảnh")])]
for lab, ytop, tiles in rows_:
    header(s, gx, ytop, 4 * tw + 3 * tg, lab, size=15)
    for j, (f, c1, c2) in enumerate(tiles):
        x = gx + j * (tw + tg)
        image_fill(s, os.path.join(PP, f), x, ytop + 26, tw, th, border="CBD5E1")
        text(s, x, ytop + 26 + th + 6, tw, 40, [[(c1, {"font": F_SEMI, "color": DARK})], [c2]],
             size=13, color=BODY, align="c", wrap=False)
gwid = 4 * tw + 3 * tg
xr = gx + gwid + 26; wr = RIGHT - xr
box(s, LEFT, 664, CW, 42, fill=ORANGE_BG, line=None)
text(s, LEFT + 20, 664, CW - 40, 42,
     [[("Kết quả tách lá: ", {"font": F_BOLD, "color": ORANGE}),
       "mask phủ 97,5% ảnh, vượt ngưỡng hợp lệ 97% nên bị loại và ảnh giữ nguyên. Cả tập chỉ 0,3% ảnh cắt được."]],
     size=14, color=DARK, anchor="m")
box(s, xr, 182, wr, 466)
header(s, xr + 20, 198, wr - 40, "TĂNG CƯỜNG DỮ LIỆU", size=15)
text(s, xr + 20, 222, wr - 40, 20, "chỉ áp dụng khi huấn luyện", size=13, color=MUTED)
text(s, xr + 20, 252, wr - 40, 170,
     bullets(["RandomResizedCrop, tỉ lệ 0,75–1", "Lật ngang, lật dọc, xoay ±15°",
              "ColorJitter: sáng 0,2, tương phản 0,2, bão hoà 0,15, hue 0,02"]),
     size=15, color=DARK, spacing=10)
header(s, xr + 20, 420, wr - 40, "CHỌN PHÉP TIỀN XỬ LÝ", size=15)
text(s, xr + 20, 452, wr - 40, 190,
     bullets(["Sàng lọc 4 phép trên SVM bằng validation", "Phép tốt nhất (CLAHE) đưa lên EfficientNet-B3",
              "Bilateral, median: có trong code, chưa đánh giá"]),
     size=15, color=DARK, spacing=10)
main.append(("pp", s))

# ---------- Khối 2, 3: EfficientNet-B3 và ngưỡng ----------
s = new_slide("3. Phương pháp · Khối 2 và 3", "EfficientNet-B3 và quyết định đa nhãn",
              "Fine-tune toàn bộ mạng từ ImageNet; mỗi nhãn một đầu sigmoid và một ngưỡng riêng", ring=False)
lw_ = 620
kv = [("10,7 M", "tham số, tinh chỉnh hết"), ("384 px", "ảnh đầu vào"), ("6 sigmoid", "BCE từng nhãn")]
kw = (lw_ - 2 * 16) / 3
for i, (k, v) in enumerate(kv):
    x = LEFT + i * (kw + 16)
    box(s, x, 186, kw, 96, fill=NAVY if i == 0 else CARD, line=None if i == 0 else CARD_LN)
    text(s, x + 16, 198, kw - 32, 40, k, size=26, color=WHITE if i == 0 else NAVY, font=F_BOLD)
    text(s, x + 16, 242, kw - 32, 36, v, size=13, color="DCEBFA" if i == 0 else BODY)
rows = [["Thành phần", "Thiết lập"],
        ["Khởi tạo", "Trọng số ImageNet, thay lớp cuối bằng 6 đầu ra"],
        ["Tối ưu", "AdamW, lr 2e-4, weight decay 1e-4, warmup 1 epoch"],
        ["Lịch huấn luyện", "Tối đa 15 epoch, dừng sớm sau 4 epoch"],
        ["Batch, phần cứng", "24 ảnh, mixed precision, GPU T4, 95 phút"],
        ["Chọn checkpoint", "Epoch 12, sample-F1 validation cao nhất"]]
table(s, LEFT, 302, lw_, rows, [2.4, 5.6], row_h=52, size=15, align="ll")
text(s, LEFT, 302 + 52 * 6 + 18, lw_, 64,
     [[("Vì sao chọn: ", {"font": F_BOLD, "color": MID}),
       "tốt nhất trong thiết kế 2 × 2 (Q2); ngang ConvNeXt-T với số tham số ít hơn 2,6 lần."]],
     size=15, color=DARK)
xr = LEFT + lw_ + 24; wr = RIGHT - xr
box(s, xr, 186, wr, 520)
header(s, xr + 24, 204, wr - 48, "QUY TẮC GÁN NHÃN")
box(s, xr + 24, 238, wr - 48, 64, fill=WHITE, line=CARD_LN)
text(s, xr + 24, 238, wr - 48, 64, [M("ŷ_{k} = 1   nếu   p_{k} ≥ t_{k}")], size=26, color=NAVY, align="c", anchor="m")
bar_chart(s, xr + 12, 312, wr - 24, 250, LBL, [("Ngưỡng", [0.77, 0.74, 0.64, 0.64, 0.16, 0.31])],
          [BLUE], vmin=0, vmax=1, legend=False, size=13, label_size=13)
text(s, xr + 24, 566, wr - 48, 20, "Ngưỡng của mô hình cuối, quét 0,05–0,95 (bước 0,01) trên validation",
     size=13, color=MUTED, align="c")
text(s, xr + 24, 604, wr - 48, 96,
     bullets([("Fallback: ", "không nhãn nào vượt ngưỡng thì lấy nhãn có xác suất lớn nhất"),
              ("complex: ", "ngưỡng thấp nhất (0,16), mô hình ít tự tin với nhãn này")]),
     size=15, color=DARK, spacing=10)
main.append(("model", s))

# ---------- Giao thức đánh giá ----------
s = new_slide("4. Dữ liệu và đánh giá", "Giao thức đánh giá",
              "Chia tập theo Sci Rep 2026; mọi lựa chọn làm trên validation, test chỉ để báo cáo")
stats = [("13.005", "Train"), ("1.858", "Validation"), ("3.727", "Test, dùng một lần"), ("42", "Ảnh loại do trùng lặp")]
sw4 = (CW - 3 * 24) / 4
for i, (v, l) in enumerate(stats):
    x = LEFT + i * (sw4 + 24)
    nv = i == 2
    box(s, x, 186, sw4, 104, fill=NAVY if nv else CARD, line=None if nv else CARD_LN)
    text(s, x, 196, sw4, 48, v, size=36, color=WHITE if nv else NAVY, font=F_BOLD, align="c")
    text(s, x + 12, 250, sw4 - 24, 26, l, size=15, color="DCEBFA" if nv else BODY, font=F_SEMI, align="c")
cards = [("ĐỘ ĐO", [("Sample-F1 (chính): ", "F1 giữa tập nhãn thật và tập nhãn dự đoán của từng ảnh, rồi lấy trung bình. Đúng một phần vẫn được một phần điểm"),
                    ("Macro-F1 (song song): ", "trung bình F1 của 6 nhãn; nhãn hiếm có trọng số ngang nhãn phổ biến"),
                    ("Theo nhãn: ", "precision, recall, F1; exact match")]),
         ("KIỂM ĐỊNH", ["CI 95%: bootstrap 1.000 lần trên tập test",
                        "So sánh hai mô hình: paired bootstrap 2.000 lần, p hai phía, mức 0,05",
                        "3 seed cho ResNet18 256 và EffB3 384: độ lệch chuẩn ≈ 0,003"]),
         ("QUY TẮC KẾT LUẬN", ["Epoch, ngưỡng, phép tiền xử lý đều chọn trên validation",
                              "Khác biệt thật khi p < 0,05 và chênh lệch vượt rõ dao động giữa các seed",
                              "Rà soát 27 cặp ảnh trùng: không nhóm trùng nào nằm ở hai tập"])]
cw3 = (CW - 2 * 24) / 3
for i, (h, items) in enumerate(cards):
    x = LEFT + i * (cw3 + 24)
    box(s, x, 314, cw3, 282)
    header(s, x + 24, 332, cw3 - 48, h)
    text(s, x + 24, 368, cw3 - 48, 222, bullets(items), size=16, color=DARK, spacing=10)
box(s, LEFT, 616, CW, 90, fill=GREY_BG, line=None)
text(s, LEFT + 28, 616, CW - 56, 90,
     [[("Ví dụ áp dụng: ", {"font": F_BOLD, "color": MID}),
       "CLAHE trên CNN giảm 0,006 với p = 0,039, nhưng mức giảm chỉ khoảng 2 lần độ lệch giữa các seed, "
       "nên kết luận là không cải thiện, không kết luận là gây hại."]],
     size=16, color=DARK, anchor="m")
main.append(("protocol", s))

# =====================================================================
# NGƯỜI 3 · KẾT QUẢ Q1–Q3
# =====================================================================
# ---------- Kết quả chính ----------
s = new_slide("5. Kết quả", "Kết quả chính", "Cùng tập test 3.727 ảnh; ngưỡng chọn trên validation")
rows = [["Mô hình", "Val", "Test sample-F1 [CI 95%]", "Macro-F1", "Kaggle Private"],
        ["Màu + kết cấu + SVM (A3)", "0,636", "0,633 [0,620–0,645]", "0,637", "0,422"],
        ["ResNet18 – 256 px", "0,915", "0,915 [0,907–0,922]", "0,887", "0,794"],
        ["EfficientNet-B3 – 384 px", "0,942", "0,935 [0,928–0,941]", "0,911", "0,823"],
        ["ConvNeXt-T – 400 px (tái lập)", "0,942", "0,931 [0,925–0,937]", "0,904", "–"]]
hl = {(3, j): ("E3F0FF", NAVY) for j in range(5)}
table(s, LEFT, 186, 880, rows, [3.6, 1.1, 2.8, 1.4, 1.7], row_h=58, size=15, color_cells=hl)
text(s, LEFT, 186 + 58 * 5 + 14, 880, 44,
     ["ConvNeXt-T không nộp Kaggle · Top Private của cuộc thi: 0,883",
      "p-value EfficientNet-B3 so với ConvNeXt-T: chưa có (cần chạy lại notebook 03)"],
     size=13, color=MUTED, spacing=2)
sx = LEFT + 880 + 32; swd = RIGHT - sx
cards = [("0,935", "Test sample-F1 của mô hình cuối", NAVY, WHITE),
         ("0,933 ± 0,003", "Trung bình 3 seed", CARD, NAVY),
         ("2,6×", "ít tham số hơn ConvNeXt-T, F1 tương đương", GREEN_BG, GREEN)]
for i, (v, l, f, c) in enumerate(cards):
    y = 186 + i * 124
    box(s, sx, y, swd, 108, fill=f, line=None)
    text(s, sx + 24, y + 14, swd - 48, 48, v, size=34, color=c, font=F_BOLD)
    text(s, sx + 24, y + 66, swd - 48, 26, l, size=15, color=WHITE if f == NAVY else BODY, font=F_SEMI)
box(s, LEFT, 580, CW, 126, fill=GREY_BG, line=None)
text(s, LEFT + 28, 580, CW - 56, 126,
     [[("Đọc kết quả: ", {"font": F_BOLD, "color": MID}),
       ("thứ hạng SVM < ResNet18 < EfficientNet-B3 giữ nguyên trên val, test và Kaggle. "
        "EfficientNet-B3 và ConvNeXt-T chênh 0,003, nằm trong dao động giữa các seed, nên xem là ngang nhau.", {})]],
     size=17, color=DARK, anchor="m")
main.append(("overview", s))

# ---------- Q1 ----------
s = new_slide("5. Kết quả · Q1", "Đặc trưng thủ công so với CNN",
              "F1 từng nhãn trên test: CNN vượt trội ở mọi nhãn", ring=False)
bar_chart(s, LEFT, 176, 860, 504, LBL,
          [("Màu + kết cấu + SVM", F1["A3"]), ("ResNet18 256", F1["R18"]), ("EfficientNet-B3 384", F1["EB3"])],
          ["F59E0B", "93C5FD", "1D4ED8"], vmin=0.4, vmax=1.0, size=13, gap=70, label_size=11)
text(s, LEFT, 684, 860, 20, "F1 từng nhãn; trục tung bắt đầu từ 0,4", size=13, color=MUTED, align="c")
sx = LEFT + 892; swd = RIGHT - sx
kp = [("+0,282", ["sample-F1, ResNet18 so với SVM", "CI 95% [0,268–0,296], p < 0,001"]),
      ("+0,33", ["frog_eye_leaf_spot: nhãn hưởng lợi nhiều nhất"]),
      ("+0,09", ["ghép màu + kết cấu so với từng loại riêng (A1 0,540; A2 0,539)"])]
for i, (v, l) in enumerate(kp):
    y = 186 + i * 140
    box(s, sx, y, swd, 124)
    text(s, sx + 24, y + 14, swd - 48, 44, v, size=32, color=NAVY, font=F_BOLD)
    text(s, sx + 24, y + 62, swd - 48, 56, l, size=14, color=BODY)
text(s, sx, 610, swd, 96,
     "SVM yếu nhất ở frog_eye (0,54) và complex (0,55): đặc trưng thống kê trên toàn ảnh không tách được vết bệnh nhỏ khỏi nền.",
     size=15, color=DARK)
main.append(("q1", s))

# ---------- Q2 ----------
s = new_slide("5. Kết quả · Q2", "Kiến trúc, độ phân giải và tăng cường dữ liệu",
              "Thiết kế 2 × 2 kiến trúc × độ phân giải, cộng một đối chứng không tăng cường dữ liệu")
gx, gy, cwg, chg = LEFT + 190, 236, 250, 150
text(s, gx, 190, cwg, 30, "256 px", size=18, color=MID, font=F_BOLD, align="c")
text(s, gx + cwg + 24, 190, cwg, 30, "384 px", size=18, color=MID, font=F_BOLD, align="c")
vals = [["0,915", "0,926"], ["0,924", "0,935"]]
for r, arch in enumerate(["ResNet18", "EfficientNet-B3"]):
    text(s, LEFT, gy + r * (chg + 24), 176, chg, arch, size=18, color=MID, font=F_BOLD, anchor="m")
    for c in range(2):
        x = gx + c * (cwg + 24); y = gy + r * (chg + 24)
        best = r == 1 and c == 1
        box(s, x, y, cwg, chg, fill=NAVY if best else CARD, line=None if best else CARD_LN)
        text(s, x, y + 34, cwg, 56, vals[r][c], size=40, color=WHITE if best else NAVY, font=F_BOLD, align="c")
        text(s, x, y + 96, cwg, 24, "test sample-F1", size=14, color="DCEBFA" if best else BODY, align="c")
text(s, LEFT, gy + 2 * chg + 48, gx + 2 * cwg + 24 - LEFT, 112,
     bullets(["Tăng độ phân giải: +0,011 ở cả hai mạng (p ≤ 0,001)",
              "Đổi kiến trúc: +0,009 ở cả hai độ phân giải (p ≤ 0,004)",
              "Mỗi chênh lệch ≈ 3–4 lần độ lệch giữa các seed (0,003)"]),
     size=15, color=DARK, font=F_SEMI, spacing=8)
xr = LEFT + 760; wr = RIGHT - xr
box(s, xr, 186, wr, 300)
header(s, xr + 28, 206, wr - 56, "TĂNG CƯỜNG DỮ LIỆU", size=17)
text(s, xr + 28, 246, wr - 56, 50, [[("0,926 → 0,935", {"font": F_BOLD, "size": 30, "color": GREEN}),
                                     ("   +0,009, p = 0,002", {"font": F_SEMI, "size": 18, "color": GREEN})]], size=20)
text(s, xr + 28, 306, wr - 56, 170,
     bullets(["Val sample-F1: 0,934 → 0,942 khi thêm augmentation",
              "frog_eye +0,023 (p < 0,001)",
              "Lưu ý: bản không augmentation đạt tốt nhất ở epoch cuối (15), có thể chưa hội tụ"]),
     size=16, color=DARK, spacing=14)
box(s, xr, 506, wr, 200, fill=GREY_BG, line=None)
header(s, xr + 28, 524, wr - 56, "CHI PHÍ HUẤN LUYỆN (GPU T4)", color=MID)
text(s, xr + 28, 562, wr - 56, 136,
     ["ResNet18 256: 41 phút  ·  384: 84 phút", "EffB3 256: 53 phút  ·  384: 95 phút",
      "Ảnh 384 px tốn gần gấp đôi thời gian"], size=16, color=DARK, spacing=12)
main.append(("q2", s))

# ---------- Q3 ----------
s = new_slide("5. Kết quả · Q3", "Tiền xử lý ảnh: giúp nhẹ SVM, không giúp CNN",
              "Sàng lọc 4 phép trên SVM (A3) bằng validation, rồi đưa phép tốt nhất (CLAHE) lên EfficientNet-B3")
lw_ = 640
rows = [["Phép tiền xử lý", "SVM val", "SVM test", "Δ test", "ms/ảnh"],
        ["Không xử lý", "0,636", "0,633", "–", "0"],
        ["CLAHE (kênh L)", "0,649", "0,641", "+0,008", "4,5"],
        ["Tách lá (HSV)", "0,636", "0,633", "0,000", "5,6"],
        ["Gamma tự động", "0,625", "0,622", "−0,011", "1,5"],
        ["Gray-world", "0,614", "0,617", "−0,015", "9,3"]]
cc = {(2, 3): (GREEN_BG, GREEN), (4, 3): (ORANGE_BG, ORANGE), (5, 3): (ORANGE_BG, ORANGE)}
table(s, LEFT, 186, lw_, rows, [3.0, 1.3, 1.3, 1.3, 1.2], row_h=50, size=15, color_cells=cc)
yb = 186 + 50 * 6 + 24
box(s, LEFT, yb, lw_, 706 - yb, fill=CARD)
header(s, LEFT + 24, yb + 16, lw_ - 48, "TRÊN CNN (EFFICIENTNET-B3 384)")
text(s, LEFT + 24, yb + 50, lw_ - 48, 40, [[("0,935 → 0,929", {"font": F_BOLD, "size": 26, "color": ORANGE}),
                                          ("   CLAHE: −0,006, p = 0,039", {"font": F_SEMI, "size": 17, "color": ORANGE})]], size=18)
text(s, LEFT + 24, yb + 100, lw_ - 48, 70,
     "Mức giảm chỉ khoảng 2 lần độ lệch giữa các seed: kết luận là không cải thiện, chưa đủ để nói là gây hại.",
     size=15, color=DARK)
# biểu đồ Δ hai phía (vẽ tay)
xr = LEFT + lw_ + 24; wr = RIGHT - xr
box(s, xr, 186, wr, 300)
header(s, xr + 24, 204, wr - 48, "Δ TEST SAMPLE-F1 SO VỚI KHÔNG XỬ LÝ")
dl = [("SVM · CLAHE", 0.008), ("SVM · tách lá", 0.0), ("SVM · gamma", -0.011),
      ("SVM · gray-world", -0.015), ("CNN · CLAHE", -0.006)]
lx = xr + 24; lwid = 170; px = lx + lwid + 10; pw = wr - 48 - lwid - 10 - 84; zx = px + pw * 0.6
scale = (pw * 0.6) / 0.016
for i, (lb, d) in enumerate(dl):
    yy = 244 + i * 46
    text(s, lx, yy, lwid, 34, lb, size=14, color=DARK, font=F_SEMI if lb.startswith("CNN") else F_REG, anchor="m")
    if d > 0: box(s, zx, yy + 7, d * scale, 20, fill="22A55A", line=None, shape=MSO_SHAPE.RECTANGLE)
    elif d < 0: box(s, zx + d * scale, yy + 7, -d * scale, 20, fill="F97316", line=None, shape=MSO_SHAPE.RECTANGLE)
    v = ("+" if d > 0 else ("−" if d < 0 else "")) + f"{abs(d):.3f}".replace(".", ",")
    text(s, xr + wr - 24 - 76, yy, 76, 34, v, size=14, color=GREEN if d > 0 else (ORANGE if d < 0 else MUTED),
         font=F_BOLD, align="r", anchor="m")
ln = s.shapes.add_connector(1, P(zx), P(238), P(zx), P(244 + 4 * 46 + 40))
ln.line.color.rgb = rgb("94A3B8"); ln.line.width = P(1)
box(s, xr, 506, wr, 200, fill=GREY_BG, line=None)
text(s, xr + 24, 520, wr - 48, 176,
     bullets([("CNN không hưởng lợi: ", "giả thuyết là ColorJitter khi train đã giúp mạng bền với thay đổi sáng và màu"),
              ("Gamma, gray-world giảm: ", "làm lệch màu của lá và vết bệnh, đặc trưng màu mất thông tin"),
              ("Tách lá: ", "nền cũng là lá xanh, chỉ 0,3% ảnh cắt được nên trùng ảnh gốc")]),
     size=15, color=DARK, spacing=10)
main.append(("q3", s))

# =====================================================================
# NGƯỜI 4 · Q4, DEMO, KẾT LUẬN
# =====================================================================
# ---------- Q4: nhãn yếu ----------
s = new_slide("5. Kết quả · Q4", "Nhãn yếu, ảnh đa nhãn và tập test ẩn",
              "complex và ảnh có nhiều bệnh là hai điểm yếu chính của mô hình cuối")
rows = [["Nhãn", "Số ảnh", "Precision", "Recall", "F1"],
        ["healthy", "925", "0,979", "0,992", "0,986"], ["scab", "1.142", "0,932", "0,906", "0,919"],
        ["frog_eye_leaf_spot", "870", "0,893", "0,914", "0,903"], ["rust", "416", "0,936", "0,947", "0,942"],
        ["complex", "431", "0,719", "0,773", "0,745"], ["powdery_mildew", "254", "0,976", "0,961", "0,968"]]
cc = {(5, j): (ORANGE_BG, ORANGE) for j in range(5)}
table(s, LEFT, 186, 700, rows, [3, 1.3, 1.5, 1.4, 1.2], row_h=60, size=16, color_cells=cc, head_h=54)
text(s, LEFT, 186 + 54 + 60 * 6 + 12, 700, 24, "EfficientNet-B3 384 trên test, ngưỡng chọn trên validation", size=13, color=MUTED)
xr = LEFT + 732; wr = RIGHT - xr; hw2 = (wr - 24) / 2
for i, (t, v1, v2, f) in enumerate([("ẢNH ĐƠN NHÃN · 3.456", "0,953", "0,930", CARD),
                                    ("ẢNH ĐA NHÃN · 271", "0,697", "0,288", ORANGE_BG)]):
    x = xr + i * (hw2 + 24)
    box(s, x, 186, hw2, 230, fill=f, line=None)
    text(s, x + 20, 204, hw2 - 40, 24, t, size=15, color=MID if i == 0 else ORANGE, font=F_BOLD)
    text(s, x + 20, 240, hw2 - 40, 48, v1, size=36, color=NAVY if i == 0 else ORANGE, font=F_BOLD)
    text(s, x + 20, 290, hw2 - 40, 22, "sample-F1", size=14, color=BODY)
    text(s, x + 20, 324, hw2 - 40, 48, v2, size=36, color=NAVY if i == 0 else ORANGE, font=F_BOLD)
    text(s, x + 20, 374, hw2 - 40, 22, "đúng toàn bộ tập nhãn", size=14, color=BODY)
box(s, xr, 440, wr, 266)
header(s, xr + 24, 458, wr - 48, "CẢI THIỆN NHÃN YẾU, TỔNG QUÁT HOÁ")
text(s, xr + 24, 494, wr - 48, 204,
     bullets([("BCE pos_weight: ", "F1 complex 0,733 so với 0,745, không cải thiện"),
              ("Ảnh 384 px: ", "F1 complex +0,015, p = 0,28, chưa có ý nghĩa"),
              ("Ngưỡng complex 0,16: ", "recall 0,77 nhưng precision chỉ 0,72"),
              ("Tập test ẩn Kaggle: ", "Private 0,823, giữ thứ hạng; CNN giảm ≈ 0,11, SVM giảm 0,21")]),
     size=16, color=DARK, spacing=14)
main.append(("q4", s))

# ---------- Q4: Grad-CAM ----------
s = new_slide("5. Kết quả · Q4", "Phân tích lỗi: mô hình nhìn vào đâu?",
              "Grad-CAM cho nhãn complex: 4 ca đoán đúng (trái) và 4 ca bỏ sót (phải)")
CT = 0.115  # cắt phần tiêu đề và nhãn chữ nhỏ của matplotlib phía trên ảnh
gh = CW * 660 * (1 - CT) / 2640
pic = s.shapes.add_picture(os.path.join(REP, "gradcam_complex.png"), P(LEFT), P(214), P(CW), P(gh))
pic.crop_top = CT
half = CW / 2
for k, (lb, f, c) in enumerate([("4 CA ĐOÁN ĐÚNG COMPLEX", GREEN_BG, GREEN), ("4 CA BỎ SÓT COMPLEX", ORANGE_BG, ORANGE)]):
    box(s, LEFT + k * half + 6, 178, half - 12, 30, fill=f, line=None, radius=0.3)
    text(s, LEFT + k * half + 6, 178, half - 12, 30, lb, size=14, color=c, font=F_BOLD, align="c", anchor="m")
yb = 214 + gh + 22
cw3 = (CW - 2 * 28) / 3
obs = [("CA ĐÚNG", "Vùng nóng phủ nhiều vết bệnh trên lá chính."),
       ("CA BỎ SÓT", "Vùng nóng lệch ra nền, mép ảnh, hoặc chỉ rơi vào vài vết đơn lẻ; p(complex) ≈ 0."),
       ("NHẦM LẪN", "33% ảnh complex bị đoán có frog_eye, 17% có scab: vết đơn lẻ trông giống một bệnh cụ thể.")]
for i, (h, t) in enumerate(obs):
    x = LEFT + i * (cw3 + 28)
    box(s, x, yb, cw3, 706 - yb, fill=CARD)
    header(s, x + 22, yb + 16, cw3 - 44, h)
    text(s, x + 22, yb + 50, cw3 - 44, 706 - yb - 60, t, size=18, color=DARK)
main.append(("gradcam", s))

# ---------- Demo ----------
s = new_slide("5. Kết quả · Demo", "Demo ứng dụng nhận diện bệnh lá táo",
              "Tải ảnh lá → nhãn dự đoán, xác suất và ngưỡng của từng nhãn")
placeholder(s, LEFT, 186, 800, 520, "Chèn ảnh chụp màn hình demo\n(gợi ý: một ảnh đa nhãn, thấy rõ xác suất, ngưỡng và Grad-CAM)")
xr = LEFT + 832; wr = RIGHT - xr
box(s, xr, 186, wr, 300)
header(s, xr + 24, 206, wr - 48, "CHỨC NĂNG")
text(s, xr + 24, 242, wr - 48, 236,
     bullets(["Cùng chuỗi xử lý với lúc train: 640 px → 384 px → ngưỡng theo nhãn",
              "3 chế độ: local (có mô hình), server trên Kaggle/Colab, client gọi server",
              "Có sẵn ảnh mẫu 6 nhãn và ảnh đa nhãn"]),
     size=15, color=DARK, spacing=12)
hw2 = (wr - 24) / 2
box(s, xr, 506, hw2, 200, fill=CARD)
text(s, xr + 18, 526, hw2 - 36, 44, "41 MB", size=32, color=NAVY, font=F_BOLD)
text(s, xr + 18, 576, hw2 - 36, 60, "dung lượng model.pt", size=14, color=BODY)
box(s, xr + hw2 + 24, 506, hw2, 200, fill=CARD)
text(s, xr + hw2 + 42, 526, hw2 - 36, 44, "≈ 95 ms", size=32, color=NAVY, font=F_BOLD)
text(s, xr + hw2 + 42, 576, hw2 - 36, 120,
     ["mỗi ảnh, gồm Grad-CAM", "GPU laptop RTX 2050", "CPU i5-13420H: ≈ 0,6 s"], size=14, color=BODY, spacing=4)
main.append(("demo", s))

# ---------- Kết luận và hướng phát triển ----------
s = new_slide("6. Kết luận và hướng phát triển", "Kết luận và hướng phát triển")
goals2 = [("Mục tiêu 1 · Mô hình", "EffB3: test 0,935, Private 0,823, demo"),
          ("Mục tiêu 2 · So sánh", "Trả lời bởi Q1, Q2, Q3"),
          ("Mục tiêu 3 · Phân tích lỗi", "Q4: complex, ảnh đa nhãn, Grad-CAM")]
gw = (CW - 2 * 24) / 3
for i, (t, d) in enumerate(goals2):
    x = LEFT + i * (gw + 24)
    box(s, x, 176, gw, 92, fill=GREEN_BG, line=None)
    badge(s, x + 18, 176 + 24, 44, "✓", fill=GREEN, size=18)
    text(s, x + 78, 176 + 16, gw - 96, 26, t, size=16, color=GREEN, font=F_BOLD)
    text(s, x + 78, 176 + 46, gw - 96, 36, d, size=14, color=DARK)
tw_ = 820
rows = [["Câu hỏi", "Trả lời"],
        ["Q1 · Thủ công vs CNN", "CNN hơn 0,28 (p < 0,001), rõ nhất ở frog_eye (+0,33)"],
        ["Q2 · Yếu tố CNN", "Độ phân giải, kiến trúc, augmentation đều có ích: mỗi yếu tố ≈ +0,01, vững qua 3 seed"],
        ["Q3 · Tiền xử lý", "CLAHE giúp nhẹ SVM (+0,008); với CNN không cải thiện; tách lá theo màu thất bại"],
        ["Q4 · Điểm yếu", "complex F1 0,745, ảnh đa nhãn 0,697; trên tập ẩn giảm ≈ 0,11 nhưng giữ thứ hạng"]]
table(s, LEFT, 290, tw_, rows, [2.3, 6.0], row_h=93, size=16, align="ll", head_h=44,
      color_cells={(i, 0): ("F7FAFE" if i % 2 == 0 else WHITE, MID) for i in range(1, 5)})
xr = LEFT + tw_ + 24; wr = RIGHT - xr
box(s, xr, 290, wr, 416)
header(s, xr + 24, 306, wr - 48, "HẠN CHẾ → HƯỚNG PHÁT TRIỂN")
lim = [("Tách lá theo màu thất bại", "GrabCut, ExG + Otsu hoặc mô hình phân đoạn"),
       ("complex còn yếu (0,745)", "Ensemble 3 seed, ASL loss, rà soát lại nhãn"),
       ("Chưa đối chứng học chuyển giao", "Train từ đầu, đóng băng backbone để đo đóng góp"),
       ("Giảm điểm trên tập ẩn", "TTA, augmentation mạnh hơn, ensemble")]
for i, (a, b) in enumerate(lim):
    yy = 344 + i * 90
    text(s, xr + 24, yy, wr - 48, 22, a, size=15, color=ORANGE, font=F_BOLD)
    text(s, xr + 24, yy + 26, wr - 48, 56, b, size=14, color=DARK)
main.append(("concl", s))

# ---------- Tài liệu tham khảo ----------
s = new_slide("7. Tài liệu tham khảo", "Tài liệu tham khảo chính")
refs = ["[1] Thapa R. et al. (2020). The Plant Pathology Challenge 2020 data set. Applications in Plant Sciences.",
        "[2] Plant Pathology 2021 – FGVC8. Kaggle competition và tài liệu challenge, CVPR 2021 Workshop.",
        "[3] Toutounchian S. et al. (2026). Deep learning for apple leaf disease diagnosis: a comparative study with convolutional neural networks and transformers. Sci Rep 16:24134.",
        "[4] Vora K., Padalia D. (2022). An ensemble of CNNs to detect foliar diseases in apple plants. arXiv:2210.00298.",
        "[5] Tan M., Le Q. (2019). EfficientNet: Rethinking model scaling for CNNs. ICML.",
        "[6] He K. et al. (2016). Deep residual learning for image recognition. CVPR.",
        "[7] Liu Z. et al. (2022). A ConvNet for the 2020s (ConvNeXt). CVPR.",
        "[8] Selvaraju R. et al. (2017). Grad-CAM: Visual explanations from deep networks. ICCV.",
        "[9] Zuiderveld K. (1994). Contrast limited adaptive histogram equalization. Graphics Gems IV.",
        "[10] Ojala T. et al. (2002). Multiresolution gray-scale and rotation invariant texture classification (LBP). IEEE TPAMI.",
        "[11] Haralick R. et al. (1973). Textural features for image classification (GLCM). IEEE TSMC.",
        "[12] Efron B., Tibshirani R. (1993). An Introduction to the Bootstrap. Chapman & Hall."]
text(s, LEFT, 186, CW, 520, refs, size=18, color=DARK, spacing=18)
main.append(("refs", s))

# =====================================================================
# PHỤ LỤC
# =====================================================================
# ---------- A. Công thức ----------
s = new_slide("Phụ lục A", "Công thức sử dụng", "Ký hiệu: Y, Ŷ là tập nhãn thật và dự đoán; p là xác suất; k chạy qua 6 nhãn")
fx = [("SAMPLE-F1 (ĐỘ ĐO CHÍNH)", "Sample-F1 = (1/N) Σ_{i} 2|Y_{i} ∩ Ŷ_{i}| / (|Y_{i}| + |Ŷ_{i}|)", "Trung bình trên N ảnh của F1 giữa hai tập nhãn"),
      ("MACRO-F1", "F1_{k} = 2TP_{k} / (2TP_{k} + FP_{k} + FN_{k}),   Macro = (1/6) Σ_{k} F1_{k}", "Mỗi nhãn đóng góp như nhau"),
      ("HÀM MẤT MÁT BCE", "L = −(1/6) Σ_{k} [ y_{k} log p_{k} + (1 − y_{k}) log(1 − p_{k}) ]", "6 bài toán nhị phân độc lập"),
      ("GAMMA TỰ ĐỘNG", "I′ = 255 · (I / 255)^{γ},   γ = clip( ln 0,5 / ln μ_{V} ;  0,6 ;  1,6 )", "$μ_{V}$: độ sáng trung bình kênh V (HSV), chuẩn hoá về [0, 1]"),
      ("GRAY-WORLD", "I′_{c} = I_{c} · μ / μ_{c},   c ∈ {R, G, B}", "$μ_{c}$: trung bình kênh c;  $μ$: trung bình của 3 kênh"),
      ("PAIRED BOOTSTRAP", "Δ* = M_{A} − M_{B} trên mẫu lặp;   p = 2 · min( P(Δ* ≤ 0), P(Δ* ≥ 0) )", "Cùng tập ảnh lấy mẫu lại 2.000 lần cho cả hai mô hình")]
cw2 = (CW - 24) / 2; chh = 160
for i, (h, f, d) in enumerate(fx):
    x = LEFT + (i % 2) * (cw2 + 24); y = 186 + (i // 2) * (chh + 14)
    box(s, x, y, cw2, chh)
    header(s, x + 24, y + 16, cw2 - 48, h, size=15)
    box(s, x + 24, y + 48, cw2 - 48, 60, fill=WHITE, line=CARD_LN)
    text(s, x + 36, y + 48, cw2 - 72, 60, [M(f)], size=19, color=NAVY, align="c", anchor="m")
    text(s, x + 24, y + 118, cw2 - 48, 34, [[(t, dict(o, size=17) if o.get("font") == MATH else o) for t, o in D(d)]], size=14, color=BODY)
appendix.append(("ax_formula", s))

# ---------- B. Seed và kiểm định ----------
s = new_slide("Phụ lục B", "Độ ổn định theo seed và ý nghĩa thống kê",
              "Chỉ coi là khác biệt thật khi vượt rõ dao động giữa các lần huấn luyện")
rows = [["Nhóm (3 seed)", "Seed 42", "Seed 1", "Seed 2", "Trung bình ± SD"],
        ["ResNet18 256", "0,915", "0,918", "0,915", "0,916 ± 0,002"],
        ["EfficientNet-B3 384", "0,935", "0,930", "0,935", "0,933 ± 0,003"]]
table(s, LEFT, 186, CW, rows, [3, 1.4, 1.4, 1.4, 2.2], row_h=54, size=16)
rows = [["So sánh (test sample-F1)", "Δ", "CI 95%", "p", "Đánh giá"],
        ["CNN (ResNet18) – SVM (A3)", "+0,282", "[0,268; 0,296]", "< 0,001", "Khác biệt rất lớn"],
        ["384 – 256 px (EffB3)", "+0,011", "[0,005; 0,016]", "< 0,001", "Vững (≈ 4 SD)"],
        ["EffB3 – ResNet18 (384 px)", "+0,009", "[0,003; 0,014]", "0,001", "Vững"],
        ["Có – không augmentation", "+0,009", "[0,004; 0,014]", "0,002", "Khá vững"],
        ["CLAHE – không xử lý (EffB3)", "−0,006", "[−0,011; −0,000]", "0,039", "Xu hướng giảm nhẹ"],
        ["BCE pos_weight – BCE (EffB3)", "−0,005", "[−0,010; −0,001]", "0,022", "Không cải thiện"]]
cc = {}
for i in (1, 2, 3, 4): cc[(i, 4)] = (GREEN_BG, GREEN)
for i in (5, 6): cc[(i, 4)] = (ORANGE_BG, ORANGE)
table(s, LEFT, 186 + 54 * 3 + 28, CW, rows, [3.6, 1.2, 2.0, 1.1, 2.2], row_h=46, size=15, color_cells=cc)
text(s, LEFT, 186 + 54 * 3 + 28 + 46 * 7 + 14, CW, 46,
     "Paired bootstrap chỉ đo dao động do chọn mẫu ảnh test, không đo dao động do seed. Vì vậy hai thay đổi cuối "
     "(lệch ≈ 1,5–2 SD) được kết luận là không giúp, chưa đủ để nói là gây hại.", size=14, color=MUTED)
appendix.append(("ax_stats", s))

# ---------- C. Tái lập Sci Rep ----------
s = new_slide("Phụ lục C", "Tái lập Sci Rep 2026 trên cùng tập test",
              "F1 từng nhãn – cùng cách chia tập nên so sánh trực tiếp được")
rows = [["Nhãn", "EffB3 · nhóm", "ConvNeXt · nhóm", "ConvNeXt · báo", "SwinV2 · báo"]]
for i, l in enumerate(FULL):
    rows.append([l, f4(F1["EB3"][i]), f4(F1["CNX"][i]), f4(F1["PCNX"][i]), f4(F1["PSWIN"][i])])
cc = {}
for i in range(6):
    vals_ = [F1["EB3"][i], F1["CNX"][i], F1["PCNX"][i], F1["PSWIN"][i]]
    for j, v in enumerate(vals_):
        if v == max(vals_): cc[(i + 1, 1 + j)] = ("E3F0FF", NAVY)
table(s, LEFT, 186, 860, rows, [2.6, 2, 2, 2.1, 2], row_h=56, size=15, color_cells=cc)
text(s, LEFT, 186 + 56 * 7 + 14, 860, 110,
     [[("Ô tô đậm: ", {"font": F_BOLD}), "giá trị cao nhất mỗi nhãn."],
      [("Số liệu bài báo: ", {"font": F_BOLD}), "Table 8, đã đối chiếu bản PDF; ngưỡng tối ưu bằng thuật toán bầy đàn, trung bình 5 mô hình 5-fold."],
      [("Macro-F1: ", {"font": F_BOLD}), "bài báo ConvNeXt-T 0,916 · nhóm EffB3 0,910, ConvNeXt tái lập 0,904."]],
     size=13, color=MUTED, spacing=4)
xr = LEFT + 892; wr = RIGHT - xr
box(s, xr, 186, wr, 270)
header(s, xr + 24, 204, wr - 48, "TÁI LẬP MỘT PHẦN")
text(s, xr + 24, 240, wr - 48, 206,
     bullets([("Giữ: ", "ConvNeXt-T, 400 px, Adam 5e-5, BCE + label smoothing 0,2, dropout 0,2"),
              ("Khác: ", "không DropBlock, 1 lần chia thay 5-fold, ngưỡng chọn bằng lưới, augmentation của nhóm"),
              "Dừng sớm ở epoch 11/30 (tốt nhất epoch 5)", "Chênh với bài báo dưới 0,032 ở mọi nhãn"]),
     size=14, color=DARK, spacing=6)
box(s, xr, 476, wr, 230, fill=NAVY, line=None)
header(s, xr + 24, 494, wr - 48, "EFFB3 SO VỚI CONVNEXT-T TÁI LẬP", color="BFDBFE")
text(s, xr + 24, 526, wr - 48, 46, "0,935 vs 0,931", size=28, color=WHITE, font=F_BOLD)
text(s, xr + 24, 576, wr - 48, 124,
     ["Sample-F1 chênh 0,003, cỡ độ lệch giữa các seed; CI 95% chồng lấn → xem như ngang nhau.",
      "EffB3: 10,7 M tham số so với 27,8 M.", "p-value kiểm định cặp: chưa có (cần chạy lại notebook 03)."],
     size=13, color="E0ECFA", spacing=4)
appendix.append(("ax_paper", s))

# ---------- D. Phân tích bổ sung ----------
s = new_slide("Phụ lục D", "Phân tích bổ sung", "Ma trận nhầm lẫn theo nhãn, lỗi theo độ sáng và các phân tích còn thiếu")
image(s, os.path.join(REP, "nham_lan_theo_nhan.png"), LEFT, 180, 600, 526)
xr = LEFT + 624; wr = RIGHT - xr
text(s, xr, 186, wr, 44,
     "Ô (hàng, cột): tỉ lệ ảnh có nhãn thật ở hàng mà dự đoán chứa nhãn ở cột.", size=14, color=MUTED)
box(s, xr, 240, wr, 170)
header(s, xr + 24, 256, wr - 48, "SAMPLE-F1 THEO ĐỘ SÁNG ẢNH (TEST)")
bw3 = (wr - 48 - 32) / 3
for i, (lb, n, v) in enumerate([("Tối", "1.336", "0,951"), ("Trung bình", "1.227", "0,928"), ("Sáng", "1.164", "0,923")]):
    x = xr + 24 + i * (bw3 + 16)
    text(s, x, 292, bw3, 40, v, size=28, color=NAVY, font=F_BOLD, align="c")
    text(s, x, 336, bw3, 22, lb, size=14, color=DARK, font=F_SEMI, align="c")
    text(s, x, 360, bw3, 20, f"{n} ảnh", size=13, color=MUTED, align="c")
text(s, xr + 24, 384, wr - 48, 20, "Chỉ là tương quan, chưa phải nhân quả", size=13, color=MUTED, align="c")
placeholder(s, xr, 430, wr, 128, "Ablation ngưỡng: 0,5 so với ngưỡng tối ưu, có/không fallback\n(tính trên CPU từ preds.csv – chưa có)", size=14)
placeholder(s, xr, 578, wr, 128, "Đường cong huấn luyện loss / val sample-F1\n(cần history.csv của các lượt chạy – chưa tải)", size=14)
appendix.append(("ax_more", s))

# ---------- E. Phân công ----------
s = new_slide("Phụ lục E", "Phân công nhóm", "Nhóm 10 – mỗi thành viên phụ trách một luồng việc")
names = ["Ngọc Long", "Anh Nguyên", "Đức Minh", "Hải Nam"]
cw4 = (CW - 3 * 24) / 4
for i, nm in enumerate(names):
    x = LEFT + i * (cw4 + 24)
    box(s, x, 196, cw4, 500)
    badge(s, x + (cw4 - 80) / 2, 226, 80, nm.split()[-1][0], size=30)
    text(s, x + 16, 326, cw4 - 32, 34, nm, size=22, color=MID, font=F_BOLD, align="c")
    placeholder(s, x + 20, 384, cw4 - 40, 290, "Phần việc:\ncần điền")
appendix.append(("ax_team", s))

# =====================================================================
# Bìa, slide Cảm ơn (giữ từ giữa kỳ), sắp thứ tự
# =====================================================================
s1, s14 = old[0], old[13]
for sh in s1.shapes:
    if sh.has_text_frame and "Cáp Phạm Đinh Thăng" in sh.text_frame.text:
        for p in sh.text_frame.paragraphs:
            for r in p.runs: r.text = r.text.replace("Đinh", "Đình")
text(s1, 80, 150, 600, 36, "BÁO CÁO CUỐI KỲ", size=22, color=BLUE, font=F_BOLD)

order = [s1] + [sl for _, sl in main] + [s14] + [sl for _, sl in appendix]
keep = set(id(x) for x in order)
sldIdLst = prs.slides._sldIdLst
id_by_slide = {}
for sldId in list(sldIdLst):
    id_by_slide[id(prs.part.related_part(sldId.rId).slide)] = sldId
for sldId in list(sldIdLst):
    if id(prs.part.related_part(sldId.rId).slide) not in keep:
        prs.part.drop_rel(sldId.rId); sldIdLst.remove(sldId)
for sldId in list(sldIdLst): sldIdLst.remove(sldId)
for sl in order: sldIdLst.append(id_by_slide[id(sl)])

for n, sl in enumerate(order, 1):
    if sl is s1: continue
    if sl is s14:
        for sh in sl.shapes:
            if sh.has_text_frame and sh.text_frame.text.strip() == "14":
                sh.text_frame.paragraphs[0].runs[0].text = f"{n}"
        continue
    page_no(sl, n)

prs.save(OUT)
print("saved", OUT, "slides:", len(order), "main:", len(main) + 2, "appendix:", len(appendix))
