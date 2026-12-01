"""Xuất dự thảo báo cáo Word theo thể thức NĐ 30/2020/NĐ-CP từ _trung-gian/bao-cao.md.

Cú pháp bao-cao.md (mỗi dòng không trống là một đoạn):
  TRICH_YEU: ...            (tùy chọn, dòng đầu) thay trích yếu mặc định
  ## I. KẾT QUẢ ...         đề mục cấp 1 (đậm)
  ### 1. Công tác ...       đề mục cấp 2 (đậm)
  #### a) ...               đề mục cấp 3 (nghiêng)
  ##### - ...               đề mục cấp 4 (nghiêng)
  **đậm**  *nghiêng*  ==tô vàng (chỗ cần kiểm tra)==
  [^3] chú thích; định nghĩa:  [^3]: Nội dung chú thích.
  [CẦN BỔ SUNG: ...] và [CẦN KIỂM TRA: ...] tự động tô vàng.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_LINE_SPACING
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from common import LoiSkill, read_json, thu_muc_trung_gian

FONT = "Times New Roman"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _font(run, size=14, bold=None, italic=None):
    run.font.name = FONT
    run.font.size = Pt(size)
    rpr = run._r.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), FONT)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def _para(container, text="", size=14, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.CENTER,
          after=0, before=0, indent=None):
    p = container.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_after, pf.space_before = Pt(after), Pt(before)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    if indent is not None:
        pf.first_line_indent = indent
    if text:
        _font(p.add_run(text), size, bold, italic)
    return p


def _gach(container, rong_cm, o_cm):
    """Đường kẻ ngắn (tên cơ quan, tiêu ngữ, trích yếu): đoạn trống cao 5pt có viền dưới, thu hẹp bằng thụt lề."""
    p = container.add_paragraph()
    lui = max((o_cm - rong_cm) / 2, 0)
    pf = p.paragraph_format
    pf.left_indent, pf.right_indent = Cm(lui), Cm(lui)
    pf.space_after, pf.space_before = Pt(0), Pt(0)
    pf.line_spacing = Pt(5)
    ppr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "000000")):
        bot.set(qn(k), v)
    bdr.append(bot)
    ppr.append(bdr)
    r = p.add_run()
    _font(r, 2)
    return p


def _do_rong_bang(table, widths_cm):
    """Word dùng tblGrid/tblW chứ không dùng độ rộng ô của python-docx: khai báo đủ để cột không bị co."""
    tbl = table._tbl
    tblPr = tbl.tblPr
    for tag, attrs in (("w:tblW", {"w:w": str(int(sum(widths_cm) * 567)), "w:type": "dxa"}),
                       ("w:tblLayout", {"w:type": "fixed"})):
        el = tblPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            tblPr.append(el)
        for k, v in attrs.items():
            el.set(qn(k), v)
    grid = tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), widths_cm):
        gc.set(qn("w:w"), str(int(w * 567)))
    for row in table.rows:
        for cell, w in zip(row.cells, widths_cm):
            cell.width = Cm(w)


def _o(cell, width_cm):
    cell.width = Cm(width_cm)
    cell.paragraphs[0]._p.getparent().remove(cell.paragraphs[0]._p)
    return cell


def _so_trang(section):
    section.different_first_page_header_footer = True
    p = section.header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    _font(r, 13)
    for tag, attr in (("w:fldChar", {"w:fldCharType": "begin"}), ("w:instrText", None), ("w:fldChar", {"w:fldCharType": "end"})):
        el = OxmlElement(tag)
        if attr:
            for k, v in attr.items():
                el.set(qn(k), v)
        else:
            el.set(qn("xml:space"), "preserve")
            el.text = " PAGE "
        r._r.append(el)


class ChuThich:
    def __init__(self, doc):
        self.doc, self.items = doc, []

    def ref(self, para, text):
        n = len(self.items) + 1
        self.items.append(text)
        r = para.add_run()
        _font(r, 14)
        rpr = r._r.get_or_add_rPr()
        va = OxmlElement("w:vertAlign")
        va.set(qn("w:val"), "superscript")
        rpr.append(va)
        fr = OxmlElement("w:footnoteReference")
        fr.set(qn("w:id"), str(n))
        r._r.append(fr)

    def ghi(self):
        if not self.items:
            return
        rpr = (f'<w:rPr><w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:cs="{FONT}" w:eastAsia="{FONT}"/>'
               '<w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr>')
        rpr_sup = rpr.replace("<w:sz ", '<w:vertAlign w:val="superscript"/><w:sz ')
        notes = [
            '<w:footnote w:type="separator" w:id="-1"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:r><w:separator/></w:r></w:p></w:footnote>',
            '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>',
        ]
        for i, t in enumerate(self.items, 1):
            notes.append(
                f'<w:footnote w:id="{i}"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr>'
                f'<w:r>{rpr_sup}<w:footnoteRef/></w:r><w:r>{rpr}<w:t xml:space="preserve"> {escape(t)}</w:t></w:r></w:p></w:footnote>')
        xml = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:footnotes xmlns:w="{W_NS}">'
               + "".join(notes) + "</w:footnotes>")
        part = Part(PackURI("/word/footnotes.xml"),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml",
                    xml.encode("utf-8"), self.doc.part.package)
        self.doc.part.relate_to(part, RT.FOOTNOTES)


RE_INLINE = re.compile(r"(\*\*.+?\*\*|==.+?==|\[\^\d+\]|\[CẦN (?:BỔ SUNG|KIỂM TRA)[^\]]*\]|(?<!\*)\*(?!\*).+?(?<!\*)\*(?!\*))")


def _inline(p, text, notes: dict, ct: ChuThich, size=14, bold=False, italic=False):
    for tok in RE_INLINE.split(text):
        if not tok:
            continue
        b, i, hl = bold, italic, False
        if tok.startswith("**") and tok.endswith("**"):
            tok, b = tok[2:-2], True
        elif tok.startswith("==") and tok.endswith("=="):
            tok, hl = tok[2:-2], True
        elif re.fullmatch(r"\[\^\d+\]", tok):
            key = tok[2:-1]
            ct.ref(p, notes.get(key, f"[CẦN BỔ SUNG: nội dung chú thích {key}]"))
            continue
        elif tok.startswith("[CẦN "):
            hl = True
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            tok, i = tok[1:-1], True
        r = p.add_run(tok)
        _font(r, size, b, i)
        if hl:
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW


def xuat(lam_viec: Path) -> Path:
    import cau_hinh as ch_mod

    tg = thu_muc_trung_gian(lam_viec)
    md_path = tg / "bao-cao.md"
    if not md_path.exists():
        raise LoiSkill(f"Chưa có {md_path}. Claude cần viết nội dung báo cáo trước khi xuất.")
    kk = read_json(tg / "kiem-ke.json")
    ch = ch_mod.doc(Path(kk["cau_hinh"]["file"]).parent)["chung"]
    nam, nam_kh = ch.get("nam_bao_cao"), ch.get("nam_ke_hoach")

    lines = md_path.read_text(encoding="utf-8").splitlines()
    notes, body = {}, []
    trich_yeu = (f"Tổng kết công tác tư pháp năm {nam} và nhiệm vụ, giải pháp công tác tư pháp "
                 f"năm {nam_kh} của {ch.get('ten_co_quan') or 'Bộ Nông nghiệp và Môi trường'}")
    for ln in lines:
        m = re.match(r"\[\^(\d+)\]:\s*(.*)", ln)
        if m:
            notes[m[1]] = m[2].strip()
        elif ln.startswith("TRICH_YEU:"):
            trich_yeu = ln.split(":", 1)[1].strip()
        elif ln.strip():
            body.append(ln.rstrip())

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = FONT, Pt(14)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)
    sec.left_margin, sec.right_margin = Cm(3), Cm(1.5)
    sec.header_distance = Cm(1)
    _so_trang(sec)

    # phần đầu: bảng 2 cột không viền
    # Bảng rộng 17,7 cm (lấn nhẹ ra lề, căn giữa) để tên Bộ và Quốc hiệu cỡ 12 nằm trên một dòng.
    W1, W2 = 8.3, 9.4
    t = doc.add_table(rows=2, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    c = _o(t.cell(0, 0), W1)
    ten_cq = str(ch.get("co_quan_ban_hanh", "")).upper()
    co_cq = 12 if len(ten_cq.replace("|", "")) > 22 else 13  # NĐ 30 cho phép 12–13
    if ch.get("co_quan_chu_quan"):
        _para(c, str(ch["co_quan_chu_quan"]).upper(), co_cq)
    for dong in ten_cq.split("|"):  # dấu | trong cấu hình = chủ động xuống dòng
        _para(c, dong.strip(), co_cq, bold=True)
    _gach(c, 2.4, W1)
    c = _o(t.cell(0, 1), W2)
    _para(c, "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", 12, bold=True)
    _para(c, "Độc lập - Tự do - Hạnh phúc", 14, bold=True)
    _gach(c, 6.1, W2)
    c = _o(t.cell(1, 0), W1)
    _para(c, f"Số:        /{ch.get('ky_hieu', 'BC')}", 13, before=6)
    c = _o(t.cell(1, 1), W2)
    thang = ch.get("thang_ban_hanh") or dt.date.today().month
    _para(c, f"{ch.get('dia_danh', 'Hà Nội')}, ngày      tháng {int(thang):02d} năm {nam}" if str(thang).isdigit()
          else f"{ch.get('dia_danh', 'Hà Nội')}, ngày      tháng {thang} năm {nam}", 14, italic=True, before=6)
    _do_rong_bang(t, [W1, W2])

    _para(doc, "BÁO CÁO", 14, bold=True, before=18)
    ct = ChuThich(doc)
    p = _para(doc, "", 14, bold=True)
    _inline(p, trich_yeu, notes, ct, 14, bold=True)
    _gach(doc, 3.5, 16.5)
    _para(doc, f"Kính gửi: {ch.get('kinh_gui', '')}", 14, before=12, after=12)

    for ln in body:
        m = re.match(r"(#{2,5})\s+(.*)", ln)
        lvl = len(m[1]) if m else 0
        txt = m[2] if m else ln
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.first_line_indent = Cm(1.27)
        pf.space_before, pf.space_after = Pt(0), Pt(6)
        pf.line_spacing = 1.15
        if lvl in (2, 3):
            pf.keep_with_next = True
            _inline(p, txt, notes, ct, 14, bold=True)
        elif lvl >= 4:
            pf.keep_with_next = True
            _inline(p, txt, notes, ct, 14, italic=True)
        else:
            _inline(p, txt, notes, ct, 14)

    # nơi nhận + chữ ký
    t2 = doc.add_table(rows=1, cols=2)
    t2.autofit = False
    _do_rong_bang(t2, [8.0, 8.5])
    left = _o(t2.cell(0, 0), 8.0)
    _para(left, "Nơi nhận:", 12, bold=True, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT, before=12)
    for item in [x.strip() for x in str(ch.get("noi_nhan", "")).split("|") if x.strip()]:
        _para(left, f"- {item}", 11, align=WD_ALIGN_PARAGRAPH.LEFT)
    right = _o(t2.cell(0, 1), 8.5)
    qh = str(ch.get("quyen_han_ky") or "").strip()
    _para(right, qh.upper(), 14, bold=True, before=12) if qh else None
    _para(right, str(ch.get("chuc_vu_ky") or "[CẦN BỔ SUNG: chức vụ]").upper(), 14, bold=True)
    for _ in range(4):
        _para(right, "", 14)
    nk = str(ch.get("nguoi_ky") or "").strip()
    p = _para(right, "", 14, bold=True)
    _inline(p, nk or "[CẦN BỔ SUNG: họ tên người ký]", notes, ct, 14, bold=True)

    ct.ghi()
    out = Path(lam_viec) / f"Du-thao-BC-tong-ket-cong-tac-tu-phap-{nam}.docx"
    try:
        doc.save(out)
    except PermissionError:
        raise LoiSkill(f"Không ghi được {out.name}: file đang mở trong Word. Đóng file rồi chạy lại.")
    return out
