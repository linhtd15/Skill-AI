"""Dựng ebook từ thư mục dự án -> PDF A4.

Cách dùng:  python3 build.py <thư-mục-dự-án> [đường-dẫn-pdf-đầu-ra]

Thư mục dự án gồm:
  ebook.json        thông số (xem example/ebook.json)
  content/*.html    nội dung, ghép theo thứ tự tên file (00-mo-dau.html, 01-chuong-1.html, ...)
  img/              ảnh minh hoạ (src="img/..." trong content)

build.py tự thêm: bìa, mục lục có số trang (2 lượt render), đầu trang/chân trang mọi trang.
Logo và dòng người biên soạn lấy từ ebook.json ("logo", "logo_dark", "byline").
Cần: playwright (chromium), pypdfium2, pypdf.
"""
import base64, html, json, pathlib, re, sys
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter

TPL = pathlib.Path(__file__).resolve().parent

P = pathlib.Path(sys.argv[1]).expanduser().resolve()
CFG = json.loads((P / "ebook.json").read_text(encoding="utf-8"))
OUT = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else CFG.get("output", P / "ebook.pdf")).expanduser()

TITLE = CFG["title"]
uri = lambda p: pathlib.Path(p).resolve().as_uri()

# ---------- nội dung ----------
body = "".join(f.read_text(encoding="utf-8") for f in sorted((P / "content").glob("*.html")))
body = re.sub(r"<!--CTA\s+(.*?)-->", "", body, flags=re.S)   # bỏ macro CTA cũ nếu còn trong nội dung

# ---------- mục lục ----------
entries = []  # (level, nhãn, chuỗi để dò trang)
for sec in re.findall(r'<section class="chapter[^"]*">(.*?)</section>', body, re.S):
    h1 = re.search(r"<h1>(.*?)</h1>", sec)
    num = re.search(r'<div class="num">(.*?)</div>', sec)
    if h1:
        entries.append(("ch", f"{num.group(1)} · {h1.group(1)}" if num else h1.group(1), h1.group(1)))
        entries += [("sec", h2, h2) for h2 in re.findall(r"<h2>(.*?)</h2>", sec)]
    else:
        entries += [("ch", h2, h2) for h2 in re.findall(r"<h2>(.*?)</h2>", sec)]

def toc_html(pages):
    return "\n".join(f'<div class="row {l}"><span>{lab}</span><span class="dots"></span><span class="pg">{pg}</span></div>'
                     for (l, lab, _), pg in zip(entries, pages))

