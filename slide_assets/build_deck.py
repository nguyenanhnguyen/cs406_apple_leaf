# -*- coding: utf-8 -*-
"""Dựng slide cuối kỳ từ CS406.pptx (giữa kỳ). Chạy: python build_deck.py <do_an_dir>"""
import copy, os, sys
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree
from PIL import Image

ROOT = sys.argv[1]
SRC = os.path.join(ROOT, "CS406.pptx")
OUT = os.path.join(ROOT, "CS406_cuoi_ky.pptx")
REP = os.path.join(ROOT, "results", "report")

# ---------------- bảng màu & font (lấy từ slide giữa kỳ) ----------------
DARK = "1E293B"; NAVY = "17476D"; BLUE = "2F88DF"; MID = "1E527F"
SUB = "597183"; BODY = "475569"; MUTED = "64748B"
CARD = "F1F7FE"; CARD_LN = "D6E6FA"; WHITE = "FFFFFF"
GREEN = "15803D"; GREEN_BG = "E8F5EC"; ORANGE = "C2410C"; ORANGE_BG = "FFF1E6"
GREY_BG = "F1F5F9"
F_REG, F_MED, F_SEMI, F_BOLD = "Montserrat", "Montserrat Medium", "Montserrat Semi-Bold", "Montserrat Bold"
LEFT, RIGHT = 68, 1372            # lề trái/phải nội dung (pt)
CW = RIGHT - LEFT                  # 1304

def rgb(h): return RGBColor.from_string(h)

prs = Presentation(SRC)
SW, SH = prs.slide_width, prs.slide_height
BLANK = [l for l in prs.slide_layouts if l.name == "Blank"][0]
old = list(prs.slides)

# ---------- lấy phần trang trí từ slide 12 giữa kỳ ----------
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

def text(slide, x, y, w, h, paras, size=16, color=BODY, font=F_REG, align="l", anchor="t",
         spacing=None, wrap=True, name=None):
    """paras: str | list[para]; para: str | list[run]; run: str | (str, dict)"""
    tb = slide.shapes.add_textbox(P(x), P(y), P(w), P(h))
    if name: tb.name = name
    tf = tb.text_frame; tf.word_wrap = wrap
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    if isinstance(paras, str): paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        popt = {}
        if isinstance(para, dict): popt = para; para = para["runs"]
        if isinstance(para, str): para = [para]
        if spacing: p.space_after = P(spacing)
        if popt.get("bullet"):
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(Pt(18)))); pPr.set("indent", str(int(-Pt(18))))
            bf = etree.SubElement(pPr, qn("a:buFont")); bf.set("typeface", "Arial")
            bc = etree.SubElement(pPr, qn("a:buChar")); bc.set("char", "•")
        if popt.get("before"): p.space_before = P(popt["before"])
        for run in para:
            t, o = (run, {}) if isinstance(run, str) else run
            r = p.add_run(); r.text = t
            f = r.font; f.size = P(o.get("size", size)); f.name = o.get("font", font)
            f.bold = o.get("font", font) in (F_BOLD, F_SEMI) or o.get("bold", False)
            f.italic = o.get("italic", False)
            f.color.rgb = rgb(o.get("color", color))
    return tb

def box(slide, x, y, w, h, fill=CARD, line=CARD_LN, radius=0.06, shape=MSO_SHAPE.ROUNDED_RECTANGLE, lw=1, name=None):
    s = slide.shapes.add_shape(shape, P(x), P(y), P(w), P(h))
    if name: s.name = name
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE: s.adjustments[0] = radius
    if fill: s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    else: s.fill.background()
    if line: s.line.color.rgb = rgb(line); s.line.width = P(lw)
    else: s.line.fill.background()
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s

def badge(slide, x, y, d, label, fill=BLUE, color=WHITE, size=16):
    s = box(slide, x, y, d, d, fill=fill, line=None, shape=MSO_SHAPE.OVAL)
    tf = s.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = label; r.font.size = P(size); r.font.name = F_BOLD; r.font.bold = True
    r.font.color.rgb = rgb(color)
    return s

def arrow(slide, x, y, w=26, h=26, color=BLUE):
    s = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, P(x), P(y), P(w), P(h))
    s.fill.solid(); s.fill.fore_color.rgb = rgb(color); s.line.fill.background(); s.shadow.inherit = False
    return s

def image(slide, path, x, y, w=None, h=None):
    iw, ih = Image.open(path).size
    if w and h:  # vừa khung, giữ tỉ lệ, căn giữa
        sc = min(w / iw, h / ih); ww, hh = iw * sc, ih * sc
        return slide.shapes.add_picture(path, P(x + (w - ww) / 2), P(y + (h - hh) / 2), P(ww), P(hh))
    if w: return slide.shapes.add_picture(path, P(x), P(y), P(w), P(w * ih / iw))
    return slide.shapes.add_picture(path, P(x), P(y), P(h * iw / ih), P(h))

def placeholder(slide, x, y, w, h, msg):
    s = box(slide, x, y, w, h, fill=GREY_BG, line="94A3B8", radius=0.04)
    s.line.dash_style = 4  # dash
    text(slide, x + 24, y, w - 48, h, msg, size=16, color=MUTED, font=F_SEMI, align="c", anchor="m")

def table(slide, x, y, w, rows, col_w, row_h=34, size=14, head_fill=NAVY, zebra=True,
          bold_rows=(), color_cells=None, align=None, head_h=None):
    nr, nc = len(rows), len(rows[0])
    hh = head_h or row_h
    gs = slide.shapes.add_table(nr, nc, P(x), P(y), P(w), P(row_h * (nr - 1) + hh))
    tbl = gs.table
    tblPr = tbl._tbl.tblPr
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is not None: sid.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # No Style, Table Grid
    tot = sum(col_w)
    for j, cw in enumerate(col_w): tbl.columns[j].width = P(w * cw / tot)
    for i in range(nr):
        tbl.rows[i].height = P(hh if i == 0 else row_h)
        for j in range(nc):
            c = tbl.cell(i, j); c.margin_left = c.margin_right = P(8); c.margin_top = c.margin_bottom = P(2)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            val = rows[i][j]
            fill = head_fill if i == 0 else (("F7FAFE" if i % 2 == 0 else WHITE) if zebra else WHITE)
            col = WHITE if i == 0 else DARK
            fnt = F_BOLD if (i == 0 or i in bold_rows) else F_REG
            if color_cells and (i, j) in color_cells:
                fill, col = color_cells[(i, j)]
                fnt = F_BOLD
            c.fill.solid(); c.fill.fore_color.rgb = rgb(fill)
            tf = c.text_frame; tf.word_wrap = True
            p = tf.paragraphs[0]
            a = (align[j] if align and j < len(align) else ("l" if j == 0 else "c"))
            p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[a]
            r = p.add_run(); r.text = str(val)
            r.font.size = P(size); r.font.name = fnt; r.font.bold = fnt == F_BOLD; r.font.color.rgb = rgb(col)
            # viền mảnh màu xám nhạt
            tcPr = c._tc.get_or_add_tcPr()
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
    if labels:
        plot.has_data_labels = True; dl = plot.data_labels
        dl.number_format = fmt; dl.number_format_is_linked = False
        dl.font.size = P(label_size or size - 1); dl.font.name = F_SEMI; dl.font.color.rgb = rgb(DARK)
        dl.position = XL_LABEL_POSITION.OUTSIDE_END
    return gf

