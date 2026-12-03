# -*- coding: utf-8 -*-
"""Kiểm kê hồ sơ thẩm định dự thảo văn bản quy phạm pháp luật.

Cách dùng:
    python kiem_ke.py <thu_muc_ho_so> [--them THU_MUC ...] [--du-thao FILE] [--loai "Thông tư"] [--ra THU_MUC]

Việc script làm (phần máy móc, Claude đọc kết quả và tự xác minh):
  1. Đọc mọi file (.docx .pdf .xlsx .txt .md), trích văn bản ra _trung-gian/van-ban/*.txt có số dòng.
  2. Phân loại từng file theo thành phần hồ sơ thẩm định; phát hiện file trùng, nhiều bản dự thảo khác nhau,
     PDF không có lớp chữ.
  3. Phân tích dự thảo: tên, căn cứ, chương, điều, khoản, điểm, phụ lục, dẫn chiếu nội bộ sai, chỗ trống chưa điền.
  4. Đối chiếu chéo giữa các tài liệu: cùng số hiệu mà khác ngày ban hành; chuỗi "sửa đổi, bổ sung bởi" khác nhau;
     tên dự thảo gọi khác nhau; bố cục Tờ trình nêu khác dự thảo; các con số về ý kiến góp ý.
  5. Đối chiếu với danh mục hồ sơ cần có → còn thiếu gì, thiếu thì báo cáo thẩm định không làm được gì.

Sản phẩm (trong --ra, mặc định <thu_muc_ho_so>/ket-qua):
  kiem-ke-ho-so.md              báo cáo cho người dùng
  _trung-gian/kiem-ke.json      dữ liệu cho Claude và xuat_word.py
  _trung-gian/van-ban/*.txt     văn bản đã trích (mỗi dòng có số dòng ở đầu: 'L123: ...')
"""
from __future__ import annotations

import argparse
import difflib
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from chung import (BO_QUA_THU_MUC, DOC_EXT, LoiSkill, bo_dau, chuan_so_hieu, doc_file, gon, khoa,  # noqa: E402
                   sha1, tach_dieu, tim_so_hieu, write_json)

# ------------------------------------------------------------------ thành phần hồ sơ

LOAI = {
    "DU_THAO": "Dự thảo văn bản",
    "PHU_LUC": "Phụ lục kèm theo dự thảo",
    "TO_TRINH": "Dự thảo Tờ trình",
    "CV_DE_NGHI_TD": "Văn bản đề nghị thẩm định của đơn vị chủ trì",
    "BANG_SO_SANH": "Bản so sánh, thuyết minh",
    "DANH_GIA_TTHC": "Bản đánh giá TTHC, phân quyền/phân cấp, KHCN-ĐMST-CĐS, bình đẳng giới, chính sách dân tộc",
    "BC_RA_SOAT": "Báo cáo rà soát chủ trương, đường lối, VBQPPL, điều ước quốc tế",
    "BC_TONG_KET": "Báo cáo tổng kết thi hành / đánh giá tác động chính sách",
    "TONG_HOP_Y_KIEN": "Bản tổng hợp, tiếp thu, giải trình ý kiến góp ý",
    "CV_LAY_Y_KIEN": "Văn bản lấy ý kiến dự thảo",
    "KQ_DANG_TAI": "Kết quả đăng tải lấy ý kiến trên Cổng TTĐT",
    "QD_SOAN_THAO": "Quyết định thành lập Ban/Tổ soạn thảo",
    "GIAY_MOI_HOP": "Giấy mời họp thẩm định",
    "BIEN_BAN_HOP": "Biên bản / ý kiến tại cuộc họp thẩm định",
    "Y_KIEN_DANG_UY": "Ý kiến cấp ủy (Ban Thường vụ Đảng ủy)",
    "BCTD_MAU": "Báo cáo thẩm định đã ban hành (tham khảo văn phong, quan điểm của Vụ)",
    "QUY_TAC": "Quy tắc / ghi chú riêng của người dùng",
    "VB_CAN_CU": "Văn bản pháp luật / văn bản của Bộ dùng để đối chiếu",
    "CV_KHAC": "Văn bản khác trong quá trình xây dựng",
    "KHAC": "Chưa xác định",
}

