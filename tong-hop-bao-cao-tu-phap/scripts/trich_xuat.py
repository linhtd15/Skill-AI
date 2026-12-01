"""Bước 1: kiểm kê thư mục báo cáo đơn vị, trích văn bản có đánh dấu vị trí, đọc biểu Excel.

Kết quả trong <lam_viec>/_trung-gian/:
  van-ban/<thư mục đơn vị>/<tên file>.txt   văn bản có mốc '=== TRANG n ===' (PDF) hoặc '[¶n]' (Word)
  kiem-ke.json                              danh sách nộp bài, file chính/nháp/biểu, số liệu biểu
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from common import BIEU_MA, khong_dau, nfc, parse_ngay, read_json, thu_muc_trung_gian, to_number, write_json, fmt_ngay
import cau_hinh

DUOI_HO_TRO = {".pdf", ".docx", ".doc", ".xlsx", ".xlsm", ".txt", ".md"}


# ---------------------------------------------------------------- trích văn bản

def _pdf(p: Path) -> tuple[str, dict]:
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz  # PyMuPDF bản cũ

    out, info = [], {"so_trang": 0, "ky_so": False, "trang_khong_chu": []}
    with fitz.open(p) as doc:
        info["so_trang"] = doc.page_count
        try:
            for page in doc:
                for w in page.widgets() or []:
                    if w.field_type == fitz.PDF_WIDGET_TYPE_SIGNATURE:
                        info["ky_so"] = True
        except Exception:
            pass
        for i, page in enumerate(doc, 1):
            t = page.get_text("text", sort=True)
            if len(t.strip()) < 20:
                info["trang_khong_chu"].append(i)
            out.append(f"=== TRANG {i} ===\n{t.rstrip()}\n")
    if not info["ky_so"]:
        raw = p.read_bytes()
        info["ky_so"] = b"/ByteRange" in raw and b"/Sig" in raw
    return "\n".join(out), info


def _docx(p: Path) -> tuple[str, dict]:
    import docx
    from docx.table import Table

    d = docx.Document(p)
    out, n = [], 0
    for el in d.element.body.iterchildren():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "p":
            txt = "".join(t.text or "" for t in el.iter() if t.tag.endswith("}t"))
            if txt.strip():
                n += 1
                out.append(f"[¶{n}] {txt}")
        elif tag == "tbl":
            for r in Table(el, d).rows:
                cells = []
                for c in r.cells:
                    ct = c.text.replace("\n", " / ").strip()
                    if not cells or ct != cells[-1]:
                        cells.append(ct)
                if any(cells):
                    n += 1
                    out.append(f"[¶{n}] " + " | ".join(cells))
    # chú thích cuối trang
    for rel in d.part.rels.values():
        if rel.reltype.endswith("/footnotes"):
            import xml.etree.ElementTree as ET
            W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            root = ET.fromstring(rel.target_part.blob)
            for f in root.findall(f"{W}footnote"):
                fid = int(f.get(f"{W}id", "0"))
                if fid <= 0:
                    continue
                txt = "".join(t.text or "" for t in f.iter(f"{W}t")).strip()
                if txt:
                    out.append(f"[Chú thích {fid}] {txt}")
    return "\n".join(out), {"so_doan": n}


def _tim_antiword() -> str | None:
    for c in [shutil.which("antiword"), r"C:\Program Files\Git\mingw64\bin\antiword.exe",
              r"C:\Program Files\Git\usr\bin\antiword.exe"]:
        if c and Path(c).exists():
            return c
    return None


def _doc(p: Path) -> tuple[str, dict]:
    """File .doc cũ: thử Word (COM) chuyển sang .docx, sau đó antiword."""
    tmp = Path(tempfile.mkdtemp()) / (p.stem + ".docx")
    ps = (
        "$w=New-Object -ComObject Word.Application;$w.Visible=$false;"
        f"$d=$w.Documents.Open('{str(p)}',$false,$true);$d.SaveAs2('{str(tmp)}',16);$d.Close();$w.Quit()"
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=120)
        if tmp.exists():
            t, info = _docx(tmp)
            info["chuyen_doi"] = "Word"
            return t, info
    except Exception:
        pass
    aw = _tim_antiword()
    if aw:
        r = subprocess.run([aw, "-m", "UTF-8.txt", "-w", "0", str(p)], capture_output=True)
        lines = [ln for ln in r.stdout.decode("utf-8", "replace").splitlines() if ln.strip()]
        return "\n".join(f"[¶{i}] {ln.strip()}" for i, ln in enumerate(lines, 1)), {"chuyen_doi": "antiword"}
    return "", {"loi": "Không đọc được .doc (cần Microsoft Word hoặc antiword). Hãy lưu lại dạng .docx."}


def _xlsx_text(p: Path) -> str:
    from openpyxl import load_workbook

    wb = load_workbook(p, data_only=True)
    out = []
    for ws in wb.worksheets:
        out.append(f"=== SHEET {ws.title} ===")
        for r in ws.iter_rows():
            vals = [("" if c.value is None else str(c.value).replace("\n", " ")) for c in r]
            if any(v.strip() for v in vals):
                out.append(f"[dòng {r[0].row}] " + " | ".join(vals).rstrip(" |"))
    return "\n".join(out)


def trich_van_ban(p: Path) -> tuple[str, dict]:
    ext = p.suffix.lower()
    if ext == ".pdf":
        return _pdf(p)
    if ext == ".docx":
        return _docx(p)
    if ext == ".doc":
        return _doc(p)
    if ext in (".xlsx", ".xlsm"):
        return _xlsx_text(p), {}
    return p.read_text(encoding="utf-8", errors="replace"), {}


# ---------------------------------------------------------------- đọc biểu thống kê

def _o_merge(ws):
    """Trả về hàm lấy giá trị ô, ô thuộc vùng gộp lấy giá trị ô đầu vùng."""
    m = {}
    for rng in ws.merged_cells.ranges:
        v = ws.cell(rng.min_row, rng.min_col).value
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                m[(r, c)] = v
    return lambda r, c: m.get((r, c), ws.cell(r, c).value)


def _so_cot(v):
    """Ô đánh số cột: 1, '(1)', -1 (Excel hiểu '(1)' là -1), 'A'."""
    if v is None:
        return None
    if isinstance(v, (int, float)) and float(v).is_integer():
        return abs(int(v))
    s = str(v).strip()
    m = re.fullmatch(r"\(?-?(\d{1,2})\)?", s)
    if m:
        return int(m[1])
    if s.upper() == "A":
        return 0
    return None


def doc_bieu_sheet(ws) -> dict | None:
    head = " ".join(str(c.value) for row in ws.iter_rows(max_row=4) for c in row if c.value)
    ma = None
    for k, code in BIEU_MA.items():
        if code.replace("Đ", "D").lower() in khong_dau(head).lower().replace(" ", "") or f"{k}/" in head.lower():
            ma = k
    if not ma:
        return None
    get = _o_merge(ws)
    max_c = min(ws.max_column, 60)
    hang_so, cot_so = None, {}
    for r in range(1, min(ws.max_row, 40) + 1):
        cs = {}
        for c in range(1, max_c + 1):
            n = _so_cot(ws.cell(r, c).value)
            if n is not None:
                cs[c] = n
        nums = sorted(v for v in cs.values() if v > 0)
        if len(nums) >= 3 and nums[:3] == [1, 2, 3]:
            hang_so, cot_so = r, {c: n for c, n in cs.items() if n > 0}
            break
    if not hang_so:
        return {"ma": ma, "sheet": ws.title, "loi": "Không tìm thấy hàng đánh số cột"}
    # nhãn cột: ghép tiêu đề phía trên hàng số
    bat_dau = 2
    for r in range(1, hang_so):
        if any("biểu số" in nfc(str(ws.cell(r, c).value or "")).lower() for c in range(1, max_c + 1)):
            bat_dau = r + 1
    nhan = {}
    for c, n in cot_so.items():
        parts = []
        for r in range(bat_dau, hang_so):
            v = get(r, c)
            if v is None:
                continue
            s = re.sub(r"\s+", " ", nfc(str(v))).strip()
            if not s or len(s) > 120 or s in parts:
                continue
            parts.append(s)
        nhan[n] = " / ".join(parts)
    cot_nhan = [c for c in range(1, min(cot_so) if cot_so else 2)]
    dong = []
    for r in range(hang_so + 1, min(ws.max_row, hang_so + 40) + 1):
        texts = [nfc(str(ws.cell(r, c).value)).strip() for c in range(1, max_c + 1) if ws.cell(r, c).value is not None]
        joined = " ".join(texts)
        if re.search(r"Người lập biểu|Ô có dấu|Lưu ý|THỦ TRƯỞNG", joined, re.I):
            break
        label = " ".join(nfc(str(ws.cell(r, c).value)).strip() for c in cot_nhan if ws.cell(r, c).value not in (None, ""))
        gt, tho = {}, {}
        for c, n in cot_so.items():
            v = ws.cell(r, c).value
            if v in (None, "", "-"):
                continue
            num = to_number(v)
            if num is not None:
                gt[n] = num
            else:
                tho[n] = str(v)
        if label or gt or tho:
            dong.append({"dong_excel": r, "nhan": label, "gia_tri": gt, "khac": tho})
    co_so = any(d["gia_tri"] for d in dong)
    return {"ma": ma, "sheet": ws.title, "hang_so_cot": hang_so, "nhan_cot": nhan, "dong": dong,
            "trong": not co_so}


def doc_bieu_xlsx(p: Path) -> list[dict]:
    from openpyxl import load_workbook

    wb = load_workbook(p, data_only=True)
    out = []
    for ws in wb.worksheets:
        b = doc_bieu_sheet(ws)
        if b:
            out.append(b)
    return out


def ma_bieu_tu_ten(s: str) -> str | None:
    s2 = khong_dau(s).lower()
    for k in BIEU_MA:
        if re.search(rf"(bieu|biểu)?[\s_\-]*{k}\b", s2) or f"{k}_" in s2 or f"{k}-" in s2 or f"{k}/" in s2:
            return k
    return None


# ---------------------------------------------------------------- đầu văn bản

RE_SO = re.compile(r"Số\s*[:：]\s*(\d+)\s*[/／]\s*([A-ZĐa-zđ0-9\-\s]{2,30}?)(?=\s{2,}|\n|Hà Nội|$)")
RE_NGAY = re.compile(r"ngày\s*(\d{1,2})\s*tháng\s*(\d{1,2})\s*năm\s*(\d{4})", re.I)


def dau_van_ban(text: str) -> dict:
    head = nfc(text[:2500])
    so = None
    m = RE_SO.search(head)
    if m:
        ky_hieu = re.sub(r"\s+", "", m[2])
        so = f"{m[1]}/{ky_hieu}"
    else:
        # số được đóng dấu/điền tay nên nằm lệch dòng: "Số:   /MT-CSPC" và "4680" ở dòng trên/dưới
        lines = head.splitlines()
        for i, ln in enumerate(lines):
            mk = re.search(r"Số\s*[:：]\s*[/／]\s*([A-ZĐ][A-ZĐ0-9\-]{1,25})", ln)
            if mk:
                for j in (i - 1, i + 1, i - 2, i + 2):
                    if 0 <= j < len(lines) and re.fullmatch(r"\s*(\d{1,6})\s*", lines[j]):
                        so = f"{lines[j].strip()}/{mk[1]}"
                        break
                if not so:
                    so = f"[không đọc được số]/{mk[1]}"
                break
    ngay = None
    mn = RE_NGAY.search(head)
    if mn:
        ngay = fmt_ngay(parse_ngay(mn[0]))
    loai = "Công văn" if re.search(r"V/v", head) else ("Báo cáo" if re.search(r"BÁO\s*CÁO", head) else "")
    return {"so": so, "ngay": ngay, "loai": loai}


# ---------------------------------------------------------------- kiểm kê

def kiem_ke(dau_vao: Path, lam_viec: Path, cau_hinh_dir: Path) -> dict:
    dau_vao, lam_viec = Path(dau_vao), Path(lam_viec)
    tg = thu_muc_trung_gian(lam_viec)
    (tg / "van-ban").mkdir(parents=True, exist_ok=True)
    ch = cau_hinh.doc(cau_hinh_dir)

    # nhóm theo thư mục con cấp 1; file nằm ngay gốc thì mỗi file là một nhóm
    nhom: dict[str, list[Path]] = {}
    for p in sorted(dau_vao.rglob("*")):
        if not p.is_file() or p.name.startswith("~$"):
            continue
        rel = p.relative_to(dau_vao)
        key = rel.parts[0] if len(rel.parts) > 1 else p.stem
        nhom.setdefault(key, []).append(p)

    ket_qua = {"dau_vao": str(dau_vao), "cau_hinh": ch, "ho_so": []}
    for key, files in nhom.items():
        hs = {"thu_muc": key, "don_vi": None, "files": [], "file_chinh": None}
        for p in files:
            rel = p.relative_to(dau_vao).as_posix()
            f = {"file": rel, "duoi": p.suffix.lower(), "kich_thuoc": p.stat().st_size}
            if p.suffix.lower() not in DUOI_HO_TRO:
                f.update(vai_tro="bo_qua", ly_do="Định dạng không hỗ trợ")
                hs["files"].append(f)
                continue
            if p.stat().st_size == 0:
                f.update(vai_tro="bo_qua", ly_do="File trống (0 byte)")
                hs["files"].append(f)
                continue
            text, info = trich_van_ban(p)
            out = tg / "van-ban" / (rel + ".txt")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
            f.update(info)
            f["van_ban_txt"] = out.relative_to(tg).as_posix()
            f["ky_so"] = bool(info.get("ky_so")) or "signed" in p.name.lower()
            ma_b = ma_bieu_tu_ten(p.name)
            if not ma_b:
                for k, code in BIEU_MA.items():
                    if code.lower() in nfc(text[:800]).lower() and re.search(r"Biểu\s*số", text[:800], re.I):
                        ma_b = k
            if ma_b or p.suffix.lower() in (".xlsx", ".xlsm"):
                f["vai_tro"] = "bieu"
                f["ma_bieu"] = ma_b
                if p.suffix.lower() in (".xlsx", ".xlsm"):
                    f["bieu"] = doc_bieu_xlsx(p)
                    if f["bieu"] and not f["ma_bieu"]:
                        f["ma_bieu"] = f["bieu"][0]["ma"]
                else:
                    f["can_doc_tay"] = True
            else:
                f["vai_tro"] = "van_ban"
                f.update(dau_van_ban(text))
                if info.get("trang_khong_chu"):
                    f["canh_bao"] = f"Trang không có lớp chữ (có thể là bản scan): {info['trang_khong_chu']}"
            hs["files"].append(f)

        # chọn file chính: ưu tiên PDF ký số, ngày văn bản muộn nhất
        vb = [f for f in hs["files"] if f.get("vai_tro") == "van_ban"]

        def diem(f):
            d = parse_ngay(f.get("ngay"))
            return (f["ky_so"], f["duoi"] == ".pdf", d.toordinal() if d else 0, f["kich_thuoc"])

        if vb:
            chinh = max(vb, key=diem)
            chinh["vai_tro"] = "chinh"
            hs["file_chinh"] = chinh["file"]
            for f in vb:
                if f is chinh:
                    continue
                f["vai_tro"] = "nhap"
                f["ly_do"] = ("Đã có bản ký số" if chinh["ky_so"] else "Đã có bản mới hơn") + f": {Path(chinh['file']).name}"
        txt0 = ""
        if hs["file_chinh"]:
            fc = next(f for f in hs["files"] if f["file"] == hs["file_chinh"])
            txt0 = (tg / fc["van_ban_txt"]).read_text(encoding="utf-8")
            hs["so"], hs["ngay"], hs["loai"] = fc.get("so"), fc.get("ngay"), fc.get("loai")
        dv = cau_hinh.nhan_dien_don_vi(key, txt0, ch["don_vi"])
        if dv:
            hs["don_vi"] = {"ma": dv["ma"], "ten": dv["ten"]}
        else:
            m = re.search(r"(CỤC|VỤ|VIỆN|TRUNG TÂM|VĂN PHÒNG|THANH TRA)\s+[A-ZÀ-Ỹ ,\-]+", nfc(txt0[:600]))
            hs["don_vi"] = {"ma": None, "ten": m[0].strip().title() if m else None, "chua_khai_bao": True}
        hs["bieu"] = sorted({f["ma_bieu"] for f in hs["files"] if f.get("vai_tro") == "bieu" and f.get("ma_bieu")})
        ket_qua["ho_so"].append(hs)

    write_json(tg / "kiem-ke.json", ket_qua)
    return ket_qua


def trich_tham_khao(paths: list[Path], lam_viec: Path) -> list[str]:
    """Trích văn bản tham khảo (báo cáo năm trước, đề cương, danh mục VBQPPL của Vụ) vào _trung-gian/tham-khao/."""
    out_dir = thu_muc_trung_gian(lam_viec) / "tham-khao"
    out_dir.mkdir(parents=True, exist_ok=True)
    done = []
    files = []
    for p in paths:
        p = Path(p)
        files += [x for x in sorted(p.rglob("*")) if x.is_file()] if p.is_dir() else [p]
    for p in files:
        if p.suffix.lower() not in DUOI_HO_TRO or p.stat().st_size == 0:
            print(f"   (bỏ qua tham khảo: {p.name} – trống hoặc không hỗ trợ)")
            continue
        text, _ = trich_van_ban(p)
        o = out_dir / (p.name + ".txt")
        o.write_text(text, encoding="utf-8")
        done.append(str(o))
        nguon_map = out_dir / "_nguon.json"
        m = read_json(nguon_map) if nguon_map.exists() else {}
        m["tham-khao/" + p.name] = str(p.resolve())
        write_json(nguon_map, m)
        print(f"   Tham khảo: {p.name} → {o.name}")
    return done


def in_tom_tat(kq: dict) -> None:
    print(f"Cấu hình: {kq['cau_hinh']['file']}  ({len(kq['cau_hinh']['don_vi'])} đơn vị khai báo)")
    for hs in kq["ho_so"]:
        dv = hs["don_vi"] or {}
        ten = dv.get("ten") or "?"
        flag = "  [CHƯA KHAI BÁO TRONG cau-hinh.xlsx]" if dv.get("chua_khai_bao") else ""
        print(f"\n■ {hs['thu_muc']}  →  {ten}{flag}")
        print(f"   Văn bản chính: {hs.get('file_chinh') or 'KHÔNG CÓ'}  | Số: {hs.get('so')} | Ngày: {hs.get('ngay')}")
        for f in hs["files"]:
            extra = f.get("ly_do") or f.get("canh_bao") or ""
            if f.get("vai_tro") == "bieu":
                if f.get("bieu"):
                    extra = "; ".join(f"{b['ma']}@{b['sheet']}" + (" (trống)" if b.get("trong") else "") for b in f["bieu"])
                elif f.get("can_doc_tay"):
                    extra = "biểu dạng PDF → Claude đọc và nhập tay"
            print(f"   - [{f.get('vai_tro')}] {Path(f['file']).name}  {extra}")
    da_nop = {(h['don_vi'] or {}).get('ma') for h in kq['ho_so']}
    thieu = [d["ten"] for d in kq["cau_hinh"]["don_vi"] if d["ma"] not in da_nop]
    print(f"\nĐơn vị chưa thấy báo cáo ({len(thieu)}): " + (", ".join(thieu) if thieu else "không"))