PAGE = {}
def new_slide(kicker, title, subtitle=None, ring=True):
    s = prs.slides.add_slide(BLANK)
    add_deco(s, ring)
    if kicker:
        text(s, LEFT, 40, 900, 22, kicker.upper(), size=15, color=BLUE, font=F_BOLD)
    text(s, LEFT, 66, 1150, 60, title, size=40, color=DARK, font=F_BOLD, anchor="m")
    if subtitle:
        text(s, LEFT, 130, 1150, 28, subtitle, size=19, color=SUB, font=F_REG)
    return s

def page_no(slide, n):
    text(slide, 1300, 752, 72, 26, f"{n:02d}", size=18, color="4A5772", font=F_SEMI, align="r")

# =====================================================================
# Dữ liệu kết quả (từ results/report)
# =====================================================================
LBL = ["healthy", "scab", "frog_eye", "rust", "complex", "powdery"]
F1 = {  # F1 từng nhãn trên test
    "A3": [0.6897, 0.6139, 0.5428, 0.7113, 0.5525, 0.7107],
    "R18": [0.9751, 0.9030, 0.8691, 0.9156, 0.7119, 0.9490],
    "EB3": [0.9855, 0.9192, 0.9034, 0.9415, 0.7450, 0.9683],
    "CNX": [0.9871, 0.9188, 0.8931, 0.9233, 0.7366, 0.9650],
    "PCNX": [0.9921, 0.9341, 0.9022, 0.9327, 0.7680, 0.9679],
    "PSWIN": [0.9904, 0.9341, 0.9052, 0.9331, 0.7672, 0.9667],
}
def f3(v): return f"{v:.3f}".replace(".", ",")
def f4(v): return f"{v:.4f}".replace(".", ",")

slides_new = []   # (key, slide)

# ---------- S2: Nội dung trình bày ----------
s = new_slide(None, "Nội dung trình bày", "Báo cáo cuối kỳ tập trung vào phương pháp chính và kết quả thực nghiệm")
items = [("Giới thiệu bài toán, mục tiêu", "Bài toán đa nhãn, dữ liệu FGVC8"),
         ("Nghiên cứu liên quan, câu hỏi nghiên cứu", "Khoảng trống và bốn câu hỏi RQ1–RQ4"),
         ("Phương pháp thực hiện", "Kiến trúc hệ thống, EfficientNet-B3, chọn ngưỡng"),
         ("Dữ liệu và đánh giá", "Chia tập Sci Rep, độ đo, kiểm định"),
         ("Kết quả", "Trả lời từng câu hỏi nghiên cứu"),
         ("Kết luận và hướng phát triển", "Đóng góp, hạn chế, việc tiếp theo"),
         ("Tài liệu tham khảo", "")]
cw, chh = 632, 96
for i, (t, d) in enumerate(items):
    col, row = i % 2, i // 2
    x = LEFT + col * (cw + 40); y = 200 + row * (chh + 22)
    box(s, x, y, cw, chh)
    badge(s, x + 24, y + (chh - 52) / 2, 52, f"{i+1}")
    text(s, x + 96, y + 18, cw - 120, 30, t, size=21, color=MID, font=F_BOLD)
    if d: text(s, x + 96, y + 54, cw - 120, 26, d, size=16, color=BODY)
slides_new.append(("agenda", s))

# ---------- S6: Nghiên cứu liên quan ----------
s = new_slide("2. Nghiên cứu liên quan", "Nghiên cứu liên quan và khoảng trống",
              "Các công trình trên bộ dữ liệu Plant Pathology tập trung vào kiến trúc mô hình")
rows = [["Công trình", "Cách tiếp cận", "Kết quả / trọng tâm"],
        ["Thapa et al. (2020)", "Bộ dữ liệu Plant Pathology 2020, CNN baseline", "Đặt nền bài toán bệnh lá táo ngoài thực địa"],
        ["Challenge FGVC8 (2021)", "18.632 ảnh, 6 nhãn, tập test ẩn trên Kaggle", "Top Private Mean F1 = 0,883"],
        ["Vora & Padalia (2022)", "Ensemble Xception + InceptionResNet + MobileNet", "Tự chia tập, khó so sánh trực tiếp"],
        ["Toutounchian et al. (2026)", "So sánh CNN và Transformer (ConvNeXt-T, SwinV2-T)", "Công bố cách chia tập; complex thấp nhất (F1 ≈ 0,77)"]]
table(s, LEFT, 186, CW, rows, [3.2, 5.6, 5.2], row_h=62, size=16, align="lll")
gy = 186 + 62 * 5 + 30
box(s, LEFT, gy, CW, 118, fill=ORANGE_BG, line="F9C9A6")
text(s, LEFT + 28, gy + 16, 220, 28, "KHOẢNG TRỐNG", size=17, color=ORANGE, font=F_BOLD)
text(s, LEFT + 28, gy + 46, CW - 56, 64,
     ["Vai trò của xử lý ảnh (tăng cường, tiền xử lý, cắt vùng lá) khi kết hợp với CNN và độ tin cậy thống kê "
      "của các khác biệt chưa được đánh giá có đối chứng trên cùng một cách chia tập."],
     size=18, color=DARK, font=F_MED)
slides_new.append(("related", s))

# ---------- S7: Câu hỏi nghiên cứu ----------
s = new_slide("2. Nghiên cứu liên quan", "Câu hỏi nghiên cứu",
              "Mỗi nhóm thực nghiệm được thiết kế để trả lời một câu hỏi")
rqs = [("Q1", "Đặc trưng thủ công màu – kết cấu so với CNN học đặc trưng: chênh lệch bao nhiêu, ở nhãn nào?"),
       ("Q2", "Tiền xử lý ảnh (CLAHE, gamma, gray-world, cắt vùng lá) có giúp không, và có khác nhau giữa SVM với CNN?"),
       ("Q3", "Với CNN, yếu tố nào quan trọng: kiến trúc, độ phân giải đầu vào hay tăng cường dữ liệu?"),
       ("Q4", "Mô hình yếu ở đâu (nhãn complex, ảnh đa nhãn) và có giữ được hiệu năng trên tập test ẩn?")]
for i, (q, t) in enumerate(rqs):
    y = 196 + i * 128
    box(s, LEFT, y, CW, 106)
    badge(s, LEFT + 28, y + 21, 64, q, fill="14B8A6", size=20)
    text(s, LEFT + 120, y, CW - 150, 106, t, size=22, color=DARK, font=F_SEMI, anchor="m")
