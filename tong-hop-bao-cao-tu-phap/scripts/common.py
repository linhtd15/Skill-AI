"""Hàm dùng chung cho skill tong-hop-bao-cao-tu-phap."""
from __future__ import annotations

import datetime as dt
import json
import re
import unicodedata
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent

# Khung 13 mục đơn vị báo cáo (theo đề cương Vụ Pháp chế gửi các đơn vị) + phần II, III.
MUC_DON_VI = [
    ("chi_dao", "1. Công tác chỉ đạo, điều hành"),
    ("xay_dung", "2. Xây dựng VBQPPL"),
    ("ra_soat", "3. Rà soát VBQPPL"),
    ("kiem_tra", "4. Kiểm tra, xử lý VBQPPL"),
    ("hop_nhat_phap_dien", "5. Hợp nhất, pháp điển"),
    ("thi_hanh_xlvphc", "6. Thi hành pháp luật, theo dõi THPL; XLVPHC"),
    ("pbgdpl", "7. Phổ biến, giáo dục pháp luật"),
    ("giam_dinh", "8. Giám định tư pháp"),
    ("ho_tro_dn", "9. Hỗ trợ pháp lý cho doanh nghiệp"),
    ("boi_thuong", "10. Bồi thường nhà nước"),
    ("htqt", "11. Hợp tác quốc tế về pháp luật"),
    ("danh_gia", "12. Đánh giá chung (kết quả, hạn chế)"),
    ("to_chuc_phap_che", "13. Tổ chức, người làm pháp chế"),
    ("ke_hoach", "II. Kế hoạch, nhiệm vụ năm sau"),
    ("kien_nghi", "III. Đề xuất, kiến nghị"),
]
MUC_KEYS = [k for k, _ in MUC_DON_VI]
TRANG_THAI_MUC = {"co", "khong_phat_sinh", "thieu", "bao_cao_rieng"}

BIEU_MA = {"04d": "04d/TP/PBGDPL", "12d": "12d/TP/GĐTP", "18d": "18d/TP/PC"}
BIEU_TEN = {"04d": "Kết quả công tác PBGDPL (Biểu 04d/TP/PBGDPL)",
            "12d": "Số vụ việc đã thực hiện giám định tư pháp (Biểu 12d/TP/GĐTP)",
            "18d": "Số tổ chức và người làm công tác pháp chế (Biểu 18d/TP/PC)"}

# Danh mục chỉ tiêu tổng hợp (phụ lục số liệu theo đơn vị). Claude có thể dùng mã khác, kèm "nhan".
CHI_TIEU = [
    # mã, nhãn, đơn vị tính, mục
    ("vb_luat", "Dự án luật chủ trì đã được Quốc hội thông qua", "dự án", "xay_dung"),
    ("vb_nd", "Nghị định chủ trì đã được ban hành", "văn bản", "xay_dung"),
    ("vb_nq_cp", "Nghị quyết của Chính phủ (QPPL) đã được ban hành", "văn bản", "xay_dung"),
    ("vb_qd_ttg", "Quyết định của Thủ tướng (QPPL) đã được ban hành", "văn bản", "xay_dung"),
    ("vb_tt", "Thông tư chủ trì đã được ban hành", "văn bản", "xay_dung"),
    ("vb_dang_xd", "Dự thảo VBQPPL đang xây dựng, trình", "văn bản", "xay_dung"),
    ("rs_so_vb", "VBQPPL đã rà soát", "văn bản", "ra_soat"),
    ("rs_kien_nghi_xl", "VBQPPL kiến nghị xử lý sau rà soát", "văn bản", "ra_soat"),
    ("kt_tu_kiem_tra", "VBQPPL đã tự kiểm tra", "văn bản", "kiem_tra"),
    ("kt_trai_pl", "VBQPPL phát hiện có dấu hiệu trái pháp luật", "văn bản", "kiem_tra"),
    ("hn_vbhn", "Văn bản hợp nhất đã ký ban hành", "văn bản", "hop_nhat_phap_dien"),
    ("xl_bien_ban", "Biên bản vi phạm hành chính đã lập", "biên bản", "thi_hanh_xlvphc"),
    ("xl_qd_xu_phat", "Quyết định xử phạt VPHC đã ban hành", "quyết định", "thi_hanh_xlvphc"),
    ("xl_tien_phat", "Tổng số tiền phạt", "đồng", "thi_hanh_xlvphc"),
    ("pb_hoi_nghi", "Hội nghị, lớp tập huấn PBGDPL đã tổ chức", "cuộc", "pbgdpl"),
    ("pb_luot_nguoi", "Lượt người tham dự PBGDPL", "lượt người", "pbgdpl"),
    ("pb_kinh_phi", "Kinh phí PBGDPL", "đồng", "pbgdpl"),
    ("gd_tiep_nhan", "Vụ việc giám định tư pháp đã tiếp nhận", "vụ việc", "giam_dinh"),
    ("gd_ket_luan", "Vụ việc đã ban hành kết luận giám định", "vụ việc", "giam_dinh"),
    ("dn_pakn_tiep_nhan", "Phản ánh, kiến nghị về VBQPPL đã tiếp nhận", "phản ánh", "ho_tro_dn"),
    ("dn_pakn_da_xl", "Phản ánh, kiến nghị đã xử lý", "phản ánh", "ho_tro_dn"),
    ("bt_vu_viec", "Vụ việc bồi thường nhà nước", "vụ việc", "boi_thuong"),
    ("qt_hoat_dong", "Hoạt động hợp tác quốc tế về pháp luật", "hoạt động", "htqt"),
    ("pc_tong", "Người làm công tác pháp chế", "người", "to_chuc_phap_che"),
    ("pc_chuyen_trach", "Trong đó: chuyên trách", "người", "to_chuc_phap_che"),
]
CHI_TIEU_MAP = {c[0]: c for c in CHI_TIEU}

