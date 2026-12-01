"""Tạo và đọc file cau-hinh.xlsx (người dùng tự sửa bằng Excel)."""
from __future__ import annotations

import re
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from common import khong_dau, nfc, parse_ngay

TEN_FILE = "cau-hinh.xlsx"

THAM_SO = [
    # khóa, giá trị mặc định, mô tả
    ("nam_bao_cao", 2026, "Năm báo cáo"),
    ("nam_ke_hoach", 2027, "Năm kế hoạch (nhiệm vụ, giải pháp)"),
    ("ky_so_lieu_tu", "01/01/2026", "Kỳ số liệu: từ ngày"),
    ("ky_so_lieu_den", "31/10/2026", "Kỳ số liệu: đến ngày"),
    ("han_nop_don_vi", "", "Hạn các đơn vị gửi báo cáo về Vụ (dd/mm/yyyy). Để trống = chưa xác định, bảng theo dõi sẽ không tính muộn."),
    ("cv_yeu_cau_vu", "Công văn số 2369/PC ngày 22/10/2026 của Vụ Pháp chế", "Văn bản Vụ yêu cầu đơn vị báo cáo (các đơn vị trích dẫn văn bản này)"),
    ("cv_bo_tu_phap", "Công văn số 8610/BTP-VP ngày 29/10/2026 của Bộ Tư pháp", "Văn bản Bộ Tư pháp yêu cầu Bộ báo cáo (mở đầu báo cáo Bộ)"),
    ("co_quan_chu_quan", "", "Tên cơ quan chủ quản (nếu có, để trống với Bộ)"),
    ("co_quan_ban_hanh", "BỘ NÔNG NGHIỆP VÀ MÔI TRƯỜNG", "Tên cơ quan ban hành (IN HOA). Muốn xuống dòng thì chèn dấu |, ví dụ: BỘ NÔNG NGHIỆP|VÀ MÔI TRƯỜNG"),
    ("ten_co_quan", "Bộ Nông nghiệp và Môi trường", "Tên cơ quan viết thường (dùng trong trích yếu, lời văn)"),
    ("ky_hieu", "BC-BNNMT", "Ký hiệu văn bản sau dấu /"),
    ("dia_danh", "Hà Nội", "Địa danh ghi trước ngày tháng"),
    ("thang_ban_hanh", "", "Tháng ban hành dự kiến (để trống = tháng hiện tại)"),
    ("kinh_gui", "Bộ Tư pháp", "Kính gửi"),
    ("quyen_han_ky", "KT. BỘ TRƯỞNG", "Quyền hạn ký (KT./TL./TM. ...)"),
    ("chuc_vu_ky", "THỨ TRƯỞNG", "Chức vụ người ký"),
    ("nguoi_ky", "", "Họ tên người ký (để trống = [CẦN BỔ SUNG])"),
    ("noi_nhan", "Như trên;|Bộ trưởng (để báo cáo);|Lưu: VT, PC.", "Nơi nhận, ngăn cách bằng dấu |"),
]

# Các Cục đã biết qua báo cáo mẫu năm 2026. Danh sách CHƯA ĐỦ: bổ sung các Cục, Vụ, đơn vị sự nghiệp còn lại.
DON_VI_MAU = [
    ("TTBVTV", "Cục Trồng trọt và Bảo vệ thực vật", "TTBVTV"),
    ("CNTY", "Cục Chăn nuôi và Thú y", "CNTY"),
    ("TSKN", "Cục Thủy sản và Kiểm ngư", "TSKN"),
    ("LNKL", "Cục Lâm nghiệp và Kiểm lâm", "LNKL"),
    ("TL", "Cục Quản lý và Xây dựng công trình thủy lợi", "QLXDCT; TL"),
    ("DDPCTT", "Cục Quản lý đê điều và Phòng, chống thiên tai", "DDPCTT; PCTT"),
    ("CLCB", "Cục Chất lượng, Chế biến và Phát triển thị trường", "CLCB"),
    ("QLDD", "Cục Quản lý đất đai", "QLDD"),
    ("MT", "Cục Môi trường", "MT"),
    ("BHD", "Cục Biển và Hải đảo Việt Nam", "BHD; BHDVN"),
    ("DDBD", "Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam", "DDBD"),
    ("BDKH", "Cục Biến đổi khí hậu", "BDKH"),
    ("QLTNN", "Cục Quản lý tài nguyên nước", "QLTNN; TNN"),
]
BIEU_MAC_DINH = "04d, 12d, 18d"

COT_DON_VI = ["STT", "Mã", "Tên đơn vị", "Từ khóa nhận diện thư mục/file", "Biểu phải nộp", "Ngày nhận báo cáo", "Ghi chú"]