slides_new.append(("rq", s))

# ---------- S8: Kiến trúc hệ thống ----------
s = new_slide("3. Phương pháp thực hiện", "Kiến trúc tổng thể hệ thống",
              "Cùng một chuỗi xử lý cho huấn luyện, đánh giá, nộp Kaggle và demo")
steps = [("Ảnh RGB", "Ảnh lá táo\nkích thước bất kỳ"),
         ("Chuẩn hoá ảnh", "Cạnh dài 640 px\nJPEG q92 (như train)"),
         ("Tiền xử lý", "Tuỳ chọn: CLAHE,\ngamma, gray-world"),
         ("EfficientNet-B3", "Pretrained ImageNet\nđầu vào 384 × 384"),
         ("6 đầu sigmoid", "Xác suất p_k\ncho từng nhãn"),
         ("Ngưỡng t_k", "Chọn trên val\n+ fallback"),
         ("Tập nhãn", "vd. scab +\nfrog_eye_leaf_spot")]
n = len(steps); aw = 22; bw = (CW - (n - 1) * (aw + 12)) / n; by = 196; bh = 150
for i, (t, d) in enumerate(steps):
    x = LEFT + i * (bw + aw + 12)
    main = i in (3, 5)
    box(s, x, by, bw, bh, fill=NAVY if main else CARD, line=None if main else CARD_LN)
    text(s, x + 10, by + 18, bw - 20, 30, t, size=16, color=WHITE if main else MID, font=F_BOLD, align="c")
    text(s, x + 10, by + 62, bw - 20, 70, d.split("\n"), size=13, color="DCEBFA" if main else BODY, align="c")
    if i < n - 1: arrow(s, x + bw + 6, by + bh / 2 - 11, aw, 22)
# hàng dưới: huấn luyện / đánh giá / triển khai
cols = [("HUẤN LUYỆN", ["Rà soát ảnh trùng, loại ảnh mâu thuẫn nhãn", "Chia tập theo Sci Rep 2026",
                        "Chọn epoch tốt nhất theo val sample-F1"]),
        ("ĐÁNH GIÁ", ["Chọn ngưỡng từng nhãn trên val rồi khoá", "Test: CI 95% bootstrap, kiểm định cặp",
                      "Grad-CAM và phân tích lỗi"]),
        ("TRIỂN KHAI", ["Notebook 04: submission.csv (Internet tắt)", "Late submission trên test ẩn của Kaggle",
                        "Demo web: tải ảnh → nhãn + xác suất"])]
cw3 = (CW - 2 * 32) / 3; yy = 396
for i, (h, lines) in enumerate(cols):
    x = LEFT + i * (cw3 + 32)
    box(s, x, yy, cw3, 300)
    text(s, x + 26, yy + 22, cw3 - 52, 26, h, size=17, color=BLUE, font=F_BOLD)
    text(s, x + 26, yy + 66, cw3 - 52, 220, [{"runs": [l], "bullet": True} for l in lines],
         size=18, color=DARK, spacing=16)
slides_new.append(("arch", s))

# ---------- S9: Phương pháp chính ----------
s = new_slide("3. Phương pháp thực hiện", "Phương pháp chính: fine-tune EfficientNet-B3",
              "Học chuyển giao từ ImageNet, thay lớp phân loại bằng 6 đầu ra sigmoid độc lập")
lw_ = 400
box(s, LEFT, 186, lw_, 520)
text(s, LEFT + 28, 208, lw_ - 56, 28, "KIẾN TRÚC", size=17, color=BLUE, font=F_BOLD)
kv = [("10,7 M", "tham số"), ("384 px", "kích thước đầu vào"), ("6", "đầu ra sigmoid (BCE)")]
for i, (k, v) in enumerate(kv):
    yv = 256 + i * 100
    text(s, LEFT + 28, yv, lw_ - 56, 46, k, size=36, color=NAVY, font=F_BOLD)
    text(s, LEFT + 28, yv + 48, lw_ - 56, 24, v, size=15, color=BODY)
text(s, LEFT + 28, 566, lw_ - 56, 120,
     ["Compound scaling cân bằng độ sâu, độ rộng và độ phân giải; khối MBConv nhẹ, phù hợp ảnh lớn."],
     size=16, color=DARK, font=F_MED, anchor="b")
x2 = LEFT + lw_ + 32; w2 = CW - lw_ - 32
rows = [["Thành phần", "Thiết lập"],
        ["Tăng cường dữ liệu", "RandomResizedCrop (0,75–1), lật ngang/dọc, xoay ±15°, ColorJitter"],
        ["Hàm mất mát", "Binary cross-entropy cho 6 nhãn"],
        ["Tối ưu", "AdamW, lr 2e-4, weight decay 1e-4, warmup 1 epoch"],
        ["Lịch huấn luyện", "Tối đa 15 epoch, dừng sớm sau 4 epoch không cải thiện"],
        ["Batch / phần cứng", "24 ảnh, mixed precision, GPU T4 (≈ 95 phút)"],
        ["Chọn checkpoint", "Epoch có sample-F1 cao nhất trên validation (epoch 12)"]]
table(s, x2, 186, w2, rows, [2.6, 6.4], row_h=60, size=16, align="ll")
text(s, x2, 186 + 60 * 7 + 22, w2, 60,
     [[("Vì sao chọn: ", {"font": F_BOLD, "color": MID}),
       ("tốt nhất trong thiết kế 2 × 2; ngang ConvNeXt-T với số tham số ít hơn 2,6 lần.", {})]],
     size=16, color=DARK)
slides_new.append(("method", s))

# ---------- S10: Ngưỡng ----------
s = new_slide("3. Phương pháp thực hiện", "Từ xác suất đến tập nhãn",
              "Ngưỡng riêng cho từng nhãn, chọn trên validation rồi giữ cố định khi đánh giá test", ring=False)
box(s, LEFT, 186, 560, 520)
text(s, LEFT + 28, 208, 500, 28, "QUY TẮC GÁN NHÃN", size=17, color=BLUE, font=F_BOLD)
box(s, LEFT + 28, 250, 504, 86, fill=WHITE, line=CARD_LN)
text(s, LEFT + 28, 250, 504, 86, "ŷ_k = 1  nếu  p_k ≥ t_k", size=28, color=NAVY, font=F_BOLD, align="c", anchor="m")
text(s, LEFT + 28, 356, 504, 330,
     [{"runs": [("t_k ", {"font": F_BOLD}), "quét từ 0,05 đến 0,95 trên val, chọn giá trị tối đa F1 của nhãn k"], "bullet": True},
      {"runs": [("Fallback: ", {"font": F_BOLD}), "nếu không nhãn nào vượt ngưỡng, gán nhãn có p_k lớn nhất (mỗi lá luôn có ít nhất 1 nhãn)"], "bullet": True},
      {"runs": [("complex ", {"font": F_BOLD}), "có ngưỡng thấp nhất (0,16): nhãn hiếm, mô hình ít tự tin, hạ ngưỡng để không bỏ sót"], "bullet": True}],
     size=18, color=DARK, spacing=18)