def norm(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()

def page_html(inner, css_files=("style.css",), extra_css=""):
    links = "".join(f'<link rel="stylesheet" href="{uri(TPL / c)}">' for c in css_files)
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>{TITLE}</title>
{links}<style>{extra_css}{CFG.get("extra_css", "")}</style></head><body>{inner}</body></html>"""

# ---------- đầu trang / chân trang ----------
_s = html.escape(CFG.get("series") or "")
if CFG.get("logo"):   # logo ở đầu trang (header của Chrome cần ảnh nhúng base64)
    _l = base64.b64encode(pathlib.Path(CFG["logo"]).read_bytes()).decode()
    _s = f'<img src="data:image/png;base64,{_l}" style="height:14px;vertical-align:middle;margin-right:6px">{_s}'
_b = html.escape(CFG.get("byline") or "")
HEADER = f"""<div style="width:100%;padding:0 18mm;font-family:Helvetica,Arial,sans-serif;-webkit-print-color-adjust:exact">
<div style="display:flex;align-items:center;justify-content:space-between;padding-bottom:5px;border-bottom:1px solid #e3e7ef">
<span style="font-size:10px;font-weight:800;color:#0b2a5b">{_s}</span>
<span style="font-size:8.5px;color:#5b6475;letter-spacing:.3px;white-space:nowrap">{TITLE}</span></div>
<div style="height:2px;width:60px;background:linear-gradient(90deg,#2f6bff,#38c6f4)"></div></div>"""
FOOTER = f"""<div style="width:100%;padding:0 18mm;font-family:Helvetica,Arial,sans-serif;-webkit-print-color-adjust:exact">
<div style="display:flex;align-items:center;justify-content:space-between;border-top:1px solid #e3e7ef;padding-top:5px;font-size:8.5px;color:#5b6475">
<span style="font-weight:700;color:#0b2a5b">{_b}</span>
<span>{html.escape(CFG.get("footer_note") or "")}</span>
<span style="font-weight:700;color:#0b2a5b"><span class="pageNumber"></span></span></div></div>"""

# ---------- bìa ----------
cv = CFG.get("cover", {})
if cv.get("image"):
    bg = f'<img class="poster" src="{cv["image"]}">'
else:
    imgs = "".join('<img src="%s">' % i for i in cv.get("images", []))
    bg = f'<div class="mosaic">{imgs}</div>'
_lg = CFG.get("logo_dark") or CFG.get("logo")
TOP = (f'<div class="top">{f"<img src={chr(34)}{uri(_lg)}{chr(34)} style={chr(34)}height:30px;width:auto{chr(34)}>" if _lg else ""}'
       f'<span>{html.escape(CFG.get("series") or "")}</span></div>')
COVER = f"""<div class="cover">{bg}<div class="shade"></div>
 {TOP}
 <div class="main">
  <div class="kicker">{cv.get("kicker", "")}</div>
  <h1>{cv.get("title_html", TITLE)}</h1>
  <p>{cv.get("subtitle_html", "")}</p>
  <div class="bar"></div>
  <div class="by">{_b}{f'<br><span>{cv["source"]}</span>' if cv.get("source") else ""}</div>
 </div>
 <div class="foot"></div>
</div>"""

def render(pg, htmlstr, path, hf=True):
    f = P / "_tmp.html"
    f.write_text(htmlstr, encoding="utf-8")
    pg.goto(f.as_uri(), wait_until="networkidle")
    pg.evaluate("document.fonts.ready")
    opts = dict(path=str(path), prefer_css_page_size=True, print_background=True)
    if hf:
        opts.update(display_header_footer=True, header_template=HEADER, footer_template=FOOTER)
    pg.pdf(**opts)

with sync_playwright() as p:
    b = None
    for kw in ({}, {"channel": "chromium"}, {"channel": "chrome"}):  # Chromium của Playwright, rồi Google Chrome có sẵn
        try:
            b = p.chromium.launch(**kw)
            break
        except Exception:
            continue
    if b is None:
        sys.exit("Không mở được Chromium/Chrome. Cài: python3 -m playwright install chromium")
    pg = b.new_page()
    # Lượt 1: render với số trang giả để tìm vị trí thật của từng mục
    render(pg, page_html(body.replace("<!--TOC-->", toc_html(["00"] * len(entries)))), P / "_pass1.pdf")
    doc = pdfium.PdfDocument(str(P / "_pass1.pdf"))
    texts = [re.sub(r"\s+", " ", doc[i].get_textpage().get_text_range()) for i in range(len(doc))]
    toc_end = next((i for i, t in enumerate(texts) if "Mục lục" in t), 0)
    start = toc_end + 1
    if entries:
        k1 = norm(entries[0][2])
        while start < len(texts) and k1 not in texts[start]:
            start += 1
    pages, cur = [], start
    for _, _, key in entries:
        k = norm(key)
        found = next((i for i in range(cur, len(texts)) if k in texts[i]), None)
        if found is None:
            print("KHÔNG TÌM THẤY TRONG PDF:", k); pages.append("–"); continue
        pages.append(str(found + 1)); cur = found  # khớp số ở footer (bìa không đánh số)
    doc.close()
    # Lượt 2: render thật
    render(pg, page_html(body.replace("<!--TOC-->", toc_html(pages))), P / "_body.pdf")
    render(pg, page_html(COVER, ("style.css", "cover.css")), P / "_cover.pdf", hf=False)
    b.close()

w = PdfWriter()
for part in ["_cover.pdf", "_body.pdf"]:
    for page in PdfReader(str(P / part)).pages:
        w.add_page(page)
w.add_metadata({"/Title": TITLE, "/Author": CFG.get("byline") or "", "/Subject": CFG.get("series") or ""})
OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, "wb") as fh:
    w.write(fh)
for f in ["_tmp.html", "_pass1.pdf", "_body.pdf", "_cover.pdf"]:
    (P / f).unlink(missing_ok=True)
print("OK:", OUT, "| số trang:", len(PdfReader(str(OUT)).pages), "| MB:", round(OUT.stat().st_size / 1e6, 1))