# Danh mục hồ sơ cần có. muc: Bắt buộc / Rất nên có / Nên có / Tùy chọn
DANH_MUC = [
    ("DU_THAO", "Bắt buộc",
     "Không thẩm định được → dừng."),
    ("TO_TRINH", "Bắt buộc",
     "Không đánh giá được sự cần thiết, mục đích, quan điểm, quá trình xây dựng, nguồn lực; Mục I.1, I.6 chỉ nêu được ở mức đề nghị bổ sung; "
     "phải kết luận hồ sơ chưa đủ."),
    ("CV_DE_NGHI_TD", "Rất nên có",
     "Không có số, ngày văn bản đề nghị thẩm định cho đoạn mở đầu (để [CẦN BỔ SUNG]); không biết đơn vị chủ trì đề nghị thẩm định vấn đề gì "
     "(ví dụ: xin ý kiến về hình thức văn bản)."),
    ("BANG_SO_SANH", "Rất nên có",
     "Không biết điều nào mới, điều nào kế thừa văn bản cũ; không kiểm tra được thuyết minh, căn cứ của từng điều."),
    ("TONG_HOP_Y_KIEN", "Bắt buộc",
     "Không kiểm tra được việc lấy ý kiến và tiếp thu, giải trình; không phát hiện được ý kiến còn khác nhau cần nêu trong kết luận."),
    ("DANH_GIA_TTHC", "Rất nên có",
     "Mục I.5 (thủ tục hành chính, KHCN-ĐMST-CĐS) và I.6 (phân cấp) chỉ dựa vào đọc dự thảo; không đối chiếu được đánh giá của đơn vị."),
    ("BC_RA_SOAT", "Rất nên có",
     "Mục I.3 (đường lối) và I.4.2 (điều ước quốc tế) không có cơ sở đối chiếu; không biết đơn vị đã rà soát văn bản nào."),
    ("BC_TONG_KET", "Nên có",
     "Không đánh giá được cơ sở thực tiễn, bất cập, văn bản cũ cần bãi bỏ; ý về sự cần thiết chỉ dựa vào Tờ trình."),
    ("CV_LAY_Y_KIEN", "Nên có",
     "Không kiểm tra được đối tượng, thời hạn lấy ý kiến và nội dung đề nghị góp ý."),
    ("KQ_DANG_TAI", "Nên có",
     "Không kiểm tra được việc đăng tải lấy ý kiến trên Cổng TTĐT (thời gian, kết quả)."),
    ("GIAY_MOI_HOP", "Nên có",
     "Chú thích thành phần, thời gian cuộc họp thẩm định để [CẦN BỔ SUNG]."),
    ("BIEN_BAN_HOP", "Rất nên có (nếu đã họp)",
     "Không đưa được ý kiến của đại biểu tại cuộc họp thẩm định vào báo cáo; báo cáo chỉ phản ánh ý kiến của Vụ."),
    ("VB_CAN_CU", "Rất nên có",
     "Ý về căn cứ, thẩm quyền, tính thống nhất chỉ dựa vào hiểu biết chung (có mốc thời gian) → mức tin cậy thấp, phải kiểm tra. "
     "Văn bản ban hành sau mốc hiểu biết của Claude thì không đối chiếu được gì."),
    ("QD_SOAN_THAO", "Tùy chọn", "Không kiểm tra được thành phần Ban/Tổ soạn thảo."),
    ("Y_KIEN_DANG_UY", "Tùy chọn", "Không kiểm tra được việc xin ý kiến cấp ủy (nếu quy chế yêu cầu)."),
    ("BCTD_MAU", "Nên có", "Dùng văn phong, quan điểm mặc định của skill (theo Báo cáo 35/BCTĐ-PC)."),
]


def phan_loai(ten: str, dong: list[str]) -> str:
    dau = [d for d in dong[:60] if not d.startswith("=== ")]
    dau_txt = " \n ".join(dau)
    noi = khoa(dau_txt)
    f = khoa(ten)
    hoa = bo_dau(dau_txt).upper()
    # vùng tiêu đề: 12 dòng đầu (tên loại + trích yếu); tránh bắt nhầm chữ trong thân văn bản
    tieu = bo_dau(" \n ".join(dau[:12])).upper()
    tieu_k = khoa(" ".join(dau[:12]))

    if "quy-tac" in f or "quy tac" in f:
        return "QUY_TAC"
    if Path(ten).suffix.lower() == ".xlsx" or re.search(r"phu ?luc|phuluc", f):
        if not any(re.match(r"Điều\s+1\.", d) for d in dong[:500]):
            return "PHU_LUC"
    if "BAO CAO THAM DINH" in tieu or re.search(r"/bctd-", noi.replace(" ", "")) or "bc tham dinh" in f:
        return "BCTD_MAU"
    if "GIAY MOI" in tieu:
        return "GIAY_MOI_HOP" if "tham dinh" in noi else "CV_KHAC"
    # công văn (có V/v ở phần đầu) xét trước nội dung, vì thân công văn hay liệt kê tên các tài liệu khác
    vv = re.search(r"V/v(.{0,250})", bo_dau(" \n ".join(dau[:15])), re.S | re.I)
    if not vv:
        if re.search(r"\bBIEN BAN\b", tieu):
            return "BIEN_BAN_HOP"
        if re.search(r"dang uy|ban thuong vu", tieu_k) and re.search(r"ket luan|y kien|thong bao", tieu_k):
            return "Y_KIEN_DANG_UY"
        if re.search(r"^\s*TO TRINH\b", tieu, re.M):
            return "TO_TRINH"
        if "BAN DANH GIA" in tieu and "THU TUC HANH CHINH" in tieu:
            return "DANH_GIA_TTHC"
        if re.search(r"(BANG|BAN) SO SANH|BAN THUYET MINH|BANG THUYET MINH", tieu):
            return "BANG_SO_SANH"
        i_bc = next((i for i, d in enumerate(dau[:12]) if bo_dau(d).strip().upper() == "BAO CAO"), None)
        if i_bc is not None:
            sau = khoa(" ".join(dau[i_bc + 1:i_bc + 5]))
            if sau.startswith("ra soat") or " ra soat" in sau[:40]:
                return "BC_RA_SOAT"
            if re.search(r"tong ket|danh gia tac dong|danh gia chinh sach", sau):
                return "BC_TONG_KET"
        if re.search(r"TONG HOP.{0,80}(TIEP THU|GIAI TRINH)", tieu, re.S):
            return "TONG_HOP_Y_KIEN"
        if "QUYET DINH" in tieu and re.search(r"thanh lap (ban|to) soan thao", noi):
            return "QD_SOAN_THAO"
    if vv:
        v = khoa(vv.group(1))
        if "tham dinh" in v and "hop" not in v[:10]:
            return "CV_DE_NGHI_TD"
        if "ket qua lay y kien" in v or ("ket qua" in v and "dang tai" in v):
            return "KQ_DANG_TAI"
        if re.search(r"tham gia y kien|lay y kien|xin y kien|gop y", v) and "dang tai" not in v:
            return "CV_LAY_Y_KIEN"
        return "CV_KHAC"
    tieu_de = any(re.fullmatch(r"(LUAT|BO LUAT|NGHI DINH|THONG TU|THONG TU LIEN TICH|QUYET DINH|NGHI QUYET|PHAP LENH)",
                               bo_dau(d).strip().upper()) for d in dau)
    co_dieu1 = any(re.match(r"Điều\s+1\.", d) for d in dong[:600])
    if tieu_de and co_dieu1 and ("du thao" in noi or re.search(r"du ?thao|duthao", f)):
        return "DU_THAO"
    if tieu_de and co_dieu1 and re.search(r"so:\s*/|so:\s*$|/20\d\d/tt-|/20\d\d/nd-", noi) and "ngay  " in dau_txt:
        return "DU_THAO"
    if tieu_de or co_dieu1:
        return "VB_CAN_CU" if not re.search(r"du ?thao", f) else "DU_THAO"
    return "KHAC"


