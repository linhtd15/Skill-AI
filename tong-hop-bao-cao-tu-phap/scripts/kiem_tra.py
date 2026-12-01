"""Bước 3: kiểm tra tự động + kiểm tra dữ liệu Claude ghi trong tong-hop.json.

Ghi <lam_viec>/_trung-gian/kiem-tra.json. Trả về số lỗi CHẶN (trích dẫn bịa, sai cấu trúc).
Các phép cộng, so ngày, so số hiệu đều do script tính, không do Claude tính nhẩm.
"""
from __future__ import annotations

import re
from pathlib import Path

from common import (CHI_TIEU_MAP, MUC_KEYS, TRANG_THAI_MUC, fmt_ngay, fmt_so, gon, nap_tong_hop, nfc,
                    parse_ngay, read_json, thu_muc_trung_gian, to_number, write_json)


# ---------------------------------------------------------------- văn bản nguồn

class KhoVanBan:
    """Văn bản đã trích, chia khối theo trang/đoạn/dòng để dẫn nguồn."""

    def __init__(self, lam_viec: Path, kk: dict):
        self.tg = thu_muc_trung_gian(lam_viec)
        self.txt: dict[str, Path] = {}
        self.vai_tro: dict[str, str] = {}
        for hs in kk["ho_so"]:
            for f in hs["files"]:
                if f.get("van_ban_txt"):
                    self.txt[f["file"]] = self.tg / f["van_ban_txt"]
                    self.vai_tro[f["file"]] = f.get("vai_tro", "")
        tk = self.tg / "tham-khao"
        if tk.exists():
            for p in sorted(tk.glob("*.txt")):
                key = "tham-khao/" + p.name[:-4]
                self.txt[key] = p
                self.vai_tro[key] = "tham_khao"
        self._cache: dict[str, list[tuple[str, str]]] = {}

    def khoi(self, file: str) -> list[tuple[str, str]]:
        if file in self._cache:
            return self._cache[file]
        p = self.txt.get(file)
        if not p or not p.exists():
            self._cache[file] = []
            return []
        t = p.read_text(encoding="utf-8")
        out = []
        if "=== TRANG " in t:
            for m in re.finditer(r"=== TRANG (\d+) ===\n(.*?)(?=\n=== TRANG |\Z)", t, re.S):
                out.append((f"trang {m[1]}", m[2]))
        elif "=== SHEET " in t:
            sheet = ""
            for ln in t.splitlines():
                ms = re.match(r"=== SHEET (.*) ===", ln)
                if ms:
                    sheet = ms[1]
                    continue
                md = re.match(r"\[dòng (\d+)\] (.*)", ln)
                if md:
                    out.append((f"sheet {sheet}, dòng {md[1]}", md[2]))
        else:
            for ln in t.splitlines():
                md = re.match(r"\[¶(\d+)\] (.*)", ln)
                if md:
                    out.append((f"đoạn {md[1]}", md[2]))
                else:
                    mc = re.match(r"\[Chú thích (\d+)\] (.*)", ln)
                    if mc:
                        out.append((f"chú thích {mc[1]}", mc[2]))
        self._cache[file] = out
        return out

    def tim(self, file: str, trich: str, vi_tri: str | None = None):
        """Trả về (tìm_thấy, vị_trí_thực). Khớp sau khi gộp khoảng trắng (văn bản PDF xuống dòng tùy ý)."""
        q = gon(trich)
        if not q:
            return False, None
        blocks = self.khoi(file)
        if vi_tri:
            for vt, txt in blocks:
                if gon(vt) == gon(vi_tri) and q in gon(txt):
                    return True, vt
        for vt, txt in blocks:
            if q in gon(txt):
                return True, vt
        # trích dẫn vắt qua hai trang/khối liền nhau
        for (vt1, t1), (_, t2) in zip(blocks, blocks[1:]):
            if q in gon(t1 + " " + t2):
                return True, vt1
        return False, None


# ---------------------------------------------------------------- tiện ích

