# -*- coding: utf-8 -*-
"""Kiểm kê hồ sơ góp ý dự thảo văn bản.

Đọc mọi file trong thư mục hồ sơ (và thư viện chung nếu có), phân loại từng file,
trích văn bản ra .txt có mốc trang/đoạn, liệt kê các điều của dự thảo, căn cứ ban hành,
các điều có từ khóa thuộc lĩnh vực của Bộ, rồi đối chiếu với danh mục dữ liệu cần có
để báo cái gì còn thiếu và nếu thiếu thì bản góp ý không làm được gì.

Cách dùng:
    python kiem_ke.py <thu_muc_ho_so> [--them THU_MUC_HOAC_FILE ...] [--ra THU_MUC_KET_QUA]

Sản phẩm (trong --ra, mặc định <thu_muc_ho_so>/ket-qua):
    _trung-gian/van-ban/*.txt   văn bản đã trích
    _trung-gian/kiem-ke.json    dữ liệu cho Claude và cho xuat_word.py
    kiem-ke-du-lieu.md          báo cáo dữ liệu đã có / còn thiếu (đưa cho người dùng)
"""
import argparse
import html
import json
import re
import sys
import unicodedata
import zipfile
from datetime import date
from pathlib import Path

DOC_EXT = {".docx", ".pdf", ".doc", ".txt", ".md"}
BO_QUA = {"ket-qua", "_trung-gian"}

# ---------------------------------------------------------------- tiện ích chữ


def bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D")