bar_chart(s, LEFT + 592, 186, CW - 592, 400, LBL, [("Ngưỡng", [0.77, 0.74, 0.64, 0.64, 0.16, 0.31])],
          ["2F88DF"], vmin=0, vmax=1, legend=False, size=14)
text(s, LEFT + 592, 592, CW - 592, 24, "Ngưỡng chọn trên validation – effb3_384", size=14, color=MUTED, align="c")
placeholder(s, LEFT + 592, 630, CW - 592, 76, "Ablation ngưỡng 0,5 so với ngưỡng tối ưu và có/không fallback: chưa có số liệu")
slides_new.append(("thr", s))

# ---------- S11: Dữ liệu và giao thức ----------
s = new_slide("4. Dữ liệu và đánh giá", "Dữ liệu và giao thức đánh giá",
              "Chia tập theo Sci Rep 2026 để so sánh trực tiếp với bài báo")
stats = [("13.005", "Train"), ("1.858", "Validation"), ("3.727", "Test"), ("42", "Ảnh bị loại")]
sw4 = (CW - 3 * 24) / 4
for i, (v, l) in enumerate(stats):
    x = LEFT + i * (sw4 + 24)
    box(s, x, 186, sw4, 118, fill=NAVY if i == 2 else CARD, line=None if i == 2 else CARD_LN)
    text(s, x, 200, sw4, 52, v, size=40, color=WHITE if i == 2 else NAVY, font=F_BOLD, align="c")
    text(s, x, 258, sw4, 28, l, size=17, color="DCEBFA" if i == 2 else BODY, font=F_SEMI, align="c")
hw = (CW - 32) / 2
box(s, LEFT, 330, hw, 376)
text(s, LEFT + 28, 352, hw - 56, 26, "RÀ SOÁT DỮ LIỆU", size=17, color=BLUE, font=F_BOLD)
text(s, LEFT + 28, 394, hw - 56, 300,
     [{"runs": ["27 cặp ảnh trùng nội dung (54 ảnh), phát hiện bằng hash"], "bullet": True},
      {"runs": ["Loại 32 ảnh mâu thuẫn nhãn và 10 ảnh trùng với tập test"], "bullet": True},
      {"runs": ["Giữ 12 ảnh mâu thuẫn trong test (gắn cờ) để giữ nguyên tập test của bài báo"], "bullet": True},
      {"runs": ["Kiểm tra rò rỉ: không nhóm ảnh trùng nào nằm ở hai tập"], "bullet": True}],
     size=18, color=DARK, spacing=18)
x2 = LEFT + hw + 32
box(s, x2, 330, hw, 376)
text(s, x2 + 28, 352, hw - 56, 26, "ĐỘ ĐO VÀ KIỂM ĐỊNH", size=17, color=BLUE, font=F_BOLD)
text(s, x2 + 28, 394, hw - 56, 300,
     [{"runs": [("Sample-wise F1 ", {"font": F_BOLD}), "(chính), macro-F1, F1 từng nhãn, exact match"], "bullet": True},
      {"runs": ["Khoảng tin cậy 95%: bootstrap 1.000 lần trên test"], "bullet": True},
      {"runs": ["So sánh hai mô hình: paired bootstrap 2.000 lần"], "bullet": True},
      {"runs": ["3 seed cho mô hình cơ sở và mô hình cuối để đo độ dao động"], "bullet": True},
      {"runs": ["Kaggle late submission: tập test ẩn của cuộc thi"], "bullet": True}],
     size=18, color=DARK, spacing=18)
slides_new.append(("data", s))

# ---------- S12: Kết quả tổng quan ----------
s = new_slide("5. Kết quả", "Kết quả tổng quan", "Cùng tập test 3.727 ảnh; ngưỡng chọn trên validation")
rows = [["Mô hình", "Val", "Test sample-F1 [CI 95%]", "Macro-F1", "Kaggle Private"],
        ["Màu + kết cấu + SVM (A3)", "0,636", "0,633 [0,620–0,645]", "0,637", "0,422"],
        ["ResNet18 – 256 px", "0,915", "0,915 [0,907–0,922]", "0,887", "0,794"],
        ["EfficientNet-B3 – 384 px", "0,942", "0,935 [0,928–0,941]", "0,911", "0,823"],
        ["ConvNeXt-T – 400 px (tái lập)", "0,942", "0,931 [0,925–0,937]", "0,904", "–"]]
hl = {(3, j): ("E3F0FF", NAVY) for j in range(5)}
table(s, LEFT, 186, 880, rows, [3.6, 1.1, 2.8, 1.4, 1.7], row_h=58, size=15, color_cells=hl)
text(s, LEFT, 186 + 58 * 5 + 14, 880, 24, "Kaggle Private của ConvNeXt: không nộp.  Top Private của cuộc thi: 0,883.",
     size=14, color=MUTED)
sx = LEFT + 880 + 32; swd = CW - 880 - 32
cards = [("0,935", "Test sample-F1 của mô hình cuối", NAVY, WHITE),
         ("0,933 ± 0,003", "Trung bình 3 seed", CARD, NAVY),
         ("+0,28", "So với đặc trưng thủ công", GREEN_BG, GREEN)]
for i, (v, l, f, c) in enumerate(cards):
    y = 186 + i * 124
    box(s, sx, y, swd, 108, fill=f, line=None)
    text(s, sx + 24, y + 14, swd - 48, 48, v, size=34, color=c, font=F_BOLD)
    text(s, sx + 24, y + 66, swd - 48, 26, l, size=15, color=WHITE if f == NAVY else BODY, font=F_SEMI)
box(s, LEFT, 580, CW, 126, fill=GREY_BG, line=None)
text(s, LEFT + 28, 596, CW - 56, 100,
     [[("Đọc kết quả: ", {"font": F_BOLD, "color": MID}),
       ("thứ hạng SVM < ResNet18 < EfficientNet-B3 giữ nguyên trên val, test và Kaggle. "
        "EfficientNet-B3 và ConvNeXt-T chênh 0,003, nằm trong độ dao động giữa các seed.", {})]],
     size=17, color=DARK, anchor="m")
slides_new.append(("overview", s))

# ---------- S13: RQ1 ----------
s = new_slide("5. Kết quả · Q1", "Đặc trưng thủ công so với CNN",
              "F1 từng nhãn trên test – CNN vượt trội ở mọi nhãn", ring=False)
bar_chart(s, LEFT, 176, 860, 520, LBL,
          [("Màu + kết cấu + SVM", F1["A3"]), ("ResNet18 256", F1["R18"]), ("EfficientNet-B3 384", F1["EB3"])],
          ["F59E0B", "93C5FD", "1D4ED8"], vmin=0.4, vmax=1.0, size=13, gap=70, label_size=10)