# ------------------------------------------------------------------ phân tích dự thảo

def la_ma(r: str) -> int:
    gt = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    s = 0
    for i, c in enumerate(r):
        v = gt.get(c, 0)
        s += -v if i + 1 < len(r) and gt.get(r[i + 1], 0) > v else v
    return s


TEN_LOAI_VB = ("THÔNG TƯ", "NGHỊ ĐỊNH", "QUYẾT ĐỊNH", "LUẬT", "NGHỊ QUYẾT", "THÔNG TƯ LIÊN TỊCH")


def ten_du_thao(dong: list[str]):
    for i, d in enumerate(dong[:40]):
        if d.strip().upper() in TEN_LOAI_VB:
            ten = []
            for x in dong[i + 1:i + 6]:
                if x.startswith("Căn cứ") or x.startswith("Chương") or x.startswith("Điều"):
                    break
                ten.append(x)
            return d.strip().title().replace("Tư", "tư") if False else d.strip(), gon(" ".join(ten))
    return "", ""


def phan_tich_du_thao(dong: list[str], ten_file: str):
    loai, ten = ten_du_thao(dong)
    loai_vb = {"THÔNG TƯ": "Thông tư", "NGHỊ ĐỊNH": "Nghị định", "QUYẾT ĐỊNH": "Quyết định", "LUẬT": "Luật",
               "NGHỊ QUYẾT": "Nghị quyết", "THÔNG TƯ LIÊN TỊCH": "Thông tư liên tịch"}.get(loai.upper(), "")
    can_cu = [d for d in dong[:80] if d.startswith("Căn cứ")]
    de_nghi = next((d for d in dong[:90] if d.startswith("Theo đề nghị")), "")
    chuong = [d for d in dong if re.fullmatch(r"Chương [IVXLC]+", d)]
    dieu = tach_dieu(dong)
    # đơn vị chủ trì: "Theo đề nghị của Cục trưởng Cục Chuyển đổi số"
    don_vi = ""
    m = re.search(r"Theo đề nghị của (?:Cục trưởng|Vụ trưởng|Tổng Cục trưởng|Chánh Văn phòng|Viện trưởng|Giám đốc)?\s*(.+?);?$", de_nghi)
    if m:
        don_vi = m.group(1).strip().rstrip(";,.")
    phu_luc = sorted({x.upper() for x in re.findall(r"Phụ lục\s+([IVXLC]+)\b", " ".join(dong))}, key=la_ma)
    # dẫn chiếu nội bộ
    sai = []
    tham_chieu = 0
    for i, d in enumerate(dong):
        for mm in re.finditer(r"(?:điểm\s+([a-zđ])\s+)?(?:khoản\s+(\d+)\s+)?Điều\s+(\d+)\s+(Thông tư này|Nghị định này|Quyết định này|Luật này)", d):
            tham_chieu += 1
            diem, k, so = mm.group(1), mm.group(2), int(mm.group(3))
            dd = next((x for x in dieu if x["so"] == so), None)
            loi = None
            if not dd:
                loi = f"không có Điều {so}"
            elif k and k not in dd["khoan"]:
                loi = f"Điều {so} không có khoản {k}"
            elif k and diem and diem not in dd["khoan"].get(k, []):
                loi = f"khoản {k} Điều {so} không có điểm {diem}"
            if loi:
                sai.append({"dong": i + 1, "dan_chieu": mm.group(0), "loi": loi, "ngu_canh": d[:220]})
        # 'khoản 4 Điều này' trong cùng điều
    # chỗ trống chưa điền
    trong = []
    for i, d in enumerate(dong):
        if re.search(r"số\s*[.…_]*\s*/\s*20\d\d/|ngày\s*[.…_]*\s*tháng\s*[.…_]*\s*năm|tháng\s*[.…_]*\s*năm\s+20\d\d|…", d) \
                and not d.startswith("Số:") and "Hà Nội, ngày" not in d and not re.search(r"ngày\s+\d+\s+tháng\s+\d+\s+năm", d):
            trong.append({"dong": i + 1, "noi_dung": d[:220]})
    dieu_cuoi = dieu[-1] if dieu else None
    hl = ""
    for d in dong:
        if re.search(r"có hiệu lực (thi hành )?(kể )?từ ngày", d):
            hl = d[:300]
            break
    # chỉ tính là có điều khoản bãi bỏ khi nêu đích danh văn bản bị bãi bỏ/hết hiệu lực/thay thế
    co_bai_bo = any(re.search(r"(bãi bỏ|hết hiệu lực|thay thế)[^.;]{0,40}(Thông tư|Nghị định|Quyết định|Điều|khoản)\s+(số\s+)?\d",
                              d, re.I) for d in dong[(dieu_cuoi or {}).get("dong", 0):])
    qd_chi_tiet = any("quy định chi tiết" in d for d in dong[:120])
    return {
        "file": ten_file, "loai_van_ban": loai_vb, "ten": ten, "can_cu": can_cu, "theo_de_nghi": de_nghi,
        "don_vi_chu_tri": don_vi, "so_chuong": len(chuong), "so_dieu": len(dieu), "phu_luc": phu_luc,
        "dieu": [{"so": d["so"], "tieu_de": d["tieu_de"], "dong_txt": d["dong"] + 1, "khoan": d["khoan"]} for d in dieu],
        "dan_chieu_noi_bo": tham_chieu, "dan_chieu_sai": sai, "cho_trong": trong[:40], "hieu_luc": hl,
        "co_dieu_khoan_bai_bo": co_bai_bo, "co_cum_quy_dinh_chi_tiet": qd_chi_tiet,
    }