def gon(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip()


def khoa(s: str) -> str:
    """Khóa so khớp: bỏ dấu, chữ thường, gộp khoảng trắng."""
    return gon(bo_dau(s)).lower()


# ---------------------------------------------------------------- đọc file


def doc_docx(p: Path):
    with zipfile.ZipFile(p) as z:
        x = z.read("word/document.xml").decode("utf8")
    x = re.sub(r"<w:instrText[^>]*>.*?</w:instrText>", "", x, flags=re.S)
    x = re.sub(r"<wp:posOffset>.*?</wp:posOffset>", "", x, flags=re.S)  # số rác của text box
    x = re.sub(r"<w:tab/>", " ", x)
    x = re.sub(r"<w:br[^>]*/>", "\n", x)
    x = x.replace("</w:p>", "\n")
    x = re.sub(r"<[^>]+>", "", x)
    x = html.unescape(x)
    dong = [gon(d) for d in x.split("\n")]
    dong = [d for d in dong if d]
    return dong, None


def doc_pdf(p: Path):
    try:
        import pymupdf as fitz  # type: ignore
    except ImportError:
        import fitz  # type: ignore
    trang_text = []
    with fitz.open(p) as d:
        for pg in d:
            trang_text.append(pg.get_text())
    dong, so_trang_scan = [], 0
    for i, t in enumerate(trang_text, 1):
        dong.append(f"=== TRANG {i} ===")
        ds = [gon(x) for x in t.split("\n") if gon(x)]
        if sum(len(x) for x in ds) < 40:
            so_trang_scan += 1
        dong.extend(ds)
    return dong, {"so_trang": len(trang_text), "trang_khong_co_chu": so_trang_scan}


def doc_file(p: Path):
    ext = p.suffix.lower()
    if ext == ".docx":
        return doc_docx(p)
    if ext == ".pdf":
        return doc_pdf(p)
    if ext in (".txt", ".md"):
        t = p.read_text(encoding="utf-8", errors="replace")
        return [gon(x) for x in t.splitlines() if gon(x)], None
    raise ValueError("Định dạng .doc (Word cũ) chưa đọc được: mở bằng Word và lưu lại thành .docx")


# ---------------------------------------------------------------- phân loại

LOAI = {
    "CONG_VAN_DEN": "Công văn xin ý kiến",
    "DU_THAO": "Dự thảo văn bản",
    "TO_TRINH": "Tờ trình",
    "BAO_CAO_DGTD": "Báo cáo đánh giá tác động / tổng kết thi hành",
    "BANG_SO_SANH": "Bảng so sánh / thuyết minh",
    "Y_KIEN_DON_VI": "Ý kiến đơn vị thuộc Bộ",
    "GOP_Y_DA_GUI": "Văn bản góp ý Vụ đã gửi (mẫu văn phong)",
    "VB_PHAP_LUAT": "Văn bản pháp luật (căn cứ, đối chiếu)",
    "QUY_TAC": "Quy tắc / hướng dẫn riêng của Vụ",
    "KHAC": "Chưa xác định",
}
TIEU_DE_VB = ("LUAT", "BO LUAT", "NGHI DINH", "THONG TU", "THONG TU LIEN TICH", "QUYET DINH",
              "NGHI QUYET", "CHI THI", "PHAP LENH")


def phan_loai(ten: str, dong: list[str]) -> str:
    dau = [d for d in dong[:45] if not d.startswith("=== TRANG")]
    dau_bd = [bo_dau(d) for d in dau]
    noi = khoa(" ".join(dau))
    f = khoa(ten)

    if "quy tac" in f or "quy-tac" in f or "huong dan noi bo" in f:
        return "QUY_TAC"

    # Công văn: có dòng V/v
    vv_idx = next((i for i, d in enumerate(dau_bd) if re.match(r"\s*V/v\b", d, re.I)), None)
    if vv_idx is not None:
        vv = khoa(" ".join(dau[vv_idx:vv_idx + 3]))
        if re.search(r"lay y kien|xin y kien|de nghi (gop|cho) y|tham gia y kien|de nghi tham gia", vv):
            return "CONG_VAN_DEN"
        if re.search(r"gop y|y kien", vv):
            if re.search(r"bnnmt-pc", noi.replace(" ", "")):
                return "GOP_Y_DA_GUI"
            if "bo nong nghiep va moi truong" in noi:
                return "Y_KIEN_DON_VI"
        return "KHAC"

    if any(d.strip().upper().startswith("TO TRINH") for d in dau_bd):
        return "TO_TRINH"
    if any(re.match(r"\s*(BANG SO SANH|BANG THUYET MINH|BAN THUYET MINH)", d.upper()) for d in dau_bd) \
            or "so sanh" in f or "thuyet minh" in f:
        return "BANG_SO_SANH"
    if ("BAO CAO" in " ".join(dau_bd).upper() and re.search(r"danh gia tac dong|tong ket|danh gia chinh sach", noi)) \
            or "danh gia tac dong" in f:
        return "BAO_CAO_DGTD"

    co_tieu_de = any(d.strip().upper() in TIEU_DE_VB for d in dau_bd)
    co_dieu_1 = any(re.match(r"Điều 1\.", d) for d in dong[:400])
    if co_tieu_de and co_dieu_1 and ("du thao" in noi or "du thao" in f):
        return "DU_THAO"
    if co_tieu_de or re.search(r"\bquoc hoi\b", noi):
        return "VB_PHAP_LUAT"
    if "du thao" in f and co_dieu_1:
        return "DU_THAO"
    return "KHAC"


# ---------------------------------------------------------------- phân tích nội dung

# Từ khóa lĩnh vực của Bộ NN&MT (dùng để gợi ý điều cần đọc kỹ, không thay cho việc đọc toàn văn)
LINH_VUC = {
    "Đất đai": ["đất đai", "quyền sử dụng đất", "thửa đất", "giấy chứng nhận quyền sử dụng đất",
                "đăng ký đất đai", "văn phòng đăng ký đất đai", "cơ sở dữ liệu đất đai", "giao đất",
                "cho thuê đất", "thu hồi đất", "bản đồ địa chính", "tiền thuê đất", "gắn liền với đất"],
    "Biển và hải đảo": ["khu vực biển", "hải đảo", "vùng bờ", "nhận chìm"],
    "Môi trường": ["môi trường", "chất thải", "đánh giá tác động môi trường", "giấy phép môi trường", "ô nhiễm"],
    "Tài nguyên nước": ["tài nguyên nước", "nguồn nước", "khai thác nước"],
    "Địa chất, khoáng sản": ["khoáng sản", "địa chất"],
    "Khí tượng, biến đổi khí hậu": ["khí tượng", "thủy văn", "biến đổi khí hậu", "phát thải", "tín chỉ carbon"],
    "Lâm nghiệp": ["rừng", "lâm nghiệp", "lâm sản", "kiểm lâm"],
    "Thủy sản": ["thủy sản", "tàu cá", "nuôi trồng"],
    "Trồng trọt, chăn nuôi, thú y": ["cây trồng", "giống cây", "cây lâu năm", "cây hằng năm", "chăn nuôi",
                                     "thú y", "bảo vệ thực vật", "phân bón"],
    "Thủy lợi, đê điều, thiên tai": ["thủy lợi", "đê điều", "thiên tai"],
    "Đo đạc, bản đồ": ["đo đạc", "bản đồ", "thông tin địa lý"],
    "Nhiệm vụ giao cho Bộ/Sở NN&MT": ["bộ nông nghiệp và môi trường", "sở nông nghiệp và môi trường"],
}


def tach_dieu(dong: list[str]):
    """Trả về danh sách điều: so, tieu_de, dong_bat_dau, dong_ket_thuc, so_khoan."""
    ds, truoc = [], 0
    for i, d in enumerate(dong):
        m = re.match(r"Điều (\d+)\.\s*(.*)", d)
        if not m:
            continue
        so = int(m.group(1))
        if ds and so <= truoc:  # gặp lại Điều 1 (mục lục) -> dừng
            break
        ds.append({"so": so, "tieu_de": m.group(2).strip(), "dong": i})
        truoc = so
    for k, d in enumerate(ds):
        ket = ds[k + 1]["dong"] if k + 1 < len(ds) else len(dong)
        # cắt ở Chương/Mục kế tiếp hoặc phần Nơi nhận
        than = dong[d["dong"] + 1:ket]
        for j, x in enumerate(than):
            if re.match(r"(Chương [IVXLC]+|Mục \d+|Nơi nhận|MỤC LỤC)\b", x):
                than = than[:j]
                break
        d["ket"] = d["dong"] + 1 + len(than)
        d["so_khoan"] = sum(1 for x in than if re.match(r"\d+\.\s", x))
        d["than"] = than
    return ds


def can_cu(dong: list[str]):
    out = []
    for d in dong[:120]:
        if re.match(r"Điều 1\.|Chương I\b", d):
            break
        if d.startswith("Căn cứ"):
            out.append(d.rstrip(";."))
    return out


def ten_vb_trong_can_cu(cc: str) -> str:
    m = re.match(r"Căn cứ\s+(.*?)(?:\s+số\s+\d\S*|\s+ngày\s|$)", cc)
    return gon(m.group(1)) if m else gon(cc[7:])


def thong_tin_cong_van(dong: list[str]):
    txt = " ".join(dong)
    info = {}
    m = re.search(r"Số\s*:\s*([0-9A-Za-zĐđ&/\-\.]+)", txt)
    if m:
        info["so_ky_hieu"] = m.group(1).strip(" .")
    m = re.search(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})", txt)
    if m:
        info["ngay"] = f"{int(m.group(1)):02d}/{int(m.group(2)):02d}/{m.group(3)}"
    m = re.search(r"V/v\s+(.*?)(?=\s+(?:Kính gửi|Hà Nội|[A-ZÀ-Ỹ][a-zà-ỹ]+,\s*ngày|CỘNG HÒA|CỘNG HOÀ))", txt)
    if m:
        info["trich_yeu"] = gon(m.group(1))
    dau = []
    for d in dong:
        if d.startswith("=== TRANG"):
            continue
        if re.search(r"CỘNG HO[ÀA]", d) or d.startswith("Số"):
            break
        dau.append(d)
    if dau:
        info["co_quan_gui"] = " / ".join(dau[:4])
    m = re.search(r"trước ngày\s+(\d{1,2}/\d{1,2}/\d{4})", txt)
    if m:
        info["han_tra_loi"] = m.group(1)
    info["co_ma_qr"] = bool(re.search(r"\bQR\b", txt))
    m = re.search(r"(đề nghị Quý [^.]{20,400}\.)", txt)
    if m:
        info["noi_dung_de_nghi"] = gon(m.group(1))
    m = re.search(r"thay thế\s+((?:Nghị định|Thông tư|Luật|Quyết định)\s+số\s+[0-9/A-ZĐa-z\-]+)", txt)
    if m:
        info["van_ban_bi_thay_the"] = m.group(1)
    return info


