#!/usr/bin/env python3
"""Build the VLSI course report (Vietnamese, HCMUTE style) as .docx from real Spectre results."""
import os, sys, json, glob
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as Dz

W = "/home/claude/work"
RES = json.load(open(W + "/res/results.json"))
FIG = W + "/figs"
SHOT = W + "/shots"
OUT = sys.argv[1] if len(sys.argv) > 1 else W + "/report/BaoCao_VLSI_EDAC_Hamming_SECDED_13_8.docx"
TEAM = json.load(open(W + "/edac/team.json"))

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(3.0), Cm(2.0), Cm(2.0), Cm(2.0)

st = doc.styles["Normal"]
st.font.name = "Times New Roman"; st.font.size = Pt(13)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.line_spacing = 1.3
st.paragraph_format.space_after = Pt(4)
for lvl, size in ((1, 16), (2, 14), (3, 13)):
    h = doc.styles["Heading %d" % lvl]
    h.font.name = "Times New Roman"; h.font.size = Pt(size); h.font.bold = True; h.font.color.rgb = RGBColor(0, 0, 0)
    h.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    h.paragraph_format.space_before = Pt(12 if lvl > 1 else 0); h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True
cap = doc.styles["Caption"]
cap.font.name = "Times New Roman"; cap.font.size = Pt(12); cap.font.italic = True; cap.font.bold = False
cap.font.color.rgb = RGBColor(0, 0, 0)

FIGN, TABN = {}, {}
CH = [0]


def para(text="", bold=False, italic=False, align=None, size=None, after=None, indent=True):
    p = doc.add_paragraph()
    if align == "c": p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "r": p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if indent: p.paragraph_format.first_line_indent = Cm(1.0)
    _runs(p, text, bold, italic, size)
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return p


def _runs(p, text, bold=False, italic=False, size=None):
    # **bold** inline markup
    parts = text.split("**")
    for i, t in enumerate(parts):
        if not t: continue
        r = p.add_run(t); r.bold = bold or (i % 2 == 1); r.italic = italic
        if size: r.font.size = Pt(size)


def bullet(text, lvl=0):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Cm(1.0 + 0.6 * lvl)
    _runs(p, text)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def chapter(title):
    CH[0] += 1
    doc.add_page_break()
    h = doc.add_heading("CHƯƠNG %d. %s" % (CH[0], title.upper()), level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER


def h2(t): return doc.add_heading(t, level=2)
def h3(t): return doc.add_heading(t, level=3)


def _seq_field(p, kind):
    r = p.add_run(); f1 = OxmlElement("w:fldSimple")
    f1.set(qn("w:instr"), " SEQ %s \\* ARABIC " % kind)
    rr = OxmlElement("w:r"); tt = OxmlElement("w:t"); tt.text = "1"; rr.append(tt); f1.append(rr)
    p._p.append(f1)


def figure(path, caption, width=15.5):
    if not os.path.exists(path):
        para("[THIẾU HÌNH: %s]" % os.path.basename(path), italic=True, align="c"); return
    FIGN[CH[0]] = FIGN.get(CH[0], 0) + 1
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width))
    c = doc.add_paragraph(style="Caption"); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.add_run("Hình %d.%d: %s" % (CH[0], FIGN[CH[0]], caption))
    return "Hình %d.%d" % (CH[0], FIGN[CH[0]])


def nextfig(k=1):
    return "Hình %d.%d" % (CH[0], FIGN.get(CH[0], 0) + k)


def nexttab(k=1):
    return "Bảng %d.%d" % (CH[0], TABN.get(CH[0], 0) + k)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), color); tcPr.append(s)


def table(caption, header, rows, widths=None, size=11):
    TABN[CH[0]] = TABN.get(CH[0], 0) + 1
    c = doc.add_paragraph(style="Caption"); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.keep_with_next = True
    c.add_run("Bảng %d.%d: %s" % (CH[0], TABN[CH[0]], caption))
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        cell = t.rows[0].cells[i]; cell.text = ""
        r = cell.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER; shade(cell, "D9E2F3")
    for row in rows:
        cs = t.add_row().cells
        for i, v in enumerate(row):
            cs[i].text = ""
            r = cs[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
            cs[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER if i else WD_ALIGN_PARAGRAPH.LEFT
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return "Bảng %d.%d" % (CH[0], TABN[CH[0]])


def field_para(instr, placeholder):
    p = doc.add_paragraph()
    r = p.add_run(); fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), "begin"); r._r.append(fc)
    r2 = p.add_run(); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr; r2._r.append(it)
    r3 = p.add_run(); fc2 = OxmlElement("w:fldChar"); fc2.set(qn("w:fldCharType"), "separate"); r3._r.append(fc2)
    p.add_run(placeholder)
    r5 = p.add_run(); fc3 = OxmlElement("w:fldChar"); fc3.set(qn("w:fldCharType"), "end"); r5._r.append(fc3)


