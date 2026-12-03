#!/usr/bin/env python3
"""Build Pages CMS content and optimize large displayed photos for GitHub Pages."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
site = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))

# Retain the original CMS image paths and files. Optimized images are generated
# only for the published site's output; CMS JSON remains editable as before.
def optimized_image(value):
    if not isinstance(value, str) or not value.startswith("/media/"):
        return value
    source = (ROOT / value.lstrip("/")).resolve()
    media_root = (ROOT / "media").resolve()
    if not source.is_relative_to(media_root) or not source.is_file():
        return value
    if source.suffix.lower() not in {".jpg", ".jpeg", ".png"} or source.stat().st_size < 300_000:
        return value
    target = source.with_name(source.stem + "-optimized.webp")
    try:
        from PIL import Image, ImageOps
        with Image.open(source) as original:
            image = ImageOps.exif_transpose(original)
            image.thumbnail((1920, 1920), Image.Resampling.LANCZOS)
            if image.mode not in ("RGB", "RGBA"):
                image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
            image.save(target, "WEBP", quality=80, method=5)
        if target.stat().st_size >= source.stat().st_size:
            target.unlink(missing_ok=True)
            return value
        return "/" + target.relative_to(ROOT).as_posix()
    except (ImportError, OSError, ValueError) as error:
        print(f"Keeping original image {value}: {error}")
        return value

for field in ("hero_image", "about_image", "logo_image"):
    site[field] = optimized_image(site.get(field))

projects = []
for filename in ("kitchen.json", "living.json", "wardrobe.json"):
    path = ROOT / filename
    if path.exists():
        item = json.loads(path.read_text(encoding="utf-8"))
        if item.get("published", True):
            projects.append(item)

cms_projects = ROOT / "content" / "projects"
if cms_projects.exists():
    for path in sorted(cms_projects.glob("*.json")):
        item = json.loads(path.read_text(encoding="utf-8"))
        if item.get("published", True):
            projects.append(item)

for project in projects:
    project["image"] = optimized_image(project.get("image"))
    if isinstance(project.get("gallery"), list):
        project["gallery"] = [optimized_image(p) for p in project["gallery"]]

site["projects"] = sorted(
    projects,
    key=lambda item: (int(item.get("order", 999)), item.get("title", "").lower())
)
payload = json.dumps(site, ensure_ascii=False)
payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
(ROOT / "site-data.js").write_text("window.SITE = " + payload + ";\n", encoding="utf-8")
import hashlib
version = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
html_path = ROOT / "index.html"
html = html_path.read_text(encoding="utf-8")
import re
html = re.sub(r'src="site-data\.js(?:\?v=[^"]*)?"', f'src="site-data.js?v={version}"', html)
html_path.write_text(html, encoding="utf-8")
print(f"Built {len(site['projects'])} published project entries; data version {version}")
