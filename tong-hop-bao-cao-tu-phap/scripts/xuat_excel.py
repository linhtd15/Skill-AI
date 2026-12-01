"""Xuất 3 file Excel: phụ lục số liệu, theo dõi nộp báo cáo, điểm cần kiểm tra."""
from __future__ import annotations

import re
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from common import (BIEU_TEN, CHI_TIEU, CHI_TIEU_MAP, LOAI_DIEM, MUC_DO, MUC_DON_VI, LoiSkill, parse_ngay,
                    read_json, thu_muc_trung_gian, to_number)

FONT = "Times New Roman"
THIN = Side(style="thin", color="999999")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD_FILL = PatternFill("solid", fgColor="DDEBF7")
SUM_FILL = PatternFill("solid", fgColor="F2F2F2")
FILL = {
    "do": PatternFill("solid", fgColor="F8CBAD"), "vang": PatternFill("solid", fgColor="FFE699"),
    "xanh": PatternFill("solid", fgColor="C6EFCE"), "xam": PatternFill("solid", fgColor="E7E6E6"),
}
MUC_TEN = dict(MUC_DON_VI) | {"kstthc": "Kiểm soát thủ tục hành chính", "kien_toan": "Kiện toàn tổ chức pháp chế"}


def _ws_setup(ws, title_lines, header, widths, row_header=None):
    r = 1
    for i, t in enumerate(title_lines):
        ws.cell(r, 1, t).font = Font(name=FONT, bold=(i == 0), italic=(i > 0), size=14 if i == 0 else 12)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(header))
        ws.cell(r, 1).alignment = Alignment(horizontal="center", wrap_text=True)
        r += 1
    r += 1 if title_lines else 0
    hr = row_header or r
    for c, h in enumerate(header, 1):
        cell = ws.cell(hr, c, h)
        cell.font = Font(name=FONT, bold=True, size=11)
        cell.fill = HEAD_FILL
        cell.border = BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for c, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.freeze_panes = ws.cell(hr + 1, 1)
    return hr


def _cell(ws, r, c, v, bold=False, wrap=True, align="left", fill=None, fmt=None):
    cell = ws.cell(r, c, v)
    cell.font = Font(name=FONT, size=11, bold=bold)
    cell.border = BORDER
    cell.alignment = Alignment(horizontal=align, vertical="top", wrap_text=wrap)
    if fill:
        cell.fill = fill
    if fmt:
        cell.number_format = fmt
    return cell


def _luu(wb, p: Path) -> Path:
    try:
        wb.save(p)
    except PermissionError:
        raise LoiSkill(f"Không ghi được {p.name}: file đang mở trong Excel. Đóng file rồi chạy lại.")
    return p


def _nguon_txt(n: dict) -> str:
    if not n:
        return ""
    s = f"{Path(n.get('file', '')).name}"
    if n.get("vi_tri"):
        s += f" – {n['vi_tri']}"
    return s


class Ctx:
    def __init__(self, lam_viec: Path):
        import cau_hinh as ch_mod
        self.lv = Path(lam_viec)
        self.tg = thu_muc_trung_gian(self.lv)
        self.kk = read_json(self.tg / "kiem-ke.json")
        self.kt = read_json(self.tg / "kiem-tra.json")
        p = self.tg / "tong-hop.da-kiem.json"
        self.th = read_json(p) if p.exists() else {"don_vi": []}
        self.ch = ch_mod.doc(Path(self.kk["cau_hinh"]["file"]).parent)
        self.nam = self.ch["chung"].get("nam_bao_cao")
        nm = self.tg / "tham-khao" / "_nguon.json"
        self.tk_map = read_json(nm) if nm.exists() else {}
        self.ten_dv = {d["ma"]: d["ten"] for d in self.ch["don_vi"]}
        for hs in self.kk["ho_so"]:
            dv = hs.get("don_vi") or {}
            if dv.get("ma"):
                self.ten_dv.setdefault(dv["ma"], dv.get("ten"))
        for d in self.th.get("don_vi", []):
            if d.get("ma") and d.get("ten"):
                self.ten_dv.setdefault(d["ma"], d["ten"])

    def duong_dan(self, rel: str) -> str | None:
        if not rel:
            return None
        if rel.startswith("tham-khao/"):
            return self.tk_map.get(rel)
        p = Path(self.kk["dau_vao"]) / rel
        return str(p) if p.exists() else None

    def link(self, cell, rel):
        p = self.duong_dan(rel)
        if p:
            cell.hyperlink = Path(p).as_uri()
            cell.font = Font(name=FONT, size=11, color="0563C1", underline="single")

    def ky_so_lieu(self):
        c = self.ch["chung"]
        return f"Kỳ số liệu: từ ngày {c.get('ky_so_lieu_tu')} đến ngày {c.get('ky_so_lieu_den')}"


