# -*- coding: utf-8 -*-
"""Dựng công văn góp ý và ghi chú nội bộ (Word) từ gop-y.json, có tự kiểm tra trước khi xuất.

Cách dùng:
    python xuat_word.py <thu_muc_ket_qua> [--cho-phep-loi]

Đầu vào:  <ket_qua>/gop-y.json  (Claude viết, theo references/schema-gop-y.md)
          <ket_qua>/_trung-gian/kiem-ke.json (do kiem_ke.py tạo; dùng để tự kiểm tra)
Sản phẩm: <ket_qua>/Cong-van-gop-y.docx        bản gửi đi (sau khi chuyên viên sửa, trình ký)
          <ket_qua>/Ghi-chu-noi-bo.docx         KHÔNG gửi kèm: mức tin cậy, dữ liệu thiếu, cảnh báo
          <ket_qua>/_trung-gian/tu-kiem-tra.json

Tự kiểm tra:
  LỖI (chặn xuất, trừ khi --cho-phep-loi):
    - trích dẫn nguyên văn ("trich_dan") không có trong dự thảo/tờ trình;
    - dẫn chiếu "Điều N" vượt quá số điều của dự thảo; "khoản K Điều N" vượt số khoản của điều đó;
    - ý thiếu mức tin cậy; ý mức tin cậy thấp mà không ghi việc cần làm.
  CẢNH BÁO:
    - tên cơ quan nhận không xuất hiện nguyên văn trong công văn xin ý kiến;
    - lặp từ liền nhau ("thì thì"), lỗi chính tả hay gặp;
    - còn chỗ [CẦN BỔ SUNG ...] (được tô vàng trong Word).
"""
import argparse
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

FONT = "Times New Roman"
LOI_CHINH_TA = {
    "bảo đồng bộ": "bảo đảm đồng bộ",
    "bảo thống nhất": "bảo đảm thống nhất",
    "đề nghi ": "đề nghị ",
    "Quý cục": "Quý Cục",
    "nghị đinh": "nghị định",
    "hiệm vụ": "nhiệm vụ",
}
LAP_TU_CHO_PHEP = {"dần dần", "từ từ", "thường thường", "đâu đâu", "ai ai", "người người", "nhà nhà"}
MUC_TIN_CAY = {"cao", "trung bình", "thấp"}


# ---------------------------------------------------------------- tiện ích


def gon(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s or "")).strip()


