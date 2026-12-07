# -*- coding: utf-8 -*-
"""Build the Word report: conclusion + detailed comparison with prior studies."""
from __future__ import annotations

import sys
import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(sys.argv[1])
OUT = Path(sys.argv[2])
R = ROOT / "results"

LATIN = "Times New Roman"
CJK = "PMingLiU"
ACCENT = RGBColor(0x1F, 0x3A, 0x5F)
HEAD_FILL = "1F3A5F"
ZEBRA = "EEF2F7"
NEW_FILL = "E8F3EA"

# ------------------------------------------------------------------ data
manifest = pd.read_csv(R / "corpus_manifest.csv")
coords = pd.read_csv(R / "pca_coords.csv", index_col=0)
attrib = pd.read_csv(R / "unknown_attribution.csv")
member = pd.read_csv(R / "clustering_membership.csv", index_col=0)
metrics = pd.read_csv(R / "replication_metrics.csv").iloc[0]
chunk_results = json.loads((R / "chunk_sensitivity.json").read_text(encoding="utf-8"))


def parse_md_table(path: Path, header_startswith: str) -> list[list[str]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    rows, on = [], False
    for ln in lines:
        if ln.startswith(header_startswith):
            on = True
            continue
        if on:
            if not ln.startswith("|"):
                break
            if set(ln.replace("|", "").strip()) <= {"-"}:
                continue
            rows.append([c.strip() for c in ln.strip().strip("|").split("|")])
    return rows


repl_rows = parse_md_table(R / "replication_report.md", "| label |")

# ------------------------------------------------------------------ helpers
doc = Document()


def set_fonts(style, size=None, bold=None, color=None):
    style.font.name = LATIN
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for k in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(k), LATIN)
    rfonts.set(qn("w:eastAsia"), CJK)
    for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(k)) is not None:
            del rfonts.attrib[qn(k)]
    if size:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color


st = doc.styles
set_fonts(st["Normal"], 12)
st["Normal"].paragraph_format.space_after = Pt(6)
st["Normal"].paragraph_format.line_spacing = 1.3
for name, size in (("Title", 22), ("Heading 1", 16), ("Heading 2", 13.5), ("Heading 3", 12)):
    set_fonts(st[name], size, True, ACCENT)
st["Heading 1"].paragraph_format.space_before = Pt(18)
st["Heading 2"].paragraph_format.space_before = Pt(12)
st["Heading 3"].paragraph_format.space_before = Pt(8)
for name in ("List Bullet", "List Number", "Caption"):
    set_fonts(st[name])
set_fonts(st["Caption"], 10, False, RGBColor(0x44, 0x44, 0x44))
st["Caption"].font.italic = True

sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.top_margin = sec.bottom_margin = Cm(2.2)
sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.0)