sx = LEFT + 892; swd = CW - 892
kp = [("+0,282", "sample-F1 (ResNet18 so với SVM)\nCI 95% [0,268–0,296], p < 0,001"),
      ("+0,33", "frog_eye_leaf_spot – nhãn hưởng lợi nhiều nhất"),
      ("+0,09", "ghép màu + kết cấu so với từng loại riêng (A1 0,540; A2 0,539)")]
for i, (v, l) in enumerate(kp):
    y = 186 + i * 140
    box(s, sx, y, swd, 124)
    text(s, sx + 24, y + 14, swd - 48, 44, v, size=32, color=NAVY, font=F_BOLD)
    text(s, sx + 24, y + 62, swd - 48, 56, l.split("\n"), size=14, color=BODY)
text(s, sx, 610, swd, 90,
     ["SVM yếu nhất ở frog_eye (0,54) và complex (0,55): đặc trưng thống kê trên toàn ảnh không tách được vết bệnh nhỏ khỏi nền."],
     size=14, color=DARK, font=F_MED)
slides_new.append(("rq1", s))

# ---------- S14: RQ2 ----------
s = new_slide("5. Kết quả · Q2", "Tiền xử lý: CLAHE giúp nhẹ SVM, không giúp CNN",
              "Sàng lọc trên SVM (A3), sau đó áp phép tốt nhất (CLAHE) lên EfficientNet-B3")
rows = [["Phép tiền xử lý", "SVM val", "SVM test", "Δ test", "ms/ảnh"],
        ["Không xử lý", "0,636", "0,633", "–", "0"],
        ["CLAHE (kênh L)", "0,649", "0,641", "+0,008", "4,5"],
        ["Cắt vùng lá (HSV)", "0,636", "0,633", "0,000", "5,6"],
        ["Gamma tự động", "0,625", "0,622", "−0,011", "1,5"],
        ["Gray-world", "0,614", "0,617", "−0,015", "9,3"]]
cc = {(2, 3): (GREEN_BG, GREEN), (4, 3): (ORANGE_BG, ORANGE), (5, 3): (ORANGE_BG, ORANGE)}
table(s, LEFT, 186, 700, rows, [3.0, 1.3, 1.3, 1.3, 1.2], row_h=52, size=15, color_cells=cc)
box(s, LEFT, 186 + 52 * 6 + 24, 700, 172, fill=CARD)
yb = 186 + 52 * 6 + 24
text(s, LEFT + 24, yb + 16, 652, 26, "TRÊN CNN (EFFICIENTNET-B3 384)", size=16, color=BLUE, font=F_BOLD)
text(s, LEFT + 24, yb + 50, 652, 40, [[("0,935 → 0,929", {"font": F_BOLD, "size": 26, "color": ORANGE}),
                                     ("   CLAHE: −0,006", {"font": F_SEMI, "size": 18, "color": ORANGE})]], size=18)
text(s, LEFT + 24, yb + 100, 652, 60,
     ["Mức giảm cỡ 2 lần độ lệch giữa các seed: kết luận là không cải thiện, có xu hướng giảm nhẹ."],
     size=15, color=DARK)
xr = LEFT + 732; wr = CW - 732
placeholder(s, xr, 186, wr, 250, "Hình trước/sau tiền xử lý\n(cs406_01/figures/tien_xu_ly_truoc_sau.png – chưa tải về)")
text(s, xr, 462, wr, 240,
     [{"runs": [("Vì sao CNN không hưởng lợi: ", {"font": F_BOLD}),
                "augmentation có ColorJitter đã giúp mạng bền với thay đổi màu và độ sáng; CLAHE làm lệch phân bố màu so với ảnh ImageNet."], "bullet": True},
      {"runs": [("Cắt vùng lá thất bại: ", {"font": F_BOLD}),
                "chỉ 0,3% ảnh cắt được vì nền cũng là lá xanh, nên kết quả trùng ảnh gốc."], "bullet": True}],
     size=15, color=DARK, spacing=12)
slides_new.append(("rq2", s))

# ---------- S15: RQ3 ----------
s = new_slide("5. Kết quả · Q3", "Kiến trúc, độ phân giải và tăng cường dữ liệu",
              "Thiết kế 2 × 2 kiến trúc × độ phân giải, cộng một đối chứng không tăng cường dữ liệu")
gx, gy, cwg, chg = LEFT + 190, 236, 250, 150
text(s, gx, 190, cwg, 30, "256 px", size=18, color=MID, font=F_BOLD, align="c")
text(s, gx + cwg + 24, 190, cwg, 30, "384 px", size=18, color=MID, font=F_BOLD, align="c")
vals = [[("0,915", "ResNet18 256"), ("0,926", "ResNet18 384")], [("0,924", "EffB3 256"), ("0,935", "EffB3 384")]]
for r, arch in enumerate(["ResNet18", "EfficientNet-B3"]):
    text(s, LEFT, gy + r * (chg + 24), 176, chg, arch, size=18, color=MID, font=F_BOLD, anchor="m")
    for c in range(2):
        x = gx + c * (cwg + 24); y = gy + r * (chg + 24)
        best = r == 1 and c == 1
        box(s, x, y, cwg, chg, fill=NAVY if best else CARD, line=None if best else CARD_LN)
        text(s, x, y + 34, cwg, 56, vals[r][c][0], size=40, color=WHITE if best else NAVY, font=F_BOLD, align="c")
        text(s, x, y + 96, cwg, 24, "test sample-F1", size=14, color="DCEBFA" if best else BODY, align="c")
text(s, gx, gy + 2 * chg + 48 + 8, 2 * cwg + 24, 56,
     ["Tăng độ phân giải: +0,011 ở cả hai mạng (p ≤ 0,001)", "Đổi kiến trúc: +0,009 ở cả hai độ phân giải (p ≤ 0,004)"],
     size=15, color=DARK, font=F_SEMI)
xr = LEFT + 760; wr = CW - 760
box(s, xr, 186, wr, 300)
text(s, xr + 28, 206, wr - 56, 26, "TĂNG CƯỜNG DỮ LIỆU", size=17, color=BLUE, font=F_BOLD)
text(s, xr + 28, 246, wr - 56, 50, [[("0,926 → 0,935", {"font": F_BOLD, "size": 30, "color": GREEN}),
                                    ("   +0,009", {"font": F_SEMI, "size": 20, "color": GREEN})]], size=20)
text(s, xr + 28, 306, wr - 56, 170,
     [{"runs": ["Val sample-F1: 0,934 khi không augmentation, 0,942 khi có"], "bullet": True},
      {"runs": ["frog_eye +0,023 (p < 0,001)"], "bullet": True},
      {"runs": ["Lưu ý: bản không augmentation đạt tốt nhất ở epoch cuối (15), có thể chưa hội tụ"], "bullet": True}],
     size=16, color=DARK, spacing=14)