def tao_mau(thu_muc: Path) -> Path:
    p = Path(thu_muc) / TEN_FILE
    if p.exists():
        return p
    wb = Workbook()
    ws = wb.active
    ws.title = "Chung"
    bold = Font(bold=True)
    fill = PatternFill("solid", fgColor="DDEBF7")
    ws.append(["Khóa (không sửa)", "Giá trị (sửa ở cột này)", "Ý nghĩa"])
    for c in ws[1]:
        c.font, c.fill = bold, fill
    for k, v, mt in THAM_SO:
        ws.append([k, v, mt])
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 55
    ws.column_dimensions["C"].width = 70
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")

    wd = wb.create_sheet("DonVi")
    wd.append(COT_DON_VI)
    for c in wd[1]:
        c.font, c.fill = bold, fill
    for i, (ma, ten, tk) in enumerate(DON_VI_MAU, 1):
        wd.append([i, ma, ten, tk, BIEU_MAC_DINH, None, None])
    n = len(DON_VI_MAU) + 1
    wd.append([n, "", "[CẦN BỔ SUNG: các Cục, Vụ, đơn vị sự nghiệp còn lại phải báo cáo]", "", "", None, "Xóa dòng này khi đã bổ sung đủ"])
    for col, w in zip("ABCDEFG", (5, 10, 52, 26, 16, 18, 40)):
        wd.column_dimensions[col].width = w
    for r in range(2, 200):
        wd.cell(r, 6).number_format = "DD/MM/YYYY"
    wd.freeze_panes = "A2"
    dv = DataValidation(type="date", operator="greaterThan", formula1="DATE(2000,1,1)", allow_blank=True,
                        error="Nhập ngày dạng dd/mm/yyyy")
    wd.add_data_validation(dv)
    dv.add("F2:F200")

    hd = wb.create_sheet("HuongDan")
    for line in [
        "CÁCH DÙNG FILE CẤU HÌNH",
        "1. Sheet Chung: sửa cột B (năm, kỳ số liệu, hạn nộp, người ký, nơi nhận...).",
        "2. Sheet DonVi: mỗi dòng một đơn vị PHẢI báo cáo. Đơn vị không có dòng ở đây sẽ không bị đánh dấu 'chưa nộp'.",
        "   - Mã: viết tắt ngắn, không dấu (ví dụ CNTY).",
        "   - Từ khóa nhận diện: các chữ xuất hiện trong tên thư mục/file báo cáo của đơn vị, ngăn cách bằng dấu ;",
        "     Ví dụ thư mục '114_BC_CNTY_VP' được nhận là Cục Chăn nuôi và Thú y nhờ từ khóa CNTY.",
        "   - Biểu phải nộp: 04d, 12d, 18d (bỏ biểu đơn vị không phải nộp, ví dụ không có giám định thì bỏ 12d).",
        "   - Ngày nhận báo cáo: ngày Vụ nhận (nếu khác ngày ký). Để trống thì lấy ngày ký trên báo cáo.",
        "3. Lưu file, rồi yêu cầu Claude chạy lại bước tổng hợp.",
    ]:
        hd.append([line])
    hd.column_dimensions["A"].width = 110
    wb.save(p)
    return p


def doc(thu_muc: Path) -> dict:
    p = Path(thu_muc) / TEN_FILE
    if not p.exists():
        tao_mau(thu_muc)
    wb = load_workbook(p, data_only=True)
    chung = {k: v for k, v, _ in THAM_SO}
    if "Chung" in wb.sheetnames:
        for row in wb["Chung"].iter_rows(min_row=2, values_only=True):
            if row and row[0]:
                chung[str(row[0]).strip()] = row[1] if row[1] is not None else ""
    don_vi = []
    if "DonVi" in wb.sheetnames:
        for row in wb["DonVi"].iter_rows(min_row=2, values_only=True):
            if not row or not row[1] or not row[2]:
                continue
            ten = nfc(str(row[2]).strip())
            if ten.startswith("[CẦN BỔ SUNG"):
                continue
            tk = [t.strip() for t in re.split(r"[;,]", str(row[3] or "")) if t.strip()]
            bieu = [b.strip().lower() for b in re.split(r"[;,\s]+", str(row[4] or "")) if b.strip()]
            don_vi.append({
                "ma": str(row[1]).strip(),
                "ten": ten,
                "tu_khoa": tk or [str(row[1]).strip()],
                "bieu_phai_nop": bieu,
                "ngay_nhan": parse_ngay(row[5]).strftime("%d/%m/%Y") if parse_ngay(row[5]) else "",
                "ghi_chu": row[6] or "",
            })
    chung["han_nop_don_vi"] = parse_ngay(chung.get("han_nop_don_vi")).strftime("%d/%m/%Y") if parse_ngay(chung.get("han_nop_don_vi")) else ""
    return {"file": str(p), "chung": chung, "don_vi": don_vi}


def nhan_dien_don_vi(ten_thu_muc: str, van_ban_text: str, ds: list[dict]) -> dict | None:
    """Khớp thư mục/file với đơn vị: theo token trong tên thư mục, rồi theo tên đơn vị trong nội dung."""
    tokens = {khong_dau(t).upper() for t in re.split(r"[_\s\-.]+", nfc(ten_thu_muc)) if t}
    for dv in ds:
        if any(khong_dau(t).upper() in tokens for t in dv["tu_khoa"]):
            return dv
    dau = khong_dau(van_ban_text[:600]).upper()
    for dv in sorted(ds, key=lambda d: -len(d["ten"])):
        if khong_dau(dv["ten"]).upper() in dau:
            return dv
    return None