class DS:
    def __init__(self):
        self.items: list[dict] = []

    def them(self, muc_do, loai, van_de, don_vi="", muc="", ghi="", doi_chieu="", nguon=None, de_xuat="",
             phat_hien="Tự động", chan=False):
        self.items.append({
            "muc_do": muc_do, "loai": loai, "don_vi": don_vi, "muc": muc, "van_de": van_de,
            "gia_tri_ghi": "" if ghi is None else str(ghi), "gia_tri_doi_chieu": "" if doi_chieu is None else str(doi_chieu),
            "nguon": nguon or [], "de_xuat": de_xuat, "phat_hien": phat_hien, "chan": chan,
        })


def _ten_dv(hs):
    dv = hs.get("don_vi") or {}
    return dv.get("ma") or dv.get("ten") or hs["thu_muc"]


# ---------------------------------------------------------------- 1. hồ sơ

def kiem_tra_ho_so(kk, ds: DS):
    for hs in kk["ho_so"]:
        dv = _ten_dv(hs)
        if (hs.get("don_vi") or {}).get("chua_khai_bao"):
            ds.them("trung_binh", "ho_so", f"Thư mục '{hs['thu_muc']}' chưa khớp đơn vị nào trong cau-hinh.xlsx",
                    dv, de_xuat="Thêm đơn vị (hoặc từ khóa nhận diện) vào sheet DonVi của cau-hinh.xlsx")
        if not hs.get("file_chinh"):
            ds.them("cao", "ho_so", "Không có văn bản báo cáo chính (chỉ có biểu hoặc file trống)", dv)
            continue
        fc = next(f for f in hs["files"] if f["file"] == hs["file_chinh"])
        if not fc.get("ky_so"):
            ds.them("thap", "ho_so", "Văn bản chính chưa phải bản ký số/bản chính thức", dv,
                    nguon=[{"file": fc["file"]}], de_xuat="Đề nghị đơn vị gửi bản ký số")
        if fc.get("canh_bao"):
            ds.them("trung_binh", "ho_so", fc["canh_bao"], dv, nguon=[{"file": fc["file"]}],
                    de_xuat="Đọc trực tiếp các trang này; số liệu trên trang scan không được tự động kiểm tra")
        if not hs.get("so") or "không đọc được" in str(hs.get("so")):
            ds.them("thap", "ho_so", "Không đọc được số văn bản ở phần đầu", dv, nguon=[{"file": fc["file"], "vi_tri": "trang 1"}])
        nhap = [f for f in hs["files"] if f.get("vai_tro") == "nhap"]
        for f in nhap:
            ds.them("thap", "ho_so", f"Có thêm phiên bản khác của báo cáo ({f.get('ly_do')}); chỉ dùng bản chính",
                    dv, nguon=[{"file": f["file"]}], de_xuat="Không cần xử lý nếu bản ký số là bản cuối")
        for f in hs["files"]:
            if f.get("vai_tro") == "bo_qua" and "trống" in f.get("ly_do", ""):
                ds.them("trung_binh", "ho_so", "File trống (0 byte)", dv, nguon=[{"file": f["file"]}],
                        de_xuat="Đề nghị đơn vị gửi lại file")


# ---------------------------------------------------------------- 2. biểu thống kê

def _g(gt, *cols):
    vals = [gt.get(str(c), gt.get(c)) for c in cols]
    return [to_number(v) or 0 for v in vals], any(v is not None for v in vals)


