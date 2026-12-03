"""Bộ nhận diện của tài liệu: đọc từ thư mục `thuong-hieu/` của skill (brand.json, logo, mẫu ebook).

brand.json: {"name", "byline", "logo", "logo_dark", "footer_note"}; đường dẫn logo tương đối theo thư mục thuong-hieu/.
Bản thảo (ban-thao.json) có thể ghi đè: "byline", "logo", "logo_dark" (đường dẫn tương đối theo thư mục dự án).
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path


def _brand_dir() -> Path:
    """Thư mục nhận diện: biến BRAND_DIR nếu có, không thì thuong-hieu/ cạnh thư mục mã."""
    if os.environ.get("BRAND_DIR"):
        return Path(os.environ["BRAND_DIR"]).expanduser()
    return Path(__file__).resolve().parent.parent / "thuong-hieu"


SKILL_DIR = _brand_dir()
ASSETS = SKILL_DIR
EBOOK_TEMPLATE = SKILL_DIR / "templates" / "ebook"


@lru_cache(maxsize=1)
def brand() -> dict:
    path = SKILL_DIR / "brand.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def byline(doc: dict | None) -> str:
    """Dòng người/đơn vị biên soạn ở bìa và chân trang: bản thảo trước, rồi brand.json."""
    doc = doc or {}
    return doc["byline"] if doc.get("byline") is not None and "byline" in doc else brand().get("byline", "")


def custom_logo(doc: dict | None, work: Path | None, dark: bool = False) -> Path | None:
    """Logo cho nền sáng (logo) hoặc nền tối (logo_dark). Thứ tự: bản thảo, rồi brand.json; thiếu bản nào dùng bản còn lại."""
    keys = ("logo_dark", "logo") if dark else ("logo", "logo_dark")
    for src, base in (((doc or {}), work), (brand(), SKILL_DIR)):
        for k in keys:
            if src.get(k):
                p = Path(src[k]).expanduser()
                p = p if p.is_absolute() or base is None else Path(base) / p
                if p.exists():
                    return p
    return None


def closing(doc: dict) -> dict:
    """Slide/khối kết thúc."""
    c = (doc or {}).get("closing") or {}
    return {"title": c.get("title") or "Cảm ơn và hỏi đáp", "text": c.get("text") or doc.get("series") or ""}


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