box(s, xr, 506, wr, 200, fill=GREY_BG, line=None)
text(s, xr + 28, 524, wr - 56, 26, "CHI PHÍ HUẤN LUYỆN (GPU T4)", size=16, color=MID, font=F_BOLD)
text(s, xr + 28, 560, wr - 56, 140,
     ["ResNet18 256: 41 phút  ·  384: 84 phút", "EffB3 256: 53 phút  ·  384: 95 phút",
      "Độ phân giải 384 px tốn gần gấp đôi thời gian"], size=16, color=DARK, spacing=12)
slides_new.append(("rq3", s))

# ---------- S16: Tái lập Sci Rep ----------
s = new_slide("5. Kết quả · So sánh bài báo", "Tái lập Sci Rep 2026 trên cùng tập test",
              "F1 từng nhãn – cùng cách chia tập nên so sánh trực tiếp được")
rows = [["Nhãn", "EffB3 384 (nhóm)", "ConvNeXt-T (nhóm)", "ConvNeXt-T (bài báo)", "SwinV2-T (bài báo)"]]
full = ["healthy", "scab", "frog_eye_leaf_spot", "rust", "complex", "powdery_mildew"]
for i, l in enumerate(full):
    rows.append([l, f4(F1["EB3"][i]), f4(F1["CNX"][i]), f4(F1["PCNX"][i]), f4(F1["PSWIN"][i])])
cc = {}
for i in range(6):
    vals_ = [F1["EB3"][i], F1["CNX"][i], F1["PCNX"][i], F1["PSWIN"][i]]
    j = 1 + vals_.index(max(vals_)); cc[(i + 1, j)] = ("E3F0FF", NAVY)
table(s, LEFT, 186, 860, rows, [2.6, 2, 2, 2.1, 2], row_h=56, size=15, color_cells=cc)
text(s, LEFT, 186 + 56 * 7 + 14, 860, 40,
     "Ô tô đậm: giá trị cao nhất mỗi nhãn. Số liệu bài báo lấy từ Table 8, cần đối chiếu lại với bản toàn văn.",
     size=13, color=MUTED)
xr = LEFT + 892; wr = CW - 892
box(s, xr, 186, wr, 230)
text(s, xr + 24, 204, wr - 48, 26, "TÁI LẬP MỘT PHẦN", size=16, color=BLUE, font=F_BOLD)
text(s, xr + 24, 240, wr - 48, 170,
     [{"runs": ["Cùng cấu hình chính: ConvNeXt-T, 400 px, Adam 5e-5, label smoothing 0,2"], "bullet": True},
      {"runs": ["Dừng sớm ở epoch 11/30 (tốt nhất epoch 5)"], "bullet": True},
      {"runs": ["Chênh với bài báo dưới 0,032 ở mọi nhãn"], "bullet": True}],
     size=14, color=DARK, spacing=8)
box(s, xr, 436, wr, 270, fill=NAVY, line=None)
text(s, xr + 24, 456, wr - 48, 26, "EFFB3 SO VỚI CONVNEXT-T", size=16, color="BFDBFE", font=F_BOLD)
text(s, xr + 24, 492, wr - 48, 50, "0,935 vs 0,931", size=30, color=WHITE, font=F_BOLD)
text(s, xr + 24, 548, wr - 48, 150,
     ["Chênh 0,003 < độ lệch giữa các seed → xem như ngang nhau.",
      "EffB3: 10,7 M tham số so với 27,8 M.", "p-value kiểm định cặp: chưa có (cần chạy lại notebook 03)."],
     size=14, color="E0ECFA", spacing=6)
slides_new.append(("paper", s))

# ---------- S17: Seed & thống kê ----------
s = new_slide("5. Kết quả · Độ tin cậy", "Độ ổn định theo seed và ý nghĩa thống kê",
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
     ["Paired bootstrap chỉ đo dao động do chọn mẫu ảnh test, không đo dao động do seed. Vì vậy hai cải tiến cuối "
      "(lệch ≈ 1,5–2 SD) được kết luận là không giúp, chưa đủ để nói là gây hại."], size=14, color=MUTED)
slides_new.append(("stats", s))

# ---------- S18: RQ4 ----------
s = new_slide("5. Kết quả · Q4", "Nhãn yếu và ảnh đa nhãn",
              "complex và ảnh có nhiều bệnh là hai điểm yếu chính của mô hình cuối")
rows = [["Nhãn", "Số ảnh", "Precision", "Recall", "F1"],
        ["healthy", "925", "0,979", "0,992", "0,986"], ["scab", "1.142", "0,932", "0,906", "0,919"],
        ["frog_eye_leaf_spot", "870", "0,893", "0,914", "0,903"], ["rust", "416", "0,936", "0,947", "0,942"],
        ["complex", "431", "0,719", "0,773", "0,745"], ["powdery_mildew", "254", "0,976", "0,961", "0,968"]]
cc = {(5, j): (ORANGE_BG, ORANGE) for j in range(5)}
table(s, LEFT, 186, 700, rows, [3, 1.3, 1.5, 1.4, 1.2], row_h=52, size=15, color_cells=cc)
text(s, LEFT, 186 + 52 * 7 + 12, 700, 24, "effb3_384 trên test, ngưỡng chọn trên validation", size=13, color=MUTED)
xr = LEFT + 732; wr = CW - 732; hw2 = (wr - 24) / 2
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
text(s, xr + 24, 458, wr - 48, 24, "CÓ CẢI THIỆN ĐƯỢC NHÃN YẾU?", size=16, color=BLUE, font=F_BOLD)
text(s, xr + 24, 494, wr - 48, 200,
     [{"runs": [("BCE pos_weight: ", {"font": F_BOLD}), "F1 complex 0,733 so với 0,745 – không cải thiện"], "bullet": True},
      {"runs": [("Ngưỡng complex 0,16: ", {"font": F_BOLD}), "recall 0,77 nhưng precision chỉ 0,72"], "bullet": True},
      {"runs": [("Độ phân giải 384 px: ", {"font": F_BOLD}), "F1 complex +0,015 (p = 0,28, chưa có ý nghĩa)"], "bullet": True},
      {"runs": [("Theo độ sáng ảnh: ", {"font": F_BOLD}), "tối 0,951 · trung bình 0,928 · sáng 0,923 (tương quan, chưa phải nhân quả)"], "bullet": True}],
     size=15, color=DARK, spacing=12)
slides_new.append(("rq4", s))

# ---------- S19: Phân tích lỗi ----------
s = new_slide("5. Kết quả · Q4", "Phân tích lỗi: mô hình nhìn vào đâu?",
              "Grad-CAM cho nhãn complex: 4 ca đoán đúng (trái) và 4 ca bỏ sót (phải)")
image(s, os.path.join(REP, "gradcam_complex.png"), LEFT, 172, w=CW)
yb = 172 + CW * 660 / 2640 + 22
cw3 = (CW - 2 * 28) / 3
obs = [("CA ĐÚNG", "Vùng nóng nằm trên các vết bệnh của lá chính."),
       ("CA BỎ SÓT", "Mô hình nhìn vào nền hoặc lá phía sau; nhiều ảnh có p(complex) ≈ 0."),
       ("NHẦM LẪN", "complex hay đi kèm hoặc bị đoán thành frog_eye (33%) và scab (17%); nhãn complex vốn mơ hồ.")]