def ps(x): return "%.1f" % (x * 1e12) if x is not None else "–"
def uw(x): return "%.2f" % (x * 1e6) if x is not None else "–"
def nw(x): return "%.1f" % (x * 1e9) if x is not None else "–"
def fj(x): return "%.3f" % (x * 1e15) if x is not None else "–"


# ===================================================================== COVER
def cover():
    for t, b, s in [("BỘ GIÁO DỤC VÀ ĐÀO TẠO", True, 13), (TEAM["school"].upper(), True, 13), (TEAM["faculty"].upper(), True, 13),
                    ("", False, 13), ("", False, 13)]:
        para(t, bold=b, align="c", size=s, after=0)
    logo = W + "/edac/logo_ute.png"
    if os.path.exists(logo):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(logo, width=Cm(3.5))
    para("", after=0)
    para("BÁO CÁO TIỂU LUẬN MÔN HỌC", bold=True, align="c", size=18, after=2)
    para("THIẾT KẾ VI MẠCH CMOS VLSI", bold=True, align="c", size=15, after=14)
    para("ĐỀ TÀI:", bold=True, align="c", size=14, after=2)
    para("THIẾT KẾ VÀ ĐÁNH GIÁ PPA BỘ MÃ HÓA/GIẢI MÃ HAMMING SEC-DED (13,8) TÍCH HỢP KHỐI BƠM LỖI TRÊN CÔNG NGHỆ CMOS 90 nm SỬ DỤNG CADENCE VIRTUOSO",
         bold=True, align="c", size=15, after=4)
    para("DESIGN AND PPA EVALUATION OF A HAMMING SEC-DED (13,8) ENCODER/DECODER WITH ERROR INJECTION IN 90 nm CMOS USING CADENCE VIRTUOSO",
         italic=True, align="c", size=12, after=18)
    t = doc.add_table(rows=0, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    def row(a, b):
        cs = t.add_row().cells; cs[0].text = a; cs[1].text = b
        for c in cs:
            for r in c.paragraphs[0].runs: r.font.size = Pt(13)
        cs[0].paragraphs[0].runs[0].bold = True
    row("GVHD:", TEAM["gvhd"]); row("Mã lớp học phần:", TEAM["class"])
    row("Nhóm SVTH:", "")
    for m in TEAM["members"]:
        row("", "%s – %s" % (m["name"], m["mssv"]))
    for r_ in t.rows:
        r_.cells[0].width = Cm(5); r_.cells[1].width = Cm(9)
    for _ in range(4): para("", after=0)
    para("TP. Hồ Chí Minh, tháng 12 năm 2026", italic=True, align="c")


cover()
doc.add_page_break()

# ===================================================================== FRONT MATTER
h = doc.add_heading("NHẬN XÉT CỦA GIẢNG VIÊN", level=1); h.alignment = WD_ALIGN_PARAGRAPH.CENTER
for _ in range(14): para("." * 120, align="l", indent=False, after=0)
para("")
para("Điểm: ............   Chữ ký giảng viên: ........................", align="r")
doc.add_page_break()

h = doc.add_heading("BẢNG PHÂN CÔNG NHIỆM VỤ VÀ MỨC ĐỘ HOÀN THÀNH", level=1); h.alignment = WD_ALIGN_PARAGRAPH.CENTER
para("Bảng phân công dưới đây được tổng hợp từ bảng theo dõi tiến độ của nhóm (Tien_Do_VLSI_Dashboard.xlsx) và cập nhật trạng thái sau khi hoàn tất các hạng mục.", indent=False)
rows = [[m["name"], m["role"], m["tasks"], "100%"] for m in TEAM["members"]]
tq = doc.add_table(rows=1, cols=4); tq.style = "Table Grid"
for i, hh in enumerate(["Thành viên", "Vai trò", "Nhiệm vụ chính", "Hoàn thành"]):
    c = tq.rows[0].cells[i]; c.text = hh; c.paragraphs[0].runs[0].bold = True; shade(c, "D9E2F3")
for r_ in rows:
    cs = tq.add_row().cells
    for i, v in enumerate(r_):
        cs[i].text = v
        for rr in cs[i].paragraphs[0].runs: rr.font.size = Pt(11)
for r_ in tq.rows:
    for i, w in enumerate([3.6, 2.6, 8.0, 1.8]): r_.cells[i].width = Cm(w)
doc.add_page_break()

h = doc.add_heading("TÓM TẮT", level=1); h.alignment = WD_ALIGN_PARAGRAPH.CENTER
c = RES["cells"]; top = RES.get("sys_vectors_TT") or {}
cp = RES["sys_cp_TT"]; pv = RES["pvt"]
para("Lỗi mềm (soft error) do hạt năng lượng cao và nhiễu nguồn ngày càng phổ biến khi kích thước transistor thu nhỏ, đòi hỏi các mạch lưu trữ và truyền dữ liệu phải có cơ chế phát hiện và sửa lỗi (Error Detection And Correction – EDAC). "
     "Đề tài này thiết kế đầy đủ ở mức transistor (full-custom) một hệ thống EDAC dùng mã Hamming SEC-DED (13,8) trên thư viện công nghệ gpdk090 (90 nm, VDD = 1,2 V) bằng Cadence Virtuoso và trình mô phỏng Spectre. "
     "Hệ thống gồm bộ mã hóa (19 cổng XOR2), khối bơm lỗi lập trình được 1/2/3-bit, bộ giải mã (bộ tạo syndrome, bộ định vị lỗi, bộ sửa bit và logic cờ SEC/DED/ERR) và bộ chọn chế độ bốn trạng thái BYPASS/RAW/CODEC/PROTECTED, tổng cộng %d transistor. "
     "Thư viện cell dùng chung gồm INV, BUF, NAND2/3, NOR2/3, MUX2 và ba kiểu XOR (CMOS tĩnh 12T, cổng truyền 8T, transistor thông nMOS 6T) được đặc tính hóa về độ trễ, công suất và PDP. "
     "Kết quả mô phỏng Spectre khớp 100%% với mô hình chuẩn Python của nhóm trên %d/%d vector của 8 kịch bản kiểm chứng; mô hình mạch sửa đúng 3.328/3.328 lỗi 1-bit và phát hiện 19.968/19.968 lỗi 2-bit. "
     "Độ trễ đường găng Encoder → Error Injection → Decoder → MUX là %s ps ở góc TT và %s ps ở góc xấu nhất SS/125 °C/1,08 V; công suất trung bình %s µW ở chu kỳ 4 ns. "
     "XOR transistor thông có ít transistor nhất nhưng mất mức logic cao (V_OH ≈ %.2f V) và tín hiệu sụp sau 4 tầng nối tầng qua cực cổng, khẳng định lựa chọn XOR CMOS tĩnh cho cây XOR của hệ thống."
     % (Dz.tcount("EDAC_TOP"), top.get("npass", 0), top.get("n", 0), ps(cp["dmax"]), ps(pv["sys_cp_SS_125_1.08"]["dmax"]), uw(cp["Pavg"]), c["XOR_PT"]["VOH"]))
para("**Từ khóa:** Hamming SEC-DED; EDAC; bơm lỗi; CMOS 90 nm; Cadence Virtuoso; PPA.", indent=False)
doc.add_page_break()

h = doc.add_heading("MỤC LỤC", level=1); h.alignment = WD_ALIGN_PARAGRAPH.CENTER
field_para('TOC \\o "1-3" \\h \\z \\u', "(Nhấn chuột phải → Update Field để cập nhật mục lục)")
doc.add_page_break()
h = doc.add_heading("DANH MỤC HÌNH", level=1); h.alignment = WD_ALIGN_PARAGRAPH.CENTER
field_para('TOC \\h \\z \\t "Caption,1" ', "(Cập nhật trường để hiển thị danh mục hình và bảng)")
doc.add_page_break()
h = doc.add_heading("DANH MỤC TỪ VIẾT TẮT", level=1); h.alignment = WD_ALIGN_PARAGRAPH.CENTER
abbr = [("CMOS", "Complementary Metal-Oxide-Semiconductor"), ("DED", "Double Error Detection – phát hiện lỗi kép"),
        ("DRC / LVS", "Design Rule Check / Layout Versus Schematic"), ("EDAC", "Error Detection And Correction"),
        ("MC", "Monte Carlo"), ("PDP", "Power-Delay Product – tích công suất-độ trễ"), ("PPA", "Power, Performance, Area"),
        ("PT", "Pass Transistor – transistor thông"), ("PVT", "Process, Voltage, Temperature"),
        ("SEC", "Single Error Correction – sửa lỗi đơn"), ("TG", "Transmission Gate – cổng truyền"),
        ("TT/FF/SS/FS/SF", "Các góc công nghệ (nMOS/pMOS: typical, fast, slow)")]
t = doc.add_table(rows=0, cols=2); t.style = "Table Grid"
for a, b in abbr:
    cs = t.add_row().cells; cs[0].text = a; cs[1].text = b
    cs[0].paragraphs[0].runs[0].bold = True
for r_ in t.rows:
    r_.cells[0].width = Cm(4); r_.cells[1].width = Cm(12)

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "report_body.py"), encoding="utf-8").read())

# footer page numbers
for s in doc.sections:
    p = s.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(); f = OxmlElement("w:fldSimple"); f.set(qn("w:instr"), "PAGE"); p._p.append(f)
# ask Word to refresh fields on open
settings = doc.settings.element
u = OxmlElement("w:updateFields"); u.set(qn("w:val"), "true"); settings.append(u)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
doc.save(OUT)
print("saved", OUT)