def kiem_tra_mot_bieu(ma, gt, dv, nguon, ds: DS, nhan_dong=""):
    gt = {str(k): v for k, v in gt.items()}
    ten = f"Biểu {ma}" + (f" – dòng '{nhan_dong}'" if nhan_dong else "")
    if ma == "18d":
        tong = to_number(gt.get("4"))
        nhom = {"Chuyên trách + Kiêm nhiệm (5)+(6)": ("5", "6"),
                "Đại học + Sau đại học + Chuyên môn khác (7)+(8)+(9)": ("7", "8", "9"),
                "Dưới 5 năm + Từ 5 năm (10)+(11)": ("10", "11")}
        sums = {}
        for nm, cols in nhom.items():
            vals, co = _g(gt, *cols)
            if co:
                sums[nm] = sum(vals)
        if tong is None and sums:
            ds.them("cao", "thieu", f"{ten}: cột Tổng số (4) để trống trong khi các cột chi tiết có số", dv, "to_chuc_phap_che",
                    "trống", "; ".join(f"{k} = {fmt_so(v)}" for k, v in sums.items()), nguon,
                    "Đề nghị đơn vị điền Tổng số và kiểm tra lại các cột chi tiết")
        ref = tong if tong is not None else (next(iter(sums.values())) if sums else None)
        for nm, s in sums.items():
            if ref is not None and s != ref:
                ds.them("cao", "sai_so_hoc", f"{ten}: {nm} không bằng {'Tổng số (4)' if tong is not None else 'nhóm cột khác'}",
                        dv, "to_chuc_phap_che", fmt_so(s), fmt_so(ref), nguon, "Đối chiếu với đơn vị để sửa biểu")
    elif ma == "12d":
        linh_vuc = ["2", "7"] + [str(i) for i in range(12, 21)]
        tong = to_number(gt.get("1"))
        vals, co = _g(gt, *linh_vuc)
        if co and tong is not None and sum(vals) != tong:
            ds.them("cao", "sai_so_hoc", f"{ten}: Tổng số (1) khác tổng các lĩnh vực", dv, "giam_dinh",
                    fmt_so(tong), fmt_so(sum(vals)), nguon)
    elif ma == "04d":
        tong = to_number(gt.get("16"))
        vals, co = _g(gt, "17", "18", "19")
        if co and tong is not None and sum(vals) != tong:
            ds.them("trung_binh", "sai_so_hoc", f"{ten}: Tổng kinh phí (16) khác (17)+(18)+(19)", dv, "pbgdpl",
                    fmt_so(tong), fmt_so(sum(vals)), nguon)
        for a, b, nm in (("3", "5", "số cuộc"), ("4", "6", "lượt người")):
            va, vb = to_number(gt.get(a)), to_number(gt.get(b))
            if va is not None and vb is not None and vb > va:
                ds.them("trung_binh", "sai_so_hoc", f"{ten}: {nm} trực tuyến ({b}) lớn hơn tổng ({a})", dv, "pbgdpl",
                        fmt_so(vb), fmt_so(va), nguon)


def kiem_tra_bieu(kk, th, ds: DS):
    for hs in kk["ho_so"]:
        dv = _ten_dv(hs)
        for f in hs["files"]:
            for b in f.get("bieu") or []:
                if b.get("loi"):
                    ds.them("trung_binh", "ho_so", f"Không đọc được biểu {b['ma']} (sheet {b['sheet']}): {b['loi']}", dv,
                            nguon=[{"file": f["file"]}], de_xuat="Claude đọc biểu và nhập tay vào tong-hop.json (nhap_tay_bieu)")
                    continue
                if b.get("trong"):
                    continue
                dong = [d for d in b["dong"] if d["gia_tri"]]
                for d in dong:
                    nguon = [{"file": f["file"], "vi_tri": f"sheet {b['sheet']}, dòng {d['dong_excel']}",
                              "trich": " | ".join(f"({k}) {v}" for k, v in d["gia_tri"].items())}]
                    kiem_tra_mot_bieu(b["ma"], d["gia_tri"], dv, nguon, ds, d["nhan"][:40])
                if b["ma"] == "12d" and dong:
                    tong_dong = next((d for d in dong if d["nhan"].lower().startswith("tổng")), None)
                    con = [d for d in dong if d is not tong_dong]
                    if tong_dong and con:
                        s = sum(to_number(d["gia_tri"].get("1", d["gia_tri"].get(1))) or 0 for d in con)
                        t = to_number(tong_dong["gia_tri"].get("1", tong_dong["gia_tri"].get(1)))
                        if t is not None and s != t:
                            ds.them("cao", "sai_so_hoc", "Biểu 12d: dòng Tổng số khác tổng các dòng theo người trưng cầu", dv,
                                    "giam_dinh", fmt_so(t), fmt_so(s), [{"file": f["file"], "vi_tri": f"sheet {b['sheet']}"}])
                    if tong_dong:
                        lv = [k for k in tong_dong["gia_tri"] if str(k) != "1"]
                        if not lv and any(len(d["gia_tri"]) > 1 for d in con):
                            ds.them("thap", "thieu", "Biểu 12d: dòng Tổng số chưa chia theo lĩnh vực (chỉ ghi ở các dòng chi tiết)", dv,
                                    "giam_dinh", nguon=[{"file": f["file"], "vi_tri": f"sheet {b['sheet']}, dòng {tong_dong['dong_excel']}"}])
    for dv in (th or {}).get("don_vi", []):
        for b in dv.get("nhap_tay_bieu", []) or []:
            kiem_tra_mot_bieu(b.get("ma"), b.get("gia_tri", {}), dv.get("ma"), b.get("nguon", []), ds)