# ---------------------------------------------------------------- 1. phụ lục số liệu

NHOM_VB = [("quoc_hoi", "I. VĂN BẢN THUỘC THẨM QUYỀN CỦA QUỐC HỘI, ỦY BAN THƯỜNG VỤ QUỐC HỘI"),
           ("chinh_phu", "II. VĂN BẢN THUỘC THẨM QUYỀN CỦA CHÍNH PHỦ, THỦ TƯỚNG CHÍNH PHỦ"),
           ("bo_truong", "III. VĂN BẢN THUỘC THẨM QUYỀN CỦA BỘ TRƯỞNG")]
TINH_TRANG = {"da_ban_hanh": "Đã ban hành/thông qua", "dang_trinh": "Đang trình", "dang_soan_thao": "Đang soạn thảo"}


def _so_key(vb):
    m = re.match(r"(\d+)", str(vb.get("so") or ""))
    return (list(TINH_TRANG).index(vb.get("tinh_trang", "da_ban_hanh")) if vb.get("tinh_trang") in TINH_TRANG else 9,
            vb.get("loai", ""), int(m[1]) if m else 10**6)


def sheet_danh_muc(wb, x: Ctx):
    ws = wb.create_sheet("PL1 Danh mục VBQPPL")
    hdr = ["STT", "Loại văn bản", "Số, ký hiệu", "Ngày ban hành", "Trích yếu", "Đơn vị chủ trì", "Tình trạng", "Nguồn"]
    r = _ws_setup(ws, [f"DANH MỤC VĂN BẢN QUY PHẠM PHÁP LUẬT ĐÃ TRÌNH, BAN HÀNH NĂM {x.nam}",
                       "(Tổng hợp từ báo cáo các đơn vị – Kèm theo Báo cáo số     /" + str(x.ch['chung'].get('ky_hieu')) + ")",
                       x.ky_so_lieu()], hdr, [6, 14, 22, 13, 70, 14, 16, 40])
    ds = x.th.get("van_ban_qppl", []) or []
    for nhom, ten in NHOM_VB:
        r += 1
        _cell(ws, r, 1, ten, bold=True, fill=SUM_FILL)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(hdr))
        stt = 0
        for vb in sorted([v for v in ds if v.get("nhom") == nhom], key=_so_key):
            r += 1
            stt += 1
            n0 = (vb.get("nguon") or [{}])[0]
            vals = [stt, vb.get("loai", ""), vb.get("so") or "", vb.get("ngay") or "", vb.get("trich_yeu", ""),
                    vb.get("don_vi", ""), TINH_TRANG.get(vb.get("tinh_trang"), vb.get("tinh_trang", "")), _nguon_txt(n0)]
            for c, v in enumerate(vals, 1):
                cell = _cell(ws, r, c, v, align="center" if c in (1, 4, 6) else "left")
            x.link(ws.cell(r, 8), n0.get("file"))
            if n0.get("trich"):
                ws.cell(r, 8).comment = Comment(f"Trích: {n0['trich'][:900]}", "Tổng hợp")
        if stt == 0:
            r += 1
            _cell(ws, r, 1, "(Chưa có văn bản từ báo cáo đơn vị)")
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(hdr))
    r += 2
    ws.cell(r, 1, "Ghi chú: Danh mục chỉ gồm văn bản quy phạm pháp luật do đơn vị báo cáo; chưa gồm văn bản do Vụ Pháp chế "
                  "theo dõi trực tiếp. Văn bản cá biệt (quyết định phê duyệt kế hoạch, đề án...) không đưa vào.").font = Font(name=FONT, italic=True)


