"""Đọc nhiều câu hỏi lẻ từ các dòng của file Excel/CSV (phần dùng ở server của js/question-import.js).
Trình duyệt vẫn dùng js/question-import.js để xem trước văn bản dán vào; hai bên phải giữ cùng quy tắc."""
from __future__ import annotations

import csv
import io
import re
import unicodedata

LETTERS = ["A", "B", "C", "D"]
MAX_TEXT = 2000


def key(s) -> str:
    """Bỏ dấu tiếng Việt, chữ thường, chỉ giữ chữ và số: "Đáp án đúng" → "dapandung"."""
    t = unicodedata.normalize("NFD", "" if s is None else str(s))
    t = re.sub(r"[̀-ͯ]", "", t)
    t = re.sub(r"[đĐ]", "d", t).lower()
    return re.sub(r"[^a-z0-9]", "", t)


TYPE_ALIASES = {
    "mcq": ["mcq", "tracnghiem", "abcd", "multiplechoice"],
    "tfng": ["tfng", "dungsai", "dungsaikhongcothongtin", "truefalse", "truefalsenotgiven"],
    "fill": ["fill", "dientu", "dienvaochotrong", "gapfill", "completion"],
}
TFNG_ALIASES = {
    "TRUE": ["true", "t", "dung"],
    "FALSE": ["false", "f", "sai"],
    "NOT_GIVEN": ["notgiven", "ng", "khongcothongtin", "khongduathongtin"],
}
COLUMN_ALIASES = {
    "type": ["dangcau", "dang", "loai", "loaicau", "type", "questiontype"],
    "text": ["cauhoi", "noidung", "noidungcauhoi", "question", "questiontext"],
    "A": ["a", "optiona", "dapana"],
    "B": ["b", "optionb", "dapanb"],
    "C": ["c", "optionc", "dapanc"],
    "D": ["d", "optiond", "dapand"],
    "answer": ["dapan", "dapandung", "answer", "correctanswer", "correct"],
}


def find_alias(table: dict, value) -> str | None:
    k = key(value)
    return next((name for name, aliases in table.items() if k in aliases), None)


def build_question(raw: dict) -> dict:
    """Dựng câu hỏi từ phần thô { type?, text, options: {A..D}, starred: [], answer }."""
    text = str(raw.get("text") or "").strip()
    options = raw.get("options") or {}
    answer = str(raw.get("answer") or "").strip()
    has_options = any(options.get(l) for l in LETTERS)
    if not text:
        return {"error": "Thiếu nội dung câu hỏi"}
    if len(text) > MAX_TEXT:
        return {"error": f"Nội dung câu hỏi dài quá {MAX_TEXT} ký tự"}
    qtype = find_alias(TYPE_ALIASES, raw["type"]) if raw.get("type") else None
    if raw.get("type") and not qtype:
        return {"error": f"Không hiểu dạng câu \"{raw['type']}\" (dùng Trắc nghiệm, Đúng/Sai hoặc Điền từ)"}
    if not qtype:
        qtype = "mcq" if has_options else "tfng" if find_alias(TFNG_ALIASES, answer) else "fill"
    q: dict = {"question_type": qtype, "question_text": text}
    if qtype == "mcq":
        for l in LETTERS:
            q["option_" + l.lower()] = str(options.get(l) or "").strip() or None
        if not q["option_a"] or not q["option_b"]:
            return {"error": "Câu trắc nghiệm cần ít nhất đáp án A và B"}
        if not q["option_c"] and q["option_d"]:
            return {"error": "Có đáp án D nhưng thiếu đáp án C"}
        starred = raw.get("starred") or []
        if len(starred) > 1:
            return {"error": "Chỉ đánh dấu * cho một đáp án đúng"}
        m = re.match(r"^\(?\s*([A-D])(?![A-Za-z0-9])", answer, re.I) if answer else None
        letter = m.group(1).upper() if m else ""
        if answer and not letter:
            return {"error": f"Đáp án \"{answer}\" không hợp lệ, hãy ghi một chữ A, B, C hoặc D"}
        if letter and starred and starred[0] != letter:
            return {"error": f"Dấu * ở {starred[0]} khác với dòng Đáp án {letter}"}
        q["correct_answer"] = letter or (starred[0] if starred else None)
        if not q["correct_answer"]:
            return {"error": 'Thiếu đáp án đúng (thêm dòng "Đáp án: B" hoặc dấu * trước đáp án)'}
        if not q["option_" + q["correct_answer"].lower()]:
            return {"error": f"Đáp án đúng là {q['correct_answer']} nhưng chưa có nội dung đáp án {q['correct_answer']}"}
    elif qtype == "tfng":
        if not answer:
            return {"error": "Thiếu đáp án (True, False hoặc Not Given)"}
        q["correct_answer"] = find_alias(TFNG_ALIASES, answer)
        if not q["correct_answer"]:
            return {"error": f"Đáp án \"{answer}\" không hợp lệ, hãy ghi True, False hoặc Not Given"}
    else:
        accepted = list(dict.fromkeys(a for a in (x.strip() for x in answer.split("|")) if a))
        if not accepted:
            return {"error": "Thiếu đáp án (nhiều đáp án được chấp nhận thì cách nhau bằng dấu |)"}
        q["accepted_answers"] = accepted
    return {"question": q}


def parse_rows(rows: list[dict]) -> list[dict]:
    items = []
    for i, row in enumerate(rows or []):
        values = {}
        for header, value in row.items():
            hk = key(header)
            field = next((f for f, aliases in COLUMN_ALIASES.items() if hk in aliases), None)
            if field:
                values[field] = str("" if value is None else value).strip()
        if not any(values.values()):
            continue
        built = build_question({"type": values.get("type"), "text": values.get("text"),
                                "options": {l: values.get(l) for l in LETTERS}, "answer": values.get("answer")})
        items.append({"line": i + 2, **built})  # dòng 1 là tiêu đề
    return items


# ── Đọc file thành các dòng { tiêu đề cột: giá trị } như XLSX.utils.sheet_to_json ──
def _cell_text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _rows_to_objects(table: list[list]) -> list[dict]:
    table = [[_cell_text(c) for c in row] for row in table]
    if not table:
        return []
    # Tiêu đề trùng được thêm hậu tố _1, _2 như SheetJS
    headers, out, seen = [], [], {}
    for h in table[0]:
        name = h if h not in seen else f"{h}_{seen[h]}"
        seen[h] = seen.get(h, 0) + 1
        headers.append(name)
    for row in table[1:]:
        if not any(c.strip() for c in row):
            continue  # sheet_to_json bỏ dòng trống
        out.append({h: (row[i] if i < len(row) else "") for i, h in enumerate(headers)})
    return out


def read_sheet(filename: str, data: bytes) -> list[dict]:
    """Đọc trang tính đầu tiên của .xlsx/.xls hoặc file .csv. Lỗi định dạng thì ném ValueError."""
    if filename.lower().endswith(".csv"):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("cp1252", errors="replace")
        text = text.lstrip("﻿")
        return _rows_to_objects(list(csv.reader(io.StringIO(text))))
    try:
        from python_calamine import CalamineWorkbook
        wb = CalamineWorkbook.from_filelike(io.BytesIO(data))
        return _rows_to_objects(wb.get_sheet_by_index(0).to_python(skip_empty_area=False))
    except Exception as e:  # noqa: BLE001
        raise ValueError(str(e)) from e
