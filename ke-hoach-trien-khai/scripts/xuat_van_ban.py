"""Dựng các văn bản Word (thể thức Nghị định 30/2020/NĐ-CP) từ tệp đặc tả JSON và tự kiểm tra.

Dùng:
    python xuat_van_ban.py <van-ban.json> <thư mục ra> [--hom-nay dd/mm/yyyy] [--chi-kiem-tra]

Cấu trúc JSON: xem references/schema-dac-ta.md. Ví dụ đầy đủ: assets/vi-du-1949/van-ban.json.
Chỗ chưa có thông tin ghi trong ngoặc vuông [ ... ] – script tự tô vàng và liệt kê.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

sys.stdout.reconfigure(encoding="utf-8")
FONT = "Times New Roman"
RONG = {"doc": 16.5, "ngang": 26.2}  # bề rộng vùng chữ (cm)
C, J, L = WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.LEFT


# ------------------------------------------------------------------ tiện ích Word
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


RE_INLINE = re.compile(r"(\*\*.+?\*\*|__.+?__|\[[^\]]+\])")


def _chu(p, text, size=14, bold=False, italic=False):
    """Ghi chữ có định dạng nội dòng: **đậm**, __nghiêng__, [chỗ cần điền] (tô vàng)."""
    for tok in RE_INLINE.split(text or ""):
        if not tok:
            continue
        b, i, hl = bold, italic, False
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            tok, b = tok[2:-2], True
        elif tok.startswith("__") and tok.endswith("__") and len(tok) > 4:
            tok, i = tok[2:-2], True
        elif tok.startswith("[") and tok.endswith("]"):
            hl = True
        r = p.add_run(tok)
        _font(r, size, b, i)
        if hl:
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW


def _para(c, text="", size=14, bold=False, italic=False, align=C, before=0, after=0, indent=False, line=1.0):
    p = c.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    if line == 1.0:
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    else:
        pf.line_spacing = line
    if indent:
        pf.first_line_indent = Cm(1)
    if text:
        _chu(p, text, size, bold, italic)
    return p


def _gach(c, rong_cm, o_cm):
    """Đường kẻ ngang ngắn dưới quốc hiệu, tên cơ quan, trích yếu."""
    p = c.add_paragraph()
    lui = max((o_cm - rong_cm) / 2, 0)
    pf = p.paragraph_format
    pf.left_indent = pf.right_indent = Cm(lui)
    pf.space_after = pf.space_before = Pt(0)
    pf.line_spacing = Pt(5)
    bdr = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "000000")):
        bot.set(qn(k), v)
    bdr.append(bot)
    p._p.get_or_add_pPr().append(bdr)
    _font(p.add_run(), 2)


def _bang(c, widths, style=None, le_o=None):
    t = c.add_table(rows=0, cols=len(widths))
    if style:
        t.style = style
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = t._tbl.tblPr
    for tag, attrs in (("w:tblW", {"w:w": str(int(sum(widths) * 567)), "w:type": "dxa"}), ("w:tblLayout", {"w:type": "fixed"})):
        el = tblPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            tblPr.append(el)
        for k, v in attrs.items():
            el.set(qn(k), v)
    for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(w * 567)))
    if le_o is not None:  # lề trái/phải của ô (cm); bảng đầu văn bản cần hẹp để quốc hiệu không xuống dòng
        mar = OxmlElement("w:tblCellMar")
        for side in ("left", "right"):
            e = OxmlElement(f"w:{side}")
            e.set(qn("w:w"), str(int(le_o * 567)))
            e.set(qn("w:type"), "dxa")
            mar.append(e)
        look = tblPr.find(qn("w:tblLook"))  # đúng thứ tự schema: tblCellMar đứng trước tblLook
        look.addprevious(mar) if look is not None else tblPr.append(mar)
    return t


def _dong(t, widths, header=False):
    r = t.add_row()
    trPr = r._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader" if header else "w:cantSplit")
    trPr.append(el)
    for cell, w in zip(r.cells, widths):
        cell.width = Cm(w)
    return r


def _don_dep(t):
    """Bỏ đoạn rỗng mặc định ở đầu mỗi ô (giữ lại nếu ô chỉ có đoạn đó)."""
    for row in t.rows:
        for cell in row.cells:
            ps = cell.paragraphs
            if len(ps) > 1 and not ps[0].text and not ps[0].runs:
                ps[0]._p.getparent().remove(ps[0]._p)


def _to_mau(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def _so_trang(sec):
    """Số trang giữa lề trên, không hiện ở trang đầu, đánh lại từ 1 mỗi phần."""
    sec.different_first_page_header_footer = True
    sec.header.is_linked_to_previous = False
    sec.first_page_header.is_linked_to_previous = False
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:start"), "1")
    sec._sectPr.append(pg)
    p = sec.header.paragraphs[0]
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    p.alignment = C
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


def _cai_trang(sec, kho):
    if kho == "ngang":
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Cm(29.7), Cm(21)
        sec.left_margin, sec.right_margin = Cm(2), Cm(1.5)
    else:
        sec.orientation = WD_ORIENT.PORTRAIT
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin, sec.right_margin = Cm(3), Cm(1.5)
    sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)
    sec.header_distance = Cm(1)
    _so_trang(sec)


# ------------------------------------------------------------------ các khối
def k_tieu_de(doc, k, dac_ta, rong):
    """Tên cơ quan + quốc hiệu (2 cột). Có/không số, ngày, trích yếu (V/v)."""
    cq = k.get("co_quan") or dac_ta.get("co_quan", ["BỘ NÔNG NGHIỆP", "VÀ MÔI TRƯỜNG"])
    w1 = k.get("rong_trai", 6.3 if rong < 20 else 9)
    w2 = rong - w1
    t = _bang(doc, [w1, w2], le_o=0.1)
    r = _dong(t, [w1, w2])
    tr, ph = r.cells
    if len(cq) == 1:
        _para(tr, cq[0], 13, bold=True)
    else:
        # dòng trên: cơ quan chủ quản (đứng thường) nếu có cơ quan ban hành ở dòng dưới, ngược lại cả 2 dòng in đậm
        tren_dam = k.get("co_quan_dam_ca_hai", len(cq) == 2 and not k.get("co_quan_chu_quan"))
        for i, x in enumerate(cq):
            _para(tr, x, k.get("co_chu_quan", 13) if i < len(cq) - 1 and not tren_dam else 13, bold=tren_dam or i == len(cq) - 1)
    _gach(tr, 2.0, w1)
    if k.get("so"):
        _para(tr, k["so"], 13, before=6)
    for x in k.get("trich_yeu", []):
        _para(tr, x, 12)
    # NĐ 30: quốc hiệu cỡ 12–13; cột phải hẹp (khi có cơ quan chủ quản dài) thì dùng 12 để không xuống dòng
    _para(ph, "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", 13 if w2 >= 9.5 else 12, bold=True)
    _para(ph, "Độc lập - Tự do - Hạnh phúc", 14, bold=True)
    _gach(ph, 5.8, w2)
    if k.get("ngay"):
        _para(ph, k["ngay"], 14, italic=True, before=6)
    _don_dep(t)


def k_giua(doc, k, rong):
    for x in k.get("dong", []):
        _para(doc, x, k.get("co", 14), bold=k.get("dam", False), italic=k.get("nghieng", False),
              before=k.get("truoc", 0), after=0)
    if k.get("gach_duoi"):
        _gach(doc, k.get("rong_gach", 3.5), rong)


def k_muc(doc, k, rong):
    p = _para(doc, k["text"], 14, bold=True, align=J, before=6, after=3, indent=k.get("thut", True), line=1.15)
    p.paragraph_format.keep_with_next = True


def k_doan(doc, k, rong):
    _para(doc, k["text"], k.get("co", 14), bold=k.get("dam", False), italic=k.get("nghieng", False),
          align={"giua": C, "trai": L}.get(k.get("can"), J), before=3, after=3, indent=k.get("thut", True), line=1.15)


def k_ky(doc, k, rong):
    w1 = rong * 0.5
    t = _bang(doc, [w1, rong - w1])
    r = _dong(t, [w1, rong - w1])
    tr, ph = r.cells
    if k.get("noi_nhan"):
        _para(tr, "Nơi nhận:", 12, bold=True, italic=True, align=L, before=6)
        for x in k["noi_nhan"]:
            _para(tr, x, 11, align=L)
    for i, x in enumerate(k.get("chuc_vu", [])):
        _para(ph, x, 14, bold=True, before=6 if i == 0 else 0)
    for _ in range(4):
        _para(ph, " ", 14)
    _para(ph, k.get("ten", "[Họ và tên]"), 14, bold=True)
    _don_dep(t)


def k_bang(doc, k, rong):
    cot = k["cot"]
    widths = [c["rong"] for c in cot]
    tong = sum(widths)
    if tong > rong + 0.05:
        widths = [w * rong / tong for w in widths]
    t = _bang(doc, widths, style="Table Grid")
    co = k.get("co", 11)
    r = _dong(t, widths, header=True)
    for cell, c in zip(r.cells, cot):
        _para(cell, c["ten"], co, bold=True)
        _to_mau(cell, "E7E6E6")
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for d in k["dong"]:
        r = _dong(t, widths)
        if len(d) == 2 and len(cot) > 2:  # dòng nhóm
            a = r.cells[1].merge(r.cells[-1])
            _para(r.cells[0], d[0], co, bold=True)
            _para(a, d[1], co, bold=True, align=L)
            for cell in r.cells:
                _to_mau(cell, "F2F2F2")
            continue
        for j, (cell, v) in enumerate(zip(r.cells, d)):
            can = C if cot[j].get("can") == "giua" else L
            _para(cell, str(v), cot[j].get("co", co), italic=cot[j].get("nghieng", False), align=can, before=1, after=1)
    _don_dep(t)
    if k.get("ghi_chu"):
        _para(doc, k["ghi_chu"], 11, italic=True, align=J, before=6)


def k_trong(doc, k, rong):
    for _ in range(k.get("so", 1)):
        _para(doc, " ")


KHOI = {"giua": k_giua, "muc": k_muc, "doan": k_doan, "ky": k_ky, "bang": k_bang, "trong": k_trong}


def dung(vb: dict, dac_ta: dict, ra: Path) -> Path:
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = FONT, Pt(14)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    for i, ph in enumerate(vb["phan"]):
        kho = ph.get("kho", "doc")
        sec = doc.sections[0] if i == 0 else doc.add_section(WD_SECTION.NEW_PAGE)
        _cai_trang(sec, kho)
        rong = RONG[kho]
        for k in ph["khoi"]:
            if k["loai"] == "tieu_de":
                k_tieu_de(doc, k, dac_ta, rong)
            else:
                KHOI[k["loai"]](doc, k, rong)
    # bỏ đoạn rỗng mặc định đầu tài liệu
    body = doc.element.body
    first = body[0]
    if first.tag == qn("w:p") and not first.xpath(".//w:t"):
        body.remove(first)
    p = ra / vb["ten_file"]
    try:
        doc.save(p)
    except PermissionError:
        raise SystemExit(f"LỖI: không ghi được {p.name} – file đang mở trong Word. Đóng file rồi chạy lại.")
    return p


# ------------------------------------------------------------------ tự kiểm tra
def _chu_cua(vb):
    out = []
    for ph in vb["phan"]:
        for k in ph["khoi"]:
            for key in ("text", "so", "ngay", "ten", "ghi_chu"):
                if isinstance(k.get(key), str):
                    out.append(k[key])
            for key in ("dong", "trich_yeu", "noi_nhan", "chuc_vu"):
                for x in k.get(key, []) or []:
                    out.append(" ".join(map(str, x)) if isinstance(x, list) else str(x))
    return "\n".join(out)


def kiem_tra(dac_ta: dict, hom_nay: dt.date):
    loi, canh_bao, thong_tin = [], [], []
    bang_nv = None
    for vb in dac_ta["van_ban"]:
        for ph in vb["phan"]:
            for k in ph["khoi"]:
                if k["loai"] == "bang" and k.get("nhiem_vu"):
                    bang_nv = k
                if k["loai"] == "bang":
                    n = len(k["cot"])
                    for d in k["dong"]:
                        if len(d) not in (2, n):
                            loi.append(f"{vb['ten_file']}: dòng bảng có {len(d)} ô, bảng có {n} cột: {d[:2]}")
    so_nv = so_nhom = 0
    if bang_nv:
        n_cot = len(bang_nv["cot"])
        bang_nv = {**bang_nv, "dong": [d for d in bang_nv["dong"] if len(d) in (2, n_cot)]}
        so_nhom = sum(1 for d in bang_nv["dong"] if len(d) == 2)
        so_nv = sum(1 for d in bang_nv["dong"] if len(d) > 2)
        thong_tin.append(f"Bảng nhiệm vụ: {so_nv} nhiệm vụ / {so_nhom} nhóm")
        stt = [d[0] for d in bang_nv["dong"] if len(d) > 2]
        if len(set(stt)) != len(stt):
            loi.append(f"STT nhiệm vụ bị trùng: {sorted({s for s in stt if stt.count(s) > 1})}")
        names = [c["ten"].lower() for c in bang_nv["cot"]]
        jh = next((i for i, x in enumerate(names) if "thời hạn" in x), None)
        if jh is not None:
            for d in bang_nv["dong"]:
                if len(d) > 2:
                    for m in re.finditer(r"(\d{1,2})/(\d{1,2})/(\d{4})", str(d[jh])):
                        try:
                            ngay = dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
                        except ValueError:
                            loi.append(f"Ngày không hợp lệ ở nhiệm vụ {d[0]}: {m.group(0)}")
                            continue
                        if ngay < hom_nay:
                            canh_bao.append(f"Nhiệm vụ {d[0]} có thời hạn {m.group(0)} đã qua (hôm nay {hom_nay:%d/%m/%Y})")
                        elif (ngay - hom_nay).days <= 31:
                            thong_tin.append(f"MỐC GẤP – nhiệm vụ {d[0]}: {m.group(0)} (còn {(ngay - hom_nay).days} ngày)")
        jc = next((i for i, x in enumerate(names) if "căn cứ" in x), None)
        if jc is not None:
            thieu = [d[0] for d in bang_nv["dong"] if len(d) > 2 and not str(d[jc]).strip()]
            if thieu:
                canh_bao.append(f"Nhiệm vụ chưa ghi căn cứ: {thieu}")
    for vb in dac_ta["van_ban"]:
        text = _chu_cua(vb)
        if bang_nv:
            for m in re.finditer(r"(\d+)\s+nhiệm vụ", text):
                if int(m.group(1)) != so_nv:
                    loi.append(f"{vb['ten_file']}: ghi “{m.group(0)}” nhưng bảng có {so_nv} nhiệm vụ")
            for m in re.finditer(r"(\d+)\s+nhóm(?: nhiệm vụ)?", text):
                if int(m.group(1)) != so_nhom and "nhóm dữ liệu" not in text[m.start():m.end() + 10]:
                    canh_bao.append(f"{vb['ten_file']}: ghi “{m.group(0)}” nhưng bảng có {so_nhom} nhóm (bỏ qua nếu nói về nhóm khác)")
        cho = sorted(set(re.findall(r"\[[^\]]+\]", text)))
        if cho:
            thong_tin.append(f"{vb['ten_file']}: {len(cho)} chỗ cần điền – " + "; ".join(cho))
        for m in re.finditer(r"(\d{1,2})/(\d{1,2})/(\d{4})", text):
            try:
                dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
            except ValueError:
                loi.append(f"{vb['ten_file']}: ngày không hợp lệ {m.group(0)}")
    return loi, canh_bao, thong_tin


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dac_ta")
    ap.add_argument("ra")
    ap.add_argument("--hom-nay", default=None, help="dd/mm/yyyy, mặc định ngày máy")
    ap.add_argument("--chi-kiem-tra", action="store_true")
    a = ap.parse_args(argv)
    dac_ta = json.loads(Path(a.dac_ta).read_text(encoding="utf-8"))
    hn = dt.datetime.strptime(a.hom_nay, "%d/%m/%Y").date() if a.hom_nay else dt.date.today()
    loi, cb, tt = kiem_tra(dac_ta, hn)
    for x in loi:
        print("LỖI:", x)
    for x in cb:
        print("CẢNH BÁO:", x)
    for x in tt:
        print("THÔNG TIN:", x)
    if loi:
        print("\nCó LỖI – sửa tệp đặc tả rồi chạy lại.")
        return 1
    if a.chi_kiem_tra:
        return 0
    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    for vb in dac_ta["van_ban"]:
        print("Đã ghi:", dung(vb, dac_ta, ra))
    return 0


if __name__ == "__main__":
    sys.exit(main())
