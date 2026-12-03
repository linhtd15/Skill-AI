# -*- coding: utf-8 -*-
"""Tự kiểm tra tham-dinh.json rồi xuất 3 file Word.

Cách dùng:
    python xuat_word.py <thu_muc_ket_qua> [--cho-phep-loi] [--chi-kiem-tra]

Đầu vào:  <thu_muc_ket_qua>/tham-dinh.json  (Claude viết, xem references/schema-tham-dinh.md)
          <thu_muc_ket_qua>/_trung-gian/kiem-ke.json và van-ban/*.txt (do kiem_ke.py tạo)
Đầu ra:   Bao-cao-tham-dinh-<ten>.docx         báo cáo trình ký (thể thức NĐ 30, có chú thích cuối trang)
          Phieu-ra-soat-noi-bo-<ten>.docx       KHÔNG gửi kèm: bảng ý thẩm định, mức tin cậy, mâu thuẫn hồ sơ, tự kiểm tra
          Bang-theo-doi-tiep-thu-<ten>.docx     bảng để đơn vị soạn thảo ghi tiếp thu/giải trình (gửi kèm nếu Vụ muốn)
          _trung-gian/tu-kiem-tra.md            kết quả tự kiểm tra
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).parent))
from chung import LoiSkill, chuan_so_hieu, gon, khoa, kiem_vi_tri, read_json, tim_so_hieu  # noqa: E402

from docx import Document  # noqa: E402
from docx.enum.section import WD_ORIENT  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_LINE_SPACING  # noqa: E402
from docx.opc.constants import RELATIONSHIP_TYPE as RT  # noqa: E402
from docx.opc.packuri import PackURI  # noqa: E402
from docx.opc.part import Part  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402

FONT = "Times New Roman"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
MUC_TIN_CAY = {"cao", "trung bình", "thấp"}
MUC_DO = {"Nghiêm trọng", "Cao", "Trung bình", "Thấp"}
DE_XUAT = {"Giữ nguyên", "Sửa", "Bổ sung", "Bỏ", "Cần nghiên cứu", "Làm rõ"}

# lỗi chính tả/soạn thảo đã gặp trong hồ sơ, báo cáo thật
LOI_HAY_GAP = {
    "Từ điện dữ liệu": "Từ điển dữ liệu", "chủ chương": "chủ trương", "Thủtướng": "Thủ tướng",
    "bảo đồng bộ": "bảo đảm đồng bộ", "giảm pháp": "giải pháp", "bảm đảm": "bảo đảm", "Cục Cục": "Cục",
    "thì thì": "thì", "của của": "của", "và và": "và", "quy định quy định": "quy định",
}

# báo cáo nói "chưa có X" trong khi hồ sơ có X → lỗi nghiêm trọng (đã gặp ở bản thử)
THANH_PHAN_TU_KHOA = {
    "TO_TRINH": r"(dự thảo )?tờ trình",
    "BANG_SO_SANH": r"(bản|bảng) so sánh",
    "DANH_GIA_TTHC": r"(bản|báo cáo) đánh giá (tác động )?(thủ tục hành chính|TTHC)",
    "BC_RA_SOAT": r"báo cáo rà soát",
    "BC_TONG_KET": r"báo cáo tổng kết|báo cáo đánh giá tác động( chính sách)?",
    "TONG_HOP_Y_KIEN": r"(bản|bảng) tổng hợp(,)? (ý kiến|tiếp thu)|tổng hợp, tiếp thu, giải trình",
    "CV_DE_NGHI_TD": r"(văn bản|công văn) đề nghị thẩm định",
    "GIAY_MOI_HOP": r"giấy mời",
    "CV_LAY_Y_KIEN": r"(văn bản|công văn) lấy ý kiến",
}
RE_PHU_DINH = r"(chưa có|chưa thấy|chưa gửi|chưa kèm|thiếu|không có|không kèm)\s+(theo\s+)?"


# ================================================================== kiểm tra

class KetQua:
    def __init__(self):
        self.loi, self.canh_bao, self.thong_tin = [], [], []

    def md(self):
        L = ["# Kết quả tự kiểm tra\n"]
        for ten, ds in (("LỖI (phải sửa trước khi xuất)", self.loi), ("CẢNH BÁO (xem và sửa cái đúng)", self.canh_bao),
                        ("Thông tin", self.thong_tin)):
            L.append(f"## {ten}: {len(ds)}\n")
            L += [f"- {x}" for x in ds] or ["- (không có)"]
            L.append("")
        return "\n".join(L)


def nap_van_ban(tg: Path):
    kho = {}
    for p in sorted((tg / "van-ban").glob("*.txt")):
        dong = [re.sub(r"^L\d+:\s?", "", x) for x in p.read_text(encoding="utf-8").splitlines()]
        kho[p.name] = khoa(" ".join(dong))
    return kho


def cac_doan(td: dict):
    """(vị trí, văn bản) của mọi chữ sẽ in trong báo cáo."""
    out = [("trích yếu", td.get("trich_yeu", "")), ("kính gửi", td.get("kinh_gui", ""))]
    out += [(f"mở đầu {i + 1}", x) for i, x in enumerate(td.get("mo_dau", []))]
    out += [(f"chú thích {k}", v) for k, v in td.get("chu_thich", {}).items()]
    for i, b in enumerate(td.get("than", [])):
        if "tieu_de" in b:
            out.append((f"đề mục {b['tieu_de'][:40]}", b["tieu_de"]))
        if "doan" in b:
            out.append((b.get("ma") or f"đoạn {i + 1}", b["doan"]))
    return out


def kiem_tra(td: dict, kk: dict, kho: dict) -> KetQua:
    kq = KetQua()
    dt = kk.get("du_thao") or {}
    dieu = [{"so": d["so"], "khoan": d["khoan"]} for d in dt.get("dieu", [])]
    phu_luc = dt.get("phu_luc", [])
    tat_ca = " ".join(kho.values())

    # --- cấu trúc bắt buộc
    for k in ("trich_yeu", "kinh_gui", "mo_dau", "than", "ky"):
        if not td.get(k):
            kq.loi.append(f"Thiếu trường `{k}` trong tham-dinh.json")
    de_muc = [khoa(b["tieu_de"]) for b in td.get("than", []) if "tieu_de" in b]
    for nhom, rx in (("1. Sự cần thiết", r"can thiet"), ("2. Phạm vi, đối tượng", r"pham vi|doi tuong"),
                     ("3. Đường lối, chủ trương", r"duong loi|chu truong"), ("4. Hợp hiến, hợp pháp, thống nhất", r"hop hien|hop phap|thong nhat"),
                     ("5. Thủ tục hành chính, KHCN, chuyển đổi số", r"thu tuc hanh chinh"),
                     ("6. Nguồn lực, phân cấp", r"nguon (tai chinh|luc|nhan luc)|phan cap"),
                     ("7. Ngôn ngữ, thể thức, trình tự", r"ngon ngu|the thuc|trinh tu")):
        if not any(re.search(rx, x) for x in de_muc):
            kq.canh_bao.append(f"Không thấy đề mục về \"{nhom}\" (bố cục chuẩn của báo cáo thẩm định có 7 nhóm vấn đề chung)")
    for so, ten in (("ii", "II. Vấn đề cụ thể"), ("iii", "III. Kết luận")):
        if not any(x.startswith(so + ".") or x.startswith(so + " ") for x in de_muc):
            kq.canh_bao.append(f"Không thấy phần \"{ten}\"")

    # --- từng ý thẩm định
    ma_da_gap = set()
    so_y = 0
    for b in td.get("than", []):
        if "doan" not in b:
            continue
        ma = b.get("ma")
        if not ma:
            if not b.get("trich_dan") and not b.get("dieu_khoan"):
                continue  # đoạn văn thường: chỉ kiểm câu chữ ở phần dưới
        else:
            so_y += 1
            if ma in ma_da_gap:
                kq.loi.append(f"{ma}: mã ý bị trùng")
            ma_da_gap.add(ma)
            mtc = (b.get("muc_tin_cay") or "").strip().lower()
            if mtc not in MUC_TIN_CAY:
                kq.loi.append(f"{ma}: thiếu/sai `muc_tin_cay` (cao | trung bình | thấp)")
            if not gon(b.get("can_cu", "")):
                kq.loi.append(f"{ma}: thiếu `can_cu` (ý dựa vào đâu)")
            if mtc == "thấp" and not gon(b.get("viec_can_lam", "")):
                kq.loi.append(f"{ma}: mức tin cậy thấp thì phải ghi `viec_can_lam`")
            if b.get("muc_do") and b["muc_do"] not in MUC_DO:
                kq.canh_bao.append(f"{ma}: `muc_do` nên là một trong {sorted(MUC_DO)}")
            if b.get("de_xuat") and b["de_xuat"] not in DE_XUAT:
                kq.canh_bao.append(f"{ma}: `de_xuat` nên là một trong {sorted(DE_XUAT)}")
        nhan = ma or b["doan"][:40]
        for t in b.get("trich_dan", []) or []:
            txt = t["text"] if isinstance(t, dict) else t
            if khoa(txt) and khoa(txt) not in tat_ca:
                kq.loi.append(f"{nhan}: trích dẫn không tìm thấy nguyên văn trong hồ sơ: \"{txt[:120]}\"")
        for vt in b.get("dieu_khoan", []) or []:
            ok, ghi = kiem_vi_tri(vt, dieu, phu_luc)
            if not ok:
                kq.loi.append(f"{nhan}: vị trí \"{vt}\" – {ghi}")

    # --- báo cáo khẳng định hồ sơ thiếu X trong khi hồ sơ có X
    co = kk.get("co", {})
    for vt, txt in cac_doan(td):
        for loai, kw in THANH_PHAN_TU_KHOA.items():
            if co.get(loai) and re.search(RE_PHU_DINH + r"(dự thảo\s+)?(" + kw + ")", txt, re.I):
                kq.loi.append(f"{vt}: báo cáo nói chưa có/thiếu \"{re.search(kw, txt, re.I).group(0)}\" nhưng hồ sơ có: "
                              f"{', '.join(co[loai])[:160]}. Nếu ý là tài liệu đó chưa đạt yêu cầu thì viết rõ thiếu nội dung gì.")

    # --- số hiệu, ngày văn bản nhắc trong báo cáo
    bang_ngay = kk.get("bang_ngay", {})
    so_co = {chuan_so_hieu(s) for s, _, _ in tim_so_hieu(tat_ca.upper())} | set(bang_ngay)
    for tt in (kk.get("thong_tin") or {}).values():  # số cấp khi ký số: thân văn bản để trống số
        if isinstance(tt, dict) and tt.get("so_cap_khi_ky") and str(tt.get("so", "")).startswith("/"):
            so_co.add(chuan_so_hieu(tt["so_cap_khi_ky"][0] + tt["so"]))
    da_bao = set()
    for vt, txt in cac_doan(td):
        for sh, ng, _ in tim_so_hieu(txt):
            c = chuan_so_hieu(sh)
            if c.endswith("/BCTD-PC") or c in da_bao:
                continue
            if c not in so_co:
                da_bao.add(c)
                kq.canh_bao.append(f"{vt}: văn bản {sh} không có trong hồ sơ – kiểm tra số hiệu; ý dựa vào văn bản này phải ghi mức tin cậy thấp")
            elif ng and c in bang_ngay and ng not in bang_ngay[c]:
                kq.canh_bao.append(f"{vt}: {sh} ghi ngày {ng}, hồ sơ ghi {', '.join(bang_ngay[c])}")
            elif ng and len(bang_ngay.get(c, [])) > 1:
                da_bao.add(c)
                kq.canh_bao.append(f"{vt}: {sh} – hồ sơ ghi nhiều ngày ban hành ({', '.join(bang_ngay[c])}); "
                                   f"chỉ ghi ngày khi đã đối chiếu văn bản gốc")

    # --- kính gửi, trích yếu
    dv = dt.get("don_vi_chu_tri", "")
    if dv and khoa(dv) not in khoa(td.get("kinh_gui", "")):
        kq.canh_bao.append(f"Kính gửi \"{td.get('kinh_gui')}\" khác đơn vị chủ trì trong dự thảo \"{dv}\"")
    if dt.get("ten") and khoa(dt["ten"]) not in khoa(td.get("trich_yeu", "")):
        kq.canh_bao.append(f"Trích yếu không chứa đúng tên dự thảo: \"{dt['ten']}\"")

    # --- chú thích
    dinh_nghia = set(td.get("chu_thich", {}))
    for vt, txt in cac_doan(td):
        for n in re.findall(r"\[\^(\d+)\]", txt):
            if n not in dinh_nghia:
                kq.loi.append(f"{vt}: chú thích [^{n}] chưa có nội dung trong `chu_thich`")

    # --- câu chữ
    for vt, txt in cac_doan(td):
        ngoai_trich = re.sub(r"[“\"][^”\"]*[”\"]", "", txt)  # bỏ phần trích trong ngoặc kép (đang nêu lỗi của hồ sơ)
        for sai, dung in LOI_HAY_GAP.items():
            if sai.lower() in ngoai_trich.lower():
                kq.canh_bao.append(f"{vt}: \"{sai}\" → \"{dung}\"")
        for m in re.finditer(r"\b([^\W\d_]{2,})\s+\1\b", ngoai_trich, re.I):
            if m.group(0).lower() not in (x.lower() for x in LOI_HAY_GAP):
                kq.canh_bao.append(f"{vt}: lặp từ \"{m.group(0)}\"")
        if "  " in txt:
            kq.thong_tin.append(f"{vt}: có hai dấu cách liền nhau")
    doan_cuoi = [b["doan"] for b in td.get("than", []) if "doan" in b]
    if doan_cuoi and not doan_cuoi[-1].rstrip().endswith("./."):
        kq.canh_bao.append("Đoạn kết (\"Trên đây là báo cáo thẩm định...\") phải kết thúc bằng \"./.\"")
    so_bs = sum(len(re.findall(r"\[CẦN (BỔ SUNG|KIỂM TRA)", t)) for _, t in cac_doan(td))
    if so_bs:
        kq.thong_tin.append(f"Có {so_bs} chỗ [CẦN BỔ SUNG/KIỂM TRA] (tô vàng trong Word)")

    # --- kết luận nhất quán với mức độ các ý
    huong = td.get("ket_luan_huong", "")
    cao = [b.get("ma") for b in td.get("than", []) if b.get("muc_do") in ("Nghiêm trọng", "Cao")
           and b.get("de_xuat") not in ("Giữ nguyên",)]
    if huong == "du_dieu_kien" and cao:
        kq.canh_bao.append(f"Kết luận \"đủ điều kiện trình\" nhưng còn ý mức Cao/Nghiêm trọng: {', '.join(cao[:8])}")
    if huong not in ("du_dieu_kien", "du_dieu_kien_sau_tiep_thu", "chua_du_dieu_kien"):
        kq.canh_bao.append("Thiếu/sai `ket_luan_huong` (du_dieu_kien | du_dieu_kien_sau_tiep_thu | chua_du_dieu_kien)")
    kq.thong_tin.append(f"Số ý thẩm định có mã: {so_y}")
    return kq


# ================================================================== Word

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


def _para(c, text="", size=14, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.CENTER, after=0, before=0):
    p = c.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_after, pf.space_before = Pt(after), Pt(before)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    if text:
        _font(p.add_run(text), size, bold, italic)
    return p


def _gach(c, rong_cm, o_cm):
    p = c.add_paragraph()
    lui = max((o_cm - rong_cm) / 2, 0)
    pf = p.paragraph_format
    pf.left_indent, pf.right_indent = Cm(lui), Cm(lui)
    pf.space_after = pf.space_before = Pt(0)
    pf.line_spacing = Pt(5)
    bdr = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "000000")):
        bot.set(qn(k), v)
    bdr.append(bot)
    p._p.get_or_add_pPr().append(bdr)
    _font(p.add_run(), 2)


def _do_rong(table, widths):
    tblPr = table._tbl.tblPr
    for tag, attrs in (("w:tblW", {"w:w": str(int(sum(widths) * 567)), "w:type": "dxa"}), ("w:tblLayout", {"w:type": "fixed"})):
        el = tblPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            tblPr.append(el)
        for k, v in attrs.items():
            el.set(qn(k), v)
    for gc, w in zip(table._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(w * 567)))
    for row in table.rows:
        for cell, w in zip(row.cells, widths):
            cell.width = Cm(w)


def _o(cell):
    cell.paragraphs[0]._p.getparent().remove(cell.paragraphs[0]._p)
    return cell


def _so_trang(sec):
    sec.different_first_page_header_footer = True
    p = sec.header.paragraphs[0]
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
        self.items.append(text)
        r = para.add_run()
        _font(r, 14)
        va = OxmlElement("w:vertAlign")
        va.set(qn("w:val"), "superscript")
        r._r.get_or_add_rPr().append(va)
        fr = OxmlElement("w:footnoteReference")
        fr.set(qn("w:id"), str(len(self.items)))
        r._r.append(fr)

    def ghi(self):
        if not self.items:
            return
        rpr = (f'<w:rPr><w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:cs="{FONT}" w:eastAsia="{FONT}"/>'
               '<w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr>')
        sup = rpr.replace("<w:sz ", '<w:vertAlign w:val="superscript"/><w:sz ')
        notes = ['<w:footnote w:type="separator" w:id="-1"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:r><w:separator/></w:r></w:p></w:footnote>',
                 '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>']
        for i, t in enumerate(self.items, 1):
            notes.append(f'<w:footnote w:id="{i}"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr>'
                         f'<w:r>{sup}<w:footnoteRef/></w:r><w:r>{rpr}<w:t xml:space="preserve"> {escape(t)}</w:t></w:r></w:p></w:footnote>')
        xml = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:footnotes xmlns:w="{W_NS}">' + "".join(notes) + "</w:footnotes>"
        part = Part(PackURI("/word/footnotes.xml"), "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml",
                    xml.encode("utf-8"), self.doc.part.package)
        self.doc.part.relate_to(part, RT.FOOTNOTES)


RE_INLINE = re.compile(r"(\*\*.+?\*\*|__.+?__|\[\^\d+\]|\[CẦN (?:BỔ SUNG|KIỂM TRA)[^\]]*\])")


def _inline(p, text, ct: ChuThich | None, notes: dict, size=14, bold=False, italic=False):
    for tok in RE_INLINE.split(text or ""):
        if not tok:
            continue
        b, i, hl = bold, italic, False
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            tok, b = tok[2:-2], True
        elif tok.startswith("__") and tok.endswith("__") and len(tok) > 4:
            tok, i = tok[2:-2], True
        elif re.fullmatch(r"\[\^\d+\]", tok):
            if ct is not None:
                ct.ref(p, notes.get(tok[2:-1], f"[CẦN BỔ SUNG: chú thích {tok[2:-1]}]"))
            continue
        elif tok.startswith("[CẦN "):
            hl = True
        r = p.add_run(tok)
        _font(r, size, b, i)
        if hl:
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW


def _doc_moi(ngang=False):
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = FONT, Pt(14)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    sec = doc.sections[0]
    if ngang:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Cm(29.7), Cm(21)
        sec.left_margin = sec.right_margin = Cm(1.5)
    else:
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin, sec.right_margin = Cm(3), Cm(1.5)
    sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)
    sec.header_distance = Cm(1)
    _so_trang(sec)
    return doc


def _luu(doc, p: Path):
    try:
        doc.save(p)
    except PermissionError:
        raise LoiSkill(f"Không ghi được {p.name}: file đang mở trong Word. Đóng file rồi chạy lại.")
    return p


def xuat_bao_cao(td: dict, ra: Path) -> Path:
    doc = _doc_moi()
    W1, W2 = 7.6, 9.4
    t = doc.add_table(rows=2, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    c = _o(t.cell(0, 0))
    _para(c, td.get("co_quan_chu_quan", "BỘ NÔNG NGHIỆP VÀ MÔI TRƯỜNG").upper(), 12)
    _para(c, td.get("co_quan", "VỤ PHÁP CHẾ").upper(), 12, bold=True)
    _gach(c, 2.2, W1)
    c = _o(t.cell(0, 1))
    _para(c, "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", 12, bold=True)
    _para(c, "Độc lập - Tự do - Hạnh phúc", 13, bold=True)
    _gach(c, 5.8, W2)
    c = _o(t.cell(1, 0))
    _para(c, f"Số:        /{td.get('ky_hieu', 'BCTĐ-PC')}", 13, before=6)
    c = _o(t.cell(1, 1))
    _para(c, td.get("dia_danh_ngay", "Hà Nội, ngày      tháng      năm 20  "), 14, italic=True, before=6)
    _do_rong(t, [W1, W2])

    ct = ChuThich(doc)
    notes = td.get("chu_thich", {})
    _para(doc, td.get("ten_loai", "BÁO CÁO THẨM ĐỊNH"), 14, bold=True, before=18)
    p = _para(doc, "", 14, bold=True)
    _inline(p, td.get("trich_yeu", ""), ct, notes, 14, bold=True)
    _gach(doc, 3.5, 16.5)
    p = _para(doc, "", 14, before=10, after=10)
    _inline(p, f"Kính gửi: {td.get('kinh_gui', '')}", None, notes, 14)

    def than(text, bold=False, italic=False, keep=False):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.first_line_indent = Cm(1.27)
        pf.space_before, pf.space_after = Pt(0), Pt(6)
        pf.line_spacing = 1.15
        pf.keep_with_next = keep
        _inline(p, text, ct, notes, 14, bold, italic)

    for x in td.get("mo_dau", []):
        than(x)
    for b in td.get("than", []):
        if "tieu_de" in b:
            cap = int(b.get("cap", 2))
            than(b["tieu_de"], bold=cap <= 2, italic=cap >= 3, keep=True)
        elif "doan" in b:
            than(b["doan"])

    ky = td.get("ky", {})
    t2 = doc.add_table(rows=1, cols=2)
    t2.autofit = False
    _do_rong(t2, [8.0, 8.5])
    left = _o(t2.cell(0, 0))
    _para(left, "Nơi nhận:", 12, bold=True, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT, before=12)
    for x in td.get("noi_nhan", ["- Như trên;", "- Lưu: VT, PC."]):
        _para(left, x, 11, align=WD_ALIGN_PARAGRAPH.LEFT)
    right = _o(t2.cell(0, 1))
    for i, x in enumerate(ky.get("quyen_han", ["KT. VỤ TRƯỞNG", "PHÓ VỤ TRƯỞNG"])):
        _para(right, x.upper(), 14, bold=True, before=12 if i == 0 else 0)
    for _ in range(4):
        _para(right, "", 14)
    p = _para(right, "", 14, bold=True)
    _inline(p, ky.get("nguoi_ky") or "[CẦN BỔ SUNG: họ tên người ký]", None, notes, 14, bold=True)
    ct.ghi()
    return _luu(doc, ra / f"Bao-cao-tham-dinh-{td.get('ten_file', 'du-thao')}.docx")


def _bang(doc, header, rows, widths, size=10, to_mau=None):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.autofit = False
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.paragraphs[0].text = ""
        _font(c.paragraphs[0].add_run(h), size, bold=True)
        sh = OxmlElement("w:shd")
        sh.set(qn("w:val"), "clear")
        sh.set(qn("w:fill"), "D9E2F3")
        c._tc.get_or_add_tcPr().append(sh)
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            p = cells[i].paragraphs[0]
            _inline(p, str(v if v is not None else ""), None, {}, size)
            if to_mau and to_mau(i, v):
                for run in p.runs:
                    run.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
                    run.bold = True
    _do_rong(t, widths)
    return t


def _tieu_de(doc, text, size=13):
    p = _para(doc, "", size, align=WD_ALIGN_PARAGRAPH.LEFT, before=10, after=4)
    _font(p.add_run(text), size, bold=True)


def xuat_noi_bo(td: dict, kk: dict, kq: KetQua, ra: Path) -> Path:
    doc = _doc_moi(ngang=True)
    _para(doc, "PHIẾU RÀ SOÁT NỘI BỘ – KHÔNG GỬI KÈM BÁO CÁO", 14, bold=True)
    _para(doc, gon(td.get("trich_yeu", "")), 12, italic=True, after=8)
    dt = kk.get("du_thao") or {}

    _tieu_de(doc, "1. Thông tin hồ sơ")
    rows = [("Dự thảo thẩm định", f"{dt.get('file', '')} – {dt.get('so_chuong', '?')} chương, {dt.get('so_dieu', '?')} điều, "
                                  f"phụ lục {', '.join(dt.get('phu_luc', []))}"),
            ("Đơn vị chủ trì", dt.get("don_vi_chu_tri", "")),
            ("Ngày kiểm kê", kk.get("ngay_kiem_ke", ""))]
    for t in kk.get("thieu", []):
        rows.append((f"Thiếu ({t['muc']})", f"{t['ten']} → {t['neu_thieu']}"))
    _bang(doc, ["Mục", "Nội dung"], rows, [5.5, 21.0])

    _tieu_de(doc, "2. Bảng ý thẩm định (mức tin cậy, căn cứ, việc cần làm)")
    rows = []
    for b in td.get("than", []):
        if b.get("ma"):
            rows.append((b["ma"], "; ".join(b.get("dieu_khoan", []) or []), b.get("tom_tat") or b["doan"][:350],
                         b.get("can_cu", ""), b.get("muc_do", ""), b.get("de_xuat", ""), b.get("muc_tin_cay", ""),
                         b.get("viec_can_lam", "")))
    _bang(doc, ["Mã", "Vị trí", "Ý thẩm định (tóm tắt)", "Căn cứ", "Mức độ", "Đề xuất", "Tin cậy", "Việc cần làm"], rows,
          [1.4, 2.6, 8.2, 5.4, 1.7, 1.8, 1.5, 4.0], 9,
          to_mau=lambda i, v: (i == 6 and str(v).lower() == "thấp") or (i == 4 and v in ("Cao", "Nghiêm trọng")))

    nb = td.get("noi_bo", {})
    _tieu_de(doc, "3. Mâu thuẫn, sai lệch trong hồ sơ")
    rows = [(x,) for x in nb.get("mau_thuan_ho_so", [])]
    dc = kk.get("doi_chieu", {})
    for x in dc.get("lech_ngay", []):
        rows.append((f"[tự động] {x['so_hieu']} ghi ngày khác nhau: " + "; ".join(f"{k} ({len(v)} tài liệu)" for k, v in x["cac_ngay"].items()),))
    for x in dc.get("chuoi_sua_doi", []):
        rows.append((f"[tự động] {x['van_ban']} ghi chuỗi sửa đổi khác nhau: " + "; ".join(x["cac_chuoi"]),))
    for x in kk.get("nhieu_ban_du_thao", []):
        rows.append((f"[tự động] Hai bản dự thảo khác nhau: {x['ban_chon']} / {x['ban_khac']} ({x['so_dong_khac']} dòng)",))
    _bang(doc, ["Nội dung"], rows or [("(không có)",)], [26.5])

    for so, ten, key in (("4", "Vấn đề cần xin ý kiến lãnh đạo Vụ/Bộ", "can_xin_y_kien"),
                         ("5", "Giới hạn của báo cáo (do thiếu dữ liệu, chưa đối chiếu được)", "gioi_han"),
                         ("6", "Ghi chú khác", "khac")):
        _tieu_de(doc, f"{so}. {ten}")
        for x in nb.get(key, []) or ["(không có)"]:
            p = _para(doc, "", 11, align=WD_ALIGN_PARAGRAPH.LEFT)
            _inline(p, f"- {x}", None, {}, 11)

    _tieu_de(doc, "7. Kết quả tự kiểm tra của skill")
    for ten, ds in (("Lỗi", kq.loi), ("Cảnh báo", kq.canh_bao), ("Thông tin", kq.thong_tin)):
        p = _para(doc, "", 11, align=WD_ALIGN_PARAGRAPH.LEFT)
        _font(p.add_run(f"{ten}: {len(ds)}"), 11, bold=True)
        for x in ds:
            _para(doc, f"- {x}", 10, align=WD_ALIGN_PARAGRAPH.LEFT)
    return _luu(doc, ra / f"Phieu-ra-soat-noi-bo-{td.get('ten_file', 'du-thao')}.docx")


def xuat_theo_doi(td: dict, ra: Path) -> Path:
    doc = _doc_moi(ngang=True)
    _para(doc, "BẢNG THEO DÕI TIẾP THU, GIẢI TRÌNH Ý KIẾN THẨM ĐỊNH", 14, bold=True)
    p = _para(doc, "", 12, italic=True, after=8)
    _inline(p, f"(Kèm theo Báo cáo thẩm định số      /{td.get('ky_hieu', 'BCTĐ-PC')} – {gon(td.get('trich_yeu', ''))})", None, {}, 12, italic=True)
    rows = []
    for i, b in enumerate([b for b in td.get("than", []) if b.get("ma") and b.get("de_xuat") != "Giữ nguyên"], 1):
        rows.append((i, b["ma"], "; ".join(b.get("dieu_khoan", []) or []), b.get("tom_tat") or b["doan"][:400], "", "", ""))
    _bang(doc, ["STT", "Mã", "Vị trí", "Ý kiến thẩm định", "Tiếp thu / Không tiếp thu", "Giải trình", "Vị trí đã chỉnh lý"],
          rows, [1.0, 1.4, 3.0, 10.0, 2.8, 5.5, 3.0], 10)
    return _luu(doc, ra / f"Bang-theo-doi-tiep-thu-{td.get('ten_file', 'du-thao')}.docx")


# ================================================================== chính

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ket_qua")
    ap.add_argument("--cho-phep-loi", action="store_true", help="vẫn xuất khi còn LỖI (chỉ dùng khi đã tự xác minh là báo nhầm)")
    ap.add_argument("--chi-kiem-tra", action="store_true")
    a = ap.parse_args(argv)
    ra = Path(a.ket_qua)
    tg = ra / "_trung-gian"
    try:
        if not (ra / "tham-dinh.json").exists():
            raise LoiSkill(f"Chưa có {ra / 'tham-dinh.json'} – Claude cần viết nội dung báo cáo trước.")
        if not (tg / "kiem-ke.json").exists():
            raise LoiSkill("Chưa có _trung-gian/kiem-ke.json – chạy kiem_ke.py trước.")
        try:
            td = read_json(ra / "tham-dinh.json")
        except ValueError as e:
            raise LoiSkill(f"tham-dinh.json không đúng cú pháp JSON: {e}")
        kk = read_json(tg / "kiem-ke.json")
        kq = kiem_tra(td, kk, nap_van_ban(tg))
        (tg / "tu-kiem-tra.md").write_text(kq.md(), encoding="utf-8")
        print(kq.md())
        if a.chi_kiem_tra:
            return 1 if kq.loi else 0
        if kq.loi and not a.cho_phep_loi:
            print(f"KHÔNG XUẤT: còn {len(kq.loi)} lỗi. Sửa tham-dinh.json rồi chạy lại.")
            return 1
        out = [xuat_bao_cao(td, ra), xuat_noi_bo(td, kk, kq, ra), xuat_theo_doi(td, ra)]
    except LoiSkill as e:
        print(f"LỖI: {e}")
        return 2
    for p in out:
        print(f"Đã xuất: {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