def sheet_chi_tieu(wb, x: Ctx):
    ws = wb.create_sheet("PL2 Số liệu theo đơn vị")
    dvs = [d for d in x.th.get("don_vi", []) if d.get("so_lieu")]
    ma = [d["ma"] for d in dvs]
    hdr = ["STT", "Chỉ tiêu", "Đơn vị tính"] + ma + ["Tổng cộng"]
    r0 = _ws_setup(ws, [f"SỐ LIỆU CÔNG TÁC TƯ PHÁP NĂM {x.nam} THEO ĐƠN VỊ", x.ky_so_lieu()], hdr,
                   [6, 55, 12] + [13] * len(ma) + [14])
    for j, m in enumerate(ma, 4):
        ws.cell(r0, j).comment = Comment(x.ten_dv.get(m, m), "Tổng hợp")
    codes = [c[0] for c in CHI_TIEU]
    extra = {}
    for d in dvs:
        for sl in d["so_lieu"]:
            if sl.get("chi_tieu") not in CHI_TIEU_MAP:
                extra.setdefault(sl["chi_tieu"], (sl["chi_tieu"], sl.get("nhan", sl["chi_tieu"]), sl.get("don_vi_tinh", ""), ""))
    dung = [c for c in codes if any(sl.get("chi_tieu") == c for d in dvs for sl in d["so_lieu"])] + list(extra)
    r = r0
    for i, code in enumerate(dung, 1):
        r += 1
        _, nhan, dvt, _ = CHI_TIEU_MAP.get(code) or extra[code]
        _cell(ws, r, 1, i, align="center")
        _cell(ws, r, 2, nhan)
        _cell(ws, r, 3, dvt, align="center")
        for j, d in enumerate(dvs, 4):
            sl = next((s for s in d["so_lieu"] if s.get("chi_tieu") == code), None)
            v = to_number(sl.get("gia_tri")) if sl else None
            cell = _cell(ws, r, j, v, align="right", fmt="#,##0")
            if sl:
                n0 = (sl.get("nguon") or [{}])[0]
                note = f"{_nguon_txt(n0)}\nTrích: {n0.get('trich', '')[:700]}"
                if sl.get("ghi_chu"):
                    note += f"\nGhi chú: {sl['ghi_chu']}"
                cell.comment = Comment(note, "Tổng hợp", width=420, height=200)
        L1, L2 = get_column_letter(4), get_column_letter(3 + len(dvs))
        _cell(ws, r, 4 + len(dvs), f"=SUM({L1}{r}:{L2}{r})" if dvs else None, bold=True, align="right",
              fill=SUM_FILL, fmt="#,##0")
    r += 2
    ws.cell(r, 2, "Ô trống: đơn vị không báo cáo chỉ tiêu này (không có nghĩa là bằng 0). "
                  "Rê chuột vào ô số để xem nguồn và trích dẫn gốc.").font = Font(name=FONT, italic=True)
    ws.cell(r + 1, 2, "Lưu ý: cột Tổng cộng là phép cộng cơ học; với văn bản nhiều đơn vị cùng tham gia, "
                      "cần loại trùng trước khi dùng cho báo cáo Bộ.").font = Font(name=FONT, italic=True)


