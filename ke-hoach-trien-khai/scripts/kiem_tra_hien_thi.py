"""Xuất các file .docx/.xlsx trong một thư mục ra PDF rồi ra ảnh PNG từng trang để Claude xem lại bố cục.

Dùng:
    python kiem_tra_hien_thi.py <thư mục chứa file> [--dpi 60] [--chi "01_*"]

Ưu tiên Microsoft Word/Excel (Windows, qua PowerShell COM); không có thì dùng LibreOffice (soffice).
Kết quả: <thư mục>/_kiem-tra/<tên>.pdf và <tên>-<trang>.png; in số trang mỗi file.
File gốc chỉ được mở ở chế độ chỉ đọc.
"""
from __future__ import annotations

import argparse
import fnmatch
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

PS = r"""
$ErrorActionPreference = 'Stop'
$src = $args[0]; $out = $args[1]; $pat = $args[2]
$docs = Get-ChildItem -LiteralPath $src -Filter *.docx | Where-Object { $_.Name -like $pat -and $_.Name -notlike '~$*' }
$xls  = Get-ChildItem -LiteralPath $src -Filter *.xlsx | Where-Object { $_.Name -like $pat -and $_.Name -notlike '~$*' }
if ($docs) { $w = New-Object -ComObject Word.Application; $w.Visible = $false
  foreach ($f in $docs) { $d = $w.Documents.Open($f.FullName, $false, $true); $d.SaveAs([ref](Join-Path $out ($f.BaseName + '.pdf')), [ref]17); $d.Close($false) }
  $w.Quit() }
if ($xls) { $x = New-Object -ComObject Excel.Application; $x.Visible = $false; $x.DisplayAlerts = $false
  foreach ($f in $xls) { $b = $x.Workbooks.Open($f.FullName, 0, $true); $b.ExportAsFixedFormat(0, (Join-Path $out ($f.BaseName + '.pdf'))); $b.Close($false) }
  $x.Quit() }
"""


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("thu_muc")
    ap.add_argument("--dpi", type=int, default=60)
    ap.add_argument("--chi", default="*")
    a = ap.parse_args(argv)
    src = Path(a.thu_muc)
    out = src / "_kiem-tra"
    out.mkdir(exist_ok=True)
    da_xuat = False
    if sys.platform == "win32":
        with tempfile.NamedTemporaryFile("w", suffix=".ps1", delete=False, encoding="utf-8-sig") as f:
            f.write(PS)
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", f.name, str(src), str(out), a.chi],
                           capture_output=True, text=True)
        Path(f.name).unlink(missing_ok=True)
        da_xuat = r.returncode == 0
        if not da_xuat:
            print("Không dùng được Word/Excel:", (r.stderr or r.stdout)[-400:])
    if not da_xuat:
        so = shutil.which("soffice") or shutil.which("soffice.exe")
        if not so:
            print("LỖI: không có Microsoft Office hoặc LibreOffice để xuất PDF.")
            return 2
        files = [p for p in src.iterdir() if p.suffix in (".docx", ".xlsx") and fnmatch.fnmatch(p.name, a.chi)]
        subprocess.run([so, "--headless", "--convert-to", "pdf", "--outdir", str(out), *map(str, files)], check=False)
    import pymupdf
    for pdf in sorted(out.glob("*.pdf")):
        if not any(fnmatch.fnmatch(pdf.stem + ext, a.chi) for ext in (".docx", ".xlsx")):
            continue
        d =pymupdf.open(pdf)
        for p in out.glob(pdf.stem + "-*.png"):
            p.unlink()
        for i, pg in enumerate(d):
            pg.get_pixmap(dpi=a.dpi).save(out / f"{pdf.stem}-{i + 1}.png")
        print(f"{pdf.stem}: {d.page_count} trang -> {out / (pdf.stem + '-1.png')} …")
    return 0


if __name__ == "__main__":
    sys.exit(main())