# ------------------------------------------------------------------ đối chiếu chéo

def doi_chieu_ngay(van_ban: dict):
    """Cùng số hiệu nhưng ngày ban hành khác nhau giữa các tài liệu."""
    bang = defaultdict(lambda: defaultdict(set))
    for ten, vb in van_ban.items():
        txt = vb["_txt"]
        for sh, ng, _ in tim_so_hieu(txt):
            if ng:
                bang[chuan_so_hieu(sh)][ng].add(ten)
    out = []
    for sh, m in bang.items():
        if len(m) > 1:
            # cùng ngày khác cách viết đã chuẩn hóa → chỉ báo khi khác ngày thật
            out.append({"so_hieu": sh, "cac_ngay": {k: sorted(v) for k, v in m.items()}})
    return sorted(out, key=lambda x: x["so_hieu"]), {k: sorted(v) for k, v in bang.items()}


RE_CHUOI = re.compile(r"(?:Luật|Nghị định)\s+(?:[^\d;\n|]{0,60}?\s)?(?:số\s+)?(\d{1,4}/\d{4}/(?:QH\d{2}|NĐ-CP))"
                      r"(?:(?!\d{1,4}/\d{4}/)[^;\n|]){0,160}?được sửa đổi, bổ sung (?:một số điều )?bởi([^;\n|.:(]{0,200})")


def doi_chieu_chuoi_sua_doi(van_ban: dict):
    bang = defaultdict(lambda: defaultdict(set))
    for ten, vb in van_ban.items():
        for m in RE_CHUOI.finditer(vb["_txt"].replace(" / ", " | ")):
            goc = chuan_so_hieu(m.group(1))
            cung_loai = "/QH" if "/QH" in m.group(1) else "NĐ-CP"
            sd = tuple(sorted({chuan_so_hieu(s) for s, _, _ in tim_so_hieu(m.group(2)) if cung_loai in s}))
            if sd:
                bang[goc][" + ".join(sd)].add(ten)
    return [{"van_ban": g, "cac_chuoi": {k: sorted(v) for k, v in m.items()}} for g, m in bang.items() if len(m) > 1]


def doi_chieu_ten(van_ban: dict, ten: str, loai_vb: str):
    """Tìm các cách gọi tên dự thảo khác nhau. Neo vào 5 từ cuối của tên chính thức."""
    if not ten:
        return []
    tu = ten.split()
    k_duoi = khoa(" ".join(tu[-8:]))
    bien = defaultdict(set)
    loai_k = khoa(loai_vb or "Thông tư")
    chuan_len = len(khoa(ten))
    for tf, vb in van_ban.items():
        kt = khoa(vb["_txt"].replace("\n", " "))
        for m in re.finditer(re.escape(k_duoi), kt):
            dau = kt.rfind(loai_k, max(0, m.start() - int(chuan_len * 1.3)), m.start())
            if dau < 0:
                continue
            cum = kt[dau + len(loai_k):m.end()].strip()
            cum = re.sub(r"^(so\s+\S+\s+)", "", cum)
            # chỉ giữ cụm có dạng tên văn bản: bắt đầu bằng 'quy dinh'/'ban hanh'/'ve'/'huong dan'
            if not re.match(r"(quy dinh|ban hanh|ve |huong dan|sua doi)", cum) or len(cum) > chuan_len * 1.4:
                continue
            bien[cum].add(tf)
    chuan = khoa(ten)
    out = [{"cach_goi": k, "file": sorted(v), "giong_ten_du_thao": k == chuan} for k, v in bien.items()]
    return sorted(out, key=lambda x: (-len(x["file"]), x["cach_goi"]))