for i, (h, t) in enumerate(obs):
    x = LEFT + i * (cw3 + 28)
    box(s, x, yb, cw3, 706 - yb, fill=CARD)
    text(s, x + 22, yb + 16, cw3 - 44, 24, h, size=16, color=BLUE, font=F_BOLD)
    text(s, x + 22, yb + 50, cw3 - 44, 706 - yb - 60, t, size=18, color=DARK)
slides_new.append(("errors", s))

# ---------- S20: Kaggle ----------
s = new_slide("5. Kết quả · Q4", "Tổng quát hoá sang tập test ẩn của Kaggle",
              "Ba bài nộp late submission; thứ hạng giữ nguyên nhưng điểm giảm trên tập ẩn", ring=False)
bar_chart(s, LEFT, 176, 860, 530, ["Màu + kết cấu + SVM", "ResNet18 256", "EfficientNet-B3 384"],
          [("Val", [0.636, 0.915, 0.942]), ("Test nội bộ", [0.633, 0.915, 0.935]),
           ("Kaggle Public", [0.426, 0.781, 0.786]), ("Kaggle Private", [0.422, 0.794, 0.823])],
          ["BFDBFE", "60A5FA", "FDBA74", "EA580C"], vmin=0.3, vmax=1.0, size=13, gap=80, label_size=11, fmt='0.000')
xr = LEFT + 892; wr = CW - 892
box(s, xr, 186, wr, 170, fill=NAVY, line=None)
text(s, xr + 24, 204, wr - 48, 50, "0,823", size=40, color=WHITE, font=F_BOLD)
text(s, xr + 24, 262, wr - 48, 80, ["Kaggle Private của mô hình cuối", "Top Private của cuộc thi: 0,883"],
     size=15, color="DCEBFA")
text(s, xr, 380, wr, 320,
     [{"runs": ["CNN giảm khoảng 0,11–0,12 từ test nội bộ sang Private; SVM giảm 0,21"], "bullet": True},
      {"runs": ["Đặc trưng thủ công nhạy hơn với khác biệt giữa hai tập"], "bullet": True},
      {"runs": [("Giả thuyết: ", {"font": F_BOLD}), "tập ẩn khác điều kiện chụp. Chưa kiểm chứng, và chưa xác minh metric "
                "Mean F1 của Kaggle trùng với sample-F1"], "bullet": True}],
     size=15, color=DARK, spacing=12)
slides_new.append(("kaggle", s))

# ---------- S21: Demo ----------
s = new_slide("Ứng dụng", "Demo ứng dụng nhận diện bệnh lá táo",
              "Tải ảnh lá → nhãn dự đoán, xác suất và ngưỡng của từng nhãn")
placeholder(s, LEFT, 186, 800, 520, "Ảnh chụp màn hình demo\n(chạy demo/app.py với results/final – chưa thực hiện)")
xr = LEFT + 832; wr = CW - 832
box(s, xr, 186, wr, 300)
text(s, xr + 24, 206, wr - 48, 24, "CHỨC NĂNG", size=16, color=BLUE, font=F_BOLD)
text(s, xr + 24, 242, wr - 48, 240,
     [{"runs": ["Cùng chuỗi xử lý với lúc train: 640 px → 384 px → ngưỡng theo nhãn"], "bullet": True},
      {"runs": ["3 chế độ: local (có mô hình), server trên Kaggle/Colab, client gọi server"], "bullet": True},
      {"runs": ["Ảnh mẫu 6 nhãn và ảnh đa nhãn có sẵn"], "bullet": True}],
     size=15, color=DARK, spacing=10)
hw2 = (wr - 24) / 2
box(s, xr, 506, hw2, 200, fill=CARD)
text(s, xr + 18, 526, hw2 - 36, 44, "41 MB", size=32, color=NAVY, font=F_BOLD)
text(s, xr + 18, 576, hw2 - 36, 60, "dung lượng model.pt", size=14, color=BODY)
placeholder(s, xr + hw2 + 24, 506, hw2, 200, "Tốc độ suy luận\nms/ảnh: chưa đo")
slides_new.append(("demo", s))

# ---------- S22: Tổng hợp ----------
s = new_slide("5. Kết quả", "Tổng hợp kết quả theo câu hỏi nghiên cứu")
rows = [["Câu hỏi", "Bằng chứng chính", "Kết luận"],
        ["Q1 · Thủ công vs CNN", "Test 0,633 → 0,915 (+0,28); frog_eye +0,33", "CNN vượt trội ở mọi nhãn"],
        ["Q2 · Tiền xử lý", "SVM: CLAHE +0,008; CNN: CLAHE −0,006; cắt lá 0,3%", "CLAHE giúp nhẹ SVM, không giúp CNN"],
        ["Q3 · Yếu tố CNN", "Độ phân giải +0,011; kiến trúc +0,009; augmentation +0,009", "Cả ba đều có ích, ổn định qua seed"],
        ["Q4 · Điểm yếu, tổng quát", "complex F1 0,745; đa nhãn 0,697; Kaggle Private 0,823", "complex là điểm yếu chính; điểm giảm rõ trên tập ẩn"]]
table(s, LEFT, 186, CW, rows, [2.6, 5.2, 3.8], row_h=112, size=18, align="lll", head_h=60, bold_rows=())
slides_new.append(("summary", s))

# ---------- S23: Kết luận ----------
s = new_slide("6. Kết luận và hướng phát triển", "Kết luận")
concl = ["Xây dựng hoàn chỉnh chuỗi xử lý: rà soát dữ liệu, huấn luyện, chọn ngưỡng, đánh giá thống kê, nộp Kaggle và demo.",
         "Mô hình cuối EfficientNet-B3 384 px đạt test sample-F1 0,935 (0,933 ± 0,003 qua 3 seed), Kaggle Private 0,823.",
         "CNN hơn đặc trưng thủ công 0,28; độ phân giải, kiến trúc và augmentation đều đóng góp khoảng 0,01.",
         "Trong các phép tiền xử lý, chỉ CLAHE giúp nhẹ đặc trưng thủ công (+0,008); với CNN không cải thiện.",
         "F1 từng nhãn sát bài báo Sci Rep 2026 (chênh ≤ 0,03) trên cùng tập test, với mô hình ít tham số hơn ConvNeXt-T 2,6 lần."]
for i, t in enumerate(concl):
    y = 176 + i * 106
    box(s, LEFT, y, CW, 90)
    badge(s, LEFT + 24, y + 19, 52, f"{i+1}")
    text(s, LEFT + 100, y, CW - 130, 90, t, size=19, color=DARK, font=F_MED, anchor="m")
slides_new.append(("concl", s))