def _bieu_don_vi(x: Ctx, ma_bieu: str):
    """Trả về [(mã đơn vị, {cột: giá trị}, nguồn, nhãn cột)] – ưu tiên số nhập tay của Claude (biểu PDF)."""
    out, nhan = [], {}
    tay = {(d.get("ma"), b.get("ma")): b for d in x.th.get("don_vi", []) for b in d.get("nhap_tay_bieu", []) or []}
    da = set()
    for hs in x.kk["ho_so"]:
        ma = (hs.get("don_vi") or {}).get("ma") or hs["thu_muc"]
        if (ma, ma_bieu) in tay:
            b = tay[(ma, ma_bieu)]
            out.append((ma, {str(k): to_number(v) for k, v in b.get("gia_tri", {}).items()}, b.get("nguon", [{}])[0]))
            da.add(ma)
            continue
        for f in hs["files"]:
            for b in f.get("bieu") or []:
                if b["ma"] != ma_bieu or b.get("trong") or b.get("loi"):
                    continue
                nhan = nhan or b["nhan_cot"]
                dong = [d for d in b["dong"] if d["gia_tri"]]
                if not dong:
                    continue
                tong = next((d for d in dong if d["nhan"].lower().startswith("tổng")), None)
                chi_tiet = [d for d in dong if d is not tong]
                vals = {}
                for k in b["nhan_cot"]:
                    v = tong["gia_tri"].get(k) if tong else None
                    if v is None:
                        nums = [d["gia_tri"].get(k) for d in (chi_tiet if tong else dong[:1]) if d["gia_tri"].get(k) is not None]
                        v = sum(nums) if nums else None
                    if v is not None:
                        vals[k] = v
                out.append((ma, vals, {"file": f["file"], "vi_tri": f"sheet {b['sheet']}"}))
                da.add(ma)
    for (ma, mb), b in tay.items():
        if mb == ma_bieu and ma not in da:
            out.append((ma, {str(k): to_number(v) for k, v in b.get("gia_tri", {}).items()}, b.get("nguon", [{}])[0]))
    return out, nhan


def sheet_bieu(wb, x: Ctx, ma_bieu: str, ten_sheet: str):
    rows, nhan = _bieu_don_vi(x, ma_bieu)
    ws = wb.create_sheet(ten_sheet)
    cols = sorted({int(k) for _, v, _ in rows for k in v} | {int(k) for k in nhan}) or [1]
    hdr = ["STT", "Đơn vị"] + [f"({c}) " + (nhan.get(str(c), "").split(" / ")[-1] if nhan else "") for c in cols] + ["Nguồn"]
    r0 = _ws_setup(ws, [BIEU_TEN[ma_bieu].upper() + f" – NĂM {x.nam}", x.ky_so_lieu()], hdr,
                   [6, 34] + [13] * len(cols) + [40])
    ws.row_dimensions[r0].height = 90
    for j, c in enumerate(cols, 3):
        if nhan.get(str(c)):
            ws.cell(r0, j).comment = Comment(nhan[str(c)], "Biểu", width=320, height=120)
    r = r0
    for i, (ma, vals, n0) in enumerate(rows, 1):
        r += 1
        _cell(ws, r, 1, i, align="center")
        _cell(ws, r, 2, x.ten_dv.get(ma, ma))
        for j, c in enumerate(cols, 3):
            _cell(ws, r, j, vals.get(str(c)), align="right", fmt="#,##0")
        cell = _cell(ws, r, 3 + len(cols), _nguon_txt(n0))
        x.link(cell, n0.get("file"))
    if rows:
        r += 1
        _cell(ws, r, 2, "Tổng cộng", bold=True, fill=SUM_FILL)
        _cell(ws, r, 1, "", fill=SUM_FILL)
        for j in range(3, 3 + len(cols)):
            L = get_column_letter(j)
            _cell(ws, r, j, f"=SUM({L}{r0 + 1}:{L}{r - 1})", bold=True, align="right", fill=SUM_FILL, fmt="#,##0")
        _cell(ws, r, 3 + len(cols), "", fill=SUM_FILL)
    else:
        _cell(ws, r0 + 1, 2, "Chưa có đơn vị nào gửi biểu này")
    r += 2
    ws.cell(r, 2, "Số liệu đọc tự động từ biểu Excel đơn vị gửi (biểu PDF do Claude nhập tay, có ghi nguồn). "
                  "Các lỗi cộng trong biểu xem file điểm cần kiểm tra.").font = Font(name=FONT, italic=True)


