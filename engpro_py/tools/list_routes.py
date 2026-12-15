"""In ra mọi route của bản Python (mỗi dòng "METHOD path"), đọc từ chính ứng dụng FastAPI.
Dùng cho tools/route_map.py và tests/static-audit.js (AUDIT_SERVER=py)."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("SESSION_SECRET", "x" * 48)  # chỉ để nạp module, không chạy server


def routes() -> list[tuple[str, str]]:
    import importlib
    import pkgutil

    from app import main, routers
    found = set()
    mods = [importlib.import_module(f"app.routers.{m.name}") for m in pkgutil.iter_modules(routers.__path__)]
    for r in [r for mod in mods for r in mod.router.routes] + list(main.app.router.routes):
        for m in getattr(r, "methods", None) or []:
            if m != "HEAD":
                found.add((m, r.path))
    return sorted(found, key=lambda x: (x[1], x[0]))


if __name__ == "__main__":
    for method, path in routes():
        print(method, path)
