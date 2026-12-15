"""In JSON {"pages/x.html": "<html>..."} của các trang Jinja2 để tests/static-audit.js rà như trang HTML thường.

Mỗi trang được dựng cho cả khách lẫn học viên (và mọi trạng thái) rồi nối lại, để không sót nhánh {% if %} nào.
Không cần CSDL.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("SESSION_SECRET", "x" * 48)  # chỉ để nạp module, không chạy server


def pages() -> dict[str, str]:
    from app.templating import APP_DIR, templates
    from tools.page_samples import USER, variants
    samples, out = variants(), {}
    for f in sorted((APP_DIR / "templates" / "pages").glob("*.html")):
        template = templates.get_template(f"pages/{f.name}")
        html = "\n".join(template.render({"active": "", "user": user, **ctx})
                         for ctx in samples.get(f.stem, [{}]) for user in ((None,) if "user" in ctx else (None, USER)))
        out["index.html" if f.stem == "home" else f"pages/{f.name}"] = html
    return out


if __name__ == "__main__":
    json.dump(pages(), sys.stdout, ensure_ascii=False)
