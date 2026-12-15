"""Bóc chữ trong tài liệu bài học để trợ lý AI bám đúng nội dung giảng viên đưa (server.js dòng 6295–6358)."""
from __future__ import annotations

import asyncio
import re
import sys
from pathlib import Path

from . import config, db

MATERIAL_TEXT_MAX = 20000   # mỗi tài liệu lưu tối đa bấy nhiêu ký tự
MATERIAL_PROMPT_MAX = 8000  # gửi cho AI tối đa bấy nhiêu ký tự mỗi lần hỏi


def extract_file_text(file_path: Path, filename: str | None) -> str:
    """Đọc chữ từ .docx, .pdf, .txt/.md/.csv. Định dạng không đọc được (ảnh, file quét, .doc cũ) trả chuỗi rỗng."""
    ext = Path(filename or str(file_path)).suffix.lower()
    try:
        if ext == ".docx":
            import mammoth
            with open(file_path, "rb") as f:
                return mammoth.extract_raw_text(f).value
        if ext == ".pdf":
            from pypdf import PdfReader
            return "\n".join((page.extract_text() or "") for page in PdfReader(file_path).pages)
        if ext in (".txt", ".md", ".csv"):
            return file_path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:  # noqa: BLE001
        print(f"Không đọc được tài liệu {filename}:", e, file=sys.stderr, flush=True)
    return ""


async def material_text(material: dict) -> str:
    """Bóc một lần rồi lưu vào materials.text_content, các lần hỏi sau dùng luôn."""
    if material.get("text_content") is not None:
        return material["text_content"]
    raw = await asyncio.to_thread(extract_file_text, config.ROOT / material["filepath"], material["filename"])
    text = re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", raw)).strip()[:MATERIAL_TEXT_MAX]
    await db.query("UPDATE materials SET text_content=? WHERE id=?", [text, material["id"]])
    return text


async def lecture_materials_text(lecture_id, course_id) -> dict:
    """Chữ trong tài liệu của bài giảng (ưu tiên tài liệu gắn thẳng vào bài, rồi tài liệu chung của khóa)."""
    rows = await db.query(
        """SELECT id, filename, filepath, text_content FROM materials
           WHERE lecture_id=? OR (lecture_id IS NULL AND course_id=?)
           ORDER BY (lecture_id IS NULL), id LIMIT 5""", [lecture_id, course_id])
    parts, used = [], 0
    for m in rows:
        text = await material_text(m)
        if not text:
            continue
        room = MATERIAL_PROMPT_MAX - used
        if room < 200:
            break
        piece = text[:room]
        used += len(piece)
        parts.append(f"### Tài liệu: {m['filename']}\n{piece}")
    return {"text": "\n\n".join(parts), "files": len(rows), "readable": len(parts)}


async def _extract_now(material_id: int) -> None:
    try:
        m = await db.query_one("SELECT id, filename, filepath, text_content FROM materials WHERE id=?", [material_id])
        if m:
            await material_text(m)
    except Exception as e:  # noqa: BLE001
        print("Không bóc được chữ trong tài liệu:", e, file=sys.stderr, flush=True)


def start_material_extraction(material_id: int) -> None:
    """Tải tài liệu lên xong thì bóc chữ ở nền, để lần hỏi đầu tiên không phải chờ."""
    task = asyncio.get_running_loop().create_task(_extract_now(material_id))
    _tasks.add(task)  # giữ tham chiếu để tác vụ không bị dọn giữa chừng
    task.add_done_callback(_tasks.discard)


_tasks: set = set()