def xuat_phu_luc(x: Ctx) -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    sheet_danh_muc(wb, x)
    sheet_chi_tieu(wb, x)
    sheet_bieu(wb, x, "12d", "PL3 Giám định (12d)")
    sheet_bieu(wb, x, "04d", "PL4 PBGDPL (04d)")
    sheet_bieu(wb, x, "18d", "PL5 Pháp chế (18d)")
    return _luu(wb, x.lv / f"Phu-luc-so-lieu-{x.nam}.xlsx")


# ---------------------------------------------------------------- 2. theo dõi nộp báo cáo

def xuat_theo_doi(x: Ctx) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Theo dõi"
    hdr = ["STT", "Mã", "Đơn vị", "Trạng thái", "Số văn bản", "Ngày văn bản", "Ngày nhận", "Hạn nộp", "Số ngày muộn",
           "Biểu đã nộp", "Biểu chưa thấy", "Mục thiếu", "Mục không phát sinh / báo cáo riêng",
           "Điểm cần kiểm tra (Cao/TB/Thấp)", "File chính", "Ghi chú"]
    han = x.ch["chung"].get("han_nop_don_vi") or "chưa xác định"
    r0 = _ws_setup(ws, [f"THEO DÕI TÌNH HÌNH NỘP BÁO CÁO CÔNG TÁC TƯ PHÁP NĂM {x.nam}",
                        f"Theo {x.ch['chung'].get('cv_yeu_cau_vu', '')} – Hạn nộp: {han}"], hdr,
                   [5, 9, 38, 18, 16, 12, 12, 12, 9, 12, 12, 30, 30, 14, 45, 30])
    dem = {}
    for d in x.kt["diem"]:
        dem.setdefault(d["don_vi"], {"cao": 0, "trung_binh": 0, "thap": 0})
        if d["muc_do"] in dem[d["don_vi"]]:
            dem[d["don_vi"]][d["muc_do"]] += 1
    ten_muc = lambda ks: "; ".join(MUC_TEN.get(k, k) for k in ks)  # noqa: E731
    r = r0
    for i, n in enumerate(x.kt["nop_bao_cao"], 1):
        r += 1
        dm = dem.get(n["ma"], {})
        tt = n["trang_thai"] + (" (chưa khai báo trong cấu hình)" if n.get("chua_khai_bao") else "")
        vals = [i, n["ma"], n["ten"], tt, n.get("so", ""), parse_ngay(n.get("ngay_vb")), parse_ngay(n.get("ngay_nhan")),
                parse_ngay(n.get("han")), None, ", ".join(n.get("bieu_da_nop", [])), ", ".join(n.get("bieu_thieu", [])),
                ten_muc(n.get("muc_thieu", [])), ten_muc(n.get("muc_khong_phat_sinh", []) + n.get("muc_bao_cao_rieng", [])),
                f"{dm.get('cao', 0)}/{dm.get('trung_binh', 0)}/{dm.get('thap', 0)}" if n["trang_thai"] != "Chưa nộp" else "",
                Path(n.get("file_chinh", "")).name, n.get("ghi_chu", "")]
        for c, v in enumerate(vals, 1):
            _cell(ws, r, c, v, align="center" if c in (1, 2, 6, 7, 8, 9, 10, 11, 14) else "left",
                  fmt="DD/MM/YYYY" if c in (6, 7, 8) else None)
        ws.cell(r, 9).value = f'=IF(AND(ISNUMBER(G{r}),ISNUMBER(H{r})),MAX(0,G{r}-H{r}),"")'
        x.link(ws.cell(r, 15), n.get("file_chinh"))
        fill = {"Chưa nộp": FILL["do"], "Nộp muộn": FILL["vang"], "Thiếu văn bản chính": FILL["do"],
                "Đúng hạn": FILL["xanh"]}.get(n["trang_thai"], FILL["xam"])
        ws.cell(r, 4).fill = fill
    last = r
    ws.auto_filter.ref = f"A{r0}:{get_column_letter(len(hdr))}{last}"

    # nội dung theo mục
    wm = wb.create_sheet("Nội dung theo mục")
    keys = [k for k, _ in MUC_DON_VI]
    hdr2 = ["Mã", "Đơn vị"] + [MUC_TEN[k] for k in keys]
    r2 = _ws_setup(wm, [f"MỨC ĐỘ ĐẦY ĐỦ NỘI DUNG BÁO CÁO CỦA CÁC ĐƠN VỊ – NĂM {x.nam}",
                        "Có = có nội dung; KPS = đơn vị ghi không phát sinh; Thiếu = không đề cập; Riêng = báo cáo ở văn bản khác; ? = chưa đánh giá"],
                   hdr2, [9, 34] + [12] * len(keys))
    wm.row_dimensions[r2].height = 75
    th_dv = {d.get("ma"): d for d in x.th.get("don_vi", [])}
    ky = {"co": ("Có", FILL["xanh"]), "khong_phat_sinh": ("KPS", FILL["xam"]), "thieu": ("Thiếu", FILL["do"]),
          "bao_cao_riêng": ("Riêng", FILL["vang"]), "bao_cao_rieng": ("Riêng", FILL["vang"])}
    for n in x.kt["nop_bao_cao"]:
        if n["trang_thai"] == "Chưa nộp":
            continue
        r2 += 1
        _cell(wm, r2, 1, n["ma"], align="center")
        _cell(wm, r2, 2, n["ten"])
        muc = (th_dv.get(n["ma"]) or {}).get("muc") or {}
        for j, k in enumerate(keys, 3):
            tt = (muc.get(k) or {}).get("trang_thai")
            txt, fill = ky.get(tt, ("?", None))
            c = _cell(wm, r2, j, txt, align="center", fill=fill)
            if muc.get(k, {}).get("tom_tat"):
                c.comment = Comment(muc[k]["tom_tat"][:900], "Tổng hợp", width=380, height=160)

    # tổng hợp
    wt = wb.create_sheet("Tổng hợp")
    _ws_setup(wt, [f"TỔNG HỢP TÌNH HÌNH NỘP BÁO CÁO NĂM {x.nam}"], ["Trạng thái", "Số đơn vị"], [40, 14])
    rr = 3
    for tt in ["Đúng hạn", "Nộp muộn", "Đã nộp (chưa xác định hạn)", "Thiếu văn bản chính", "Chưa nộp"]:
        rr += 1
        _cell(wt, rr, 1, tt)
        _cell(wt, rr, 2, f"=COUNTIF('Theo dõi'!D{r0 + 1}:D{last},\"{tt}*\")", align="center")
    rr += 1
    _cell(wt, rr, 1, "Tổng số đơn vị", bold=True, fill=SUM_FILL)
    _cell(wt, rr, 2, f"=SUM(B4:B{rr - 1})", bold=True, align="center", fill=SUM_FILL)
    return _luu(wb, x.lv / f"Theo-doi-nop-bao-cao-{x.nam}.xlsx")