# ---------------------------------------------------------------- 3. số hiệu, ngày văn bản

LOAI_VB = r"(Bộ luật|Luật|Nghị định|Nghị quyết|Quyết định|Thông tư liên tịch|Thông tư|Chỉ thị|Pháp lệnh)"
RE_VB_NGAY = re.compile(
    LOAI_VB + r"\s+(?:quy định\s+)?(?:số\s*[:.]?\s*)?(\d+(?:\.\d+)?)\s*/\s*(?:(\d{4})\s*/\s*)?"
    r"([A-ZĐ][A-ZĐa-zđ0-9]*(?:\s?-\s?[A-ZĐa-zđ0-9]+)*)"
    r"\s*,?\s*ngày\s+(\d{1,2}\s*(?:/|tháng)\s*\d{1,2}\s*(?:/|năm)\s*\d{4})")
RE_THIEU_NAM = re.compile(r"(Nghị định|Thông tư)\s+(?:số\s*)?(\d+)\s*/\s*(NĐ-CP|TT-[A-ZĐ]+)\b")
RE_DINH_DANG = re.compile(r"\b(\d{1,4}/\d{4})(NĐ|TT|QĐ|NQ)-")


def _chuan_so(so: str) -> str:
    return re.sub(r"\s+", "", so).upper().replace("Đ", "Đ")


