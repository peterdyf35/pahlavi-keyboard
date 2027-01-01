#!/usr/bin/env python3
"""ساخت نسخهٔ تک‌فایل dist/index.html با فونت و هستهٔ جاسازی‌شده."""
import base64, pathlib
here = pathlib.Path(__file__).parent
font = base64.b64encode((here / "MehrabanBookPahlaviWeb-Rg.woff2").read_bytes()).decode()
core = (here / "core.js").read_text(encoding="utf-8").replace("export const", "const").replace("export function", "function")
html = (here / "template.html").read_text(encoding="utf-8")
model = (here / "model" / "model.json").read_text(encoding="utf-8")
lexicon = (here / "db" / "lexicon.json").read_text(encoding="utf-8")
html = html.replace("/*FONT_B64*/", font).replace("/*CORE_JS*/", core).replace("/*MODEL_JSON*/", model).replace("/*LEXICON_JSON*/", lexicon)
out = here / "dist" / "index.html"
out.parent.mkdir(exist_ok=True)
out.write_text(html, encoding="utf-8")
print(out, out.stat().st_size, "bytes")