def shade(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trpr.append(el)


def add_runs(par, text):
    """Very small inline markup: **bold** and *italic*."""
    import re
    for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text):
        if not tok:
            continue
        if tok.startswith("`"):
            r = par.add_run(tok[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(10)
        elif tok.startswith("**"):
            par.add_run(tok[2:-2]).bold = True
        elif tok.startswith("*"):
            par.add_run(tok[1:-1]).italic = True
        else:
            par.add_run(tok)
    return par


def P(text, style=None, align=None, size=None):
    p = doc.add_paragraph(style=style)
    add_runs(p, text)
    if align == "j":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif align == "c":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if size:
        for r in p.runs:
            r.font.size = Pt(size)
    return p


def J(text):
    return P(text, align="j")


def B(items):
    for it in items:
        p = P(it, "List Bullet")
        p.paragraph_format.space_after = Pt(3)


def N(items):
    for it in items:
        p = P(it, "List Number")
        p.paragraph_format.space_after = Pt(3)


def H(text, level):
    return doc.add_heading(text, level)


_tab = [0]
_fig = [0]


def caption_table(text):
    _tab[0] += 1
    P(f"Bảng {_tab[0]}. {text}", "Caption")


def caption_fig(text):
    _fig[0] += 1
    P(f"Hình {_fig[0]}. {text}", "Caption", align="c")


def T(header, rows, widths=None, size=10, highlight_col=None, first_col_bold=False):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(size)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade(c, HEAD_FILL)
    repeat_header(t.rows[0])
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            add_runs(p, str(v))
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.1
            for r in p.runs:
                r.font.size = Pt(size)
                if first_col_bold and i == 0:
                    r.bold = True
            if highlight_col is not None and i == highlight_col:
                shade(cells[i], NEW_FILL)
            elif ri % 2 == 1:
                shade(cells[i], ZEBRA)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def field(par, instr, placeholder=""):
    r = par.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin"); r._r.append(b)
    r2 = par.add_run()
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr
    r2._r.append(it)
    r3 = par.add_run()
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate"); r3._r.append(s)
    par.add_run(placeholder)
    r4 = par.add_run()
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end"); r4._r.append(e)


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def fmt(x, d=3):
    return f"{x:.{d}f}".replace(".", ",").replace("-", "−")


def sci(x):
    m, e = f"{x:.1e}".split("e")
    sup = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    return f"{m.replace('.', ',')}×10{str(int(e)).translate(sup)}"


# footer page numbers
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp.add_run("Trang ")
field(fp, "PAGE", "1")
fp.add_run(" / ")
field(fp, "NUMPAGES", "1")
hp = sec.header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run("Báo cáo kết luận — Stylometry kinh điển Hán tạng")
hr.font.size = Pt(9)
hr.italic = True
sec.different_first_page_header_footer = True

# ------------------------------------------------------------------ numbers
n_docs = len(manifest)
n_trans = manifest["translator"].nunique()
acc = float(metrics["accuracy"])
rad = float(metrics["radich_agreement"])
xuzi = attrib[attrib.axis == "XUZI"].reset_index(drop=True)
style_ax = attrib[attrib.axis == "STYLE"].reset_index(drop=True)
ngram = attrib[attrib.axis == "NGRAM"].reset_index(drop=True)
early = {"T0005", "T0186", "T0263", "T0398", "T0210", "T0225", "T0474"}
pc2_early = coords[[i[:5] in early for i in coords.index]].iloc[:, 1]
pc2_late = coords[[i[:5] not in early and i[:5] != "T0006"
                   for i in coords.index]].iloc[:, 1]
pc2_t6 = coords[[i[:5] == "T0006" for i in coords.index]].iloc[0, 1]
from scipy.stats import mannwhitneyu  # noqa: E402
mw = mannwhitneyu(pc2_early, pc2_late)

# ================================================================== COVER
for _ in range(5):
    doc.add_paragraph()
P("BÁO CÁO", "Title", align="c")
P("KẾT LUẬN VÀ SO SÁNH VỚI CÁC NGHIÊN CỨU TRƯỚC", align="c", size=16).runs[0].bold = True
doc.add_paragraph()
P("Dự án: Phân tích văn bản Phật giáo bằng stylometry và NLP —", align="c", size=13)
P("định danh dịch giả kinh điển Hán tạng (CBETA / Taishō)", align="c", size=13)
for _ in range(8):
    doc.add_paragraph()
P("Tháng 11 năm 2026", align="c", size=12)
page_break()

# ================================================================== TOC
P("MỤC LỤC", align="c", size=14).runs[0].bold = True
tp = doc.add_paragraph()
field(tp, 'TOC \\o "1-2" \\h \\z \\u',
      "Nhấp chuột phải vào đây và chọn Update Field (hoặc nhấn F9) để hiển thị mục lục.")
page_break()

# ================================================================== 1
H("1. Giới thiệu và phạm vi báo cáo", 1)
J("Dự án áp dụng các phương pháp stylometry (đo lường văn phong) và xử lý ngôn ngữ tự nhiên "
  "cho kinh điển Phật giáo chữ Hán trong Đại Chính tạng (Taishō), lấy từ bản điện tử TEI XML "
  "của CBETA. Mục tiêu là kiểm tra các câu hỏi về dịch giả bằng bằng chứng định lượng: một "
  "bản kinh có thật do dịch giả được ghi trong Taishō dịch không, và một bản kinh khuyết danh "
  "(失譯) gần với văn phong của dịch giả nào.")
J("Báo cáo này trình bày kết quả cuối cùng của dự án, sau đó **so sánh chi tiết** với bảy "
  "nhóm nghiên cứu trước có liên quan trực tiếp, để xác định rõ dự án lặp lại điều gì, khác "
  "điều gì và đóng góp điều gì mới. Mọi số liệu trong báo cáo đều lấy từ thư mục `results/` "
  "của dự án và đã được chạy lại để kiểm chứng (xem Phụ lục A).")
J("Các nghiên cứu được so sánh gồm:")
B(["Hung, Bingenheimer & Wiles (2010): n-gram độ dài biến thiên và PCA cho các kinh lẻ thuộc "
   "*Trung A-hàm*;",
   "Hung & Anālayo (2017): so sánh văn phong dịch *Trung A-hàm* và *Tăng nhất A-hàm*;",
   "Bingenheimer, Hung & Hsieh (2017): hư từ (虛字) và thời kỳ dịch;",
   "Radich (2019): T7 *Đại bát Niết-bàn kinh* có phải do Pháp Hiển dịch — đối tượng tái lập chính;",
   "Park (2008) và Nattier (2008): dịch giả của T5 và T6;",
   "Lu, Zheng & Fang (2025): mô hình ngôn ngữ BERT/RBT6 cho các bản dịch của An Thế Cao;",
   "Fang & Lu (2023): tổng quan các nghiên cứu khảo biện kinh khả nghi từ góc độ ngôn ngữ."])
J("Ngoài ra, báo cáo đối chiếu cách cài đặt của dự án với các tài liệu phương pháp chuẩn "
  "của stylometry: Burrows (2002), Evert và cộng sự (2017), Eder, Rybicki & Kestemont (2016) "
  "và Stamatatos (2009).")

# ================================================================== 2
H("2. Tóm tắt dự án", 1)
H("2.1 Dữ liệu", 2)
J(f"Corpus gồm **{n_docs} văn bản** của **{n_trans} nhãn dịch giả** theo ghi chép Taishō, được "
  "chọn để phục vụ hai bài toán: (a) tái lập nghiên cứu của Radich (2019) về T7, và (b) định "
  "danh bản *Bát-nê-hoàn kinh* khuyết danh T6. Văn bản được trích từ XML, bỏ chú thích, dị bản "
  "và dấu câu trước khi tính đặc trưng.")
rows = []
for _, r in manifest.iterrows():
    rows.append([r["t_number"], r["title"], r["translator"],
                 "" if pd.isna(r["dynasty"]) else r["dynasty"],
                 f"{int(r['n_chars_clean']):,}".replace(",", ".")])
caption_table("Danh sách văn bản trong corpus (nguồn: results/corpus_manifest.csv).")
T(["Số Taishō", "Tên kinh", "Dịch giả (Taishō)", "Triều đại", "Số ký tự"], rows,
  widths=[2.0, 5.6, 4.0, 1.8, 2.4], size=9.5)
J("Độ dài văn bản chênh lệch rất lớn: ngắn nhất là T0745 (4.027 ký tự), dài nhất là T0099 "
  "(470.068 ký tự). Đây là một giới hạn quan trọng, được bàn ở mục 7.")

H("2.2 Quy trình xử lý", 2)
N(["**Tiền xử lý:** đọc TEI XML của CBETA, chuẩn hoá ký tự, loại chú thích và dị bản, ghi ra "
   "`data/clean/*.txt`.",
   "**Đặc trưng:** ba nhóm — (i) n-gram ký tự 2–4 (xuất hiện trong ít nhất 2 văn bản, giữ 5.000 "
   "n-gram phổ biến nhất, lọc thuật ngữ theo từ điển DDB); (ii) 500 ký tự phổ biến nhất (MFW); "
   "(iii) 33 hư từ theo danh sách của Bingenheimer, Hung & Hsieh (2017).",
   "**Chuẩn hoá:** z-score theo từng đặc trưng trên toàn corpus.",
   "**Khoảng cách:** Burrows' Delta cổ điển — trung bình trị tuyệt đối hiệu z-score "
   "(khoảng cách Manhattan chia cho số đặc trưng).",
   "**Phân tích:** PCA hai thành phần; phân cụm phân cấp Ward trên ma trận Delta; định danh "
   "bằng cách xếp hạng ứng viên theo Delta trung bình tới các văn bản của từng dịch giả.",
   "**Kiểm định:** ngưỡng chấp nhận đặt trước cho bài toán tái lập (độ chính xác ≥ 0,70); "
   "chỉ số ARI cho phân cụm; đối chiếu ma trận Delta với gói R `stylo`."])
H("2.3 Ba trục đặc trưng", 2)
J("Vì T0005, T0006, T0007 và T0376 đều là các bản dịch của cùng một kinh *Niết-bàn*, n-gram "
  "thô có xu hướng nhóm văn bản theo nội dung chứ không theo người dịch. Để kiểm soát hiện "
  "tượng này, dự án luôn báo cáo song song ba trục:")
J("Hư từ ít phụ thuộc thuật ngữ nội dung hơn n-gram và được định trước là trục so sánh "
  "chính, nhưng không hoàn toàn miễn nhiễm với chủ đề: cách đếm chuỗi con có thể nhận cả "
  "hư từ nằm trong thuật ngữ. Ba trục dùng chung văn bản và không phải ba phép kiểm độc lập.")
caption_table("Ba trục đặc trưng và mức độ phụ thuộc nội dung.")
T(["Trục", "Đặc trưng", "Phụ thuộc nội dung", "Vai trò"],
  [["XUZI", "33 hư từ", "Thấp nhất", "Trục chính để kết luận về dịch giả"],
   ["STYLE", "500 MFW + 33 hư từ", "Thấp", "Dùng cho tái lập Radich và phân cụm toàn tập"],
   ["NGRAM", "n-gram ký tự 2–4", "Cao", "Chỉ dùng làm đối chứng"]],
  widths=[2.0, 4.0, 3.2, 6.6])

# ================================================================== 3
H("3. Kết quả chính", 1)
H("3.1 Tái lập Radich (2019): T7 thuộc Pháp Hiển hay Cầu-na-bạt-đà-la", 2)
J("Nhóm tham chiếu được lấy đúng như Radich: Pháp Hiển gồm T376, T745, T1425, T2085; Cầu-na-"
  "bạt-đà-la gồm T99, T120, T189, T271, T462, T670. Mỗi văn bản lần lượt được bỏ ra khỏi nhóm "
  "tham chiếu và gán cho dịch giả có Delta trung bình nhỏ nhất (trục STYLE). Ngưỡng chấp nhận "
  "(độ chính xác ≥ 0,70 và T7 phải được gán cho Cầu-na-bạt-đà-la) được ghi trong "
  "`config/replication_radich.json` trước khi chạy.")
rows = [[a, b, c, d.replace(".", ","), e or "—"] for a, b, c, d, e in repl_rows]
caption_table("Kết quả gán dịch giả từng văn bản trong bài toán tái lập (nguồn: "
              "results/replication_report.md).")
T(["Văn bản", "Nhãn đúng", "Dự đoán", "Delta", "Radich"], rows,
  widths=[4.6, 2.8, 2.8, 1.8, 2.8], size=9.5)
J(f"Kết quả: T0007 được gán cho 求那跋陀羅, trùng với Radich ({rad:.0%}). Độ chính xác trên "
  f"toàn bộ 11 văn bản là **{fmt(acc*100, 2)}%** (9/11), vượt ngưỡng 0,70, nên kiểm định "
  "**đạt**. Hai lỗi đều nằm ở nhóm Pháp Hiển (T0376 và T0745 bị gán sang Cầu-na-bạt-đà-la).")

H("3.2 Định danh bản khuyết danh T6 般泥洹經", 2)
rows = []
for i in range(len(xuzi)):
    rows.append([str(i + 1), xuzi.translator[i], fmt(xuzi.mean_delta[i]),
                 style_ax.translator[i], fmt(style_ax.mean_delta[i]),
                 ngram.translator[i], fmt(ngram.mean_delta[i])])
caption_table("Xếp hạng dịch giả ứng viên cho T0006 theo Delta trung bình, ba trục (nguồn: "
              "results/unknown_attribution.csv).")
T(["Hạng", "XUZI", "Δ", "STYLE", "Δ", "NGRAM", "Δ"], rows,
  widths=[1.2, 2.6, 1.6, 2.6, 1.6, 2.6, 1.6], size=9.5)
J("Trên cả ba trục, T0006 gần T0005 nhất (T0005 mang nhãn 白法祖 trong Taishō). Trên hai trục "
  "ít phụ thuộc nội dung (XUZI, STYLE), 支謙 đứng thứ hai. Khoảng cách giữa hạng 1 và hạng 2 "
  "trên trục XUZI là 0,2825 (số làm tròn từ bảng gốc). Đây là chênh lệch mô tả, "
  "không phải mức ý nghĩa thống kê hay xác suất gán tác quyền. Mục 3.6 kiểm tra độ nhạy; "
  "mục 4.5 giải thích vì sao kết quả này nên được đọc là "
  "“T5 và T6 là một cặp, nghiêng về phía Chi Khiêm” chứ không phải “T6 do Bạch Pháp Tổ dịch”.")

H("3.3 Phân cụm toàn tập", 2)
J("Trên trục STYLE, phân cụm Ward với số cụm bằng số nhãn dịch giả cho **ARI = 0,292**; nếu "
  "bỏ các dịch giả chỉ có một văn bản thì **ARI = 0,339**. Hai thành phần chính đầu tiên giải "
  "thích 26,2% phương sai (PC1 14,5%, PC2 11,7%).")
groups = {}
for idx, r in member.iterrows():
    groups.setdefault(int(r["cluster"]), []).append(idx)
rows = [[str(k), ", ".join(v)] for k, v in sorted(groups.items())]
caption_table("Thành viên các cụm (Ward, k = 10; nguồn: results/clustering_membership.csv).")
T(["Cụm", "Văn bản"], rows, widths=[1.5, 14.3], size=9.5)
J("Ba quan sát quan trọng:")
B(["T0007 và T0189 (*Quá khứ hiện tại nhân quả kinh*) tạo thành một cụm riêng; láng giềng gần "
   "nhất của T0007 là T0189 (Δ = 0,651). Điều này trùng với kết luận chi tiết của Radich "
   "(mục 4.4).",
   "T0005 và T0006 tạo thành một cụm riêng (Δ giữa hai văn bản = 0,677).",
   "Cụm 7 gộp 竺法護, 支謙 và hai văn bản của 鳩摩羅什; cụm 8 gộp bốn văn bản của "
   "求那跋陀羅 với T0376 của 法顯. Phân cụm chỉ khôi phục được một phần nhãn dịch giả."])
doc.add_picture(str(R / "pca.png"), width=Cm(15))
doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
caption_fig("PCA của trục STYLE, tô màu theo dịch giả (nguồn: results/pca.png).")
J(f"**Khảo sát thời kỳ có điều kiện.** Giữ T0006 ra khỏi cả hai nhóm tham chiếu: "
  f"nhóm sớm (支謙, 竺法護, 維祇難, T0005 — {len(pc2_early)} văn bản) và nhóm muộn "
  f"(鳩摩羅什, 法顯, 求那跋陀羅 — {len(pc2_late)} văn bản). Trên PC2 của PCA tính "
  f"từ toàn corpus, khoảng nhóm sớm là [{fmt(pc2_early.min(), 2)}; "
  f"{fmt(pc2_early.max(), 2)}], nhóm muộn là [{fmt(pc2_late.min(), 2)}; "
  f"{fmt(pc2_late.max(), 2)}]; trung bình lần lượt {fmt(pc2_early.mean(), 2)} và "
  f"{fmt(pc2_late.mean(), 2)} (Mann–Whitney U = {mw.statistic:.0f}, "
  f"p ≈ {sci(mw.pvalue)} cho hai nhóm *tham chiếu* đã gán nhãn). "
  f"T0006 có PC2 = {fmt(pc2_t6, 2)}, nằm trong khoảng nhóm sớm trên phép chiếu này. "
  "Đây là tín hiệu mô tả nhất quán với giả thuyết niên đại sớm, không phải p-value "
  "cho niên đại T0006: PCA vẫn học từ toàn corpus gồm T0006 và nhãn thời kỳ của "
  "các bản khác cũng có bất định. Cần đối chiếu ngoại văn trước khi định niên đại.")
doc.add_picture(str(R / "dendrogram.png"), width=Cm(15))
doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
caption_fig("Phân cụm phân cấp Ward trên ma trận Burrows' Delta (nguồn: results/dendrogram.png).")

H("3.4 Đối chiếu với R stylo", 2)
J("Ma trận Delta do Python tính (n-gram ký tự 3, 100 đặc trưng phổ biến nhất, cùng cấu hình "
  "với `stylo/delta_pca.R`) được so với ma trận của gói R `stylo`. Hệ số tương quan Spearman "
  "giữa hai ma trận là **ρ = 0,913** (p ≈ 4×10⁻⁹¹), nhưng láng giềng gần nhất chỉ trùng "
  "**8/22** văn bản. Nghĩa là cấu trúc khoảng cách tổng thể nhất quán, còn thứ hạng cục bộ "
  "nhạy với chi tiết cài đặt.")

H("3.5 Nhánh ngữ nghĩa SikuBERT", 2)
J("Nhánh tuỳ chọn dùng embedding SikuBERT (trung bình theo cửa sổ trượt 510 token) và phân "
  "cụm cosine. T0005 và T0006 là hai bản dịch song song cùng nội dung, nên độ gần của hai "
  "embedding (giá trị cosine 0,0033 nêu trong phản biện, chưa tái kiểm tra) "
  "chủ yếu phù hợp với tương đồng "
  "chủ đề/ngữ nghĩa, không kiểm định cùng người dịch. SikuBERT chỉ là đối chiếu ngữ cảnh "
  "trường nghĩa và, ở mức gợi ý, niên đại; trục 33 hư từ XUZI mới là bằng chứng "
  "nội văn chủ đạo để khảo sát văn phong. Bundle hiện chưa có tệp `results/bert_clusters.csv` "
  "để tái kiểm tra số cosine này; không dùng nó như một phiếu xác nhận tác quyền độc lập.")

H("3.6 Độ nhạy theo độ dài và giới hạn cỡ mẫu", 2)
J("Với Bạch Pháp Tổ chỉ có T0005 (n = 1), không thể ước lượng phương sai *giữa các "
  "văn bản* của cùng dịch giả. Phép bootstrap dưới đây chỉ tái lấy mẫu các khối *trong* "
  "những văn bản đã có, không tạo ra văn bản Bạch Pháp Tổ thứ hai. Vì thế khoảng dưới "
  "đây là khoảng nhạy cảm có điều kiện theo bộ văn bản hiện tại, không phải khoảng tin "
  "cậy tác quyền hay p-value kiểm định giả thuyết lịch sử.")
J("Từ `data/clean/`, chia T0006, T0005 và các văn bản ứng viên thành khối không giao nhau "
  "gồm 3.000 hoặc 5.000 ký tự Hán (văn bản đã bỏ dấu câu), loại phần đuôi không đủ khối; "
  "lặp lại với điểm bắt đầu dịch nửa khối. Tính 33 tần suất hư từ trên từng khối, áp "
  "z-score của *các văn bản toàn phần* trong đúng tập ứng viên gốc (không coi các khối "
  "là các văn bản tác giả độc lập). Với từng khối T0006, lấy Delta trung bình tới "
  "các khối T0005 và tới mỗi văn bản Chi Khiêm, sau đó bình quân ngang hai văn "
  "bản Chi Khiêm. Chênh lệch dương nghĩa là T0005 gần hơn. Bootstrap 2.000 lần, "
  "seed 2026, tái lấy mẫu khối riêng trong từng văn bản; khoảng 2,5–97,5% mô tả "
  "biến thiên có điều kiện do vị trí đoạn, không phải kiểm định dịch giả.")
J("Giới hạn kỹ thuật: để so trực tiếp với chênh lệch 0,2825 ban đầu, phép "
  "chuẩn hoá giữ cả T0006 trong tập dùng tính trung bình và độ lệch chuẩn; "
  "đây chưa phải phép dự đoán mù tách mục tiêu khỏi tập huấn luyện. Cần tái "
  "kiểm định với z-score và lựa chọn đặc trưng học chỉ trên văn bản tham chiếu.")
caption_table("Kiểm tra độ nhạy XUZI theo lát cắt (nguồn: results/chunk_sensitivity.json).")
T(["Cỡ / dịch đầu", "Khối T6", "T5 gần hơn Chi", "T5 gần nhất (đủ khối)",
   "Δ(Chi − T5)", "Khoảng bootstrap 95%"],
  [[f"{r['size']:,} / {r['offset']:,}".replace(",", "."),
    str(r["target_chunks"]), f"{r['target_wins']}/{r['target_chunks']}",
    f"{r['nearest_t5']}/{r['target_chunks']}", fmt(r["observed_gap"], 4),
    f"[{fmt(r['bootstrap_ci_low'], 4)}; {fmt(r['bootstrap_ci_high'], 4)}]"]
   for r in chunk_results], widths=[2.4, 1.6, 2.9, 3.5, 2.0, 3.4], size=9)
J("So với chênh lệch toàn văn XUZI = 0,2825, dấu chênh lệch giữ nguyên ở cả "
  "bốn cấu hình và từng khối T0006 đều gần T0005 hơn trung bình hai văn bản "
  "Chi Khiêm. Nhưng chỉ một phần các khối có T0005 là *văn bản gần nhất trong "
  "các ứng viên đủ độ dài để cắt khối* "
  "(xem bảng). Các lát cắt nửa-khối dịch đầu chồng lấn mạnh với cấu hình gốc nên "
  "không phải bốn phép lặp độc lập. Mức bao phủ T0006 từ 72,9% đến 97,2%; "
  "T0745 bị loại ở cấu hình 3.000/dịch 1.500 và cả hai cấu hình 5.000; "
  "T0235 bị loại ở cấu hình 5.000/dịch 2.500. Các khác biệt này "
  "hạn chế phép ngoại suy sang toàn bộ tác phẩm và tuyệt đối không khắc phục n = 1.")

# ================================================================== 4
page_break()
H("4. So sánh chi tiết với từng nghiên cứu trước", 1)
J("Mỗi tiểu mục dưới đây gồm: tóm tắt nghiên cứu trước, bảng đối chiếu theo cùng các tiêu chí "
  "(câu hỏi, dữ liệu, đặc trưng, phương pháp, kiểm định, kết quả), và nhận xét về điểm giống, "
  "điểm khác và điều dự án bổ sung. Cột “Dự án này” được tô xanh nhạt.")

CMP_H = ["Tiêu chí", "Nghiên cứu trước", "Dự án này"]
CMP_W = [3.0, 6.4, 6.4]


def cmp_table(title, rows):
    caption_table(title)
    T(CMP_H, rows, widths=CMP_W, size=9.5, highlight_col=2, first_col_bold=True)


def ssk(same, diff, add):
    H_ = doc.add_paragraph()
    H_.add_run("Điểm giống. ").bold = True
    add_runs(H_, same)
    H_.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    H_ = doc.add_paragraph()
    H_.add_run("Điểm khác. ").bold = True
    add_runs(H_, diff)
    H_.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    H_ = doc.add_paragraph()
    H_.add_run("Dự án bổ sung. ").bold = True
    add_runs(H_, add)
    H_.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


# ---- 4.1
H("4.1 Hung, Bingenheimer & Wiles (2010)", 2)
J("Mizuno Kōgen (1969, dẫn theo Hung et al. 2010) cho rằng 24 trong số 72 kinh lẻ thuộc *Trung A-hàm* trong Taishō, vốn "
  "được ghi cho nhiều dịch giả khác nhau, thực ra là di bản của lần dịch đầu tiên do Đàm-ma-nan-"
  "đề và Trúc Phật Niệm thực hiện. Mizuno đi đến kết luận này bằng cách đọc. Hung và cộng sự "
  "kiểm tra giả thuyết bằng n-gram và PCA, và đề xuất thuật toán trích n-gram độ dài biến "
  "thiên để tránh đếm trùng các chuỗi dài.")
cmp_table("Đối chiếu với Hung, Bingenheimer & Wiles (2010).", [
    ["Câu hỏi", "24/72 kinh lẻ *Trung A-hàm* có cùng một nhóm dịch không (giả thuyết Mizuno)",
     "T7 thuộc Pháp Hiển hay Cầu-na-bạt-đà-la; T6 gần dịch giả nào"],
    ["Loại bài toán", "Kiểm chứng một nhóm có đồng nhất không; chưa xác định dịch giả",
     "Gán dịch giả cho văn bản tranh chấp, xếp hạng ứng viên"],
    ["Dữ liệu", "72 kinh lẻ thuộc *Trung A-hàm* (CBETA)", "22 văn bản, 10 nhãn dịch giả (CBETA)"],
    ["Đặc trưng", "n-gram độ dài biến thiên, chọn theo mức ý nghĩa",
     "n-gram 2–4, 500 MFW, 33 hư từ, chia thành ba trục"],
    ["Phương pháp", "PCA; xem trọng số thành phần để tìm cụm từ đặc trưng",
     "Burrows' Delta, PCA, phân cụm Ward, xếp hạng ứng viên"],
    ["Kiểm định", "Quan sát xu hướng trên PCA", "Ngưỡng đặt trước, ARI, đối chiếu R stylo"],
    ["Kết quả", "Ủng hộ mạnh giả thuyết Mizuno; dịch giả cụ thể để lại cho nghiên cứu sau",
     "T7 → Cầu-na-bạt-đà-la (PASS, 81,82%); T6 gần T5, sau đó Chi Khiêm"],
])
ssk("Cùng dùng CBETA làm nguồn, cùng dựa trên n-gram ký tự và PCA, cùng mục tiêu biến một "
    "nhận định định tính của học giả thành bằng chứng định lượng.",
    "Hung và cộng sự dừng ở câu hỏi “có cùng nhóm không” và để việc xác định dịch giả cho tương "
    "lai. Dự án này đi tiếp bước đó: dùng khoảng cách Delta để xếp hạng dịch giả ứng viên và "
    "đo độ chính xác trên các văn bản đã biết nhãn.",
    "Ba trục giúp đối chiếu độ nhạy với nội dung chung, nhưng không triệt tiêu hoàn toàn "
    "nhiễu chủ đề. Thuật toán n-gram độ dài biến thiên của Hung và cộng "
    "sự chưa được dùng trong dự án; đây là một hướng có thể bổ sung.")

# ---- 4.2
H("4.2 Hung & Anālayo (2017)", 2)
J("Bài này hỏi liệu *Tăng nhất A-hàm* (T125) có cùng dịch giả với *Trung A-hàm* (T26, Cù-đàm "
  "Tăng-già-đề-bà) không. Tác giả lấy mỗi quyển làm một mẫu (T26: 60 mẫu, T125: 51 mẫu), bỏ dấu "
  "câu, tách văn bản thành gram, giữ các gram xuất hiện ở đủ nhiều mẫu, rồi dùng PCA. Sau đó họ "
  "phân tích các cụm từ quyết định sự khác biệt và kết luận rằng khác biệt phản ánh văn phong "
  "dịch chứ không chỉ do nội dung, nên hai bộ kinh không cùng một dịch giả.")
cmp_table("Đối chiếu với Hung & Anālayo (2017).", [
    ["Câu hỏi", "T26 và T125 có cùng dịch giả không", "Như mục 4.1"],
    ["Quy mô so sánh", "Hai bộ kinh lớn, so sánh một cặp", "10 dịch giả cùng lúc"],
    ["Đơn vị mẫu", "Mỗi quyển là một mẫu (60 + 51 mẫu)", "Mỗi văn bản là một mẫu, chưa chia đoạn"],
    ["Đặc trưng", "Gram phổ biến ở nhiều văn bản", "Ba trục, có trục chỉ gồm hư từ"],
    ["Phương pháp", "PCA, sau đó đọc các cụm từ quyết định", "Delta + PCA + phân cụm + xếp hạng"],
    ["Kết quả", "T26 và T125 không cùng dịch giả",
     "Tách được nhóm sớm/muộn; khôi phục một phần nhãn dịch giả (ARI 0,29–0,34)"],
])
ssk("Cùng quy trình nền (CBETA → bỏ dấu câu → gram → PCA), cùng dùng phương pháp định lượng để "
    "bổ trợ chứ không thay thế ngữ văn học truyền thống.",
    "Bài 2017 so sánh hai khối văn bản rất lớn, nên tín hiệu mạnh. Dự án này làm việc với nhiều "
    "dịch giả và nhiều văn bản ngắn, nên khó hơn, và kết quả phân cụm toàn tập vì vậy chỉ ở mức "
    "trung bình.",
    "Cung cấp một chỉ số định lượng (ARI) cho mức độ khôi phục nhãn, thay vì chỉ đánh giá "
    "bằng mắt trên biểu đồ PCA. Ngược lại, cách lấy mỗi quyển làm một mẫu của Hung & Anālayo "
    "cho phép thấy độ phân tán bên trong một văn bản; dự án chưa làm được điều này (mục 8).")

# ---- 4.3
H("4.3 Bingenheimer, Hung & Hsieh (2017)", 2)
J("Xuất phát từ danh mục hư từ cổ văn của Wang Shumin 王叔岷 (2007), nhóm tác giả chọn các hư "
  "từ có phương sai lớn giữa các văn bản nhưng phân bố đều trong mỗi văn bản, rồi áp dụng PCA cho "
  "ba bản dịch chữ Hán của một kinh Đại thừa sớm (*Gaṇḍavyūha*) thuộc hai thời kỳ. Kết quả: hư từ "
  "tạo ra mẫu hình phân biệt được các bản dịch theo thời kỳ. Dự án dùng lại danh sách 33 hư từ "
  "từ bài này (`data/dict/xuzi_function_words.txt`).")
cmp_table("Đối chiếu với Bingenheimer, Hung & Hsieh (2017).", [
    ["Câu hỏi", "Hư từ có phản ánh **thời kỳ** dịch không", "Hư từ có phản ánh **dịch giả** không"],
    ["Dữ liệu", "3 bản dịch của cùng một kinh, 2 thời kỳ", "22 văn bản, nhiều kinh, nhiều thời kỳ"],
    ["Đặc trưng", "33 hư từ, đã loại trường hợp nằm trong thuật ngữ",
     "Đúng 33 hư từ đó, nhưng đếm theo chuỗi con (chưa loại thuật ngữ)"],
    ["Phương pháp", "PCA", "PCA và Burrows' Delta"],
    ["Kết quả", "Hư từ phân biệt được thời kỳ",
     "Trục XUZI là trục kết luận chính; PC2 tách các nhóm tham chiếu đã gán nhãn "
     "(loại T0006 khỏi hai nhóm; không phải phép kiểm định niên đại T0006)"],
])
ssk("Dùng chung danh sách 33 hư từ và cùng lập luận rằng hư từ ít phụ thuộc nội dung hơn thuật ngữ.",
    "Bài 2017 hỏi về thời kỳ; dự án hỏi về dịch giả và dùng hư từ cùng với Delta, không chỉ PCA. "
    "Cách đếm của dự án còn thô hơn vì chưa loại các trường hợp như 如 trong 如來.",
    "Mẫu hình PC2 trên corpus này tương thích với tín hiệu thời kỳ mà Bingenheimer và cộng sự "
    "mô tả; phân nhóm theo niên đại chưa tách độc lập khỏi lựa chọn corpus.")

# ---- 4.4
H("4.4 Radich (2019) — đối tượng tái lập", 2)
J("Taishō ghi T7 *Đại bát Niết-bàn kinh* là bản dịch của Pháp Hiển. Iwamatsu đã nghi ngờ và đề "
  "nghị gán cho Cầu-na-bạt-đà-la. Radich dùng TACL để tìm các từ và cụm từ có trong T7 nhưng "
  "không có trong các văn bản khác của Pháp Hiển, rồi kiểm tra chúng xuất hiện ở đâu trong "
  "corpus Cầu-na-bạt-đà-la. Kết luận của ông có ba tầng:")
N(["T7 gần văn phong của một số văn bản mang tên Cầu-na-bạt-đà-la hơn là của Pháp Hiển, nên cần "
   "bỏ ghi chép “Pháp Hiển dịch”.",
   "Không nên gán thẳng cho Cầu-na-bạt-đà-la: các dấu hiệu tập trung dày nhất ở *Quá khứ hiện "
   "tại nhân quả kinh* (T189, “Guoqu”), và T7 cùng T189 liên hệ chặt với *Mahāmāyā-sūtra* (T383) "
   "và T192/T193.",
   "Bảo Vân 寶雲 có thể là người dịch thực sự trong cả hai nhóm Pháp Hiển và Cầu-na-bạt-đà-la, "
   "nên các nhãn này nên được hiểu là “xưởng dịch” chứ không phải một cá nhân."])
cmp_table("Đối chiếu với Radich (2019).", [
    ["Nhóm tham chiếu", "Pháp Hiển: T376, T745, T1425, T2085; Cầu-na-bạt-đà-la: T99, T120, "
     "T189, T271, T462, T670", "Giữ đúng nhóm tham chiếu của Radich"],
    ["Đơn vị bằng chứng", "Từ, cụm từ, cấu trúc cú pháp hiếm do TACL tìm ra",
     "Tần suất của 500 ký tự phổ biến nhất và 33 hư từ"],
    ["Cách chọn bằng chứng", "Nhà nghiên cứu đọc, chọn và diễn giải từng mục",
     "Tự động, không chọn tay; ngưỡng đặt trước khi chạy"],
    ["Đo lường", "Đếm số lần xuất hiện và mật độ marker theo quyển",
     "Khoảng cách Burrows' Delta, độ chính xác leave-one-out"],
    ["Kết luận tầng 1", "T7 không thuộc Pháp Hiển; gần Cầu-na-bạt-đà-la",
     "T7 → Cầu-na-bạt-đà-la; khớp 100%"],
    ["Kết luận tầng 2", "T7 gần T189 nhất", "Láng giềng gần nhất của T7 là T189 (Δ = 0,651); "
     "hai văn bản tạo thành một cụm riêng"],
    ["Kết luận tầng 3", "Vai trò của Bảo Vân", "Chưa kiểm tra (không có văn bản Bảo Vân trong corpus)"],
    ["Độ chính xác nhóm Pháp Hiển", "Không phải mục tiêu của bài",
     "2/4 văn bản Pháp Hiển bị gán nhầm"],
])
ssk("Cùng câu hỏi, cùng nhóm tham chiếu và cùng kết luận ở cả tầng 1 lẫn tầng 2.",
    "Radich đọc và chọn bằng chứng bằng tay, có thể giải thích từng marker. Dự án dùng tần suất "
    "của các đơn vị rất phổ biến, không cần chọn tay nhưng cũng không giải thích được bằng từ "
    "ngữ cụ thể. Lưu ý thêm: file cấu hình ghi nhãn đúng của T0007 là 求那跋陀羅, trong khi "
    "Radich chỉ khẳng định chắc rằng T7 không thuộc Pháp Hiển.",
    "Đây là lần kiểm tra kết luận của Radich bằng một phương pháp độc lập về bản chất (thống kê "
    "tần suất thay vì marker hiếm). Hai phương pháp có nguồn lỗi khác nhau nhưng cho cùng kết "
    "quả, nên kết luận vững hơn. Điểm trùng ở tầng 2 (T7–T189) đáng chú ý vì phân cụm toàn tập "
    "không hề biết nhãn và không được thiết kế để tìm T189. Việc 2/4 văn bản Pháp Hiển bị gán "
    "nhầm cũng phù hợp với nhận định của Radich rằng “corpus Pháp Hiển” không đồng nhất.")

# ---- 4.5
H("4.5 Park (2008) và Nattier (2008) — dịch giả của T5 và T6", 2)
J("Taishō ghi T5 *Phật bát-nê-hoàn kinh* cho Bạch Pháp Tổ (白法祖, Tây Tấn) và ghi T6 "
  "*Bát-nê-hoàn kinh* là “失譯人名今附東晉錄” (khuyết danh, xếp vào lục Đông Tấn). Các ý kiến "
  "chính:")
B(["**Park (2008):** cả T5 và T6 đều “do Chi Khiêm hoặc một người kế tục trong nhóm dịch của "
   "ông”. T5 có văn phong cổ, có thể là một trong những bản dịch sớm nhất của Chi Khiêm, sớm hơn "
   "T210 (Park xác định khoảng năm 224); T6 có lẽ do người kế tục dịch, khoảng năm 280.",
   "**Nattier (2008):** T6 là bản dịch của Chi Khiêm; T5 là khuyết danh, khoảng năm 200–300. "
   "Theo Radich (2019, chú thích 38), Nattier không bị thuyết phục bởi lập luận rằng T5 thuộc "
   "Chi Khiêm.",
   "**Iwamatsu (1976):** T6 có lẽ do Trúc Pháp Hộ 竺法護 dịch (dẫn theo Radich 2019, chú thích 39).",
   "**Li Zhouyuan 李周淵 (2020):** T6 nên là bản dịch của Chi Khiêm (dẫn theo Fang & Lu 2023)."])
J("Tóm tắt các ý kiến của Park và Nattier dựa trên các trang T5, T6 trong cơ sở dữ liệu CBC@ và "
  "chú thích của Radich (2019).")
cmp_table("Đối chiếu với Park (2008) và Nattier (2008).", [
    ["Phương pháp", "Ngữ văn học: thuật ngữ, từ vựng, văn phong, kinh lục",
     "Thống kê văn phong trên ba trục"],
    ["Quan hệ T5–T6", "Park: cùng một nhóm dịch", "T6 gần T5 nhất trên cả ba trục; hai văn bản "
     "tạo thành một cụm riêng"],
    ["Dịch giả T6", "Park, Nattier, Li Zhouyuan: Chi Khiêm (hoặc nhóm của ông); Iwamatsu: "
     "Trúc Pháp Hộ", "Sau T5: 支謙 hạng 2 trên XUZI (Δ 0,854) và STYLE (0,893); 竺法護 hạng 3 "
     "(0,990 và 0,977). Chỉ trên NGRAM, trục nhiễu nội dung nhất, 竺法護 mới đứng trên 支謙 "
     "(0,947 so với 0,978)"],
    ["Niên đại", "Park: T5 trước khoảng 224, T6 khoảng 280; Nattier: T5 thế kỷ III",
     "PC2 của T6 nằm trong khoảng nhóm sớm tham chiếu, nhưng chưa định niên đại độc lập"],
])
ssk("Kết quả định lượng nhìn chung phù hợp với nhận định của Park: T5 và T6 thuộc cùng một nhóm, gần "
    "Chi Khiêm, với tín hiệu mô tả tương thích giai đoạn sớm. Trên hai trục ít phụ thuộc nội dung, dữ liệu nghiêng về "
    "Chi Khiêm hơn Trúc Pháp Hộ, tức nghiêng về Park/Nattier/Li hơn Iwamatsu.",
    "Báo cáo `results/unknown_attribution.md` hiện kết luận “gần 白法祖 nhất” vì dùng nhãn "
    "Taishō của T5. Nếu đọc cùng với Park và Nattier thì cách nói đó dễ gây hiểu lầm: nhãn Bạch "
    "Pháp Tổ của T5 chính là điều đang bị tranh luận.",
    "Bổ sung một phép đo nội văn cho cặp T5–T6 và một tín hiệu gợi ý về niên đại, "
    "khác với lập luận ngữ văn của Park và Nattier. Kết luận vẫn chỉ là nhất quán "
    "về văn phong: chỉ có 2 văn bản Chi Khiêm làm tham chiếu và T5–T6 là hai bản dịch của cùng một "
    "kinh.")

# ---- 4.6
H("4.6 Lu, Zheng & Fang (2025) — mô hình ngôn ngữ", 2)
J("Nhóm tác giả dùng 14 bản dịch được công nhận của An Thế Cao làm mẫu dương và các bản dịch "
  "khác làm mẫu âm, huấn luyện BERT, RBT6 và SVM để phân loại. RBT6 cho kết quả tốt nhất. Khi áp "
  "dụng cho 35 văn bản bị coi là không đáng tin, đánh giá của mô hình khớp với kết luận khảo "
  "chứng. Tác giả còn kiểm tra độ bền với dị bản, dấu câu và độ dài bằng che từ, chèn dấu câu "
  "ngẫu nhiên và trích đoạn ngẫu nhiên.")
cmp_table("Đối chiếu với Lu, Zheng & Fang (2025).", [
    ["Cách dùng mô hình", "Huấn luyện có giám sát (fine-tune phân loại)",
     "Embedding không giám sát, phân cụm cosine, chỉ làm đối chứng"],
    ["Mô hình", "BERT, RBT6, SVM", "SikuBERT (GuwenBERT cấu hình sẵn)"],
    ["Đánh giá", "Precision, recall; thử nghiệm độ bền", "So sánh định tính với phân cụm văn phong"],
    ["Kết quả", "Mô hình phân biệt tốt bản dịch thật của An Thế Cao",
     "Embedding nhóm theo chủ đề (ví dụ *Pháp Hoa* với *Duy-ma-cật*)"],
])
ssk("Cùng dùng mô hình ngôn ngữ tiền huấn luyện cho bài toán dịch giả kinh Hán.",
    "Hai cách dùng khác nhau về bản chất: phân loại có giám sát học được những gì phân biệt dịch "
    "giả từ dữ liệu có nhãn; embedding không giám sát chỉ phản ánh những gì mô hình đã học lúc "
    "tiền huấn luyện, chủ yếu là ngữ nghĩa.",
    "Hai kết quả không mâu thuẫn mà bổ sung cho nhau: embedding thô chưa đủ cho bài toán định danh "
    "dịch giả và cần một tầng phân loại có giám sát. Dự án cũng chưa có số liệu BERT trong bundle, "
    "nên phần này là định hướng hơn là kết luận.")

# ---- 4.7
H("4.7 Fang & Lu (2023) — vị trí của dự án trong lĩnh vực", 2)
J("Bài tổng quan ghi nhận rằng ghi chép dịch giả trong các bản Đại tạng kinh thường xuyên sai, "
  "rằng các nghiên cứu gần đây kết hợp bằng chứng ngoại tại (kinh lục, lời tựa, tiểu sử, trích "
  "dẫn) với bằng chứng nội tại (thuật ngữ, văn phong, từ vựng thông thường, ngữ pháp, ngữ âm), "
  "và rằng xu hướng hiện nay coi trọng từ vựng thông thường và cú pháp hơn thuật ngữ, vì thuật "
  "ngữ dễ bị đời sau thay thế hàng loạt.")
J("Bài tổng quan cũng nêu một giới hạn: ngay trong các “văn bản lõi” của cùng một dịch giả "
  "cũng có độ không đồng nhất, do văn phong thay đổi theo thời gian hoặc do người bút thụ "
  "(筆受者) trong nhóm dịch khác nhau; vì vậy không thể kết luận chỉ từ một vài cụm từ. Điều "
  "này giải thích một phần vì sao nhóm Pháp Hiển trong dự án kém đồng nhất (mục 3.1), và cũng "
  "trùng với cách Radich hiểu nhãn dịch giả là “xưởng dịch”.")
J("Đối chứng định lượng của dự án chủ yếu là bằng chứng nội tại; mục 4.9 mới "
  "bổ sung đối chiếu bước đầu với kinh lục. Việc chọn hư từ và ký tự phổ biến "
  "thay vì thuật ngữ đúng với xu hướng mà bài tổng quan mô tả. Khảo cứu ngoại văn "
  "vẫn chưa đủ sâu, nên các kết luận chỉ nên dùng như một nguồn bằng chứng bổ sung cho "
  "nghiên cứu ngữ văn, không thay thế nó.")

# ---- 4.8 methods
H("4.8 Đối chiếu với tài liệu phương pháp stylometry", 2)
caption_table("Cài đặt của dự án so với các tài liệu phương pháp chuẩn.")
T(["Tài liệu", "Khuyến nghị / mô tả", "Dự án", "Nhận xét"], [
    ["Burrows (2002)", "Delta: trung bình trị tuyệt đối hiệu z-score trên các từ phổ biến nhất",
     "Cài đặt đúng công thức, đơn vị là ký tự (chữ Hán không có ranh giới từ)", "Phù hợp"],
    ["Evert và cộng sự (2017)", "Chuẩn hoá độ dài vector đặc trưng (như Cosine Delta) là yếu "
     "tố quyết định giúp Delta tốt hơn", "Dùng Delta cổ điển (Manhattan), chưa chuẩn hoá vector",
     "Nên thử Cosine Delta"],
    ["Eder, Rybicki & Kestemont (2016)", "Gói R `stylo` làm chuẩn tham chiếu",
     "Đối chiếu: ρ = 0,913, trùng láng giềng 8/22", "Khớp tổng thể, lệch cục bộ"],
    ["Stamatatos (2009)", "Tổng quan đặc trưng và quy trình đánh giá trong định danh tác giả",
     "Dùng n-gram ký tự, MFW, hư từ; đánh giá leave-one-out", "Phù hợp; chưa chia mẫu đều"],
], widths=[3.2, 5.0, 4.6, 3.0], size=9.5)

H("4.9 Đối chiếu kinh lục cổ về T0005 và T0006", 2)
J("Cần phân biệt ghi chép về một *nhan đề* với chứng cứ văn bản còn lại tương ứng "
  "đúng số Taishō. Trong *Xuất Tam Tạng Ký Tập* 出三藏記集, Tăng Hựu liệt kê "
  "*Đại bát nê-hoàn kinh* 大般泥洹經 hai quyển trong mục Chi Khiêm; ở mục "
  "tổng kê các bản 般泥洹, ông viết «其餘三部並闕，未詳同異» (ba bản còn lại "
  "đều thất lạc, chưa rõ giống khác). Phần về 帛法祖 (Bạch/Phách Pháp Tổ) "
  "tại đây chỉ ghi *Duy đãi Bồ-tát kinh* 惟逮菩薩經 một quyển, không phải "
  "một chứng cứ trực tiếp cho T0005 hiện tồn. Các mục trùng tên không thể tự "
  "động đồng nhất với T0005 hoặc T0006.[1]")
J("*Lịch Đại Tam Bảo Ký* 歷代三寶紀, quyển 6, xếp *Nê-hoàn kinh* 泥洹經 "
  "hai quyển vào danh mục của 白法祖; nhưng chính người biên soạn thừa nhận "
  "«《高僧傳》止云祖出一經» (*Cao Tăng Truyện* chỉ nói ông dịch một kinh), "
  "và vì ghi chép thất tán nên phải sưu tập các lục khác. Đây là quy thuộc "
  "thư mục muộn cần khảo chứng, không phải chứng cứ độc lập về chính tay dịch.[2]")
J("*Khai Nguyên Thích Giáo Lục* 開元釋教錄, quyển 13, phân riêng "
  "*Phật bát nê-hoàn kinh* 佛般泥洹經 hai quyển (gán 西晉河內沙門白法祖譯, "
  "tức T0005) với *Bát nê-hoàn kinh* 般泥洹經 hai quyển (新為失譯, "
  "附東晉錄, tức T0006). Tác giả bác cách gán bản thứ hai cho Cầu-na-bạt-đà-la "
  "và cảnh báo có bản chép làm quyển thượng của hai kinh giống hệt nhau do "
  "chép nhầm: «其佛般泥洹經上卷與般泥洹經上卷文句全同者本錯也».[3] "
  "Đây là lý do phải kiểm tra dị bản, ranh giới quyển và đoạn trùng trước khi "
  "diễn giải sự gần nhau của các lát cắt như dấu vân tay người dịch.")
J("Đối thoại hai nguồn chứng cứ: khoảng cách hư từ T0005–T0006 gợi ý quan hệ "
  "văn phong hoặc môi trường dịch, tương thích với giả thuyết nhóm dịch sớm. "
  "Kinh lục vừa ghi nhận các quy thuộc khác nhau vừa chỉ rõ nguy cơ lẫn bản. "
  "Do đó số liệu không thể dùng để xác nhận hay bác bỏ dứt điểm nhãn của "
  "kinh lục; cần đối chiếu từng quyển và các bản truyền trước khi xét người dịch.")

# ================================================================== 5
sec2 = doc.add_section()
sec2.orientation = WD_ORIENT.LANDSCAPE
sec2.page_width, sec2.page_height = Cm(29.7), Cm(21.0)
sec2.left_margin = sec2.right_margin = Cm(2.0)
H("5. Bảng so sánh tổng hợp", 1)
caption_table("So sánh tổng hợp dự án với các nghiên cứu trước theo cùng tiêu chí.")
T(["Tiêu chí", "Hung et al. 2010", "Hung & Anālayo 2017", "Bingenheimer et al. 2017",
   "Radich 2019", "Lu et al. 2025", "Dự án này"], [
    ["Bài toán", "Một nhóm văn bản có đồng nhất không", "Hai bộ kinh có cùng dịch giả không",
     "Hư từ có phản ánh thời kỳ không", "Ghi chép dịch giả của T7 có đúng không",
     "Văn bản nào thật sự của An Thế Cao", "Gán dịch giả T7, định danh T6"],
    ["Dữ liệu", "72 kinh lẻ *Trung A-hàm*", "T26 và T125 (mỗi quyển một mẫu)", "3 bản dịch *Gaṇḍavyūha*",
     "Corpus Pháp Hiển và Cầu-na-bạt-đà-la, tra trên toàn Taishō", "14 văn bản dương + mẫu âm; 35 văn bản cần xét",
     "22 văn bản, 10 nhãn dịch giả"],
    ["Đặc trưng", "n-gram độ dài biến thiên", "Gram phổ biến", "33 hư từ",
     "Từ, cụm từ, cú pháp hiếm", "Toàn văn qua mô hình ngôn ngữ", "n-gram, MFW, 33 hư từ (3 trục)"],
    ["Phương pháp", "PCA", "PCA", "PCA", "TACL + đọc định tính", "BERT, RBT6, SVM có giám sát",
     "Delta, PCA, Ward, xếp hạng; SikuBERT đối chứng"],
    ["Có giám sát", "Không", "Không", "Không", "Không (định tính)", "Có", "Bán giám sát (xếp hạng theo nhãn tham chiếu) + không giám sát"],
    ["Kiểm soát nội dung", "—", "—", "Dùng hư từ", "Đọc ngữ cảnh từng marker", "—",
     "So sánh 3 trục, kết luận theo trục hư từ"],
    ["Kiểm định", "Xu hướng trên PCA", "Xu hướng trên PCA + cụm từ quyết định", "Mẫu hình trên PCA",
     "Bảng marker và mật độ", "Precision/recall, thử độ bền (che từ, chèn dấu câu, trích đoạn)", "Ngưỡng đặt trước, ARI, R stylo"],
    ["Kết luận", "Ủng hộ Mizuno", "Hai văn phong khác nhau", "Phân biệt được thời kỳ",
     "T7 không thuộc Pháp Hiển; gần T189", "Phân loại khớp khảo chứng", "T7 → Cầu-na-bạt-đà-la, gần T189; T5–T6 một cặp, gần Chi Khiêm; tín hiệu thời kỳ chưa định niên đại T6"],
], widths=[2.6, 3.3, 3.3, 3.3, 3.6, 3.6, 4.0], size=8.5, highlight_col=6, first_col_bold=True)
J("Ghi chú: dấu “—” nghĩa là phần tóm tắt và các đoạn đã đọc của bài không mô tả bước này như "
  "một bước riêng; không có nghĩa là tác giả không quan tâm tới vấn đề đó.")

sec3 = doc.add_section()
sec3.orientation = WD_ORIENT.PORTRAIT
sec3.page_width, sec3.page_height = Cm(21.0), Cm(29.7)
sec3.left_margin, sec3.right_margin = Cm(3.0), Cm(2.0)

# ================================================================== 6
H("6. Điểm mới của dự án", 1)
news = [
    ("Kiểm chứng độc lập kết luận của Radich (2019).",
     "Dùng phương pháp thống kê tần suất, khác hẳn phương pháp marker hiếm của Radich, với ngưỡng "
     "chấp nhận đặt trước khi chạy. Kết quả trùng cả tầng 1 (T7 không thuộc Pháp Hiển, gần "
     "Cầu-na-bạt-đà-la) lẫn tầng 2 (T7 gần T189 nhất)."),
    ("Bằng chứng thống kê cho cặp T5–T6.",
     "T5 và T6 gần nhau nhất trên cả ba trục, ứng viên tiếp theo là Chi Khiêm (đứng trên Trúc "
     "Pháp Hộ ở hai trục ít phụ thuộc nội dung), và cả hai nằm trong nhóm văn bản sớm. Điều này "
     "tương thích với một phần luận điểm của Park (2008), Nattier (2008) và Li Zhouyuan (2020) "
     "theo phép đo nội văn; chưa đủ để loại giả thuyết Trúc Pháp Hộ của Iwamatsu (1976)."),
    ("Khảo sát nhiễu nội dung bằng ba trục.",
     "Các nghiên cứu n-gram trước thường chỉ dùng một loại đặc trưng. Dự án báo cáo song song "
     "XUZI, STYLE và NGRAM; ba trục không độc lập và XUZI vẫn chịu ảnh hưởng của "
     "nội dung, nên chỉ dùng để đánh giá độ ổn định của tín hiệu nội văn."),
    ("Lặp lại tín hiệu thời kỳ của Bingenheimer et al. (2017) trên corpus mới.",
     "PC2 của trục STYLE tách các nhóm tham chiếu đã gán nhãn, khi giữ T0006 ngoài "
     "phép so sánh. Vị trí T0006 chỉ là tín hiệu niên đại mô tả, không phải "
     "kiểm định độc lập; corpus bao gồm nhiều kinh và dịch giả."),
    ("Đối chứng giữa mô hình ngôn ngữ và stylometry.",
     "Embedding SikuBERT không giám sát nhóm theo chủ đề, bổ sung cho kết quả có giám sát của Lu "
     "et al. (2025) và cho thấy cần tầng phân loại nếu muốn dùng mô hình ngôn ngữ."),
    ("Pipeline mở, chạy lại được, có kiểm thử.",
     "Toàn bộ quy trình từ TEI XML của CBETA tới báo cáo là các lệnh Python, có 35 kiểm thử tự "
     "động, đối chiếu chéo với R `stylo` và dashboard Streamlit. Muốn kiểm tra một giả thuyết "
     "khác chỉ cần đổi danh sách văn bản trong `config/`."),
]
caption_table("Tóm tắt điểm mới và nghiên cứu được đối chiếu.")
T(["#", "Điểm mới", "Nội dung", "Đối chiếu"],
  [[str(i + 1), a, b, c] for i, ((a, b), c) in enumerate(zip(news, [
      "Radich 2019", "Park 2008; Nattier 2008", "Hung 2010; Hung & Anālayo 2017",
      "Bingenheimer et al. 2017", "Lu et al. 2025", "Eder et al. 2016"]))],
  widths=[0.8, 4.0, 8.0, 3.0], size=9.5)

# ================================================================== 7
H("7. Giới hạn", 1)
B(["**Corpus nhỏ và không cân bằng.** 22 văn bản, 10 nhãn dịch giả; Bạch Pháp Tổ chỉ có "
   "T0005 (n = 1), không ước lượng được phương sai giữa tác phẩm. Độ dài chênh lệch hơn 100 lần. "
   "Thử chia 3.000–5.000 ký tự ở mục 3.6 là độ nhạy có điều kiện, không bổ sung tác phẩm độc lập.",
   "**Nhóm Pháp Hiển không đồng nhất.** Gồm một bản đồng dịch (T1425), một du ký (T2085) và một "
   "văn bản rất ngắn (T0745); 2/4 văn bản bị gán nhầm.",
   "**Nhãn của T0007 đơn giản hoá Radich.** Radich chỉ chắc rằng T7 không thuộc Pháp Hiển.",
   "**Nhãn của T0005 bị tranh luận.** Kết quả T6 nên diễn giải theo Park và Nattier (mục 4.5).",
   "**Đếm hư từ còn thô.** Chưa loại các trường hợp hư từ nằm trong thuật ngữ.",
   "**Phân đoạn từ chưa được đo.** `data/gold/` chưa có mẫu gán nhãn tay.",
   "**Đối chiếu với R chỉ khớp một phần.** ρ = 0,913 nhưng láng giềng gần nhất chỉ trùng 8/22.",
   "**Delta cổ điển.** Chưa thử Cosine Delta, biến thể mà Evert et al. (2017) cho thấy tốt hơn.",
   "**Chưa có đối chứng ngoại văn đầy đủ.** Đối chiếu kinh lục ngắn ở mục 4.9 "
   "không thay thế khảo chứng dị bản, lời tựa và lịch sử truyền bản.",
   "**Nhánh BERT chưa có số liệu trong bundle.**"])

# ================================================================== 8
H("8. Hướng phát triển", 1)
N(["Bổ sung các văn bản Radich nêu (T192, T193, T383 và các văn bản liên quan tới Bảo Vân) để "
   "kiểm tra trực tiếp giả thuyết “xưởng dịch”.",
   "Mở rộng corpus Bạch Pháp Tổ bằng các tác phẩm được xác minh độc lập (nếu có), "
   "rồi kiểm tra bỏ-một-văn-bản-ra và ảnh hưởng của dị bản; không coi các lát cắt "
   "trong một tác phẩm là mẫu tác giả độc lập.",
   "Thử Cosine Delta và thuật toán n-gram độ dài biến thiên của Hung et al. (2010).",
   "Lọc hư từ nằm trong thuật ngữ bằng từ điển `data/dict/ddb_terms.txt`.",
   "Thêm tầng phân loại có giám sát trên embedding SikuBERT/GuwenBERT để so sánh trực tiếp với "
   "Lu et al. (2025).",
   "Bổ sung thêm văn bản Chi Khiêm để kiểm tra kết quả T5–T6 với nhóm tham chiếu lớn hơn.",
   "Gán nhãn tay mẫu phân đoạn trong `data/gold/` để đo F1."])

# ================================================================== 9
H("9. Kết luận", 1)
J("Dự án cho thấy một quy trình stylometry đơn giản, dựa trên ký tự phổ biến và hư từ, có thể "
  "tái lập kết luận của một nghiên cứu ngữ văn chi tiết. Với T7, kết quả trùng Radich (2019) ở cả "
  "hai tầng: T7 không thuộc nhóm Pháp Hiển và gần nhất với *Quá khứ hiện tại nhân quả kinh* "
  "(T189). Với T6, kết quả nội văn phù hợp với giả thuyết T5–T6 có quan hệ gần gũi "
  "và gợi ý một môi trường dịch sớm; phép chia đoạn duy trì khoảng cách tương đối "
  "với hai văn bản Chi Khiêm, nhưng không phân giải được tác quyền cá nhân.")
J("So với các nghiên cứu trước, đóng góp chính của dự án là kiểm chứng độc lập bằng phương pháp "
  "khác, khảo sát nhiễu nội dung bằng ba trục đặc trưng, kiểm tra độ nhạy theo lát cắt "
  "và đối chiếu bước đầu với kinh lục; tín hiệu thời kỳ của hư từ trên "
  "một corpus mới cũng đáng khảo sát thêm. Giới hạn chính là corpus "
  "nhỏ, nhóm tham chiếu Bạch Pháp Tổ n = 1 và bằng chứng ngoại văn chưa toàn diện. Vì vậy, kết quả nên "
  "được dùng như bằng chứng bổ sung cho nghiên cứu ngữ văn học, không phải kết luận cuối cùng "
  "về dịch giả.")

# ================================================================== refs
page_break()
H("Tài liệu tham khảo", 1)
refs = [
    "Bingenheimer, M., Hung, J.-J. & Hsieh, C.-H. (2017). Stylometric analysis of Chinese Buddhist "
    "texts: Do different Chinese translations of the *Gaṇḍavyūha* reflect stylistic features that "
    "are typical for their age? *Journal of the Japanese Association for Digital Humanities*, 2(1), "
    "1–24. https://doi.org/10.17928/jjadh.2.1_1",
    "Burrows, J. (2002). 'Delta': A measure of stylistic difference and a guide to likely "
    "authorship. *Literary and Linguistic Computing*, 17(3), 267–287. "
    "https://doi.org/10.1093/llc/17.3.267",
    "CBETA (Chinese Buddhist Electronic Text Association). Bản điện tử *Taishō shinshū daizōkyō* "
    "大正新脩大藏經, định dạng TEI P5 XML. https://www.cbeta.org/",
    "Eder, M., Rybicki, J. & Kestemont, M. (2016). Stylometry with R: A package for computational "
    "text analysis. *The R Journal*, 8(1), 107–121. https://journal.r-project.org/articles/RJ-2016-007/",
    "Evert, S., Proisl, T., Jannidis, F., Reger, I., Pielström, S., Schöch, C. & Vitt, T. (2017). "
    "Understanding and explaining Delta measures for authorship attribution. *Digital Scholarship "
    "in the Humanities*, 32(suppl. 2), ii4–ii16. https://doi.org/10.1093/llc/fqx023",
    "Fang Yixin 方一新 & Lu Lu 卢鹭 (2023). 近十余年从语言角度考辨可疑佛经成果的回顾与展望. "
    "*浙江大学学报(人文社会科学版)*, 53(2), 5–28. "
    "https://doi.org/10.3785/j.issn.1008-942X.CN33-6000/C.2022.05.065",
    "GuwenBERT (Ethan-yt). Mô hình tiền huấn luyện cho cổ văn Trung Quốc. "
    "https://github.com/ethan-yt/guwenbert",
    "Hung, J.-J. & Anālayo (2017). A quantitative textual analysis of the translation idiom of the "
    "*Madhyama-āgama* and the *Ekottarika-āgama*. Trong Dhammadinnā (chủ biên), *Research on the "
    "Madhyama-āgama* (tr. 177–196). Taipei: Dharma Drum Publishing Corporation.",
    "Hung, J.-J., Bingenheimer, M. & Wiles, S. (2010). Quantitative evidence for a hypothesis "
    "regarding the attribution of early Buddhist translations. *Literary and Linguistic "
    "Computing*, 25(1), 119–134. https://doi.org/10.1093/llc/fqp036",
    "Iwamatsu Asao 岩松浅夫 (1976). 涅槃経小本の翻訳者 [Nehan gyō shōhon no hon'yakusha]. "
    "*印度学仏教学研究 (IBK)*, 25(1), 244–247. (Dẫn theo Radich 2019 và CBC@.)",
    "Li Zhouyuan 李周淵 (2020). 三國支謙譯經研究. Luận án tiến sĩ, 法鼓文理學院 (Dharma Drum "
    "Institute of Liberal Arts), tr. 65–68. (Dẫn theo Fang & Lu 2023.)",
    "Lu Lu 卢鹭, Zheng Yi 郑伊 & Fang Yixin 方一新 (2025). 语言模型：汉译佛经考辨的新方法 "
    "[Utilizing language models for the attribution of Chinese Buddhist translations: A case "
    "study of An Shigao's works]. *浙江大学学报(人文社会科学版)*, 55(2), 82–101. "
    "https://doi.org/10.3785/j.issn.1008-942X.CN33-6000/C.2024.03.061",
    "Nattier, J. (2008). *A Guide to the Earliest Chinese Buddhist Translations: Texts from the "
    "Eastern Han 東漢 and Three Kingdoms 三國 Periods* (Bibliotheca Philologica et Philosophica "
    "Buddhica X). Tokyo: International Research Institute for Advanced Buddhology, Soka University.",
    "Park, J. (2008 [2010]). A new attribution of the authorship of T5 and T6 "
    "*Mahāparinirvāṇa-sūtra*. *Journal of the International Association of Buddhist Studies*, "
    "31(1–2), 339–367.",
    "Radich, M. (2019). Was the *Mahāparinirvāṇa-sūtra* 大般涅槃經 T7 translated by 'Faxian'? An "
    "exercise in the computer-assisted assessment of attributions in the Chinese Buddhist canon. "
    "*Hualin International Journal of Buddhist Studies*, 2(1), 229–279. "
    "https://doi.org/10.15239/hijbs.02.01.08",
    "Radich, M. (chủ trì). *Chinese Buddhist Canonical Attributions* (CBC@). Cơ sở dữ liệu tổng hợp "
    "ý kiến về dịch giả. https://dazangthings.nz/cbc/",
    "Radich, M. và cộng sự. *TACL* — công cụ phân tích văn bản cho corpus CBETA. "
    "https://github.com/ajenhl/tacl ; hướng dẫn: https://dazangthings.nz/tacl-guide/",
    "Stamatatos, E. (2009). A survey of modern authorship attribution methods. *Journal of the "
    "American Society for Information Science and Technology*, 60(3), 538–556. "
    "https://doi.org/10.1002/asi.21001",
    "Wang Shumin 王叔岷 (2007). *古籍虛字廣義* (tái bản lần 2). Taipei: 中華書局. (Dẫn theo "
    "Bingenheimer, Hung & Hsieh 2017.)",
    "Wang Dongbo 王东波, Liu Chang 刘畅, Zhu Zihe 朱子赫, Liu Jiangfeng 刘江峰, Hu Haotian 胡昊天, "
    "Shen Si 沈思 & Li Bin 李斌 (2022). SikuBERT与SikuRoBERTa：面向数字人文的《四库全书》预训练模型"
    "构建及应用研究. *图书馆论坛*, 42(6), 31–43. Mô hình: https://huggingface.co/SIKU-BERT/sikubert",
    "[1] Tăng Hựu 僧祐, *出三藏記集*, quyển 2, T55n2145, "
    "0009c16–18 (帛法祖/惟逮菩薩經) và 0014a08–10 (các bản 般泥洹). "
    "https://cbetaonline.dila.edu.tw/zh-tw/T55n2145_p0009c16 ; "
    "https://cbetaonline.dila.edu.tw/zh-tw/T55n2145_p0014a08",
    "[2] Phí Trường Phòng 費長房, *歷代三寶紀*, quyển 6, T49n2034, 0066a28–b21. "
    "https://cbetaonline.dila.edu.tw/zh-tw/T49n2034_p0066a28",
    "[3] Trí Thăng 智昇, *開元釋教錄*, quyển 13, T55n2154, 0611a01–09. "
    "https://cbetaonline.dila.edu.tw/zh-tw/T55n2154_p0611a01",
]
for ref in refs:
    p = P(ref, align="j")
    p.paragraph_format.left_indent = Cm(1.0)
    p.paragraph_format.first_line_indent = Cm(-1.0)
    p.paragraph_format.space_after = Pt(6)

# ================================================================== appendix
H("Phụ lục A. Cách tái lập số liệu", 1)
J("Số liệu gốc được chạy bằng Python 3.12; phân tích độ nhạy lát cắt ở mục 3.6 "
  "được tính từ `data/clean/` và lưu ở `results/chunk_sensitivity.json` "
  "(bootstrap 2.000 lần, seed 2026). Bộ 35 kiểm thử đã đạt trong lần chạy kiểm tra "
  "sau khi thêm phân tích lát cắt. Thứ tự lệnh tái lập:")
for cmd in ["python -m src.features.feature_matrix",
            "python -m src.analysis.pca_cluster",
            "python -m src.analysis.attribute_anonymous",
            "python -m src.analysis.chunk_sensitivity",
            "python -m src.replication.run_replication",
            "python -m src.analysis.cross_check_delta   (cần results/delta_matrix_R.csv)",
            "pytest -q"]:
    p = doc.add_paragraph()
    r = p.add_run(cmd)
    r.font.name = "Consolas"
    r.font.size = Pt(10)
    p.paragraph_format.left_indent = Cm(1.0)
    p.paragraph_format.space_after = Pt(0)

upd = OxmlElement("w:updateFields")
upd.set(qn("w:val"), "true")
doc.settings.element.append(upd)
OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUT)
print("saved", OUT, "tables", _tab[0], "figures", _fig[0])