def kiem_tra_so_hieu(kho: KhoVanBan, kk, ds: DS):
    dv_cua_file = {}
    for hs in kk["ho_so"]:
        for f in hs["files"]:
            dv_cua_file[f["file"]] = _ten_dv(hs)
    gap: dict[str, dict[str, list]] = {}
    for file, vai in kho.vai_tro.items():
        if vai not in ("chinh", "bieu", "tham_khao"):
            continue
        for vt, txt in kho.khoi(file):
            t = re.sub(r"\s+", " ", nfc(txt))
            for m in RE_VB_NGAY.finditer(t):
                d = parse_ngay(m[5])
                if not d:
                    continue
                ky_hieu = _chuan_so(m[4])
                if not m[3] and not re.match(r"(NĐ-CP|TT-)", ky_hieu):
                    continue  # văn bản cá biệt (QĐ-TTg, NQ-CP...) không có năm trong số: bỏ qua
                nam = int(m[3]) if m[3] else d.year
                so = f"{m[2]}/{nam}/{ky_hieu}"
                nguon1 = {"file": file, "vi_tri": vt, "trich": m[0][:160]}
                gap.setdefault(so, {}).setdefault(fmt_ngay(d), []).append(nguon1)
                if m[3] and d.year != nam and not ky_hieu.startswith("QH"):
                    ds.them("thap" if vai == "tham_khao" else "cao", "dinh_dang", f"Văn bản số {so}: năm trong số hiệu ({nam}) khác năm ban hành ({d.year})",
                            dv_cua_file.get(file, ""), "xay_dung", fmt_ngay(d), f"năm {nam}", [nguon1],
                            "Kiểm tra lại số hiệu hoặc ngày ban hành")
            if vai == "tham_khao":
                continue
            for m in RE_THIEU_NAM.finditer(t):
                ds.them("trung_binh", "dinh_dang", f"Số hiệu {m[1]} thiếu năm ban hành: '{m[2]}/{m[3]}'",
                        dv_cua_file.get(file, ""), ghi=f"{m[2]}/{m[3]}",
                        nguon=[{"file": file, "vi_tri": vt, "trich": m[0]}],
                        de_xuat="Ghi đủ số/năm/ký hiệu (ví dụ 246/2026/NĐ-CP) khi đưa vào báo cáo Bộ")
            for m in RE_DINH_DANG.finditer(t):
                ds.them("thap", "dinh_dang", f"Số hiệu thiếu dấu '/': '{m[0]}'", dv_cua_file.get(file, ""),
                        nguon=[{"file": file, "vi_tri": vt, "trich": m[0]}])
    for so, theo_ngay in gap.items():
        if len(theo_ngay) < 2:
            continue
        nguon, mo_ta = [], []
        for ngay, ls in theo_ngay.items():
            nguon += ls[:2]
            noi = sorted({dv_cua_file.get(x["file"], x["file"].split("/")[-1]) for x in ls})
            mo_ta.append(f"{ngay} ({', '.join(noi)})")
        don_vi = ", ".join(sorted({dv_cua_file.get(x["file"], "") for ls in theo_ngay.values() for x in ls} - {""}))
        chi_tham_khao = all(kho.vai_tro.get(x["file"]) == "tham_khao" for ls in theo_ngay.values() for x in ls)
        ds.them("thap" if chi_tham_khao else "cao", "khong_khop",
                f"Văn bản số {so} được ghi với {len(theo_ngay)} ngày ban hành khác nhau"
                + (" (chỉ trong tài liệu tham khảo)" if chi_tham_khao else ""),
                don_vi, "xay_dung", " / ".join(mo_ta[:1]), " / ".join(mo_ta[1:]), nguon,
                "Tra Công báo/CSDL quốc gia về pháp luật để xác định ngày đúng")
    return gap


# ---------------------------------------------------------------- 4. dữ liệu Claude (tong-hop.json)