MUC_DO = {"cao": "Cao", "trung_binh": "Trung bình", "thap": "Thấp"}
LOAI_DIEM = {
    "sai_so_hoc": "Sai số học",
    "khong_khop": "Không khớp giữa các nguồn",
    "thieu": "Thiếu nội dung/số liệu",
    "dinh_dang": "Sai số hiệu, định dạng",
    "xac_minh": "Cần xác minh",
    "trich_dan": "Trích dẫn không tìm thấy",
    "ho_so": "Hồ sơ, file",
}


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s or "")


def gon(s: str) -> str:
    """Chuẩn hoá để so khớp trích dẫn: NFC, gộp khoảng trắng, bỏ dấu gạch nối ngắt dòng."""
    s = nfc(s).replace("­", "")
    s = re.sub(r"-\s*\n\s*", "-", s)
    s = re.sub(r"[‘’]", "'", s)
    s = re.sub(r"[“”]", '"', s)
    return re.sub(r"\s+", " ", s).strip().lower()


def khong_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", nfc(s)).replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def read_json(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def write_json(p: Path, data) -> None:
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def parse_ngay(s) -> dt.date | None:
    """Nhận '12/11/2026', '12-11-2026', 'ngày 12 tháng 11 năm 2026', date/datetime."""
    if s is None or s == "":
        return None
    if isinstance(s, dt.datetime):
        return s.date()
    if isinstance(s, dt.date):
        return s
    s = nfc(str(s))
    m = re.search(r"(\d{1,2})\s*tháng\s*(\d{1,2})\s*năm\s*(\d{4})", s)
    if not m:
        m = re.search(r"(\d{1,2})\s*[/.\-]\s*(\d{1,2})\s*[/.\-]\s*(\d{4})", s)
    if not m:
        m2 = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
        if m2:
            try:
                return dt.date(int(m2[1]), int(m2[2]), int(m2[3]))
            except ValueError:
                return None
        return None
    try:
        return dt.date(int(m[3]), int(m[2]), int(m[1]))
    except ValueError:
        return None


def fmt_ngay(d: dt.date | None) -> str:
    return d.strftime("%d/%m/%Y") if d else ""


def fmt_so(n) -> str:
    """1250000 -> '1.250.000'; 93.7 -> '93,7'."""
    if n is None:
        return ""
    if isinstance(n, float) and not n.is_integer():
        return f"{n:,.2f}".rstrip("0").rstrip(".").replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{int(n):,}".replace(",", ".")


def to_number(v):
    """'8.589.800.000' -> 8589800000; '93,7' -> 93.7; '06' -> 6; '' -> None."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return v
    s = str(v).strip().replace(" ", "")
    if s in ("", "-", "x", "X"):
        return None
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", s):
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d+,\d+", s):
        s = s.replace(",", ".")
    try:
        f = float(s)
    except ValueError:
        return None
    return int(f) if f.is_integer() else f


class LoiSkill(Exception):
    pass


def thu_muc_trung_gian(lam_viec: Path) -> Path:
    return Path(lam_viec) / "_trung-gian"


def nap_tong_hop(tg: Path) -> dict | None:
    """Đọc tong-hop.json và gộp các file _trung-gian/don-vi/<ma>.json (mỗi file một đơn vị,
    có thể kèm van_ban_qppl / phep_tinh / diem_kiem_tra). Trả về None nếu chưa có gì."""
    tg = Path(tg)
    p = tg / "tong-hop.json"
    th = read_json(p) if p.exists() else None
    parts = sorted((tg / "don-vi").glob("*.json")) if (tg / "don-vi").exists() else []
    if not parts:
        return th
    th = th or {}
    th.setdefault("don_vi", [])
    for k in ("van_ban_qppl", "phep_tinh", "diem_kiem_tra"):
        th.setdefault(k, [])
    co = {d.get("ma") for d in th["don_vi"]}
    for f in parts:
        d = read_json(f)
        for k in ("van_ban_qppl", "phep_tinh", "diem_kiem_tra"):
            th[k] += d.pop(k, []) or []
        if d.get("ma") in co:
            th["don_vi"] = [x for x in th["don_vi"] if x.get("ma") != d.get("ma")]
        th["don_vi"].append(d)
    return th
