"""Build app/static/css/app.css từ các lớp Tailwind dùng trong template và JS.

    uv run python tools/build_css.py           # build một lần
    uv run python tools/build_css.py --watch   # tự build lại khi sửa giao diện
    uv run python tools/build_css.py --check   # báo lỗi nếu app.css chưa được build lại

File app.css được lưu trong git nên chạy ứng dụng không cần bước này; chỉ cần khi thêm lớp Tailwind mới.
Lần đầu chạy, gói pytailwindcss tải bản Tailwind CLI chính thức (không cần Node).
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ["TAILWINDCSS_VERSION"] = "v3.4.17"  # cùng bản 3.4 mà cdn.tailwindcss.com phục vụ
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "app" / "static" / "css" / "app.css"


def build(out: Path, *extra: str) -> None:
    subprocess.run(["tailwindcss", "-c", str(ROOT / "tailwind/tailwind.config.js"), "-i", str(ROOT / "tailwind/input.css"),
                    "-o", str(out), "--minify", *extra], cwd=ROOT, check=True)


if __name__ == "__main__":
    if "--check" in sys.argv:
        with tempfile.TemporaryDirectory() as tmp:
            fresh = Path(tmp) / "app.css"
            build(fresh)
            if fresh.read_text() != OUT.read_text():
                sys.exit("app.css đã cũ, hãy chạy: uv run python tools/build_css.py")
        print("app.css đang khớp với giao diện.")
    else:
        build(OUT, *(["--watch"] if "--watch" in sys.argv else []))