def _duyet_nguon(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "nguon" and isinstance(v, list):
                for i, n in enumerate(v):
                    yield f"{path}.nguon[{i}]", n
            else:
                yield from _duyet_nguon(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _duyet_nguon(v, f"{path}[{i}]")


def kiem_tra_tong_hop(th, kho: KhoVanBan, kk, cau_hinh, ds: DS):
    # 4a. cấu trúc
    if not isinstance(th.get("don_vi"), list):
        ds.them("cao", "ho_so", "tong-hop.json thiếu danh sách 'don_vi'", chan=True)
        return
    ma_ho_so = {(h.get("don_vi") or {}).get("ma") for h in kk["ho_so"]}
    for dv in th["don_vi"]:
        ma = dv.get("ma")
        if not ma:
            ds.them("cao", "ho_so", "Một đơn vị trong tong-hop.json thiếu 'ma'", chan=True)
        elif ma not in ma_ho_so:
            ds.them("trung_binh", "ho_so", f"Mã đơn vị '{ma}' không khớp hồ sơ nào trong kiem-ke.json", ma)
        for k, m in (dv.get("muc") or {}).items():
            if k not in MUC_KEYS:
                ds.them("cao", "ho_so", f"Mục lạ '{k}' (dùng một trong: {', '.join(MUC_KEYS)})", ma, chan=True)
            elif (m or {}).get("trang_thai") not in TRANG_THAI_MUC:
                ds.them("cao", "ho_so", f"Mục '{k}': trang_thai phải là {sorted(TRANG_THAI_MUC)}", ma, k, chan=True)
        for sl in dv.get("so_lieu", []) or []:
            if sl.get("chi_tieu") not in CHI_TIEU_MAP and not sl.get("nhan"):
                ds.them("trung_binh", "ho_so", f"Chỉ tiêu '{sl.get('chi_tieu')}' không có trong danh mục và thiếu 'nhan'", ma)
            if to_number(sl.get("gia_tri")) is None:
                ds.them("cao", "ho_so", f"Chỉ tiêu '{sl.get('chi_tieu')}': gia_tri không phải số", ma, chan=True)
            if not sl.get("nguon"):
                ds.them("cao", "trich_dan", f"Chỉ tiêu '{sl.get('chi_tieu')}' = {sl.get('gia_tri')} không có nguồn", ma, chan=True)

    # 4b. mọi trích dẫn phải có thật trong văn bản nguồn
    for path, n in _duyet_nguon(th):
        f, trich = n.get("file"), n.get("trich")
        if not f:
            ds.them("cao", "trich_dan", f"Nguồn thiếu 'file' tại {path}", chan=True)
            continue
        if f not in kho.txt:
            ds.them("cao", "trich_dan", f"File nguồn không có trong hồ sơ: {f} (tại {path})", chan=True)
            continue
        if not trich:
            continue
        ok, vt = kho.tim(f, trich, n.get("vi_tri"))
        if not ok:
            ds.them("cao", "trich_dan", f"Trích dẫn không tìm thấy nguyên văn trong file nguồn (tại {path})", "",
                    ghi=trich[:200], nguon=[{"file": f, "vi_tri": n.get("vi_tri", "")}],
                    de_xuat="Chép lại đúng nguyên văn một đoạn liên tục (không sửa chính tả, không ghép câu)", chan=True)
        elif n.get("vi_tri") and gon(vt) != gon(n["vi_tri"]):
            n["vi_tri"] = vt  # tự sửa vị trí cho đúng

    # 4c. phép tính do Claude khai báo, script tính lại
    for pt in th.get("phep_tinh", []) or []:
        nguon = pt.get("nguon", [])
        if pt.get("loai") == "ti_le":
            tu, mau, ghi = to_number(pt.get("tu")), to_number(pt.get("mau")), to_number(pt.get("ti_le_ghi"))
            if not mau:
                continue
            tinh = round(tu * 100 / mau, 1)
            if ghi is None or abs(tinh - ghi) > 0.1:
                ds.them("trung_binh", "sai_so_hoc", f"{pt.get('mo_ta', 'Tỉ lệ')}: {fmt_so(tu)}/{fmt_so(mau)}",
                        pt.get("don_vi", ""), pt.get("muc", ""), f"{fmt_so(ghi)}%", f"{fmt_so(tinh)}%", nguon,
                        pt.get("de_xuat", ""), "Claude + script")
            continue
        tp = [to_number(x) or 0 for x in pt.get("thanh_phan", [])]
        ghi = to_number(pt.get("tong_ghi"))
        tinh = sum(tp)
        if ghi is None or abs(tinh - ghi) > 1e-9:
            ds.them(pt.get("muc_do", "cao"), "sai_so_hoc",
                    f"{pt.get('mo_ta', 'Phép cộng')}: {' + '.join(fmt_so(x) for x in tp)} = {fmt_so(tinh)}",
                    pt.get("don_vi", ""), pt.get("muc", ""), fmt_so(ghi), fmt_so(tinh), nguon,
                    pt.get("de_xuat", "Đối chiếu với đơn vị để xác định số đúng"), "Claude + script")

    # 4d. điểm Claude phát hiện khi đọc
    for d in th.get("diem_kiem_tra", []) or []:
        ds.them(d.get("muc_do", "trung_binh"), d.get("loai", "xac_minh"), d.get("van_de", ""), d.get("don_vi", ""),
                d.get("muc", ""), d.get("gia_tri_ghi", ""), d.get("gia_tri_doi_chieu", ""), d.get("nguon", []),
                d.get("de_xuat", ""), "Claude")

    # 4e. văn bản QPPL: thiếu năm / không có nguồn
    for vb in th.get("van_ban_qppl", []) or []:
        if not vb.get("nguon"):
            ds.them("trung_binh", "trich_dan", f"Văn bản {vb.get('so') or vb.get('trich_yeu', '')[:60]} trong danh mục không có nguồn",
                    vb.get("don_vi", ""), "xay_dung")


# ---------------------------------------------------------------- 5. nộp báo cáo

def trang_thai_nop(kk, th, cau_hinh) -> list[dict]:
    han = parse_ngay(cau_hinh["chung"].get("han_nop_don_vi"))
    th_dv = {d.get("ma"): d for d in (th or {}).get("don_vi", [])}
    hs_theo_ma = {}
    for hs in kk["ho_so"]:
        ma = (hs.get("don_vi") or {}).get("ma") or f"?{hs['thu_muc']}"
        hs_theo_ma.setdefault(ma, []).append(hs)
    rows = []
    ds_dv = list(cau_hinh["don_vi"])
    for ma, lst in hs_theo_ma.items():
        if not any(d["ma"] == ma for d in ds_dv):
            ten = (lst[0].get("don_vi") or {}).get("ten") or lst[0]["thu_muc"]
            ds_dv.append({"ma": ma, "ten": ten, "bieu_phai_nop": [], "ngay_nhan": "", "chua_khai_bao": True})
    for dv in ds_dv:
        lst = hs_theo_ma.get(dv["ma"], [])
        r = {"ma": dv["ma"], "ten": dv["ten"], "chua_khai_bao": dv.get("chua_khai_bao", False), "han": fmt_ngay(han)}
        if not lst:
            r.update(trang_thai="Chưa nộp")
            rows.append(r)
            continue
        hs = max(lst, key=lambda h: parse_ngay(h.get("ngay")) or parse_ngay("01/01/1900"))
        tdv = th_dv.get(dv["ma"], {})
        vb = tdv.get("van_ban") or {}
        ngay_vb = parse_ngay(vb.get("ngay") or hs.get("ngay"))
        ngay_nhan = parse_ngay(dv.get("ngay_nhan")) or ngay_vb
        r.update(so=vb.get("so") or hs.get("so") or "", ngay_vb=fmt_ngay(ngay_vb), ngay_nhan=fmt_ngay(ngay_nhan),
                 nguon_ngay="Ngày nhận (cấu hình)" if dv.get("ngay_nhan") else "Ngày ký văn bản",
                 file_chinh=hs.get("file_chinh") or "", thu_muc=hs["thu_muc"],
                 so_file=len(hs["files"]), so_lan_nop=len(lst))
        if not hs.get("file_chinh"):
            r["trang_thai"] = "Thiếu văn bản chính"
        elif han and ngay_nhan:
            muon = (ngay_nhan - han).days
            r["so_ngay_muon"] = max(muon, 0)
            r["trang_thai"] = "Nộp muộn" if muon > 0 else "Đúng hạn"
        else:
            r["trang_thai"] = "Đã nộp (chưa xác định hạn)"
        muc = tdv.get("muc") or {}
        r["muc_thieu"] = [k for k in MUC_KEYS if (muc.get(k) or {}).get("trang_thai") == "thieu"]
        r["muc_khong_phat_sinh"] = [k for k in MUC_KEYS if (muc.get(k) or {}).get("trang_thai") == "khong_phat_sinh"]
        r["muc_bao_cao_rieng"] = [k for k in MUC_KEYS if (muc.get(k) or {}).get("trang_thai") == "bao_cao_rieng"]
        r["muc_chua_danh_gia"] = [] if not tdv else [k for k in MUC_KEYS if k not in muc]
        co_bieu = {f.get("ma_bieu") for f in hs["files"] if f.get("vai_tro") == "bieu"}
        co_bieu |= {b.get("ma") for b in tdv.get("nhap_tay_bieu", []) or []}
        r["bieu_da_nop"] = sorted(b for b in co_bieu if b)
        r["bieu_thieu"] = [b for b in dv.get("bieu_phai_nop", []) if b not in co_bieu]
        r["ghi_chu"] = tdv.get("ghi_chu", "")
        rows.append(r)
    return rows


# ---------------------------------------------------------------- chạy

def chay(lam_viec: Path, doi_chieu: list[Path] | None) -> int:
    import cau_hinh as ch_mod
    import trich_xuat

    tg = thu_muc_trung_gian(lam_viec)
    kk = read_json(tg / "kiem-ke.json")
    luu_dc = tg / "doi-chieu.json"
    if doi_chieu:
        trich_xuat.trich_tham_khao(doi_chieu, lam_viec)
        old = read_json(luu_dc) if luu_dc.exists() else []
        write_json(luu_dc, sorted(set(old) | {str(p) for p in doi_chieu}))
    cau_hinh = ch_mod.doc(Path(kk["cau_hinh"]["file"]).parent)
    th = nap_tong_hop(tg)

    kho = KhoVanBan(lam_viec, kk)
    ds = DS()
    kiem_tra_ho_so(kk, ds)
    kiem_tra_bieu(kk, th, ds)
    kiem_tra_so_hieu(kho, kk, ds)
    if th:
        kiem_tra_tong_hop(th, kho, kk, cau_hinh, ds)
        write_json(tg / "tong-hop.da-kiem.json", th)  # bản gộp, vị trí trích dẫn đã tự sửa
    elif (tg / "tong-hop.da-kiem.json").exists():
        (tg / "tong-hop.da-kiem.json").unlink()
    nop = trang_thai_nop(kk, th, cau_hinh)
    for r in nop:
        if r["trang_thai"] == "Nộp muộn":
            ds.them("thap", "ho_so", f"Nộp muộn {r['so_ngay_muon']} ngày so với hạn {r['han']}", r["ma"])
        if r.get("bieu_thieu"):
            ds.them("thap", "thieu", f"Chưa thấy biểu: {', '.join(r['bieu_thieu'])} (cần xác nhận đơn vị có phải nộp không)", r["ma"])
        if r.get("muc_thieu"):
            ds.them("trung_binh", "thieu", f"Báo cáo thiếu mục: {', '.join(r['muc_thieu'])}", r["ma"])

    thu_tu = {"cao": 0, "trung_binh": 1, "thap": 2}
    ds.items.sort(key=lambda d: (thu_tu.get(d["muc_do"], 3), d["don_vi"], d["loai"]))
    for i, d in enumerate(ds.items, 1):
        d["stt"] = i
    write_json(tg / "kiem-tra.json", {"diem": ds.items, "nop_bao_cao": nop, "co_tong_hop": bool(th)})

    chan = [d for d in ds.items if d.get("chan")]
    dem = {k: sum(1 for d in ds.items if d["muc_do"] == k) for k in thu_tu}
    print(f"Kiểm tra: {len(ds.items)} điểm (cao {dem['cao']}, trung bình {dem['trung_binh']}, thấp {dem['thap']}); chặn xuất: {len(chan)}")
    for d in ds.items:
        if d["muc_do"] == "cao" or d.get("chan"):
            src = d["nguon"][0] if d["nguon"] else {}
            print(f"  [{'CHẶN' if d.get('chan') else 'cao'}] {d['don_vi']}: {d['van_de']}"
                  + (f" | ghi {d['gia_tri_ghi']} ≠ {d['gia_tri_doi_chieu']}" if d['gia_tri_doi_chieu'] else "")
                  + (f"  ← {Path(src.get('file', '')).name} {src.get('vi_tri', '')}" if src else ""))
    if not th:
        print("  (Chưa có tong-hop.json – mới chạy phần kiểm tra tự động.)")
    return len(chan)
