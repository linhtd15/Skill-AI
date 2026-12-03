# -*- coding: utf-8 -*-
"""Tiện ích dùng chung: chuẩn hóa chữ, đọc file, nhận số hiệu văn bản, tách điều/khoản."""
from __future__ import annotations

import hashlib
import html
import json
import re
import unicodedata
import warnings
import zipfile
from pathlib import Path

warnings.filterwarnings("ignore")

DOC_EXT = {".docx", ".pdf", ".doc", ".txt", ".md", ".xlsx"}
BO_QUA_THU_MUC = {"ket-qua", "_trung-gian", "ket-qua-tham-dinh"}


class LoiSkill(Exception):
    pass


# ------------------------------------------------------------------ chữ

def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s or "")


def gon(s: str) -> str:
    return re.sub(r"\s+", " ", nfc(s)).strip()


def bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D")


def khoa(s: str) -> str:
    """Khóa so khớp: bỏ dấu, chữ thường, bỏ ngoặc kép, gộp khoảng trắng."""
    s = re.sub(r"[“”\"'‘’«»]", "", s or "")
    s = s.replace("–", "-").replace("—", "-").replace("…", "...")
    return gon(bo_dau(s)).lower()


def read_json(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def write_json(p: Path, data) -> None:
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def sha1(p: Path) -> str:
    return hashlib.sha1(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------ đọc file

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _docx(p: Path):
    """Đọc đoạn văn và bảng theo đúng thứ tự; ô bảng nối bằng ' | '."""
    from xml.etree import ElementTree as ET
    with zipfile.ZipFile(p) as z:
        root = ET.fromstring(z.read("word/document.xml"))
        chu_thich = []
        if "word/footnotes.xml" in z.namelist():
            fr = ET.fromstring(z.read("word/footnotes.xml"))
            for f in fr.findall(f"{W}footnote"):
                t = "".join(x.text or "" for x in f.iter(f"{W}t")).strip()
                if t:
                    chu_thich.append(t)

    def text_p(pel):
        out = []
        for el in pel.iter():
            if el.tag == f"{W}t":
                out.append(el.text or "")
            elif el.tag == f"{W}tab":
                out.append(" ")
            elif el.tag == f"{W}br":
                out.append("\n")
        return "".join(out)

    dong = []
    body = root.find(f"{W}body")
    for el in body:
        if el.tag == f"{W}p":
            for x in text_p(el).split("\n"):
                if gon(x):
                    dong.append(gon(x))
        elif el.tag == f"{W}tbl":
            for tr in el.iter(f"{W}tr"):
                o = []
                for tc in tr.findall(f"{W}tc"):
                    o.append(" / ".join(gon(text_p(pp)) for pp in tc.iter(f"{W}p") if gon(text_p(pp))))
                if any(o):
                    dong.append(" | ".join(o))
    if chu_thich:
        dong.append("=== CHÚ THÍCH ===")
        dong.extend(gon(x) for x in chu_thich)
    return dong, None


def _pdf(p: Path):
    try:
        import pymupdf as fitz  # type: ignore
    except ImportError:  # pragma: no cover
        import fitz  # type: ignore
    dong, scan, n = [], 0, 0
    with fitz.open(p) as d:
        for i, pg in enumerate(d, 1):
            n += 1
            t = pg.get_text()
            ds = [gon(x) for x in t.split("\n") if gon(x)]
            # bỏ dòng chữ ký số (Ký bởi/Email/Cơ quan/Ngày ký) khi đếm chữ thật
            that = [x for x in ds if not re.match(r"(Ký bởi|Email|Cơ quan|Ngày ký)\s*:", x)]
            if sum(len(x) for x in that) < 80:
                scan += 1
            dong.append(f"=== TRANG {i} ===")
            dong.extend(ds)
    return dong, {"so_trang": n, "trang_khong_co_chu": scan}


def _xlsx(p: Path):
    import openpyxl
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    dong = []
    for ws in wb.worksheets:
        dong.append(f"=== SHEET {ws.title} ===")
        for r in ws.iter_rows(values_only=True):
            if any(c is not None and str(c).strip() for c in r):
                dong.append(" | ".join("" if c is None else gon(str(c)) for c in r))
    return dong, {"so_sheet": len(wb.worksheets)}


def doc_file(p: Path):
    ext = p.suffix.lower()
    if ext == ".docx":
        return _docx(p)
    if ext == ".pdf":
        return _pdf(p)
    if ext == ".xlsx":
        return _xlsx(p)
    if ext in (".txt", ".md"):
        t = p.read_text(encoding="utf-8", errors="replace")
        return [gon(x) for x in t.splitlines() if gon(x)], None
    raise LoiSkill("Định dạng .doc (Word cũ) chưa đọc được: mở bằng Word và lưu lại thành .docx")


# ------------------------------------------------------------------ số hiệu, ngày

# 165/2025/NĐ-CP, 64/2025/QH15, 35/BCTĐ-PC, 12127/BNNMT-CĐS, 1805/QĐ-BNNMT, 57-NQ/TW
RE_SO_HIEU = re.compile(
    r"(?<![\w/])(\d{1,5}(?:/\d{4})?/[A-ZĐ][A-ZĐa-zđ0-9]*(?:-[A-ZĐ][A-ZĐa-zđ0-9]*)+"
    r"|\d{1,5}/\d{4}/QH\d{2}|\d{1,5}-[A-ZĐ]{1,4}/[A-ZĐ]{1,6})(?![\w])")
RE_NGAY_1 = re.compile(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})", re.I)
RE_NGAY_2 = re.compile(r"ngày\s+(\d{1,2})/(\d{1,2})/(\d{4})", re.I)


def chuan_so_hieu(s: str) -> str:
    return khoa(s).upper().replace(" ", "")


def ngay_sau(text: str, vi_tri: int, tam: int = 45):
    """Ngày ban hành đứng ngay sau số hiệu (trong khoảng tam ký tự, không vượt dấu ; hoặc .)."""
    doan = text[vi_tri:vi_tri + tam]
    cat = re.split(r"[;\n|]|\.\s", doan)[0]
    for rx in (RE_NGAY_1, RE_NGAY_2):
        m = rx.search(cat)
        if m and m.start() < 12:
            d, t, n = (int(x) for x in m.groups())
            if 1 <= d <= 31 and 1 <= t <= 12:
                return f"{d:02d}/{t:02d}/{n}"
    return None


def tim_so_hieu(text: str):
    """Trả về [(so_hieu, ngay|None, vi_tri)]."""
    out = []
    for m in RE_SO_HIEU.finditer(text):
        sh = m.group(1)
        if re.fullmatch(r"\d+/\d+", sh):
            continue
        out.append((sh, ngay_sau(text, m.end()), m.start()))
    return out


# ------------------------------------------------------------------ điều, khoản

RE_DIEU = re.compile(r"^Điều\s+(\d+)\.\s*(.*)$")
RE_KHOAN = re.compile(r"^(\d+)\.\s+\S")
RE_DIEM = re.compile(r"^([a-zđ])\)\s+\S")


def tach_dieu(dong: list[str]):
    """Danh sách điều: so, tieu_de, dong (chỉ số dòng), ket, khoan{so: [diem]}"""
    ds, truoc = [], 0
    for i, d in enumerate(dong):
        m = RE_DIEU.match(d)
        if not m:
            continue
        so = int(m.group(1))
        if ds and so <= truoc:
            break
        ds.append({"so": so, "tieu_de": m.group(2).strip(), "dong": i})
        truoc = so
    for k, d in enumerate(ds):
        ket = ds[k + 1]["dong"] if k + 1 < len(ds) else len(dong)
        than = dong[d["dong"] + 1:ket]
        for j, x in enumerate(than):
            if re.match(r"^(Chương [IVXLC]+|Mục \d+|Nơi nhận|MỤC LỤC|PHỤ LỤC)\b", x):
                than = than[:j]
                break
        d["ket"] = d["dong"] + 1 + len(than)
        khoan, cur = {}, None
        for x in than:
            mk = RE_KHOAN.match(x)
            if mk:
                cur = int(mk.group(1))
                khoan.setdefault(cur, [])
                continue
            md = RE_DIEM.match(x)
            if md:
                khoan.setdefault(cur or 0, []).append(md.group(1))
        d["khoan"] = {str(k2): v for k2, v in khoan.items()}
    return ds


RE_VI_TRI = re.compile(
    r"(?:điểm\s+(?P<diem>[a-zđ])\s+)?(?:khoản\s+(?P<khoan>\d+)\s+)?Điều\s+(?P<dieu>\d+)", re.I)


def kiem_vi_tri(vt: str, dieu_ds: list[dict], so_phu_luc: list[str] | None = None):
    """Kiểm tra 'điểm b khoản 5 Điều 11' / 'Điều 7' / 'Phụ lục V' có trong dự thảo. Trả về (ok, ghi_chu)."""
    vt = gon(vt)
    m_pl = re.search(r"Phụ lục\s+([IVXLC]+|\d+)", vt, re.I)
    if m_pl and not re.search(r"Điều\s+\d", vt):
        if so_phu_luc is None:
            return True, ""
        return (m_pl.group(1).upper() in so_phu_luc,
                "" if m_pl.group(1).upper() in so_phu_luc else f"dự thảo không có Phụ lục {m_pl.group(1)}")
    found = False
    for m in RE_VI_TRI.finditer(vt):
        found = True
        so = int(m.group("dieu"))
        d = next((x for x in dieu_ds if x["so"] == so), None)
        if not d:
            return False, f"dự thảo không có Điều {so}"
        if m.group("khoan"):
            k = m.group("khoan")
            if k not in d["khoan"]:
                return False, f"Điều {so} không có khoản {k} (có {len([x for x in d['khoan'] if x != '0'])} khoản)"
            if m.group("diem") and m.group("diem") not in d["khoan"][k]:
                return False, f"khoản {k} Điều {so} không có điểm {m.group('diem')}"
    # dạng 'Điều 11 khoản 5' (thứ tự ngược, hay dùng trong phiếu nội bộ)
    for m in re.finditer(r"Điều\s+(\d+)\s+khoản\s+(\d+)", vt, re.I):
        found = True
        so, k = int(m.group(1)), m.group(2)
        d = next((x for x in dieu_ds if x["so"] == so), None)
        if not d:
            return False, f"dự thảo không có Điều {so}"
        if k not in d["khoan"]:
            return False, f"Điều {so} không có khoản {k}"
    return True, "" if found else "không nhận dạng được vị trí (bỏ qua)"