def doi_chieu_bo_cuc(van_ban: dict, dt: dict):
    out = []
    for tf, vb in van_ban.items():
        if vb["loai"] not in ("TO_TRINH", "BANG_SO_SANH", "BC_RA_SOAT", "DANH_GIA_TTHC"):
            continue
        for m in re.finditer(r"(\d{1,2})\s+chương,\s*(\d{1,3})\s+điều(?:\s*(?:và|,)\s*(\d{1,2})\s+phụ lục)?", vb["_txt"]):
            c, d, p = int(m.group(1)), int(m.group(2)), m.group(3)
            ghi = []
            if c != dt["so_chuong"]:
                ghi.append(f"chương: {c} ≠ {dt['so_chuong']}")
            if d != dt["so_dieu"]:
                ghi.append(f"điều: {d} ≠ {dt['so_dieu']}")
            if p and int(p) != len(dt["phu_luc"]):
                ghi.append(f"phụ lục: {p} ≠ {len(dt['phu_luc'])}")
            out.append({"file": tf, "neu": m.group(0), "khop": not ghi, "lech": ghi})
    return out


RE_SO_LIEU_YK = re.compile(
    r"[^.;\n]{0,90}?\b\d{1,4}\s+(?:lượt\s+)?(?:ý kiến|văn bản góp ý|cơ quan|đơn vị)[^.;\n]{0,140}")


def so_lieu_y_kien(van_ban: dict):
    out = []
    for tf, vb in van_ban.items():
        if vb["loai"] not in ("TO_TRINH", "TONG_HOP_Y_KIEN", "CV_KHAC", "KQ_DANG_TAI", "CV_DE_NGHI_TD", "BC_TONG_KET"):
            continue
        for i, d in enumerate(vb["_dong"]):
            if re.search(r"\b\d{1,4}\s+(lượt\s+)?ý kiến|\b\d{1,4}\s+văn bản góp ý|\b\d{1,4}\s+(cơ quan|đơn vị)[^|]{0,60}(góp ý|có ý kiến|ý kiến)", d):
                out.append({"file": tf, "dong": i + 1, "noi_dung": d[:260]})
    return out[:60]


# ------------------------------------------------------------------ trích thông tin

def thong_tin_giay_moi(dong):
    t = " ".join(dong)
    g = {}
    for k, rx in (("thoi_gian", r"Thời gian:\s*(.+?)(?:\.\s|Địa điểm)"), ("dia_diem", r"Địa điểm:\s*(.+?)(?:\.\s|Chủ trì)"),
                  ("chu_tri", r"Chủ trì:\s*(.+?)\.\s"), ("so", r"Số:\s*([^\s]*\s*/GM-[^\s]+)")):
        m = re.search(rx, t)
        if m:
            g[k] = gon(m.group(1))
    i = next((j for j, d in enumerate(dong) if "DANH SÁCH GỬI GIẤY MỜI" in d.upper()), None)
    if i is not None:
        g["thanh_phan"] = [d for d in dong[i + 1:i + 60] if not d.startswith("(") and not d.startswith("===")][:45]
    return g


def thong_tin_van_ban(dong):
    """Số, ngày (nếu đã cấp số), V/v, kính gửi của văn bản hành chính."""
    t = " \n ".join(dong[:40])
    g = {}
    m = re.search(r"Số:\s*([0-9]*\s*/[A-ZĐa-zđ\-]+)", t)
    if m:
        g["so"] = gon(m.group(1))
    m = re.search(r"V/v\s*(.+?)(?:CỘNG HÒA|Kính gửi|Hà Nội)", t.replace("\n", " "), re.S)
    if m:
        g["v_v"] = gon(m.group(1))[:300]
    m = re.search(r"Kính (?:gửi|trình):\s*(.+?)(?:\n|$)", t)
    if m:
        g["kinh_gui"] = gon(m.group(1))
    # số/ngày do hệ thống ký số in ở cuối trang 1 (ví dụ: 12127 / 22 / 10)
    so_ky = [d for d in dong[:120] if re.fullmatch(r"\d{1,5}", d)]
    if len(so_ky) >= 3 and "/ " not in g.get("so", "x") and re.match(r"\s*/", g.get("so", "")):
        g["so_cap_khi_ky"] = so_ky[:3]
    return g


# ------------------------------------------------------------------ chính

