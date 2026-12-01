"""Bản in A4 dạng Word (.docx) theo Mẫu A + lap-bien-ban.md + thể thức NĐ 30/2020, tối đa N trang, tự thu gọn.

Đếm trang bằng Microsoft Word (COM) nếu máy có Word; không có thì ước tính bằng bộ dựng PDF cùng nội dung.
Tuỳ chọn xuất kèm PDF (Word → PDF) khi cần in nhanh.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

from common import clock, fmt_t, vn_date_long

RED = RGBColor(0xB4, 0x23, 0x18)
GREY = RGBColor(0x55, 0x55, 0x55)
FONT = "Times New Roman"
MARGIN = dict(top=20, bottom=20, left=30, right=15)  # mm, NĐ 30/2020
USABLE_CM = (210 - MARGIN["left"] - MARGIN["right"]) / 10

LEVELS = [
    # cỡ chữ nội dung (NĐ 30: 13–14; giảm dần khi vượt số trang), rộng ảnh (cm), trích dẫn trong bảng, mức rút gọn
    dict(fs=13, img=5.2, quote_in_table=True, trim=0),
    dict(fs=12.5, img=4.8, quote_in_table=True, trim=0),
    dict(fs=12, img=4.5, quote_in_table=False, trim=0),
    dict(fs=11.5, img=4.2, quote_in_table=False, trim=0),
    dict(fs=11, img=3.8, quote_in_table=False, trim=1),
    dict(fs=10.5, img=3.4, quote_in_table=False, trim=2),
    dict(fs=10, img=3.0, quote_in_table=False, trim=3),
]


# ------------------------------------------------------------ tiện ích định dạng
def _font(run, size=None, bold=None, italic=None, color=None):
    run.font.name = FONT
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(k), FONT)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def para(container, parts, size, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=3, before=0, keep_next=False, indent=None):
    """parts: chuỗi hoặc danh sách (text, {"b":..,"i":..,"color":..,"size":..})."""
    p = container.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_after = Pt(after)
    pf.space_before = Pt(before)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.keep_with_next = keep_next
    if indent is not None:
        pf.first_line_indent = Cm(indent)
    if isinstance(parts, str):
        parts = [(parts, {})]
    for text, fmt in parts:
        r = p.add_run(text)
        _font(r, fmt.get("size", size), fmt.get("b"), fmt.get("i"), fmt.get("color"))
    return p


def cell_para(cell, parts, size, align=WD_ALIGN_PARAGRAPH.LEFT, after=0):
    """Ô bảng: dùng đoạn đầu tiên có sẵn thay vì thêm đoạn rỗng."""
    p = cell.paragraphs[0] if (len(cell.paragraphs) == 1 and not cell.paragraphs[0].text and not cell.paragraphs[0].runs) else cell.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    if isinstance(parts, str):
        parts = [(parts, {})]
    for text, fmt in parts:
        r = p.add_run(text)
        _font(r, fmt.get("size", size), fmt.get("b"), fmt.get("i"), fmt.get("color"))
    return p


def _borders(cell, **sides):
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders")
        tcPr.append(b)
    for side, val in sides.items():
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), val.get("val", "single"))
        el.set(qn("w:sz"), str(val.get("sz", 4)))
        el.set(qn("w:color"), val.get("color", "999999"))
        b.append(el)


def _shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def _no_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    trPr.append(el)


def _header_row(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    trPr.append(el)


def _cell_margins(table, top=30, bottom=30, left=60, right=60):
    tblPr = table._tbl.tblPr
    m = OxmlElement("w:tblCellMar")
    for side, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(v))
        el.set(qn("w:type"), "dxa")
        m.append(el)
    tblPr.append(m)


def _widths(table, cms):
    table.autofit = False
    for row in table.rows:
        for c, w in zip(row.cells, cms):
            c.width = Cm(w)


def _field(run, instr):
    """Chèn trường Word (PAGE, NUMPAGES)."""
    for tag, extra in (("begin", None), ("instr", instr), ("separate", None), ("text", "1"), ("end", None)):
        if tag == "instr":
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = f" {extra} "
        elif tag == "text":
            el = OxmlElement("w:t")
            el.text = extra
        else:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        run._r.append(el)


def _img_stream(path, width=900):
    """Chuẩn hoá ảnh (JPEG do ffmpeg tạo thiếu phần đầu JFIF mà python-docx cần) và thu nhỏ cho file Word gọn."""
    import io
    from PIL import Image
    im = Image.open(path).convert("RGB")
    if im.width > width:
        im = im.resize((width, int(im.height * width / im.width)))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    buf.seek(0)
    return buf


def first_sentence(s):
    for sep in (". ", "; "):
        if sep in s:
            return s.split(sep)[0].rstrip(".") + "."
    return s


# ------------------------------------------------------------ dựng văn bản
def build_document(bb, rep, spk, images, L, cfg) -> Document:
    fs = L["fs"]
    small = max(8.5, fs * 0.75)
    cellfs = fs * 0.88
    meta = bb.get("meta", {})
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.PORTRAIT
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.top_margin, sec.bottom_margin = Mm(MARGIN["top"]), Mm(MARGIN["bottom"])
    sec.left_margin, sec.right_margin = Mm(MARGIN["left"]), Mm(MARGIN["right"])
    sec.footer_distance = Mm(8)
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(fs)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    doc.core_properties.title = meta.get("tieu_de", "Biên bản họp")
    doc.core_properties.author = "Agent biên bản họp (bản nháp)"

    # chân trang: Trang x/y
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for txt, fld in (("Trang ", None), (None, "PAGE"), ("/", None), (None, "NUMPAGES")):
        r = fp.add_run(txt or "")
        _font(r, 9, color=GREY)
        if fld:
            _field(r, fld)

    # phần đầu: tên cơ quan | Quốc hiệu, Tiêu ngữ
    co_quan = meta.get("co_quan") or cfg.get("co_quan_mac_dinh") or "[CẦN BỔ SUNG: TÊN CƠ QUAN]"
    so = meta.get("so") or "Số: ....../BB-......"
    so = so if so.startswith("Số") else "Số: " + so
    dia_danh = meta.get("dia_danh") or cfg.get("dia_danh_mac_dinh") or "[Địa danh]"
    hfs = min(13, fs)
    t = doc.add_table(rows=2, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _widths(t, [6.3, USABLE_CM - 6.3])
    c = t.cell(0, 0)
    cell_para(c, [(co_quan.upper(), {"b": True})], hfs - 0.5, WD_ALIGN_PARAGRAPH.CENTER)
    cell_para(c, "――――――", hfs - 1, WD_ALIGN_PARAGRAPH.CENTER)
    c = t.cell(0, 1)
    cell_para(c, [("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", {"b": True})], hfs - 0.5, WD_ALIGN_PARAGRAPH.CENTER)
    cell_para(c, [("Độc lập - Tự do - Hạnh phúc", {"b": True})], hfs, WD_ALIGN_PARAGRAPH.CENTER)
    cell_para(c, "――――――――――――――", hfs - 1, WD_ALIGN_PARAGRAPH.CENTER)
    cell_para(t.cell(1, 0), so, hfs - 0.5, WD_ALIGN_PARAGRAPH.CENTER)
    cell_para(t.cell(1, 1), [(f"{dia_danh}, {vn_date_long(meta.get('ngay_hop'))}", {"i": True})], hfs, WD_ALIGN_PARAGRAPH.CENTER)

    para(doc, [("BIÊN BẢN HỌP", {"b": True})], fs + 1, WD_ALIGN_PARAGRAPH.CENTER, after=0, before=fs * 0.6)
    para(doc, [(meta.get("tieu_de", ""), {"b": True})], fs, WD_ALIGN_PARAGRAPH.CENTER, after=fs * 0.4)

    def heading(text):
        para(doc, [(text, {"b": True})], fs, WD_ALIGN_PARAGRAPH.LEFT, after=2, before=fs * 0.45, keep_next=True)

    # I. Thời gian, địa điểm, thành phần
    gio = meta.get("gio_bat_dau")
    tg = (f"bắt đầu {gio.replace(':', ' giờ ')} phút, " if gio else "bắt đầu [CHƯA RÕ] giờ, ") + vn_date_long(meta.get("ngay_hop"))
    people = bb.get("nguoi_tham_gia", [])
    present = [p for p in people if not p.get("vang")]
    absent = [p for p in people if p.get("vang")]
    tp = "; ".join(p["ten"] + (f" ({p['vai_tro']})" if p.get("vai_tro") else "") for p in present)
    ab = "; ".join(f"{p['ten']} – {p.get('ly_do_vang') or 'lý do [CHƯA RÕ]'}" for p in absent) or "không"
    heading("I. THỜI GIAN, ĐỊA ĐIỂM, THÀNH PHẦN")
    para(doc, f"- Thời gian: {tg}. Địa điểm/Hình thức: {meta.get('dia_diem') or '[CHƯA RÕ]'}"
              f"{' – ' + meta['hinh_thuc'] if meta.get('hinh_thuc') else ''}.", fs)
    para(doc, f"- Chủ trì: {meta.get('chu_tri') or '[CHƯA RÕ]'}. Thư ký: {meta.get('thu_ky') or '[CHƯA RÕ]'}.", fs)
    para(doc, f"- Thành phần tham dự (có mặt {len(present)}/{len(people)}): {tp}. Vắng: {ab}.", fs)
    para(doc, f"- Mục đích: {meta.get('muc_dich', '')}", fs)

    # II. Tóm tắt
    heading("II. TÓM TẮT")
    tt = bb.get("tom_tat", [])[:4] if L["trim"] >= 2 else bb.get("tom_tat", [])
    for x in tt:
        para(doc, f"• {x}", fs, after=2)

    # III. Diễn biến – ảnh dẫn chứng ngay bên phải từng mục
    heading("III. DIỄN BIẾN CUỘC HỌP")
    topics = bb.get("chu_de", [])[:8] if L["trim"] >= 3 else bb.get("chu_de", [])
    for i, tp_ in enumerate(topics):
        q = next((x for x in tp_.get("trich_dan", []) if x.get("chinh")), (tp_.get("trich_dan") or [None])[0])
        ck = clock(meta, tp_.get("bat_dau"))
        tm = f"{ck} · {fmt_t(tp_.get('bat_dau'))}" if ck else fmt_t(tp_.get("bat_dau"))
        body = first_sentence(tp_.get("tom_tat", "")) if L["trim"] >= 1 else tp_.get("tom_tat", "")
        img = images.get(tp_["id"])
        cols = 2 if img else 1
        tb = doc.add_table(rows=1, cols=cols)
        _cell_margins(tb, 20, 40, 0, 80)
        widths = [USABLE_CM - L["img"] - 0.3, L["img"] + 0.3] if img else [USABLE_CM]
        _widths(tb, widths)
        _no_split(tb.rows[0])
        left = tb.cell(0, 0)
        cell_para(left, [(f"{i + 1}. [{tm}] {tp_.get('tieu_de', '')}", {"b": True})], fs, after=1)
        cell_para(left, body, fs, WD_ALIGN_PARAGRAPH.JUSTIFY, after=1)
        if q:
            cell_para(left, [(f"“{q['text']}”", {"i": True}), (f" — {q.get('nguoi', '')}, {fmt_t(q.get('t'))}", {"color": GREY})],
                      fs * 0.92, after=1)
        if img:
            right = tb.cell(0, 1)
            pr = cell_para(right, "", fs, WD_ALIGN_PARAGRAPH.RIGHT)
            pr.add_run().add_picture(_img_stream(img["file"]), width=Cm(L["img"]))
            cell_para(right, [(img["chu_thich"], {"i": True, "color": GREY})], small, WD_ALIGN_PARAGRAPH.RIGHT)
        for cc in tb.rows[0].cells:
            _borders(cc, bottom={"sz": 4, "color": "999999"})

    def grid(headers, rows, widths):
        tb = doc.add_table(rows=1, cols=len(headers))
        tb.style = "Table Grid"
        _cell_margins(tb)
        for c_, h in zip(tb.rows[0].cells, headers):
            cell_para(c_, [(h, {"b": True})], cellfs)
            _shade(c_, "EEEEEE")
        _header_row(tb.rows[0])
        for r in rows:
            row = tb.add_row()
            _no_split(row)
            for c_, parts in zip(row.cells, r):
                cell_para(c_, parts, cellfs)
        _widths(tb, widths)
        return tb

    # IV. Kết luận / quyết định
    heading("IV. KẾT LUẬN CỦA CHỦ TRÌ (QUYẾT ĐỊNH)")
    qd = bb.get("quyet_dinh", [])
    if qd:
        rows = []
        for d in qd:
            q = (d.get("trich_dan") or [{}])[0]
            txt = [(d["noi_dung"], {})]
            if L["quote_in_table"] and q.get("text"):
                txt += [(f"\n“{q['text']}” — {q.get('nguoi', '')}", {"i": True, "size": cellfs * 0.9})]
            rows.append([d["id"], txt, f"{clock(meta, q.get('t')) or ''} ({fmt_t(q.get('t'))})".strip()])
        grid(["Mã", "Nội dung", "Thời điểm"], rows, [1.3, USABLE_CM - 1.3 - 2.7, 2.7])
    else:
        para(doc, "Không có quyết định nào được chốt. Cuộc họp chưa đưa ra kết luận về các nội dung đã thảo luận.", fs)

    # V. Phân công
    heading("V. PHÂN CÔNG THỰC HIỆN (KẾ HOẠCH HÀNH ĐỘNG)")
    acts = bb.get("hanh_dong", [])
    if acts:
        rows = []
        for a in acts:
            q = (a.get("trich_dan") or [{}])[0]
            owner = [(a["phu_trach"], {})] if a.get("phu_trach") else [("Chưa xác định", {"b": True, "color": RED})]
            han = ([(dt.date.fromisoformat(a["han"]).strftime("%d/%m/%Y"), {})] if a.get("han")
                   else [("Chưa có hạn", {"color": RED})])
            cc = [(f"{fmt_t(q.get('t'))} – {q.get('nguoi', '')}", {})]
            if L["quote_in_table"] and q.get("text"):
                cc += [(f": “{q['text']}”", {"i": True})]
            rows.append([a["id"], a["cong_viec"], owner, han, cc])
        wq = 5.0 if L["quote_in_table"] else 3.3
        grid(["Mã", "Công việc", "Phụ trách", "Thời hạn", "Căn cứ"], rows,
             [1.1, USABLE_CM - 1.1 - 2.9 - 2.2 - wq, 2.9, 2.2, wq])
    else:
        para(doc, "Không có công việc nào được giao trong cuộc họp.", fs)

    # VI. Vấn đề còn mở
    heading("VI. VẤN ĐỀ CÒN MỞ / CẦN XÁC NHẬN")
    vm = bb.get("van_de_mo", [])
    any_item = False
    for v in vm:
        parts = [("• ", {})] + ([("[Rủi ro] ", {"b": True})] if v.get("loai") == "RUI_RO" else []) + [(v["noi_dung"], {})]
        para(doc, parts, fs, after=2)
        any_item = True
    for c_ in bb.get("can_lam_ro", [])[: 3 if L["trim"] else 6]:
        para(doc, f"• Cần làm rõ: {c_.get('cau_hoi') or c_.get('muc')}", fs, after=2)
        any_item = True
    if not any_item:
        para(doc, "Không có.", fs)

    # Kết thúc + ký (giữ liền khối)
    gk = meta.get("gio_ket_thuc")
    end_txt = (f"Biên bản kết thúc vào lúc {gk.replace(':', ' giờ ')} phút cùng ngày" if gk
               else "Biên bản kết thúc vào lúc [CHƯA RÕ] giờ [CHƯA RÕ] phút cùng ngày")
    para(doc, end_txt + ", đã được đọc lại cho các thành viên cùng nghe và thống nhất ký tên. "
              f"Biên bản được lập thành {meta.get('so_ban') or '[..]'} bản có giá trị như nhau.", fs,
         before=fs * 0.3, keep_next=True)
    sg = doc.add_table(rows=1, cols=2)
    _widths(sg, [USABLE_CM / 2, USABLE_CM / 2])
    _no_split(sg.rows[0])
    for c_, role, name in ((sg.cell(0, 0), "THƯ KÝ", meta.get("thu_ky") or ""), (sg.cell(0, 1), "CHỦ TRÌ", meta.get("chu_tri") or "")):
        cell_para(c_, [(role, {"b": True})], fs, WD_ALIGN_PARAGRAPH.CENTER)
        cell_para(c_, [("(Ký, ghi rõ họ tên)", {"i": True})], fs - 1, WD_ALIGN_PARAGRAPH.CENTER, after=fs * 3)
        cell_para(c_, [(name, {"b": True})], fs, WD_ALIGN_PARAGRAPH.CENTER)

    # ghi chú kiểm chứng (chữ nhỏ)
    stt = rep["thong_ke"]
    lab = {"tu_gioi_thieu": "tự giới thiệu", "duoc_goi_ten": "được gọi tên", "nhan_video": "nhãn tên trên video",
           "nhan_transcript": "nhãn trong transcript", "nguoi_dung_xac_nhan": "người dùng xác nhận"}
    basis = []
    for v in spk.values():
        kinds = sorted({c["loai"] for c in v.get("can_cu", [])})
        basis.append(f"{v['ten']} ({', '.join(lab.get(x, x) for x in kinds) or 'chưa có căn cứ'})")
    note = [("Kiểm chứng: ", {"b": True}),
            (f"{stt['khop']}/{stt['trich_dan']} trích dẫn khớp nguyên văn bản ghi; mọi người phụ trách và thời hạn đều có câu nói làm căn cứ. ", {}),
            ("Nhận diện người nói: ", {"b": True}), ("; ".join(basis) + ". ", {}),
            ("Lưu ý: ", {"b": True}),
            (f"Biên bản do trợ lý AI lập nháp từ bản ghi ({meta.get('nguon', '')}); mốc mm:ss là thời điểm trên bản ghi; "
             "cần thư ký và chủ trì đối chiếu trước khi ký.", {})]
    if L["trim"]:
        note.append((" Bản in đã được rút gọn cho vừa khổ giấy; xem đầy đủ ở bản trình đọc.", {}))
    p = para(doc, [(t_, {**f_, "color": GREY}) for t_, f_ in note], small, WD_ALIGN_PARAGRAPH.LEFT, before=6, after=0)
    return doc


# ------------------------------------------------------------ đếm trang
class WordCounter:
    """Mở file bằng Word (ẩn) để đếm trang và vị trí dòng cuối. None nếu máy không có Word."""

    def __init__(self):
        self.app = None
        try:
            import pythoncom
            import win32com.client
            pythoncom.CoInitialize()
            self.app = win32com.client.DispatchEx("Word.Application")
            self.app.Visible = False
            self.app.DisplayAlerts = 0
        except Exception:  # noqa: BLE001
            self.app = None

    def measure(self, path: Path, pdf: Path | None = None):
        d = self.app.Documents.Open(str(path.resolve()), False, True, False)
        try:
            d.Repaginate()
            pages = d.ComputeStatistics(2)  # wdStatisticPages
            last = d.Paragraphs.Last.Range
            y = last.Information(6)  # wdVerticalPositionRelativeToPage (pt)
            top = MARGIN["top"] / 25.4 * 72
            usable = (297 - MARGIN["top"] - MARGIN["bottom"]) / 25.4 * 72
            fill = max(0.0, min(1.0, (y - top) / usable + 0.03))
            if pdf is not None:
                d.ExportAsFixedFormat(str(pdf.resolve()), 17)  # wdExportFormatPDF
            return pages, fill
        finally:
            d.Close(False)

    def close(self):
        if self.app is not None:
            try:
                self.app.Quit()
            except Exception:  # noqa: BLE001
                pass


def _estimate(bb, rep, spk, images, li, cfg, tmp: Path):
    """Không có Word: ước tính bằng bản PDF cùng nội dung, cùng mức thu gọn."""
    import build_pdf
    build_pdf.register_fonts()
    L = build_pdf.LEVELS[min(li, len(build_pdf.LEVELS) - 1)]
    d = build_pdf.Doc(str(tmp))
    d.build(build_pdf.build_story(bb, rep, spk, images, L, cfg), canvasmaker=build_pdf.NumberedCanvas)
    from pypdf import PdfReader
    pages = len(PdfReader(str(tmp)).pages)
    fill = 1 - (d.last_y - d.bottomMargin) / d.height if d.last_y is not None else 1
    tmp.unlink(missing_ok=True)
    return pages, fill


def build(bb, rep, spk, images, out: Path, cfg, pdf: bool = False) -> dict:
    maxp = cfg["ban_in"]["so_trang_toi_da"]
    min_last = cfg["ban_in"]["trang_cuoi_toi_thieu"]
    wc = WordCounter()
    method = "Microsoft Word" if wc.app else "ước tính (máy không có Word)"

    def make(li, path):
        try:
            build_document(bb, rep, spk, images, LEVELS[li], cfg).save(str(path))
        except PermissionError:
            from common import BBError
            raise BBError(f"Không ghi được {path.name} vì file đang mở trong Word. Hãy đóng file rồi chạy lại.")
        if wc.app:
            return wc.measure(path)
        return _estimate(bb, rep, spk, images, li, cfg, path.with_suffix(".est.pdf"))

    try:
        chosen = None
        for li in range(len(LEVELS)):
            pages, fill = make(li, out)
            chosen = {"trang": pages, "muc_thu_gon": li, "trang_cuoi_lap_day": round(fill, 2), "dem_trang": method}
            if pages > maxp:
                continue
            if pages > 1 and fill < min_last:
                tmp = out.with_name(out.stem + ".thu.docx")
                for l2 in range(li + 1, min(li + 3, len(LEVELS))):
                    p2, f2 = make(l2, tmp)
                    if p2 < pages:
                        tmp.replace(out)
                        chosen = {"trang": p2, "muc_thu_gon": l2, "trang_cuoi_lap_day": round(f2, 2), "dem_trang": method}
                        break
                tmp.unlink(missing_ok=True)
            break
        else:
            chosen["vuot_trang"] = True
        if pdf and wc.app and not chosen.get("vuot_trang"):
            wc.measure(out, out.with_suffix(".pdf"))
            chosen["pdf"] = str(out.with_suffix(".pdf"))
        return chosen
    finally:
        wc.close()
