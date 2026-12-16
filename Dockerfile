# Máy chủ EngPro (FastAPI). Chạy cùng PostgreSQL: xem docker-compose.yml
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never \
    PATH="/srv/engpro_py/.venv/bin:$PATH" PYTHONUNBUFFERED=1

WORKDIR /srv/engpro_py

# Cài thư viện trước để sửa mã nguồn không phải cài lại
COPY engpro_py/pyproject.toml engpro_py/uv.lock ./
RUN uv sync --locked --no-dev

RUN useradd --system --uid 10001 engpro
# chmod: file trên máy có thể chỉ chủ sở hữu đọc được
COPY --chmod=755 js /srv/js
COPY --chmod=755 engpro_py/app ./app
COPY --chmod=755 engpro_py/tools ./tools
# Volume mới sẽ lấy các file mẫu này và quyền ghi của người dùng engpro
COPY --chown=engpro uploads /srv/uploads
RUN for d in audio avatars cv materials videos; do mkdir -p "/srv/uploads/$d"; done && chown -R engpro /srv/uploads

USER engpro
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s \
    CMD ["python", "-c", "import os, urllib.request as r; r.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8080') + '/api/health', timeout=4)"]
CMD ["python", "-m", "app"]
