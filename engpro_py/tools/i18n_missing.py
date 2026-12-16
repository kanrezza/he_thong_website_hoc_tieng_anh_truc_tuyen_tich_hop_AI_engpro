"""Liệt kê chữ tiếng Việt chưa có bản dịch tiếng Anh trong app/locale/en/LC_MESSAGES/messages.po.

    uv run python tools/i18n_missing.py

Dựng mọi trang với dữ liệu mẫu rồi dịch như máy chủ. Không thấy được chữ do JavaScript thêm vào sau: với chữ đó,
mở trang ở chế độ English rồi gõ EngProI18n.missing() trong Console. Dòng nào là dữ liệu mẫu (tên người...) thì bỏ qua.
"""
import os
import re
import sys
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("SESSION_SECRET", "x" * 48)


def missing() -> dict[str, list[str]]:
    from app import i18n
    from app.templating import templates
    from tools.page_samples import USER, variants
    tr, out, seen = i18n.translator(), {}, set()
    for name, contexts in variants("Sample").items():
        if name.startswith("dashboard-"):
            continue   # hai bảng điều khiển chỉ có tiếng Việt
        for ctx in contexts or [{}]:
            for user in (None,) if "user" in ctx else (None, USER):
                page = tr.html(templates.get_template(f"pages/{name}.html").render({"active": "", "user": user, **ctx}))
                page = re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->", "", page, flags=re.DOTALL)
                texts = re.findall(r">([^<]+)<", page) + [m[3][1:-1] for m in i18n._ATTR.finditer(page)]
                for text in map(i18n.norm, map(unescape, texts)):
                    if i18n._VI.search(text) and text not in seen and text != "Tiếng Việt":
                        seen.add(text)
                        out.setdefault(name, []).append(text)
    return out


if __name__ == "__main__":
    found = missing()
    for name, texts in found.items():
        print(f"\n{name}.html")
        for text in texts:
            print("  " + text)
    print(f"\n{sum(map(len, found.values()))} đoạn chưa dịch.")
