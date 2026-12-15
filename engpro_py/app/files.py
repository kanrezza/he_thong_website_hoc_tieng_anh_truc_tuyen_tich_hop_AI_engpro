"""Nhận tệp tải lên và trả tệp có kiểm tra quyền (thay cho multer và res.sendFile của server.js)."""
from __future__ import annotations

import os
import random
import re
import shutil
import string
import time
from pathlib import Path
from urllib.parse import quote

from fastapi import Request, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse

from . import config
from .http import HTTPError, err

UPLOADS = config.ROOT / "uploads"
MATERIAL_DIR = UPLOADS / "materials"
VIDEO_DIR = UPLOADS / "videos"
AUDIO_DIR = UPLOADS / "audio"
AVATAR_DIR = UPLOADS / "avatars"
CV_DIR = UPLOADS / "cv"

VIDEO_MAX_MB = int(os.environ.get("VIDEO_MAX_MB") or 0) or 500
VIDEO_EXTS = [".mp4", ".webm"]
AUDIO_MAX_MB = int(os.environ.get("AUDIO_MAX_MB") or 0) or 100
AUDIO_EXTS = [".mp3", ".m4a", ".wav", ".ogg"]
MATERIAL_MAX_MB = 50


def safe_ext(name) -> str:
    """Đuôi tệp an toàn để ghép vào tên lưu trên đĩa: chỉ chữ thường và số."""
    ext = re.sub(r"[^a-z0-9.]", "", os.path.splitext(str(name or ""))[1].lower())
    return ext if re.fullmatch(r"\.[a-z0-9]{1,10}", ext) else ""


def ext_of(name) -> str:
    return os.path.splitext(str(name or ""))[1].lower()


def rand36() -> str:
    """Tương đương Math.random().toString(36).slice(2)."""
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=11))


def now_ms() -> int:
    return int(time.time() * 1000)


def fix_upload_name(name) -> str:
    """Tên tệp tiếng Việt trong multipart: chuẩn hóa dạng dựng sẵn (NFC) như fixUploadName của bản Node."""
    import unicodedata
    return unicodedata.normalize("NFC", str(name or ""))


async def get_file(request: Request, field: str) -> UploadFile | None:
    if "multipart/form-data" not in request.headers.get("content-type", ""):
        return None
    form = await request.form()
    f = form.get(field)
    return f if f is not None and not isinstance(f, str) and getattr(f, "filename", "") else None


async def save_upload(file: UploadFile, directory: Path, filename: str, max_mb: int, label: str = "file") -> Path:
    """Chép tệp vào thư mục đích, vượt dung lượng thì xóa và báo lỗi 413 như mediaUploader của bản Node."""
    directory.mkdir(parents=True, exist_ok=True)
    dest = directory / os.path.basename(filename)
    limit = max_mb * 1024 * 1024
    size = 0
    await file.seek(0)
    with dest.open("wb") as out:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > limit:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPError(f"File {label} vượt quá dung lượng cho phép ({max_mb} MB)", 413)
            out.write(chunk)
    return dest


def remove_file_in(directory: Path, filename: str | None) -> None:
    if filename:
        (directory / os.path.basename(filename)).unlink(missing_ok=True)


def remove_video_file(filename):
    remove_file_in(VIDEO_DIR, filename)


def remove_audio_file(filename):
    remove_file_in(AUDIO_DIR, filename)


def remove_material_file(filepath):
    remove_file_in(MATERIAL_DIR, filepath)


def protected_file(path: Path, download_name: str | None = None, *, inline_pdf: bool = False,
                   allow_same_origin_frame: bool = False):
    """Tệp đã kiểm tra quyền: luôn tải về (PDF xem trực tiếp được), không cho chạy mã trong tệp."""
    if not path.is_file():
        return PlainTextResponse("Không tìm thấy file", 404)
    name = download_name or path.name
    disposition = "inline" if inline_pdf and path.suffix.lower() == ".pdf" else "attachment"
    ascii_name = re.sub(r'["\\]', "_", re.sub(r"[^\x20-\x7e]", "_", name))
    headers = {
        "Content-Disposition": f"{disposition}; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(name, safe='')}",
        "Content-Security-Policy": f"sandbox; frame-ancestors {chr(39) + 'self' + chr(39) if allow_same_origin_frame else chr(39) + 'none' + chr(39)}",
        "Cache-Control": "private, no-store",
    }
    resp = FileResponse(path, headers=headers)
    if allow_same_origin_frame:
        resp.headers["X-Frame-Options"] = "SAMEORIGIN"  # middleware header bảo mật giữ giá trị route đã đặt
    return resp


def media_file(directory: Path, filename: str):
    """Tệp media hỗ trợ HTTP Range (tua được), không cho cache công khai."""
    path = directory / os.path.basename(filename or "")
    if not filename or not path.is_file():
        return err("Không tìm thấy file", 404)
    return FileResponse(path, headers={"Cache-Control": "private, max-age=0", "Content-Disposition": "inline"})


def copy_file(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


async def receive_media(request: Request, *, field: str, directory: Path, exts: list[str], max_mb: int, label: str,
                        prefix: str) -> tuple[str, int] | None:
    """mediaUploader của bản Node: nhận một tệp video/audio, kiểm tra đuôi và dung lượng. Không có tệp thì None."""
    file = await get_file(request, field)
    if not file:
        return None
    ext = ext_of(file.filename)
    if ext not in exts:
        raise HTTPError(f"Chỉ chấp nhận {label} {', '.join(exts)}")
    name = f"{prefix}_{now_ms()}_{rand36()}{ext}"
    dest = await save_upload(file, directory, name, max_mb, label)
    return name, dest.stat().st_size
