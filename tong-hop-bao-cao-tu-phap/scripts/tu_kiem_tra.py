"""Tự kiểm tra skill trên bộ dữ liệu giả lập (không đụng dữ liệu thật).

Tạo 2 đơn vị giả: một báo cáo .docx + biểu 18d .xlsx cộng sai; một báo cáo ghi lệch ngày văn bản.
Kiểm tra: nhận diện đơn vị, chọn file chính, đọc biểu, bắt lỗi cộng, bắt lệch ngày, bắt số hiệu thiếu năm,
chặn trích dẫn bịa, xuất được Word + 3 Excel, giữ ghi chú chuyên viên khi xuất lại.
"""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from openpyxl import Workbook, load_workbook

from common import read_json, write_json


def _docx(p: Path, lines: list[str]):
    import docx
    d = docx.Document()
    for ln in lines:
        d.add_paragraph(ln)
    d.save(p)


def _bieu18d(p: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "18d"
    ws["A1"] = "Biểu số 18d/TP/PC Ban hành theo Thông tư số 17/2025/TT-BTP"
    ws["B3"], ws["C3"], ws["D3"], ws["E3"] = "Tổng số", "Chuyên trách", "Kiêm nhiệm", "Đại học"
    ws.append([])
    ws["A5"] = "A"
    for i in range(1, 12):
        ws.cell(5, i + 1, -i)  # Excel hiểu '(1)' là -1
    ws.append(["Cục Giả lập", None, None, None, 7, 3, 3, 1, 1, 0, 2, 5])  # (4)=7, (5)+(6)=6 -> lệch
    ws.append(["Người lập biểu"])
    wb.save(p)


def chay() -> int:
    import cau_hinh
    import kiem_tra
    import trich_xuat
    import xuat_excel
    import xuat_word

    tmp = Path(tempfile.mkdtemp(prefix="tkt-"))
    loi = []

    def ok(dk, mo_ta):
        print(("  ✓ " if dk else "  ✗ ") + mo_ta)
        if not dk:
            loi.append(mo_ta)

    try:
        du_an = tmp / "du-an"
        vao = du_an / "03-dau-vao"
        (vao / "101_BC_GL_VP").mkdir(parents=True)
        (vao / "202_BC_KT_PC").mkdir(parents=True)
        cau_hinh.tao_mau(du_an)
        wb = load_workbook(du_an / "cau-hinh.xlsx")
        ws = wb["DonVi"]
        ws.delete_rows(2, ws.max_row)
        ws.append([1, "GL", "Cục Giả lập", "GL", "18d", None, None])
        ws.append([2, "KT", "Cục Kiểm thử", "KT", "", None, None])
        ws.append([3, "VANG", "Cục Vắng mặt", "VANG", "", None, None])
        wc = wb["Chung"]
        for r in wc.iter_rows(min_row=2):
            if r[0].value == "han_nop_don_vi":
                r[1].value = "15/11/2026"
        wb.save(du_an / "cau-hinh.xlsx")

        _docx(vao / "101_BC_GL_VP" / "bao cao.docx", [
            "Số: 101/BC-GL", "Hà Nội, ngày 12 tháng 11 năm 2026", "BÁO CÁO",
            "Cục đã chủ trì trình ban hành Thông tư số 05/2026/TT-BNNMT ngày 10/3/2026 quy định thử nghiệm.",
            "Đã ban hành 10 quyết định xử phạt (Vùng A: 6 quyết định; Vùng B: 5 quyết định).",
            "Nghị định số 99/NĐ-CP ngày 02/02/2026 quy định giả lập."])
        _bieu18d(vao / "101_BC_GL_VP" / "Bieu 18d.xlsx")
        _docx(vao / "202_BC_KT_PC" / "bao cao KT.docx", [
            "Số: 202/BC-KT", "Hà Nội, ngày 20 tháng 11 năm 2026", "BÁO CÁO",
            "Thông tư số 05/2026/TT-BNNMT ngày 11/3/2026 quy định thử nghiệm."])
        (vao / "202_BC_KT_PC" / "trong.docx").write_bytes(b"")

        lv = du_an / "ket-qua"
        kk = trich_xuat.kiem_ke(vao, lv, du_an)
        hs = {h["thu_muc"]: h for h in kk["ho_so"]}
        ok(hs["101_BC_GL_VP"]["don_vi"]["ma"] == "GL", "Nhận diện đơn vị theo tên thư mục")
        ok(hs["101_BC_GL_VP"]["so"] == "101/BC-GL", "Đọc số văn bản ở phần đầu")
        ok(hs["101_BC_GL_VP"]["bieu"] == ["18d"], "Nhận diện biểu 18d")
        ok(any(f.get("ly_do", "").startswith("File trống") for f in hs["202_BC_KT_PC"]["files"]), "Bỏ qua file 0 byte")

        kiem_tra.chay(lv, None)
        kt = read_json(lv / "_trung-gian" / "kiem-tra.json")
        vd = " || ".join(d["van_de"] for d in kt["diem"])
        ok("05/2026/TT-BNNMT" in vd and "ngày ban hành khác nhau" in vd, "Bắt lệch ngày ban hành giữa hai đơn vị")
        ok("thiếu năm" in vd and "99/NĐ-CP" in vd, "Bắt số hiệu nghị định thiếu năm")
        ok("Biểu 18d" in vd, "Bắt biểu 18d cộng sai")
        nop = {n["ma"]: n for n in kt["nop_bao_cao"]}
        ok(nop["VANG"]["trang_thai"] == "Chưa nộp", "Đánh dấu đơn vị chưa nộp")
        ok(nop["KT"]["trang_thai"] == "Nộp muộn" and nop["GL"]["trang_thai"] == "Đúng hạn", "Tính đúng hạn / nộp muộn")

        f_gl = hs["101_BC_GL_VP"]["file_chinh"]
        tg = lv / "_trung-gian"
        write_json(tg / "don-vi" / "GL.json", {
            "ma": "GL", "ten": "Cục Giả lập",
            "muc": {"xay_dung": {"trang_thai": "co", "nguon": [{"file": f_gl, "trich": "Cục đã chủ trì trình ban hành Thông tư số 05/2026/TT-BNNMT"}]},
                    "danh_gia": {"trang_thai": "thieu"}},
            "so_lieu": [{"chi_tieu": "xl_qd_xu_phat", "gia_tri": 10, "nguon": [{"file": f_gl, "trich": "Đã ban hành 10 quyết định xử phạt"}]}],
            "phep_tinh": [{"don_vi": "GL", "mo_ta": "QĐ = A + B", "thanh_phan": [6, 5], "tong_ghi": 10, "nguon": []}],
        })
        write_json(tg / "don-vi" / "KT.json", {
            "ma": "KT", "ten": "Cục Kiểm thử", "muc": {},
            "so_lieu": [{"chi_tieu": "vb_tt", "gia_tri": 1, "nguon": [{"file": hs["202_BC_KT_PC"]["file_chinh"], "trich": "câu này không có trong văn bản"}]}],
        })
        chan = kiem_tra.chay(lv, None)
        ok(chan >= 1, "Chặn trích dẫn không có trong văn bản gốc")
        kt = read_json(tg / "kiem-tra.json")
        ok(any("6 + 5 = 11" in d["van_de"] for d in kt["diem"]), "Script tự tính lại phép cộng (6 + 5 = 11 ≠ 10)")

        write_json(tg / "don-vi" / "KT.json", {"ma": "KT", "ten": "Cục Kiểm thử", "muc": {}})
        ok(kiem_tra.chay(lv, None) == 0, "Hết chặn sau khi bỏ trích dẫn bịa")
        (tg / "bao-cao.md").write_text(
            "## I. KẾT QUẢ\n### 1. Mục thử\nĐoạn văn có chú thích[^1] và ==số cần kiểm==.\n[^1]: Chú thích thử.\n", encoding="utf-8")
        pw = xuat_word.xuat(lv)
        px = xuat_excel.xuat(lv)
        ok(pw.exists() and all(p.exists() for p in px), "Xuất Word + 3 file Excel")
        import zipfile
        ok("footnotes.xml" in " ".join(zipfile.ZipFile(pw).namelist()), "Word có chú thích cuối trang")

        p_diem = px[2]
        wb = load_workbook(p_diem)
        ws = wb["Điểm cần kiểm tra"]
        r = next(r for r in range(1, ws.max_row + 1) if isinstance(ws.cell(r, 1).value, int))
        ws.cell(r, 15).value, ws.cell(r, 16).value = "Đã sửa", "đã gọi đơn vị"
        key = (ws.cell(r, 4).value, ws.cell(r, 6).value)
        wb.save(p_diem)
        xuat_excel.xuat(lv)
        ws = load_workbook(p_diem)["Điểm cần kiểm tra"]
        giu = [(ws.cell(i, 15).value, ws.cell(i, 16).value) for i in range(1, ws.max_row + 1)
               if (ws.cell(i, 4).value, ws.cell(i, 6).value) == key]
        ok(giu and giu[0] == ("Đã sửa", "đã gọi đơn vị"), "Giữ ghi chú chuyên viên khi xuất lại")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{'ĐẠT' if not loi else 'CÓ LỖI'}: {len(loi)} lỗi")
    return 1 if loi else 0