# ---------------------------------------------------------------- 3. điểm cần kiểm tra

def _ghi_chu_cu(p: Path) -> dict:
    """Giữ Trạng thái + Ghi chú chuyên viên đã nhập ở lần xuất trước (khớp theo Đơn vị + Vấn đề)."""
    if not p.exists():
        return {}
    from openpyxl import load_workbook
    try:
        ws = load_workbook(p)["Điểm cần kiểm tra"]
    except Exception:
        return {}
    out = {}
    for row in ws.iter_rows(min_row=1, values_only=True):
        if len(row) >= 16 and isinstance(row[0], int):
            tt, gc = row[14], row[15]
            if (tt and tt != "Chưa xử lý") or gc:
                out[(str(row[3] or ""), str(row[5] or ""))] = (tt, gc)
    return out


def xuat_diem(x: Ctx) -> Path:
    p = x.lv / f"Diem-can-kiem-tra-{x.nam}.xlsx"
    cu = _ghi_chu_cu(p)
    wb = Workbook()
    ws = wb.active
    ws.title = "Điểm cần kiểm tra"
    hdr = ["STT", "Mức độ", "Loại", "Đơn vị", "Mục báo cáo", "Vấn đề", "Giá trị ghi", "Giá trị đối chiếu",
           "File nguồn", "Vị trí", "Trích nguyên văn", "Nguồn khác", "Đề xuất xử lý", "Phát hiện bởi",
           "Trạng thái", "Ghi chú chuyên viên"]
    r0 = _ws_setup(ws, [f"DANH SÁCH ĐIỂM CẦN CHUYÊN VIÊN KIỂM TRA LẠI – BÁO CÁO CÔNG TÁC TƯ PHÁP NĂM {x.nam}",
                        "Bấm vào tên file để mở văn bản gốc; cột Vị trí chỉ trang (PDF), đoạn (Word) hoặc sheet/dòng (Excel)."],
                   hdr, [5, 11, 16, 9, 22, 50, 16, 22, 34, 14, 55, 34, 34, 12, 14, 30])
    r = r0
    for d in x.kt["diem"]:
        r += 1
        ns = d.get("nguon") or [{}]
        n0 = ns[0]
        khac = "\n".join(f"{_nguon_txt(n)}" + (f": “{n['trich'][:150]}”" if n.get("trich") else "") for n in ns[1:])
        tt, gc = cu.get((str(d["don_vi"] or ""), str(d["van_de"] or "")), ("Chưa xử lý", ""))
        vals = [d["stt"], MUC_DO.get(d["muc_do"], d["muc_do"]), LOAI_DIEM.get(d["loai"], d["loai"]), d["don_vi"],
                MUC_TEN.get(d["muc"], d["muc"]), d["van_de"], d["gia_tri_ghi"], d["gia_tri_doi_chieu"],
                Path(n0.get("file", "")).name, n0.get("vi_tri", ""), n0.get("trich", ""), khac, d["de_xuat"],
                d["phat_hien"], tt or "Chưa xử lý", gc or ""]
        for c, v in enumerate(vals, 1):
            _cell(ws, r, c, v, align="center" if c in (1, 2, 4, 10, 14, 15) else "left")
        x.link(ws.cell(r, 9), n0.get("file"))
        ws.cell(r, 2).fill = {"cao": FILL["do"], "trung_binh": FILL["vang"]}.get(d["muc_do"], FILL["xam"])
    last = max(r, r0 + 1)
    dv = DataValidation(type="list", formula1='"Chưa xử lý,Đã xác minh - đúng,Đã sửa,Đề nghị đơn vị sửa,Bỏ qua"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"O{r0 + 1}:O{last + 200}")
    ws.conditional_formatting.add(f"A{r0 + 1}:P{last + 200}",
                                  FormulaRule(formula=[f'LEFT($O{r0 + 1},2)="Đã"'], fill=FILL["xanh"]))
    ws.auto_filter.ref = f"A{r0}:P{last}"

    wt = wb.create_sheet("Thống kê")
    _ws_setup(wt, ["THỐNG KÊ ĐIỂM CẦN KIỂM TRA"], ["Mức độ", "Tổng", "Chưa xử lý"], [20, 10, 12])
    rr = 3
    for k, ten in MUC_DO.items():
        rr += 1
        _cell(wt, rr, 1, ten)
        _cell(wt, rr, 2, f"=COUNTIF('Điểm cần kiểm tra'!B:B,\"{ten}\")", align="center")
        _cell(wt, rr, 3, f"=COUNTIFS('Điểm cần kiểm tra'!B:B,\"{ten}\",'Điểm cần kiểm tra'!O:O,\"Chưa xử lý\")", align="center")
    return _luu(wb, p)


def xuat(lam_viec: Path) -> list[Path]:
    x = Ctx(lam_viec)
    return [xuat_phu_luc(x), xuat_theo_doi(x), xuat_diem(x)]