def chay(ho_so: Path, them: list[Path], ra: Path, du_thao_chon: str | None, loai_chon: str | None):
    if not ho_so.is_dir():
        raise LoiSkill(f"Không thấy thư mục hồ sơ: {ho_so}")
    tg = ra / "_trung-gian"
    (tg / "van-ban").mkdir(parents=True, exist_ok=True)

    files = []
    for goc in [ho_so] + them:
        if goc.is_file():
            files.append((goc, goc.parent, goc in them))
            continue
        for p in sorted(goc.rglob("*")):
            if p.is_file() and p.suffix.lower() in DOC_EXT and not any(x in BO_QUA_THU_MUC for x in p.relative_to(goc).parts) \
                    and not p.name.startswith("~$"):
                files.append((p, goc, goc != ho_so))

    van_ban, loi_doc, theo_hash = {}, [], defaultdict(list)
    for idx, (p, goc, la_thu_vien) in enumerate(files, 1):
        rel = str(p.relative_to(goc)) if not la_thu_vien else f"[thư viện] {p.name}"
        try:
            dong, meta = doc_file(p)
        except Exception as e:  # noqa: BLE001
            loi_doc.append({"file": rel, "loi": str(e)})
            continue
        txt_name = f"{idx:02d}-{re.sub(r'[^A-Za-z0-9._-]+', '_', bo_dau(p.stem))[:70]}.txt"
        (tg / "van-ban" / txt_name).write_text("\n".join(f"L{i}: {d}" for i, d in enumerate(dong, 1)), encoding="utf-8")
        h = sha1(p)
        theo_hash[h].append(rel)
        loai = "VB_CAN_CU" if la_thu_vien else phan_loai(p.name, dong)
        if la_thu_vien and phan_loai(p.name, dong) in ("BCTD_MAU", "QUY_TAC"):
            loai = phan_loai(p.name, dong)
        van_ban[rel] = {"loai": loai, "txt": txt_name, "duong_dan": str(p), "kich_thuoc": p.stat().st_size,
                        "sua_luc": p.stat().st_mtime, "so_dong": len(dong), "meta": meta, "thu_vien": la_thu_vien,
                        "hash": h, "_dong": dong, "_txt": "\n".join(dong)}

    if not van_ban:
        raise LoiSkill("Thư mục hồ sơ không có file đọc được (.docx, .pdf, .xlsx).")

    # file trùng nội dung (giống hệt từng byte)
    trung = [v for v in theo_hash.values() if len(v) > 1]
    trung_set = {x for g in trung for x in g[1:]}

    # dự thảo chính
    ung_vien = [k for k, v in van_ban.items() if v["loai"] == "DU_THAO"]
    if du_thao_chon:
        chon = next((k for k in van_ban if Path(van_ban[k]["duong_dan"]).resolve() == Path(du_thao_chon).resolve()
                     or k.endswith(du_thao_chon)), None)
        if not chon:
            raise LoiSkill(f"--du-thao: không thấy {du_thao_chon} trong hồ sơ")
        van_ban[chon]["loai"] = "DU_THAO"
        ung_vien = [chon] + [k for k in ung_vien if k != chon]
    nhieu_ban = []
    if len(ung_vien) > 1:
        uu_tien = ung_vien[0] if du_thao_chon else None
        ung_vien.sort(key=lambda k: (k != uu_tien, -van_ban[k]["sua_luc"]))
        goc_txt = van_ban[ung_vien[0]]["_dong"]
        for k in ung_vien[1:]:
            if van_ban[k]["hash"] == van_ban[ung_vien[0]]["hash"]:
                continue
            diff = [x for x in difflib.unified_diff(goc_txt, van_ban[k]["_dong"], lineterm="", n=0)
                    if (x.startswith("+") or x.startswith("-")) and not x.startswith(("+++", "---"))]
            nhieu_ban.append({"ban_chon": ung_vien[0], "ban_khac": k, "so_dong_khac": len(diff), "vi_du": [x[:240] for x in diff[:8]]})
    du_thao = phan_tich_du_thao(van_ban[ung_vien[0]]["_dong"], ung_vien[0]) if ung_vien else None
    if du_thao and loai_chon:
        du_thao["loai_van_ban"] = loai_chon

    # thông tin riêng
    tt = {}
    for k, v in van_ban.items():
        if v["loai"] == "GIAY_MOI_HOP":
            tt.setdefault("giay_moi", thong_tin_giay_moi(v["_dong"]) | {"file": k})
        elif v["loai"] in ("CV_DE_NGHI_TD", "TO_TRINH", "CV_LAY_Y_KIEN", "KQ_DANG_TAI"):
            tt.setdefault(v["loai"].lower(), thong_tin_van_ban(v["_dong"]) | {"file": k})
        if v["meta"] and v["meta"].get("trang_khong_co_chu"):
            v["can_ocr"] = f'{v["meta"]["trang_khong_co_chu"]}/{v["meta"]["so_trang"]} trang không có lớp chữ'

    # đối chiếu chéo (bỏ bản trùng để khỏi đếm hai lần)
    vb_dc = {k: v for k, v in van_ban.items() if k not in trung_set}
    lech_ngay, bang_ngay = doi_chieu_ngay(vb_dc)
    chuoi = doi_chieu_chuoi_sua_doi(vb_dc)
    ten_goi = doi_chieu_ten(vb_dc, du_thao["ten"], du_thao["loai_van_ban"]) if du_thao else []
    bo_cuc = doi_chieu_bo_cuc(vb_dc, du_thao) if du_thao else []
    so_lieu = so_lieu_y_kien(vb_dc)

    # văn bản được dẫn trong căn cứ nhưng không có file trong hồ sơ
    co_file = set()
    for k, v in van_ban.items():
        if v["loai"] in ("VB_CAN_CU",):
            co_file |= {chuan_so_hieu(s) for s, _, _ in tim_so_hieu("\n".join(v["_dong"][:25]))}
    can_cu_thieu = []
    if du_thao:
        for cc in du_thao["can_cu"]:
            for s, _, _ in tim_so_hieu(cc):
                if chuan_so_hieu(s) not in co_file:
                    can_cu_thieu.append(s)
    can_cu_thieu = list(dict.fromkeys(can_cu_thieu))

    # danh mục: có / thiếu
    co = defaultdict(list)
    for k, v in van_ban.items():
        if k not in trung_set:
            co[v["loai"]].append(k)
    thieu = [{"ma": ma, "ten": LOAI[ma], "muc": muc, "neu_thieu": hq} for ma, muc, hq in DANH_MUC if not co.get(ma)]
    if "VB_CAN_CU" in co and can_cu_thieu:
        thieu.append({"ma": "VB_CAN_CU", "ten": "Văn bản căn cứ còn thiếu: " + ", ".join(can_cu_thieu[:12]),
                      "muc": "Rất nên có", "neu_thieu": dict((m, h) for m, _, h in DANH_MUC)["VB_CAN_CU"]})

    kq = {
        "ngay_kiem_ke": date.today().isoformat(), "thu_muc_ho_so": str(ho_so), "thu_muc_ket_qua": str(ra),
        "du_thao": du_thao, "ung_vien_du_thao": ung_vien, "chon_tay": bool(du_thao_chon), "nhieu_ban_du_thao": nhieu_ban,
        "van_ban": {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")} for k, v in van_ban.items()},
        "file_trung": trung, "loi_doc": loi_doc, "thong_tin": tt, "co": dict(co), "thieu": thieu,
        "doi_chieu": {"lech_ngay": lech_ngay, "chuoi_sua_doi": chuoi, "ten_goi": ten_goi, "bo_cuc": bo_cuc,
                      "so_lieu_y_kien": so_lieu, "can_cu_khong_co_file": can_cu_thieu},
        "bang_ngay": bang_ngay,
    }
    write_json(tg / "kiem-ke.json", kq)
    (ra / "kiem-ke-ho-so.md").write_text(bao_cao_md(kq), encoding="utf-8")
    return kq


def bao_cao_md(k: dict) -> str:
    L = []
    dt = k["du_thao"]
    L.append("# Kiểm kê hồ sơ thẩm định\n")
    L.append(f"- Thư mục hồ sơ: `{k['thu_muc_ho_so']}`  \n- Ngày kiểm kê: {k['ngay_kiem_ke']}\n")
    if dt:
        L.append("## A. Dự thảo\n")
        L.append(f"- **File dự thảo dùng để thẩm định:** `{dt['file']}`")
        L.append(f"- Loại văn bản: {dt['loai_van_ban'] or '[chưa nhận ra]'} — Tên: *{dt['ten']}*")
        L.append(f"- Bố cục: {dt['so_chuong']} chương, {dt['so_dieu']} điều; phụ lục được nhắc: {', '.join(dt['phu_luc']) or 'không'}")
        L.append(f"- Đơn vị chủ trì (theo dòng \"Theo đề nghị\"): {dt['don_vi_chu_tri'] or '[chưa nhận ra]'}")
        L.append(f"- Hiệu lực: {dt['hieu_luc'] or '[không thấy điều khoản hiệu lực]'}")
        L.append(f"- Có điều khoản bãi bỏ/thay thế ở điều cuối: {'có' if dt['co_dieu_khoan_bai_bo'] else '**không thấy**'}")
        L.append(f"- Căn cứ ban hành: {len(dt['can_cu'])} dòng\n")
        for c in dt["can_cu"]:
            L.append(f"  - {c}")
        L.append("")
    else:
        L.append("## A. Dự thảo\n\n**Không tìm thấy dự thảo văn bản → không thẩm định được.**\n")

    L.append("## B. Thành phần hồ sơ\n\n### Đã có\n\n| Thành phần | File |\n|---|---|")
    for ma in LOAI:
        for f in k["co"].get(ma, []):
            ghi = f" ⚠ {k['van_ban'][f]['can_ocr']}" if k["van_ban"][f].get("can_ocr") else ""
            L.append(f"| {LOAI[ma]} | `{f}`{ghi} |")
    L.append("\n### Còn thiếu\n\n| Mức | Thành phần | Nếu thiếu thì báo cáo thẩm định chưa làm được gì |\n|---|---|---|")
    for t in k["thieu"]:
        L.append(f"| {t['muc']} | {t['ten']} | {t['neu_thieu']} |")

    L.append("\n## C. Vấn đề về file\n")
    if k["file_trung"]:
        L.append("**File trùng nội dung (giống hệt) – chỉ tính một lần:**")
        for g in k["file_trung"]:
            L.append(f"- " + " = ".join(f"`{x}`" for x in g))
    if k["nhieu_ban_du_thao"]:
        L.append("\n**⚠ Có nhiều bản dự thảo KHÁC NỘI DUNG – cần hỏi người dùng bản nào là bản gửi thẩm định:**")
        for n in k["nhieu_ban_du_thao"]:
            L.append(f"- Đang dùng `{n['ban_chon']}` ({'theo --du-thao' if k.get("chon_tay") else 'sửa gần nhất'}); khác `{n['ban_khac']}` ở {n['so_dong_khac']} dòng, ví dụ:")
            for x in n["vi_du"][:4]:
                L.append(f"  - `{x}`")
    for f, v in k["van_ban"].items():
        if v.get("can_ocr"):
            L.append(f"- `{f}`: {v['can_ocr']} (bản scan/ảnh) → cần nhận dạng chữ hoặc xin bản Word.")
    for e in k["loi_doc"]:
        L.append(f"- Không đọc được `{e['file']}`: {e['loi']}")
    for f in k["co"].get("KHAC", []):
        L.append(f"- Chưa xác định loại: `{f}` (Claude mở xem và tự phân loại).")

    dc = k["doi_chieu"]
    L.append("\n## D. Đối chiếu chéo tự động (Claude phải xác minh trước khi đưa vào báo cáo)\n")
    if dt and dt["dan_chieu_sai"]:
        L.append("**Dẫn chiếu nội bộ trỏ tới điều/khoản không có trong dự thảo:**")
        for x in dt["dan_chieu_sai"]:
            L.append(f"- dòng {x['dong']}: \"{x['dan_chieu']}\" – {x['loi']}")
    if dc["lech_ngay"]:
        L.append("\n**Cùng số hiệu nhưng ngày ban hành khác nhau giữa các tài liệu:**")
        for x in dc["lech_ngay"]:
            L.append(f"- {x['so_hieu']}: " + "; ".join(f"{ng} ({', '.join(f[:45] for f in fs)})" for ng, fs in x["cac_ngay"].items()))
    if dc["chuoi_sua_doi"]:
        L.append("\n**Cùng văn bản nhưng ghi chuỗi \"sửa đổi, bổ sung bởi\" khác nhau:**")
        for x in dc["chuoi_sua_doi"]:
            L.append(f"- {x['van_ban']}: " + "; ".join(f"[{c}] ({', '.join(f[:40] for f in fs)})" for c, fs in x["cac_chuoi"].items()))
    khac_ten = [x for x in dc["ten_goi"] if not x["giong_ten_du_thao"]]
    if khac_ten:
        L.append("\n**Tên dự thảo được gọi khác với tiêu đề dự thảo:**")
        for x in khac_ten[:10]:
            L.append(f"- \"{x['cach_goi'][:200]}\" – {', '.join(f[:45] for f in x['file'])}")
    lech_bc = [x for x in dc["bo_cuc"] if not x["khop"]]
    if lech_bc:
        L.append("\n**Bố cục nêu trong tài liệu khác với dự thảo:**")
        for x in lech_bc:
            L.append(f"- `{x['file']}` ghi \"{x['neu']}\": {'; '.join(x['lech'])}")
    if dc["so_lieu_y_kien"]:
        L.append("\n**Các con số về lấy ý kiến (so sánh xem có khớp nhau không):**")
        for x in dc["so_lieu_y_kien"]:
            L.append(f"- `{x['file'][:50]}` L{x['dong']}: {x['noi_dung']}")
    if dt and dt["cho_trong"]:
        L.append("\n**Chỗ trống chưa điền trong dự thảo:**")
        for x in dt["cho_trong"][:12]:
            L.append(f"- dòng {x['dong']}: {x['noi_dung']}")
    if dc["can_cu_khong_co_file"]:
        L.append("\n**Văn bản trong phần căn cứ chưa có file trong hồ sơ/thư viện** (đối chiếu chỉ dựa hiểu biết chung): "
                 + ", ".join(dc["can_cu_khong_co_file"]))

    tt = k["thong_tin"]
    L.append("\n## E. Thông tin trích từ hồ sơ\n")
    if "giay_moi" in tt:
        g = tt["giay_moi"]
        L.append(f"- Giấy mời họp thẩm định: {g.get('so', '')}; thời gian: {g.get('thoi_gian', '?')}; chủ trì: {g.get('chu_tri', '?')}; "
                 f"{len(g.get('thanh_phan', []))} dòng thành phần.")
    for ma in ("cv_de_nghi_td", "to_trinh", "cv_lay_y_kien", "kq_dang_tai"):
        if ma in tt:
            L.append(f"- {LOAI[ma.upper()]}: " + "; ".join(f"{a}: {b}" for a, b in tt[ma].items() if a != "file"))
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ho_so")
    ap.add_argument("--them", nargs="*", default=[], help="thư viện chung / văn bản căn cứ")
    ap.add_argument("--du-thao", default=None, help="chỉ định file dự thảo khi có nhiều bản")
    ap.add_argument("--loai", default=None, help='loại văn bản nếu script nhận sai, ví dụ "Thông tư"')
    ap.add_argument("--ra", default=None)
    a = ap.parse_args(argv)
    ho_so = Path(a.ho_so)
    ra = Path(a.ra) if a.ra else ho_so / "ket-qua"
    try:
        kq = chay(ho_so, [Path(x) for x in a.them], ra, a.du_thao, a.loai)
    except LoiSkill as e:
        print(f"LỖI: {e}")
        return 2
    dt = kq["du_thao"]
    print(f"Đã đọc {len(kq['van_ban'])} file; trùng {sum(len(g) - 1 for g in kq['file_trung'])}; "
          f"thiếu {len(kq['thieu'])} thành phần.")
    if dt:
        print(f"Dự thảo: {dt['file']} – {dt['loai_van_ban']} {dt['so_chuong']} chương, {dt['so_dieu']} điều; "
              f"dẫn chiếu nội bộ sai: {len(dt['dan_chieu_sai'])}")
    if kq["nhieu_ban_du_thao"]:
        print("CẢNH BÁO: có nhiều bản dự thảo khác nội dung – xem mục C của kiem-ke-ho-so.md")
    print(f"Báo cáo: {ra / 'kiem-ke-ho-so.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