# ---------- S24: Hạn chế ----------
s = new_slide("6. Kết luận và hướng phát triển", "Hạn chế và hướng phát triển")
lim = [("Cắt vùng lá thất bại", "Tách lá bằng GrabCut, ExG + Otsu hoặc mô hình phân đoạn"),
       ("Chưa đối chứng học chuyển giao", "Huấn luyện từ đầu và đóng băng backbone để đo đóng góp"),
       ("Ngân sách 15 epoch, 3 seed", "Huấn luyện dài hơn, thêm seed cho mọi cấu hình"),
       ("Nhãn complex mơ hồ", "Rà soát nhãn, loss cho đa nhãn mất cân bằng (ASL, focal)"),
       ("Giảm điểm trên tập ẩn", "Augmentation mạnh hơn, TTA, ensemble; phân tích khác biệt miền")]
for i, (a, b) in enumerate(lim):
    y = 176 + i * 106
    box(s, LEFT, y, 480, 88, fill=ORANGE_BG, line="F9C9A6")
    text(s, LEFT + 24, y, 432, 88, a, size=19, color=ORANGE, font=F_BOLD, anchor="m")
    arrow(s, LEFT + 500, y + 30, 34, 28, color="14B8A6")
    box(s, LEFT + 556, y, CW - 556, 88, fill=WHITE, line=CARD_LN)
    text(s, LEFT + 580, y, CW - 604, 88, b, size=18, color=DARK, font=F_MED, anchor="m")
slides_new.append(("limits", s))

# ---------- S25: Tài liệu ----------
s = new_slide("7. Tài liệu tham khảo", "Tài liệu tham khảo chính")
refs = ["[1] Thapa R. et al. (2020). The Plant Pathology Challenge 2020 data set. Applications in Plant Sciences.",
        "[2] Plant Pathology 2021 – FGVC8. Kaggle competition và tài liệu challenge, CVPR 2021 Workshop.",
        "[3] Toutounchian S. et al. (2026). Deep learning for apple leaf disease diagnosis. Scientific Reports 16:24134.",
        "[4] Vora K., Padalia D. (2022). An ensemble of CNNs to detect foliar diseases in apple plants. arXiv:2210.00298.",
        "[5] Tan M., Le Q. (2019). EfficientNet: Rethinking model scaling for CNNs. ICML.",
        "[6] He K. et al. (2016). Deep residual learning for image recognition. CVPR.",
        "[7] Liu Z. et al. (2022). A ConvNet for the 2020s (ConvNeXt). CVPR.",
        "[8] Selvaraju R. et al. (2017). Grad-CAM: Visual explanations from deep networks. ICCV.",
        "[9] Zuiderveld K. (1994). Contrast limited adaptive histogram equalization. Graphics Gems IV.",
        "[10] Ojala T. et al. (2002). Multiresolution gray-scale and rotation invariant texture classification (LBP). IEEE TPAMI.",
        "[11] Haralick R. et al. (1973). Textural features for image classification (GLCM). IEEE TSMC.",
        "[12] Efron B., Tibshirani R. (1993). An Introduction to the Bootstrap. Chapman & Hall."]
text(s, LEFT, 186, CW, 530, refs, size=18, color=DARK, spacing=12)
slides_new.append(("refs", s))

# ---------- S26: Phân công ----------
s = new_slide(None, "Phân công nhóm", "Nhóm 10 – mỗi thành viên phụ trách một luồng nghiên cứu")
names = ["Ngọc Long", "Anh Nguyên", "Đức Minh", "Hải Nam"]
cw4 = (CW - 3 * 24) / 4
for i, nm in enumerate(names):
    x = LEFT + i * (cw4 + 24)
    box(s, x, 196, cw4, 500)
    badge(s, x + (cw4 - 80) / 2, 226, 80, nm.split()[-1][0], size=30)
    text(s, x + 16, 326, cw4 - 32, 34, nm, size=22, color=MID, font=F_BOLD, align="c")
    placeholder(s, x + 20, 384, cw4 - 40, 290, "Phần việc:\ncần điền")
slides_new.append(("team", s))

# =====================================================================
# Sửa slide giữ lại, xoá slide cũ, sắp thứ tự
# =====================================================================
s1, s3, s4, s5, s14 = old[0], old[2], old[3], old[4], old[13]
for sh in s1.shapes:
    if sh.has_text_frame and "Cáp Phạm Đinh Thăng" in sh.text_frame.text:
        for p in sh.text_frame.paragraphs:
            for r in p.runs: r.text = r.text.replace("Đinh", "Đình")
# sửa lỗi ngắt chữ có sẵn từ bản Canva (slide 4, 5) và lỗi chính tả
NOWRAP = {"HEALTH", "SCAB", "RUST", "COMPLEX", "FROG EYE", "POWDERY MILDEW", "12",
          "SCAB + FROG EYE LEAF SPOT", "RUST + FROG EYE LEAF SPOT"}
def _walk(shapes):
    for sh in shapes:
        if sh.shape_type == 6: yield from _walk(sh.shapes)
        else: yield sh
for sl in (s4, s5):
    for sh in _walk(sl.shapes):
        if not sh.has_text_frame: continue
        t = sh.text_frame.text.strip()
        if t.upper() in NOWRAP or t.startswith("Thống kê trực tiếp"):
            sh.text_frame.word_wrap = False
        for para in sh.text_frame.paragraphs:
            for r in para.runs:
                if "Kaggie" in r.text: r.text = r.text.replace("Kaggie", "Kaggle")
                if r.text.strip() == "HEALTH": r.text = r.text.replace("HEALTH", "HEALTHY")
text(s1, 80, 150, 600, 36, "BÁO CÁO CUỐI KỲ", size=22, color=BLUE, font=F_BOLD)

order = [s1, slides_new[0][1], s3, s4, s5] + [sl for k, sl in slides_new[1:] if k != "team"] \
        + [dict(slides_new)["team"], s14]
keep = set(id(x) for x in order)

sldIdLst = prs.slides._sldIdLst
id_by_slide = {}
for sldId in list(sldIdLst):
    sl = prs.part.related_part(sldId.rId).slide
    id_by_slide[id(sl)] = sldId
for sldId in list(sldIdLst):
    sl = prs.part.related_part(sldId.rId).slide
    if id(sl) not in keep:
        prs.part.drop_rel(sldId.rId); sldIdLst.remove(sldId)
for sldId in list(sldIdLst): sldIdLst.remove(sldId)
for sl in order: sldIdLst.append(id_by_slide[id(sl)])

# số trang
for n, sl in enumerate(order, 1):
    if sl in (s1, s3, s4, s5, s14):
        if sl is s14:
            for sh in sl.shapes:
                if sh.has_text_frame and sh.text_frame.text.strip() == "14":
                    sh.text_frame.paragraphs[0].runs[0].text = f"{n}"
        continue
    page_no(sl, n)

prs.save(OUT)
print("saved", OUT, "slides:", len(order))
