#!/usr/bin/env python3
"""Build website data from Pages CMS JSON content."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
site = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))

# Keep the three original starter gallery entries, then include every CMS project.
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

site["projects"] = sorted(
    projects,
    key=lambda item: (int(item.get("order", 999)), item.get("title", "").lower())
)

payload = json.dumps(site, ensure_ascii=False)
payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
(ROOT / "site-data.js").write_text("window.SITE = " + payload + ";\n", encoding="utf-8")
print(f"Built {len(site['projects'])} published project entries")