def khoa(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D")
    return re.sub(r"\s+", " ", s).strip().lower()


def doc_txt(p):
    t = Path(p).read_text(encoding="utf-8")
    t = re.sub(r"\[¶\d+\]\s*", "", t)
    t = re.sub(r"=== TRANG \d+ ===", " ", t)
    return gon(t)


def tat_ca_y(g):
    for i, muc in enumerate(g.get("muc", [])):
        for j, y in enumerate(muc.get("y", [])):
            yield i, j, muc, y


# ---------------------------------------------------------------- tự kiểm tra


def tu_kiem_tra(g, kk):
    loi, canh_bao = [], []
    du_thao = (kk or {}).get("du_thao") or {}
    dieu = {d["so"]: d for d in du_thao.get("dieu", [])}
    max_dieu = max(dieu) if dieu else None

    nguon_text = {}
    for f in (kk or {}).get("files", []):
        if f.get("loai") in ("DU_THAO", "TO_TRINH", "CONG_VAN_DEN", "BANG_SO_SANH", "BAO_CAO_DGTD",
                             "Y_KIEN_DON_VI", "VB_PHAP_LUAT") and f.get("txt"):
            try:
                nguon_text[f["ten"]] = doc_txt(f["txt"])
            except OSError:
                pass
    tat_ca_nguon = " ".join(nguon_text.values())

    def kiem_dan_chieu(text, vi_tri):
        if not max_dieu:
            return
        for m in re.finditer(r"(?:khoản\s+(\d+)\s+)?Điều\s+(\d+)(?:\s+(?:dự thảo|Nghị định này|Thông tư này|Luật này))?",
                             text):
            # bỏ qua dẫn chiếu tới văn bản khác: "Điều 46 Luật Thủy sản", "Điều 22 Luật Giao dịch điện tử"
            sau = text[m.end():m.end() + 40]
            if re.match(r"\s+(Luật|Bộ luật|Nghị định số|Nghị quyết|Thông tư số|của Luật|của Nghị định)", sau):
                continue
            so = int(m.group(2))
            if so > max_dieu:
                loi.append(f"{vi_tri}: dẫn chiếu Điều {so} nhưng dự thảo chỉ có {max_dieu} điều")
            elif m.group(1) and so in dieu and dieu[so]["so_khoan"] and int(m.group(1)) > dieu[so]["so_khoan"]:
                loi.append(f"{vi_tri}: khoản {m.group(1)} Điều {so} không có (Điều {so} có {dieu[so]['so_khoan']} khoản)")

    for i, j, muc, y in tat_ca_y(g):
        vt = f"Mục {i + 1}, ý {j + 1}"
        mtc = gon(y.get("muc_tin_cay", "")).lower()
        if mtc not in MUC_TIN_CAY:
            loi.append(f"{vt}: thiếu hoặc sai 'muc_tin_cay' (cao / trung bình / thấp)")
        if mtc == "thấp" and not gon(y.get("viec_can_lam")):
            loi.append(f"{vt}: mức tin cậy thấp nhưng chưa ghi 'viec_can_lam'")
        for td in y.get("trich_dan", []) or []:
            if gon(td) and khoa(td) not in khoa(tat_ca_nguon):
                loi.append(f"{vt}: trích dẫn không tìm thấy nguyên văn trong hồ sơ: “{td[:80]}”")
        kiem_dan_chieu(y.get("noi_dung", ""), vt)
        for dk in y.get("dieu_khoan", []) or []:
            kiem_dan_chieu(dk, vt + " (dieu_khoan)")

    # tên cơ quan nhận
    cv = next((f for f in (kk or {}).get("files", []) if f.get("loai") == "CONG_VAN_DEN"), None)
    if cv:
        t = khoa(nguon_text.get(cv["ten"], ""))
        for kg in g.get("kinh_gui", []):
            ten = re.split(r",\s*(?=Bộ |Ủy ban|Văn phòng|Tòa án|Viện)", kg)[0]
            if khoa(ten) not in t:
                canh_bao.append(f"Tên cơ quan nhận “{ten}” không thấy nguyên văn trong công văn xin ý kiến - kiểm tra lại "
                                "(lỗi hay gặp: thiếu chữ trong tên Cục).")
    else:
        canh_bao.append("Không có công văn xin ý kiến trong hồ sơ: phần Kính gửi và mở đầu cần chuyên viên tự kiểm tra.")

    # chính tả, lặp từ, chỗ trống
    toan_van = [("Mở đầu", g.get("mo_dau", "")), ("Kết", g.get("ket", ""))]
    toan_van += [(f"Mục {i + 1}, ý {j + 1}", y.get("noi_dung", "")) for i, j, _, y in tat_ca_y(g)]
    toan_van += [(f"Mục {i + 1} (tiêu đề)", m.get("tieu_de", "")) for i, m in enumerate(g.get("muc", []))]
    so_cho_trong = 0
    for vt, t in toan_van:
        ngoai_ngoac = re.sub(r"“[^”]*”|\"[^\"]*\"", " ", t)  # cụm trong ngoặc kép là trích lỗi của dự thảo
        for m in re.finditer(r"\b(\w+)\s+\1\b", ngoai_ngoac, flags=re.I | re.U):
            if m.group(0).lower() not in LAP_TU_CHO_PHEP:
                canh_bao.append(f"{vt}: lặp từ “{m.group(0)}”")
        for sai, dung in LOI_CHINH_TA.items():
            if re.search(r"(?<!\w)" + re.escape(sai.strip()) + r"(?!\w)", t):  # khớp cả từ: "hiệm vụ" ≠ "nhiệm vụ"
                canh_bao.append(f"{vt}: “{sai.strip()}” → “{dung.strip()}”")
        so_cho_trong += len(re.findall(r"\[CẦN BỔ SUNG", t))
    if so_cho_trong:
        canh_bao.append(f"Còn {so_cho_trong} chỗ [CẦN BỔ SUNG ...] (tô vàng trong Word).")
    if not gon(g.get("ket", "")).endswith("./."):
        canh_bao.append("Câu kết chưa kết thúc bằng “./.”")
    return loi, canh_bao


# ---------------------------------------------------------------- dựng Word


def tao_doc():
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Mm(210), Mm(297)
    s.top_margin, s.bottom_margin, s.left_margin, s.right_margin = Mm(20), Mm(20), Mm(30), Mm(15)
    st = doc.styles["Normal"]
    st.font.name, st.font.size = FONT, Pt(14)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    st.paragraph_format.space_after = Pt(0)
    return doc


def them_run(p, text, size=14, bold=False, italic=False, color=None):
    """**đậm**, __nghiêng__, [CẦN BỔ SUNG ...] tô vàng."""
    for part in re.split(r"(\*\*.+?\*\*|__.+?__|\[CẦN BỔ SUNG[^\]]*\])", text):
        if not part:
            continue
        b, i, t, hl = bold, italic, part, False
        if part.startswith("**"):
            b, t = True, part[2:-2]
        elif part.startswith("__"):
            i, t = True, part[2:-2]
        elif part.startswith("[CẦN BỔ SUNG"):
            hl = True
        r = p.add_run(t)
        r.font.size, r.bold, r.italic, r.font.name = Pt(size), b, i, FONT
        r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        if color:
            r.font.color.rgb = RGBColor(*color)
        if hl:
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW


def doan(doc, text="", size=14, bold=False, italic=False, align=None, thut=True, truoc=0, sau=6, color=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing = Pt(truoc), Pt(sau), 1.15
    if align is None:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if thut:
            pf.first_line_indent = Mm(10)
    else:
        p.alignment = align
    if text:
        them_run(p, text, size, bold, italic, color)
    return p


def o(cell, text, size=13, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.CENTER, sau=0):
    dung_lai = len(cell.paragraphs) == 1 and not cell.paragraphs[0].runs and not getattr(cell, "_da_dung", False)
    p = cell.paragraphs[0] if dung_lai else cell.add_paragraph()
    cell._da_dung = True
    p.alignment = align
    p.paragraph_format.space_after = Pt(sau)
    them_run(p, text, size, bold, italic)


def vien(table, co=True):
    b = OxmlElement("w:tblBorders")
    for e in ("top", "left", "bottom", "right", "insideH", "insideV"):
        x = OxmlElement(f"w:{e}")
        x.set(qn("w:val"), "single" if co else "nil")
        x.set(qn("w:sz"), "4")
        x.set(qn("w:color"), "000000")
        b.append(x)
    table._tbl.tblPr.append(b)


def cong_van(g, out):
    doc = tao_doc()
    t = doc.add_table(rows=1, cols=2)
    vien(t, False)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    l, r = t.rows[0].cells
    l.width, r.width = Mm(72), Mm(95)
    cq = g.get("co_quan_ban_hanh", ["BỘ NÔNG NGHIỆP VÀ MÔI TRƯỜNG"])
    for i, x in enumerate(cq):  # cơ quan chủ quản (nếu có) chữ thường đứng, cơ quan ban hành in đậm
        o(l, x, 13, bold=(i == len(cq) - 1))
    o(l, "_______________", 13, sau=6)
    o(l, f"Số:        /{g.get('ky_hieu', 'BNNMT-PC')}", 13)
    o(l, g.get("trich_yeu", "V/v góp ý dự thảo [CẦN BỔ SUNG: tên dự thảo]"), 12)
    o(r, "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", 13, bold=True)
    o(r, "Độc lập - Tự do - Hạnh phúc", 14, bold=True)
    o(r, "________________________", 13, sau=6)
    o(r, g.get("dia_danh_ngay", f"Hà Nội, ngày      tháng      năm {date.today().year}"), 14, italic=True)

    kg = g.get("kinh_gui", ["[CẦN BỔ SUNG: cơ quan nhận]"])
    if len(kg) == 1:
        doan(doc, f"Kính gửi: {kg[0]}", align=WD_ALIGN_PARAGRAPH.CENTER, truoc=18, sau=18)
    else:
        doan(doc, "Kính gửi:", align=WD_ALIGN_PARAGRAPH.CENTER, truoc=18, sau=0)
        for x in kg:
            doan(doc, f"- {x};", align=WD_ALIGN_PARAGRAPH.CENTER, sau=0)
        doan(doc, "", sau=12)

    doan(doc, g.get("mo_dau", ""))
    for muc in g.get("muc", []):
        if muc.get("tieu_de"):
            doan(doc, f"**{muc['tieu_de']}**")
        if muc.get("dan_y"):
            doan(doc, muc["dan_y"])
        for y in muc.get("y", []):
            doan(doc, y.get("noi_dung", ""))
    doan(doc, g.get("ket", "Trân trọng gửi Quý cơ quan nghiên cứu, tổng hợp./."))

    t = doc.add_table(rows=1, cols=2)
    vien(t, False)
    l, r = t.rows[0].cells
    l.width, r.width = Mm(80), Mm(85)
    o(l, "**__Nơi nhận:__**", 12, align=WD_ALIGN_PARAGRAPH.LEFT)
    for x in g.get("noi_nhan", ["- Như trên;", "- Lưu: VT, PC."]):
        o(l, x, 11, align=WD_ALIGN_PARAGRAPH.LEFT)
    ky = g.get("ky", {})
    for x in ky.get("quyen_han", ["TL. BỘ TRƯỞNG", "KT. VỤ TRƯỞNG VỤ PHÁP CHẾ", "PHÓ VỤ TRƯỞNG"]):
        o(r, x, 14, bold=True)
    o(r, "", 14)
    o(r, "", 14)
    o(r, "", 14)
    if ky.get("nguoi_ky"):
        o(r, ky["nguoi_ky"], 14, bold=True)
    doc.save(out)


def ghi_chu(g, kk, loi, canh_bao, out):
    doc = tao_doc()
    doan(doc, "GHI CHÚ NỘI BỘ – KHÔNG GỬI KÈM CÔNG VĂN", 14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
         sau=2, color=(0xC0, 0, 0))
    doan(doc, f"__{g.get('trich_yeu', '')}__", 12, align=WD_ALIGN_PARAGRAPH.CENTER, sau=2)
    doan(doc, f"__Claude soạn ngày {date.today():%d/%m/%Y}. Mọi ý cần chuyên viên kiểm tra trước khi trình ký.__",
         12, align=WD_ALIGN_PARAGRAPH.CENTER, sau=10)

    cv = (kk or {}).get("cong_van_den") or {}
    if cv:
        doan(doc, "**1. Công văn đến**", 13, thut=False)
        for x in [f"- Số, ngày: {cv.get('so_ky_hieu', '?')} ngày {cv.get('ngay', '?')}",
                  f"- Cơ quan gửi: {cv.get('co_quan_gui', '?')}",
                  f"- Hạn trả lời: {cv.get('han_tra_loi', 'không ghi')}",
                  f"- Phạm vi đề nghị: {cv.get('noi_dung_de_nghi', '?')}"]:
            doan(doc, x, 12, thut=False, sau=2)

    doan(doc, "**2. Mức độ căn cứ của từng ý**", 13, thut=False, truoc=8)
    hang = [("Ý", "Điều khoản", "Căn cứ trong hồ sơ", "Tin cậy", "Việc cần làm")]
    for i, j, muc, y in tat_ca_y(g):
        hang.append((f"{i + 1}.{j + 1}", ", ".join(y.get("dieu_khoan", []) or []), y.get("can_cu", ""),
                     y.get("muc_tin_cay", ""), y.get("viec_can_lam", "") or "–"))
    tb = doc.add_table(rows=len(hang), cols=5)
    vien(tb, True)
    rong = [Mm(12), Mm(32), Mm(55), Mm(20), Mm(46)]
    for a, h in enumerate(hang):
        for b, v in enumerate(h):
            c = tb.rows[a].cells[b]
            c.width = rong[b]
            o(c, v, 10.5, bold=(a == 0),
              align=WD_ALIGN_PARAGRAPH.CENTER if a == 0 or b in (0, 3) else WD_ALIGN_PARAGRAPH.LEFT)

    doan(doc, "**3. Dữ liệu còn thiếu và bản góp ý chưa làm được gì**", 13, thut=False, truoc=10)
    for t in (kk or {}).get("thieu", []):
        doan(doc, f"- **{t['du_lieu']}** ({t['muc_do']}): {t['neu_thieu']}", 12, thut=False, sau=2)
    for x in g.get("ghi_chu_noi_bo", {}).get("chua_lam_duoc", []):
        doan(doc, f"- {x}", 12, thut=False, sau=2)

    vd = g.get("ghi_chu_noi_bo", {}).get("van_de_can_xin_y_kien", [])
    if vd:
        doan(doc, "**4. Vấn đề cần xin ý kiến lãnh đạo / đơn vị chuyên môn**", 13, thut=False, truoc=10)
        for x in vd:
            doan(doc, f"- {x}", 12, thut=False, sau=2)

    doan(doc, "**5. Kết quả tự kiểm tra**", 13, thut=False, truoc=10)
    if not loi and not canh_bao:
        doan(doc, "- Không phát hiện lỗi.", 12, thut=False)
    for x in loi:
        doan(doc, f"- LỖI: {x}", 12, thut=False, sau=2, color=(0xC0, 0, 0))
    for x in canh_bao:
        doan(doc, f"- Cảnh báo: {x}", 12, thut=False, sau=2)
    for x in g.get("ghi_chu_noi_bo", {}).get("khac", []):
        doan(doc, f"- {x}", 12, thut=False, sau=2)
    doc.save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ket_qua")
    ap.add_argument("--cho-phep-loi", action="store_true")
    a = ap.parse_args()
    kq = Path(a.ket_qua).resolve()
    gp = kq / "gop-y.json"
    if not gp.exists():
        sys.exit(f"Chưa có {gp}")
    g = json.loads(gp.read_text(encoding="utf-8"))
    kkp = kq / "_trung-gian" / "kiem-ke.json"
    kk = json.loads(kkp.read_text(encoding="utf-8")) if kkp.exists() else None
    if kk is None:
        print("[CẢNH BÁO] Không có kiem-ke.json: bỏ qua kiểm tra dẫn chiếu, trích dẫn, tên cơ quan.")

    loi, canh_bao = tu_kiem_tra(g, kk)
    (kq / "_trung-gian").mkdir(exist_ok=True)
    (kq / "_trung-gian" / "tu-kiem-tra.json").write_text(
        json.dumps({"loi": loi, "canh_bao": canh_bao}, ensure_ascii=False, indent=2), encoding="utf-8")
    for x in loi:
        print("[LỖI]", x)
    for x in canh_bao:
        print("[CẢNH BÁO]", x)
    if loi and not a.cho_phep_loi:
        sys.exit(f"[DỪNG] {len(loi)} lỗi. Sửa gop-y.json rồi chạy lại (hoặc --cho-phep-loi nếu đã xác minh).")

    ten = g.get("ten_file", "")
    ten = ("-" + re.sub(r"[^\w\-]+", "-", khoa(ten)).strip("-")) if ten else ""
    f1, f2 = kq / f"Cong-van-gop-y{ten}.docx", kq / f"Ghi-chu-noi-bo{ten}.docx"
    cong_van(g, f1)
    ghi_chu(g, kk, loi, canh_bao, f2)
    print(f"[XONG] {f1}\n[XONG] {f2}")


if __name__ == "__main__":
    main()