# ---------------------------------------------------------------- danh mục dữ liệu và hậu quả khi thiếu

DANH_MUC = [
    ("DU_THAO", "Bắt buộc", "Dự thảo văn bản (bản Word hoặc PDF có chữ)",
     "Không góp ý được. Skill dừng lại."),
    ("CONG_VAN_DEN", "Rất nên có", "Công văn xin ý kiến của cơ quan chủ trì soạn thảo",
     "Không biết chính xác cơ quan nhận, số và ngày công văn đến, phạm vi được đề nghị góp ý, hạn trả lời. "
     "Phần Kính gửi và câu mở đầu sẽ để [CẦN BỔ SUNG]; có thể góp ý lan sang nội dung không được hỏi."),
    ("TO_TRINH", "Rất nên có", "Tờ trình (hoặc dự thảo tờ trình)",
     "Không đối chiếu được chính sách, bất cập mà dự thảo muốn giải quyết; không kiểm tra được dự thảo đã thể hiện "
     "đúng các chính sách đó chưa; khó nhận biết điểm mới so với văn bản hiện hành."),
    ("VB_PHAP_LUAT", "Rất nên có", "Văn bản pháp luật làm căn cứ / có liên quan (nhất là luật chuyên ngành của Bộ)",
     "Không đối chiếu được tính hợp pháp, thống nhất. Ý về sự phù hợp với luật chỉ dựa vào hiểu biết chung của Claude "
     "(có mốc thời gian, không biết luật mới thông qua gần đây), ghi mức tin cậy thấp và phải kiểm tra lại."),
    ("Y_KIEN_DON_VI", "Nên có", "Ý kiến các Cục, đơn vị chuyên môn thuộc Bộ",
     "Chỉ có góc nhìn pháp chế. Các vấn đề chính sách (chuyển thẩm quyền, giao nhiệm vụ, nguồn lực) chỉ nêu được câu hỏi "
     "và phương án, không nêu được quan điểm của Bộ."),
    ("BANG_SO_SANH", "Nên có", "Bảng so sánh / thuyết minh dự thảo với văn bản hiện hành",
     "Không biết điều nào mới, điều nào giữ nguyên; dễ góp ý vào nội dung cũ không thay đổi, bỏ sót thay đổi nhỏ."),
    ("BAO_CAO_DGTD", "Nên có", "Báo cáo đánh giá tác động chính sách / tổng kết thi hành",
     "Không góp ý được về chi phí, thủ tục hành chính, nguồn lực, tác động đến cơ quan của Bộ và địa phương "
     "dựa trên số liệu; chỉ nêu được rủi ro định tính."),
    ("GOP_Y_DA_GUI", "Nên có", "Một vài văn bản góp ý Vụ đã gửi trước đây",
     "Dùng mẫu và văn phong mặc định trong skill (TL. Bộ trưởng, KT. Vụ trưởng Vụ Pháp chế)."),
    ("QUY_TAC", "Tùy chọn", "Quy tắc riêng của Vụ/chuyên viên (mức chi tiết, người ký, nơi nhận, lỗi hay gặp)",
     "Dùng bộ tiêu chí mặc định; mức góp ý mặc định là chi tiết theo điều khoản."),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ho_so")
    ap.add_argument("--them", nargs="*", default=[], help="thư viện chung: văn bản luật, mẫu, quy tắc")
    ap.add_argument("--ra", default=None)
    a = ap.parse_args()

    ho_so = Path(a.ho_so).resolve()
    if not ho_so.is_dir():
        sys.exit(f"Không thấy thư mục hồ sơ: {ho_so}")
    ra = Path(a.ra).resolve() if a.ra else ho_so / "ket-qua"
    tg = ra / "_trung-gian" / "van-ban"
    tg.mkdir(parents=True, exist_ok=True)

    nguon = [(ho_so, "hồ sơ")] + [(Path(x).resolve(), "thư viện") for x in a.them]
    files = []
    for goc, nhan in nguon:
        if goc.is_file():
            files.append((goc, nhan, goc.parent))
            continue
        if not goc.exists():
            print(f"[CẢNH BÁO] không thấy: {goc}")
            continue
        for p in sorted(goc.rglob("*")):
            if p.is_file() and p.suffix.lower() in DOC_EXT and not any(x in BO_QUA for x in p.parts) \
                    and not p.name.startswith("~$"):
                files.append((p, nhan, goc))

    ds_file, du_thao_list, ten_trung = [], [], set()
    for p, nhan, goc in files:
        muc = {"file": str(p), "ten": p.name, "nguon": nhan}
        try:
            dong, pdf = doc_file(p)
        except Exception as e:  # noqa: BLE001
            muc.update(loai="KHAC", loi=str(e))
            ds_file.append(muc)
            continue
        stem = re.sub(r"[^\w\-]+", "_", bo_dau(p.stem))[:80]
        while stem in ten_trung:
            stem += "_"
        ten_trung.add(stem)
        txt_path = tg / f"{stem}.txt"
        if p.suffix.lower() == ".docx":
            txt_path.write_text("\n".join(f"[¶{i}] {d}" for i, d in enumerate(dong, 1)), encoding="utf-8")
        else:
            txt_path.write_text("\n".join(dong), encoding="utf-8")
        loai = phan_loai(p.name, dong)
        muc.update(loai=loai, ten_loai=LOAI[loai], txt=str(txt_path), so_dong=len(dong),
                   tieu_de=" ".join(d for d in dong[:12] if not d.startswith("=== TRANG"))[:200])
        if pdf:
            muc["pdf"] = pdf
            if pdf["trang_khong_co_chu"]:
                muc["canh_bao"] = (f"{pdf['trang_khong_co_chu']}/{pdf['so_trang']} trang không có lớp chữ "
                                   "(bản scan) - cần nhận dạng chữ (OCR) hoặc xin bản Word")
        if loai == "CONG_VAN_DEN":
            muc["thong_tin"] = thong_tin_cong_van(dong)
        if loai == "DU_THAO":
            du_thao_list.append((muc, dong))
        if loai in ("VB_PHAP_LUAT", "TO_TRINH", "BAO_CAO_DGTD", "BANG_SO_SANH"):
            muc["_khoa_noi_dung"] = khoa(p.stem + " " + " ".join(dong[:40]))
        ds_file.append(muc)

    # ---- phân tích dự thảo chính (file dài nhất)
    du_thao = None
    if du_thao_list:
        muc, dong = max(du_thao_list, key=lambda x: x[0]["so_dong"])
        dieu = tach_dieu(dong)
        tieu_de_vb = next((d for d in dong[:40] if bo_dau(d).strip().upper() in TIEU_DE_VB), "")
        i_td = dong.index(tieu_de_vb) if tieu_de_vb in dong else -1
        ten_vb = dong[i_td + 1] if i_td >= 0 and i_td + 1 < len(dong) else ""
        cc = can_cu(dong)
        lien_quan = []
        for d in dieu:
            than = khoa(d["tieu_de"] + " " + " ".join(d["than"]))
            than = re.sub(r"moi truong (so|dien tu|mang)", " ", than)  # "môi trường số" không phải lĩnh vực môi trường
            # so khớp theo ranh giới từ: tránh "rung" (rừng) khớp nhầm "trung"
            hit = {lv: sorted({k for k in kws if re.search(r"\b" + re.escape(khoa(k)) + r"\b", than)})
                   for lv, kws in LINH_VUC.items()}
            hit = {k: v for k, v in hit.items() if v}
            if hit:
                lien_quan.append({"dieu": d["so"], "tieu_de": d["tieu_de"], "linh_vuc": hit})
        du_thao = {
            "file": muc["file"], "txt": muc["txt"], "loai_van_ban": tieu_de_vb, "ten": ten_vb,
            "so_dieu": len(dieu),
            "dieu": [{"so": d["so"], "tieu_de": d["tieu_de"], "so_khoan": d["so_khoan"],
                      "dong_txt": [d["dong"] + 1, d["ket"]]} for d in dieu],
            "can_cu": cc, "dieu_lien_quan_linh_vuc_bo": lien_quan,
        }

    # ---- đối chiếu căn cứ với văn bản pháp luật đã có
    co_san = [m for m in ds_file if m.get("loai") in ("VB_PHAP_LUAT",)]
    can_cu_thieu, can_cu_co = [], []
    if du_thao:
        for c in du_thao["can_cu"]:
            ten = ten_vb_trong_can_cu(c)
            k = khoa(ten)
            if re.match(r"(luat to chuc chinh phu|bo luat dan su)$", k):
                pass
            if any(k and k in m.get("_khoa_noi_dung", "") for m in co_san):
                can_cu_co.append(ten)
            else:
                can_cu_thieu.append(ten)

    # ---- văn bản bị thay thế
    thay_the = None
    for m in ds_file:
        tt = (m.get("thong_tin") or {}).get("van_ban_bi_thay_the")
        if tt:
            thay_the = tt
    if not thay_the and du_thao:
        for m in ds_file:
            if m.get("loai") == "TO_TRINH":
                t = Path(m["txt"]).read_text(encoding="utf-8")
                mm = re.search(r"thay thế\s+((?:Nghị định|Thông tư|Luật|Quyết định)\s+số\s+[0-9/A-ZĐa-z\-]+)", t)
                if mm:
                    thay_the = mm.group(1)
    thay_the_co = bool(thay_the) and any(
        khoa(thay_the.split("số")[-1].strip()) in m.get("_khoa_noi_dung", "") for m in co_san)

    for m in ds_file:
        m.pop("_khoa_noi_dung", None)

    # ---- tổng hợp đã có / thiếu
    co = {}
    for m in ds_file:
        co.setdefault(m.get("loai", "KHAC"), []).append(m["ten"])
    thieu = []
    for ma, muc_do, ten, hau_qua in DANH_MUC:
        if ma not in co:
            thieu.append({"ma": ma, "muc_do": muc_do, "du_lieu": ten, "neu_thieu": hau_qua})
    tu_khoa_bo = [khoa(k) for kws in LINH_VUC.values() for k in kws] + ["dat dai", "thuy san", "lam nghiep",
                                                                        "bao ve moi truong", "tai nguyen"]
    cc_bo = [c for c in can_cu_thieu if any(k in khoa(c) for k in tu_khoa_bo)]
    cc_khac = [c for c in can_cu_thieu if c not in cc_bo]
    if cc_bo:
        thieu.append({"ma": "CAN_CU_BO", "muc_do": "Rất nên có",
                      "du_lieu": "Luật chuyên ngành của Bộ trong phần căn cứ, chưa có file: " + "; ".join(cc_bo),
                      "neu_thieu": "Không đối chiếu được các quy định về lĩnh vực của Bộ với luật gốc (bản mới nhất, "
                                   "kể cả luật sửa đổi vừa thông qua); số hiệu, lần sửa đổi chưa xác minh được."})
    if cc_khac:
        thieu.append({"ma": "CAN_CU_KHAC", "muc_do": "Tùy chọn",
                      "du_lieu": "Văn bản căn cứ khác chưa có file: " + "; ".join(cc_khac),
                      "neu_thieu": "Chỉ ảnh hưởng ý về số hiệu/lần sửa đổi trong phần căn cứ; Vụ thường không góp ý "
                                   "sâu nội dung thuộc bộ khác."})
    if thay_the and not thay_the_co:
        thieu.append({"ma": "VB_HIEN_HANH", "muc_do": "Nên có",
                      "du_lieu": f"Văn bản hiện hành bị thay thế: {thay_the}",
                      "neu_thieu": "Không so sánh được quy định mới với quy định đang áp dụng (nếu không có bảng so sánh)."})
    cv = next((m for m in ds_file if m.get("loai") == "CONG_VAN_DEN"), None)
    if cv and (cv.get("thong_tin") or {}).get("co_ma_qr"):
        thieu.append({"ma": "HO_SO_QR", "muc_do": "Rất nên có",
                      "du_lieu": "Hồ sơ dự thảo gửi qua mã QR trong công văn (tờ trình, báo cáo, bảng so sánh...)",
                      "neu_thieu": "Claude không quét được mã QR. Cần tải các tài liệu từ đường dẫn QR về thư mục hồ sơ."})
    for m in ds_file:
        if m.get("canh_bao") or m.get("loi"):
            thieu.append({"ma": "DOC_LOI", "muc_do": "Cần xử lý", "du_lieu": f"{m['ten']}: {m.get('canh_bao') or m.get('loi')}",
                          "neu_thieu": "Nội dung file này không được đọc hoặc chỉ đọc được một phần."})

    kq = {"ngay_kiem_ke": date.today().isoformat(), "ho_so": str(ho_so), "ra": str(ra),
          "files": ds_file, "du_thao": du_thao, "cong_van_den": cv.get("thong_tin") if cv else None,
          "can_cu_da_co": can_cu_co, "can_cu_thieu": can_cu_thieu, "van_ban_bi_thay_the": thay_the,
          "thieu": thieu, "dung_lai": du_thao is None}
    (ra / "_trung-gian" / "kiem-ke.json").write_text(json.dumps(kq, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- báo cáo markdown
    L = [f"# Kiểm kê hồ sơ góp ý ({date.today():%d/%m/%Y})", "", f"Thư mục hồ sơ: `{ho_so}`", ""]
    if cv:
        t = cv.get("thong_tin") or {}
        L += ["## Công văn xin ý kiến", "",
              f"- Cơ quan gửi: {t.get('co_quan_gui', '?')}",
              f"- Số, ngày: {t.get('so_ky_hieu', '?')} ngày {t.get('ngay', '?')}",
              f"- Trích yếu: {t.get('trich_yeu', '?')}",
              f"- Hạn trả lời: **{t.get('han_tra_loi', 'không thấy trong công văn')}**", ""]
        if t.get("noi_dung_de_nghi"):
            L += [f"- Phạm vi đề nghị: {t['noi_dung_de_nghi']}", ""]
    if du_thao:
        L += ["## Dự thảo", "", f"- {du_thao['loai_van_ban']} {du_thao['ten']}: {du_thao['so_dieu']} điều", "",
              "Điều có từ khóa thuộc lĩnh vực của Bộ (gợi ý để đọc kỹ, không thay cho đọc toàn văn):", ""]
        nhom = {}
        for x in du_thao["dieu_lien_quan_linh_vuc_bo"]:
            for lv in x["linh_vuc"]:
                nhom.setdefault(lv, []).append(x["dieu"])
        for lv in LINH_VUC:
            if lv in nhom:
                L.append(f"- {lv}: Điều " + ", ".join(map(str, nhom[lv])))
        L.append("")
    L += ["## Đã có", "", "| Loại | File |", "|---|---|"]
    for m in ds_file:
        L.append(f"| {m.get('ten_loai', 'Không đọc được')} | {m['ten']} ({m['nguon']}) |")
    L += ["", "## Còn thiếu và ảnh hưởng đến bản góp ý", "", "| Mức | Dữ liệu | Nếu thiếu thì |", "|---|---|---|"]
    for t in thieu:
        L.append(f"| {t['muc_do']} | {t['du_lieu']} | {t['neu_thieu']} |")
    L += ["", "Lưu ý chung: hiểu biết pháp luật của Claude có mốc thời gian. Văn bản ban hành hoặc thông qua sau mốc đó "
          "chỉ đối chiếu được khi có file trong hồ sơ."]
    (ra / "kiem-ke-du-lieu.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
    print(f"\n[XONG] {ra / 'kiem-ke-du-lieu.md'}")
    if du_thao is None:
        print("[DỪNG] Không tìm thấy dự thảo văn bản trong hồ sơ.")


if __name__ == "__main__":
    main()
