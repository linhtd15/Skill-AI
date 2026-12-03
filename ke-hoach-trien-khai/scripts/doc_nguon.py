"""Đọc toàn bộ văn bản nguồn trong một thư mục (PDF, DOCX, XLSX) ra tệp .txt UTF-8,
phát hiện PDF scan (không có lớp chữ) và xuất ảnh từng trang để Claude đọc bằng mắt,
nhận diện số hiệu / ngày / loại văn bản, phát hiện file trùng nội dung.

Dùng:
    python doc_nguon.py "<thư mục nguồn>" [--ra "<thư mục kết quả>"] [--dpi 110]

Kết quả (mặc định <thư mục nguồn>/Ket qua/_trung-gian):
    van-ban/<tên>.txt     – văn bản có số dòng "L<n>:" và mốc "=== Trang n ==="
    anh/<tên>/pNN.png     – ảnh từng trang của PDF scan
    kiem-ke.md            – bảng kiểm kê để đọc nhanh
    kiem-ke.json          – dữ liệu kiểm kê
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")

NGUONG_SCAN = 60  # ký tự/trang: dưới mức này coi là bản scan


def chuan_duong_dan(s: str) -> Path:
    """Sửa đường dẫn bị dán lặp ổ đĩa, ví dụ 'D:\\A\\D:\\A\\B' -> 'D:\\A\\B'."""
    s = s.strip().strip('"')
    m = list(re.finditer(r"[A-Za-z]:[\\/]", s))
    if len(m) > 1:
        s = s[m[-1].start():]
    return Path(s)


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s or "")


def sha1(p: Path) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def doc_pdf(p: Path):
    import pymupdf
    d = pymupdf.open(p)
    trang = [nfc(pg.get_text()) for pg in d]
    return d, trang


def doc_docx(p: Path):
    import docx
    d = docx.Document(p)
    dong = [nfc(x.text) for x in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            dong.append(" | ".join(nfc(c.text).replace("\n", " ") for c in r.cells))
    return ["\n".join(dong)]


def doc_xlsx(p: Path):
    import openpyxl
    wb = openpyxl.load_workbook(p, data_only=True, read_only=True)
    out = []
    for ws in wb.worksheets:
        dong = [f"## Sheet: {ws.title}"]
        for row in ws.iter_rows(values_only=True):
            if any(v is not None for v in row):
                dong.append(" | ".join("" if v is None else str(v) for v in row))
        out.append("\n".join(dong))
    return out


RE_SO = re.compile(r"Số[:\s]*([0-9]{0,6})\s*/\s*((?:[0-9]{4}/)?[A-ZĐ][A-ZĐ0-9\-&]*)")
RE_NGAY = re.compile(r"ngày\s*(\d{0,2})\s*tháng\s*(\d{0,2})\s*năm\s*(\d{4})", re.I)
RE_KEM = re.compile(r"\((?:Kèm|Ban hành kèm) theo ([^)]{5,160})\)", re.I)
LOAI = ["QUYẾT ĐỊNH", "KẾ HOẠCH", "PHỤ LỤC", "NGHỊ QUYẾT", "CHỈ THỊ", "THÔNG TƯ", "NGHỊ ĐỊNH", "TỜ TRÌNH", "BÁO CÁO", "CHƯƠNG TRÌNH", "ĐỀ ÁN"]


def nhan_dien(text: str) -> dict:
    """Đoán loại, số hiệu, ngày từ phần đầu văn bản (15 dòng đầu cho số/ngày, 40 dòng đầu cho loại)."""
    dong = [x.strip() for x in text.splitlines() if x.strip()]
    dau15, dau40 = "\n".join(dong[:15]), dong[:40]
    loai = ""
    for x in dau40:
        u = x.upper()
        if x.startswith("V/v"):
            loai = "CÔNG VĂN"
            break
        hit = next((k for k in LOAI if u == k or u.startswith(k + " ") and len(u) < len(k) + 4), None)
        if hit:
            loai = hit
            break
    so = RE_SO.search(dau15)
    so_hieu = ""
    if so:
        so_hieu = f"{so.group(1)}/{so.group(2)}" if so.group(1) else f"…/{so.group(2)} (số trống trên lớp chữ – xem bản ký/dấu)"
    ngay = RE_NGAY.search(dau15)
    ngay_s = ""
    if ngay:
        dd, mm, yy = ngay.group(1), ngay.group(2), ngay.group(3)
        ngay_s = f"{int(dd):02d}/{int(mm):02d}/{yy}" if dd and mm else f"{dd or '…'}/{mm or '…'}/{yy} (ngày để trống)"
    kem = RE_KEM.search("\n".join(dong[:20]))
    return {"so_hieu": so_hieu, "ngay": ngay_s, "loai": loai,
            "kem_theo": re.sub(r"\s+", " ", kem.group(1)).strip() if kem else "", "dau_van_ban": dong[:12]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("nguon")
    ap.add_argument("--ra", default=None)
    ap.add_argument("--dpi", type=int, default=110)
    a = ap.parse_args(argv)

    goc = chuan_duong_dan(a.nguon)
    if not goc.exists():
        print(f"LỖI: không thấy thư mục {goc}")
        return 2
    ra = Path(a.ra) if a.ra else goc / "Ket qua" / "_trung-gian"
    (ra / "van-ban").mkdir(parents=True, exist_ok=True)

    files = sorted(p for p in goc.rglob("*") if p.is_file() and "Ket qua" not in p.parts and not p.name.startswith("~$"))
    ds, bam = [], {}
    for p in files:
        rel = p.relative_to(goc)
        ten = re.sub(r"[^\w\-.]+", "_", str(rel.with_suffix("")))[:120]
        muc = {"file": str(rel), "kich_thuoc_kb": round(p.stat().st_size / 1024), "ghi_chu": []}
        h = sha1(p)
        if h in bam:
            muc["ghi_chu"].append(f"TRÙNG nội dung với {bam[h]}")
        bam.setdefault(h, str(rel))
        ext = p.suffix.lower()
        trang = []
        try:
            if ext == ".pdf":
                d, trang = doc_pdf(p)
                muc["so_trang"] = len(trang)
                tb = sum(len(x.strip()) for x in trang) / max(len(trang), 1)
                muc["scan"] = tb < NGUONG_SCAN
                if muc["scan"]:
                    od = ra / "anh" / ten
                    od.mkdir(parents=True, exist_ok=True)
                    for i, pg in enumerate(d):
                        pg.get_pixmap(dpi=a.dpi).save(od / f"p{i + 1:02d}.png")
                    muc["anh"] = str(od)
                    muc["ghi_chu"].append(f"PDF SCAN – không có lớp chữ; đọc ảnh trong {od}")
            elif ext == ".docx":
                trang = doc_docx(p)
            elif ext in (".xlsx", ".xlsm"):
                trang = doc_xlsx(p)
            elif ext == ".doc":
                muc["ghi_chu"].append("File .doc cũ – mở bằng Word lưu thành .docx rồi chạy lại")
            else:
                muc["ghi_chu"].append("Bỏ qua (không phải PDF/DOCX/XLSX)")
        except Exception as e:  # file hỏng, có mật khẩu...
            muc["ghi_chu"].append(f"Không đọc được: {e}")
        if trang:
            dong_ra, n = [], 0
            for i, tx in enumerate(trang, 1):
                if ext == ".pdf":
                    dong_ra.append(f"=== Trang {i} ===")
                for x in tx.splitlines():
                    n += 1
                    dong_ra.append(f"L{n}: {x}")
            txt = ra / "van-ban" / f"{ten}.txt"
            txt.write_text("\n".join(dong_ra), encoding="utf-8")
            muc["txt"] = str(txt)
            muc["so_ky_tu"] = sum(len(x) for x in trang)
            muc.update(nhan_dien("\n".join(trang)))
        ds.append(muc)

    (ra / "kiem-ke.json").write_text(json.dumps(ds, ensure_ascii=False, indent=2), encoding="utf-8")
    md = ["# Kiểm kê văn bản nguồn", "", f"Thư mục: `{goc}`", "",
          "| # | File | Loại | Số hiệu | Ngày | Trang | Kèm theo | Ghi chú |", "|---|---|---|---|---|---|---|---|"]
    for i, m in enumerate(ds, 1):
        md.append(f"| {i} | {m['file']} | {m.get('loai', '')} | {m.get('so_hieu', '')} | {m.get('ngay', '')} | {m.get('so_trang', '')} | "
                  f"{m.get('kem_theo', '')} | {'; '.join(m['ghi_chu'])} |")
    md += ["", "Số hiệu/ngày do script đoán từ phần đầu văn bản – luôn xác minh lại khi đọc toàn văn.",
           "Phụ lục thường để trống số/ngày ở dòng “Kèm theo” và chỉ có dấu số đóng bên cạnh: không coi là sai nội dung."]
    (ra / "kiem-ke.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"\nĐã ghi: {ra}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
