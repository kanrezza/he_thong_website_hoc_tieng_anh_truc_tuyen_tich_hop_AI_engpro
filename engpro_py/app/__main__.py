"""Chạy máy chủ EngPro: `uv run python -m app` (thêm --reload khi đang sửa mã).

Giống `node --env-file-if-exists=.env server.js` của bản Node:
- Nạp ../.env nếu có; biến đã đặt sẵn trong môi trường được ưu tiên hơn giá trị trong tệp.
- Cổng lấy từ PORT (mặc định 8080), nghe trên mọi địa chỉ (HOST, mặc định 0.0.0.0).
"""
import os
import sys
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


def main() -> None:
    if ENV_FILE.is_file():
        load_dotenv(ENV_FILE, override=False)
    reload = "--reload" in sys.argv[1:]
    uvicorn.run(
        "app.main:app",
        host=os.environ.get("HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT") or 8080),
        reload=reload,
        reload_dirs=[str(Path(__file__).parent)] if reload else None,
        proxy_headers=os.environ.get("TRUST_PROXY") in ("1", "true"),
        timeout_keep_alive=65,
    )


if __name__ == "__main__":
    main()
