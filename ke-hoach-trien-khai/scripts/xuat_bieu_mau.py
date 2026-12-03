"""Dựng biểu mẫu Excel để các đơn vị thuộc Bộ điền (thống kê, rà soát, báo cáo) từ tệp đặc tả JSON.

Dùng:
    python xuat_bieu_mau.py <bieu-mau.json> <thư mục ra>

Tạo 3 sheet: "Huong dan" (các bước + 1 dòng ví dụ ghi rõ là giả định), "Bieu thong ke"
(ô nền vàng = ô đơn vị điền, danh sách chọn, ràng buộc tỷ lệ %), "Tong hop" (cho đơn vị đầu mối gom số liệu).
Không dùng công thức, nên không cần tính lại. Cấu trúc JSON: references/schema-dac-ta.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

sys.stdout.reconfigure(encoding="utf-8")
F = "Times New Roman"
thin = Side(style="thin", color="000000")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
YEL = PatternFill("solid", fgColor="FFF2CC")
HDR = PatternFill("solid", fgColor="D9E1F2")
GRP = PatternFill("solid", fgColor="F2F2F2")
WRAP = Alignment(wrap_text=True, vertical="top")
CTR = Alignment(wrap_text=True, horizontal="center", vertical="center")


def font(c, **kw):
    c.font = Font(name=F, size=kw.pop("size", 11), **kw)


def chieu_cao(text, rong_cot, co=10, toi_thieu=30):
    """Ước lượng chiều cao dòng để chữ không bị cắt khi in."""
    ky_tu_moi_dong = max(int(rong_cot * 1.05), 8)
    so_dong = max(1, -(-len(str(text)) // ky_tu_moi_dong))
    return max(toi_thieu, so_dong * (co + 4) + 6)


def tieu_de_cot(ws, r, cot):
    for i, c in enumerate(cot, 1):
        x = ws.cell(r, i, c["ten"])
        font(x, bold=True, size=10)
        x.alignment, x.fill, x.border = CTR, HDR, BOX
        ws.column_dimensions[get_column_letter(i)].width = c["rong"]
        y = ws.cell(r + 1, i, f"({i})")
        font(y, italic=True, size=9)
        y.alignment, y.border = CTR, BOX
    ws.row_dimensions[r].height = max(chieu_cao(c["ten"], c["rong"], 10, 40) for c in cot)


def rang_buoc(ws, dt, first, last, lech=0):
    for col, ds in dt.get("danh_sach", {}).items():
        dv = DataValidation(type="list", formula1='"' + ",".join(ds) + '"', allow_blank=True, showErrorMessage=False)
        dv.promptTitle, dv.prompt, dv.showInputMessage = "Chọn hoặc gõ", "Chọn trong danh sách; có thể gõ nội dung khác.", True
        L = get_column_letter(int(col) + lech)
        dv.add(f"{L}{first}:{L}{last}")
        ws.add_data_validation(dv)
    for col in dt.get("cot_ty_le", []):
        L = get_column_letter(int(col) + lech)
        dv = DataValidation(type="decimal", operator="between", formula1="0", formula2="1", allow_blank=True)
        dv.error, dv.showErrorMessage = "Nhập tỷ lệ từ 0% đến 100%, ví dụ 85%.", True
        dv.add(f"{L}{first}:{L}{last}")
        ws.add_data_validation(dv)
        for r in range(first, last + 1):
            ws[f"{L}{r}"].number_format = "0%"


def in_ngang(ws, rows):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = rows
    ws.page_margins.left = ws.page_margins.right = 0.4


def dung(dt: dict, ra: Path) -> Path:
    cot = dt["cot"]
    nc = len(cot)
    wb = Workbook()

    # --- Hướng dẫn
    g = wb.active
    g.title = "Huong dan"
    g.column_dimensions["A"].width, g.column_dimensions["B"].width, g.column_dimensions["C"].width = 3, 55, 60
    dong = [(dt["tieu_de_huong_dan"], dict(bold=True, size=13)), (dt.get("nguon", ""), dict(italic=True))]
    dong += [(x, dict(bold=x.startswith("!"))) for x in dt["huong_dan"]]
    dong += [("Chú thích: ô nền vàng ở sheet “Bieu thong ke” là ô đơn vị điền.", dict(italic=True)),
             ("Ví dụ minh họa cách ghi một dòng (số liệu giả định, không phải số liệu thực):", dict(bold=True, italic=True))]
    for i, (t, kw) in enumerate(dong, 1):
        g.merge_cells(start_row=i, start_column=2, end_row=i, end_column=3)
        c = g.cell(i, 2, t.lstrip("!"))
        font(c, **kw)
        c.alignment = Alignment(wrap_text=True, vertical="top", horizontal="center" if i <= 2 else "left")
        g.row_dimensions[i].height = chieu_cao(t, 110, 11, 18)
    g.cell(len(dong) - 1, 1).fill = YEL
    r0 = len(dong) + 1
    for j, t in enumerate(["Cột", "Ví dụ cách ghi"]):
        c = g.cell(r0, 2 + j, t)
        font(c, bold=True, size=10)
        c.fill, c.border, c.alignment = HDR, BOX, CTR
    vd = dt.get("vi_du", [])
    for i, c in enumerate(cot):
        r = r0 + 1 + i
        a = g.cell(r, 2, f"({i + 1}) {c['ten']}")
        font(a, size=10)
        a.alignment, a.border = WRAP, BOX
        v = g.cell(r, 3, vd[i] if i < len(vd) else "")
        font(v, italic=True, size=10, color="595959")
        v.alignment, v.border = Alignment(wrap_text=True, vertical="top", horizontal="left"), BOX
        if (i + 1) in dt.get("cot_ty_le", []):
            v.number_format = "0%"
        g.row_dimensions[r].height = chieu_cao(c["ten"], 55, 10)
    g.page_setup.paperSize = g.PAPERSIZE_A4
    g.page_setup.fitToWidth, g.page_setup.fitToHeight = 1, 0
    g.sheet_properties.pageSetUpPr.fitToPage = True

    # --- Biểu thống kê
    ws = wb.create_sheet("Bieu thong ke")
    for r, (t, kw) in enumerate([(dt["tieu_de"], dict(bold=True, size=13)), (dt.get("nguon", ""), dict(italic=True))], 1):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=nc)
        c = ws.cell(r, 1, t)
        font(c, **kw)
        c.alignment = Alignment(horizontal="center")
    r = 4
    for i, t in enumerate(dt.get("thong_tin_dau", [])):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
        font(ws.cell(r, 1, t), bold=not t.startswith(" "))
        ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=min(6, nc))
        for col in range(3, min(6, nc) + 1):
            ws.cell(r, col).fill = YEL
            ws.cell(r, col).border = Border(bottom=Side(style="hair", color="808080"))
        r += 1
    if dt.get("nhan_bang"):
        font(ws.cell(r + 1, 1, dt["nhan_bang"]), bold=True)
        r += 2
    H = r
    tieu_de_cot(ws, H, cot)
    first = H + 2
    for k, d in enumerate(dt["dong"]):
        rr = first + k
        nhom, cho_dien_ten = d.get("nhom", False), d["ten"].startswith("[")
        a, b = ws.cell(rr, 1, d["stt"]), ws.cell(rr, 2, d["ten"])
        font(a, bold=nhom, size=10)
        font(b, bold=nhom, size=10, italic=cho_dien_ten)
        a.alignment, b.alignment = CTR, WRAP
        for col in range(1, nc + 1):
            c = ws.cell(rr, col)
            c.border = BOX
            if nhom:
                c.fill = GRP
            elif col >= 3 or (col == 2 and cho_dien_ten):
                c.fill = YEL
                c.alignment = WRAP
                if col >= 3:
                    font(c, size=10)
        ws.row_dimensions[rr].height = chieu_cao(d["ten"], cot[1]["rong"], 10, 32)
    last = first + len(dt["dong"]) - 1
    rang_buoc(ws, dt, first, last)
    if dt.get("luu_y"):
        nr = last + 2
        ws.merge_cells(start_row=nr, start_column=1, end_row=nr, end_column=nc)
        c = ws.cell(nr, 1, dt["luu_y"])
        font(c, italic=True, size=10)
        c.alignment = WRAP
        ws.row_dimensions[nr].height = 30
    ws.freeze_panes = ws.cell(first, 3)
    in_ngang(ws, f"{H}:{H + 1}")

    # --- Tổng hợp
    th = dt.get("tong_hop")
    if th:
        t = wb.create_sheet("Tong hop")
        cot2 = [cot[0], {"ten": th.get("cot_don_vi", "Đơn vị cung cấp"), "rong": 18}] + cot[1:]
        for r, (txt, kw) in enumerate([(th["tieu_de"], dict(bold=True, size=13)), (th.get("ghi_chu", ""), dict(italic=True))], 1):
            t.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(cot2))
            c = t.cell(r, 1, txt)
            font(c, **kw)
            c.alignment = Alignment(horizontal="center")
        tieu_de_cot(t, 4, cot2)
        f2, n = 6, th.get("so_dong", 60)
        for rr in range(f2, f2 + n):
            for col in range(1, len(cot2) + 1):
                c = t.cell(rr, col)
                c.border, c.alignment = BOX, WRAP
                font(c, size=10)
        rang_buoc(t, dt, f2, f2 + n - 1, lech=1)
        t.freeze_panes = t.cell(f2, 4)
        in_ngang(t, "4:5")

    wb.active = 1
    p = ra / dt["ten_file"]
    try:
        wb.save(p)
    except PermissionError:
        raise SystemExit(f"LỖI: không ghi được {p.name} – file đang mở trong Excel. Đóng file rồi chạy lại.")
    return p


def main(argv=None):
    argv = argv or sys.argv[1:]
    if len(argv) != 2:
        print(__doc__)
        return 2
    dt = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    nc = len(dt["cot"])
    loi = [f"danh_sach cột {c} vượt số cột {nc}" for c in dt.get("danh_sach", {}) if int(c) > nc]
    loi += [f"vi_du có {len(dt['vi_du'])} giá trị, bảng có {nc} cột" for _ in [0] if dt.get("vi_du") and len(dt["vi_du"]) != nc]
    for x in loi:
        print("LỖI:", x)
    if loi:
        return 1
    ra = Path(argv[1])
    ra.mkdir(parents=True, exist_ok=True)
    print("Đã ghi:", dung(dt, ra))
    return 0


if __name__ == "__main__":
    sys.exit(main())
