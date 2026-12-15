"""Soạn đề (phần nghe/đọc, audio, câu hỏi, nhập nhiều câu) và thống kê từng câu, dùng chung cho
bài kiểm tra khóa học (GV) và test thử / luyện đề (admin) — server.js dòng 3992–4331, 4630–4668.
AI tạo câu hỏi nằm ở routers/ai.py."""
from __future__ import annotations

import io
import json
import math
import re

from fastapi import APIRouter, Request
from fastapi.responses import Response

from .. import db, security
from .. import jsutil as js
from ..courses import COURSE_PENDING_MESSAGE
from ..ai_support import PROMPTS, ai_list, ai_text, is_id
from .. import ai_support as aisup
from ..exams import QUESTION_TYPES, BULK_QUESTION_LIMIT, SECTION_TYPES, TEST_KINDS, load_test_content, parse_question_input, question_stats
from ..question_import import parse_rows, read_sheet
from ..files import get_file, AUDIO_DIR, AUDIO_EXTS, AUDIO_MAX_MB, receive_media, remove_audio_file
from ..http import HTTPError, body, err, ok
from ..learning import js_round, parse_duration_seconds

router = APIRouter()

BASES = {"course": "/api/gv/tests/{test_id}", "admin": "/api/admin/admin-tests/{test_id}"}


GENERATE_LEVELS = PROMPTS["GENERATE_LEVELS"]


def generated_to_import_items(questions) -> list[dict]:
    """Câu AI tạo → dạng xem trước giống nhập từ file; câu không hợp lệ thành dòng lỗi."""
    items = []
    for i, g in enumerate((questions if isinstance(questions, list) else [])[:20]):
        g = g if isinstance(g, dict) else {}
        qtype = g.get("question_type")
        b = {"question_type": qtype, "question_text": ai_text(g.get("question_text"), 1500)}
        if qtype == "mcq":
            opts = [re.sub(r"^[A-Da-d][.)]\s+", "", o) for o in ai_list(g.get("options"), 4, 500)]
            for idx, l in enumerate("abcd"):
                b["option_" + l] = opts[idx] if idx < len(opts) else ""
            b["correct_answer"] = js.string(g.get("correct_answer") or "").strip().upper()[:1]
        elif qtype == "tfng":
            b["correct_answer"] = re.sub(r"[\s-]+", "_", js.string(g.get("correct_answer") or "").strip().upper())
        else:
            b["accepted_answers"] = ai_list(g.get("accepted_answers"), 3, 200)
        parsed = parse_question_input(b)
        if parsed.get("error"):
            items.append({"line": i + 1, "error": f"Câu AI tạo chưa hợp lệ: {parsed['error']}"})
            continue
        accepted = parsed.pop("accepted_answers", None)
        items.append({"line": i + 1, "question": {**parsed, "accepted_answers": json.loads(accepted) if accepted else None}})
    return items


async def require_editor(request: Request, kind: str, test_id: str) -> None:
    """GV chỉ sửa bài kiểm tra thuộc khóa mình dạy; test thử / luyện đề do admin sửa."""
    if kind == "course":
        user = security.role_required(request, "gv")
        t = await db.query_one("SELECT t.id, c.status FROM tests t JOIN courses c ON c.id=t.course_id WHERE t.id=? AND c.teacher_id=?",
                               [test_id, user["id"]])
        if not t:
            raise HTTPError("Không có quyền", 403)
        if t["status"] == "pending" and request.method != "GET":
            raise HTTPError(COURSE_PENDING_MESSAGE, 409)
    else:
        security.role_required(request, "admin")
        if not await db.query_one("SELECT id FROM admin_tests WHERE id=?", [test_id]):
            raise HTTPError("Không tìm thấy đề", 404)


async def require_section(kind: str, test_id: str, sid: str) -> dict:
    section = await db.query_one(f"SELECT id, type, audio_path FROM test_sections WHERE id=? AND {TEST_KINDS[kind]['fk']}=?", [sid, test_id])
    if not section:
        raise HTTPError("Không tìm thấy phần này", 404)
    return section


async def sync_question_count(kind: str, test_id) -> None:
    k = TEST_KINDS[kind]
    await db.query(f"UPDATE {k['tests']} SET num_questions=(SELECT COUNT(*) FROM {k['questions']} WHERE {k['fk']}=?) WHERE id=?", [test_id, test_id])


def _register(kind: str) -> None:
    base = BASES[kind]
    k = TEST_KINDS[kind]

    async def content(request: Request, test_id: str):
        await require_editor(request, kind, test_id)
        return ok(await load_test_content(kind, test_id, True))

    async def add_section(request: Request, test_id: str):
        await require_editor(request, kind, test_id)
        b = await body(request)
        stype = b.get("type")
        if stype not in SECTION_TYPES:
            return err("Loại phần không hợp lệ")
        next_order = (await db.query_one(f"SELECT COALESCE(MAX(order_num), 0) + 1 AS next_order FROM test_sections WHERE {k['fk']}=?",
                                         [test_id]))["next_order"]
        title = js.string(b.get("title") or "").strip()[:200] or f"Phần {next_order} – {'Nghe' if stype == 'listening' else 'Đọc'}"
        r = await db.query(f"INSERT INTO test_sections ({k['fk']}, type, title, order_num) VALUES (?,?,?,?) RETURNING id",
                           [test_id, stype, title, next_order])
        return ok({"id": r.insert_id}, 201)

    async def update_section(request: Request, test_id: str, sid: str):
        await require_editor(request, kind, test_id)
        section = await require_section(kind, test_id, sid)
        b = await body(request)

        def text(v):
            return js.string(v).strip() or None
        plays_n = js.number(b.get("max_plays")) if "max_plays" in b else float("nan")
        plays = js_round(plays_n) if math.isfinite(plays_n) else None
        title = text(b.get("title"))
        await db.query("UPDATE test_sections SET title=?, instructions=?, passage=?, transcript=?, max_plays=? WHERE id=?",
                       [title[:200] if title else None, text(b.get("instructions")), text(b.get("passage")), text(b.get("transcript")),
                        plays if plays is not None and 0 <= plays <= 10 else 0, section["id"]])
        return ok()

    async def delete_section(request: Request, test_id: str, sid: str):
        await require_editor(request, kind, test_id)
        section = await require_section(kind, test_id, sid)
        await db.query("DELETE FROM test_sections WHERE id=?", [section["id"]])
        remove_audio_file(section["audio_path"])
        await sync_question_count(kind, test_id)
        return ok()

    async def upload_audio(request: Request, test_id: str, sid: str):
        await require_editor(request, kind, test_id)
        section = await require_section(kind, test_id, sid)
        if section["type"] != "listening":
            return err("Chỉ phần nghe mới có audio")
        received = await receive_media(request, field="audio", directory=AUDIO_DIR, exts=AUDIO_EXTS, max_mb=AUDIO_MAX_MB,
                                       label="audio", prefix=f"sec{sid}")
        if not received:
            return err("Chưa chọn file audio")
        name, size = received
        duration = parse_duration_seconds((await body(request)).get("duration_seconds"))
        try:
            await db.query("UPDATE test_sections SET audio_path=?, audio_size=?, audio_duration=? WHERE id=?", [name, size, duration, section["id"]])
        except Exception:
            remove_audio_file(name)
            raise
        remove_audio_file(section["audio_path"])
        return ok({"audio_size": size, "audio_duration": duration}, 201)

    async def delete_audio(request: Request, test_id: str, sid: str):
        await require_editor(request, kind, test_id)
        section = await require_section(kind, test_id, sid)
        await db.query("UPDATE test_sections SET audio_path=NULL, audio_size=NULL, audio_duration=NULL WHERE id=?", [section["id"]])
        remove_audio_file(section["audio_path"])
        return ok()

    async def add_question(request: Request, test_id: str):
        await require_editor(request, kind, test_id)
        b = await body(request)
        q = parse_question_input(b)
        if "error" in q:
            return err(q["error"])
        n = js.number(b.get("section_id")) if "section_id" in b else float("nan")
        section_id = int(n) if math.isfinite(n) and n else None
        if section_id and not await db.query_one(f"SELECT id FROM test_sections WHERE id=? AND {k['fk']}=?", [section_id, test_id]):
            return err("Phần được chọn không thuộc đề này")
        next_order = (await db.query_one(
            f"""SELECT COALESCE(MAX(order_num), 0) + 1 AS next_order FROM {k['questions']}
                WHERE {k['fk']}=? AND section_id IS NOT DISTINCT FROM ?::int""", [test_id, section_id]))["next_order"]
        r = await db.query(
            f"""INSERT INTO {k['questions']} ({k['fk']}, section_id, question_type, question_text, option_a, option_b, option_c, option_d,
                                              correct_answer, accepted_answers, order_num)
                VALUES (?,?,?,?,?,?,?,?,?,?,?) RETURNING id""",
            [test_id, section_id, q["question_type"], q["question_text"], q["option_a"], q["option_b"], q["option_c"], q["option_d"],
             q["correct_answer"], q["accepted_answers"], next_order])
        await sync_question_count(kind, test_id)
        return ok({"id": r.insert_id}, 201)

    async def import_template(request: Request, test_id: str):
        await require_editor(request, kind, test_id)
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Câu hỏi"
        for row in [["Dạng câu", "Câu hỏi", "A", "B", "C", "D", "Đáp án"],
                    ["Trắc nghiệm", "She ___ to school every day.", "go", "goes", "going", "gone", "B"],
                    ["Trắc nghiệm", 'What does "ubiquitous" mean?', "Rare", "Present everywhere", "", "", "B"],
                    ["Đúng/Sai", "Coffee was first grown in England.", "", "", "", "", "False"],
                    ["Điền từ", "The man will stay at ___ Hotel.", "", "", "", "", "Grand | The Grand"]]:
            ws.append(row)
        for col, width in zip("ABCDEFG", [14, 50, 20, 20, 20, 20, 22]):
            ws.column_dimensions[col].width = width
        guide = wb.create_sheet("Hướng dẫn")
        for row in [
            ["Cột", "Cách điền"],
            ["Dạng câu", "Trắc nghiệm, Đúng/Sai hoặc Điền từ. Bỏ trống thì hệ thống tự nhận: có cột A, B là trắc nghiệm; đáp án True/False/Not Given là Đúng/Sai; còn lại là điền từ."],
            ["Câu hỏi", "Nội dung câu hỏi. Câu điền từ dùng ___ (ba dấu gạch dưới) để đánh dấu chỗ trống."],
            ["A, B, C, D", "Chỉ dùng cho trắc nghiệm. Cần ít nhất A và B; C, D có thể bỏ trống."],
            ["Đáp án", "Trắc nghiệm: một chữ A, B, C hoặc D. Đúng/Sai: True, False hoặc Not Given (hoặc Đúng, Sai, Không có thông tin). Điền từ: các đáp án được chấp nhận cách nhau bằng dấu |, ví dụ: 3 | three."],
            ["Lưu ý", "Giữ nguyên dòng tiêu đề, mỗi dòng là một câu hỏi. Khi nhập, chọn thêm vào câu hỏi lẻ hoặc vào một phần nghe/đọc đã tạo; audio và bài đọc vẫn thêm trong trình soạn đề. Sau khi tải lên, bạn được xem trước từng câu trước khi thêm."],
        ]:
            guide.append(row)
        guide.column_dimensions["A"].width = 14
        guide.column_dimensions["B"].width = 110
        buf = io.BytesIO()
        wb.save(buf)
        return Response(buf.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="mau-nhap-cau-hoi.xlsx"'})

    async def import_file(request: Request, test_id: str):
        """Đọc file Excel/CSV để xem trước, chưa lưu gì. Form-data: file=<.xlsx|.xls|.csv>, tối đa 5 MB."""
        await require_editor(request, kind, test_id)
        file = await get_file(request, "file")
        if file and not re.search(r"\.(xlsx|xls|csv)$", file.filename, re.I):
            return err("Chỉ chấp nhận file .xlsx, .xls, .csv")
        if not file:
            return err("Chưa chọn file")
        data = await file.read(5 * 1024 * 1024 + 1)
        if len(data) > 5 * 1024 * 1024:
            return err("File tối đa 5 MB")
        try:
            rows = read_sheet(file.filename, data)
        except ValueError:
            return err("Không đọc được file, hãy lưu lại dưới dạng .xlsx rồi thử lại")
        items = parse_rows(rows)
        if not items:
            return err("File không có câu hỏi nào. Hãy dùng file mẫu và giữ nguyên dòng tiêu đề")
        if len(items) > BULK_QUESTION_LIMIT:
            return err(f"Mỗi lần nhập tối đa {BULK_QUESTION_LIMIT} câu")
        return ok({"items": items})

    async def generate(request: Request, test_id: str):
        """AI tạo câu hỏi để xem trước rồi mới thêm (qua route bulk).
        Body: { section_id | null, topic, count: 1-15, types: ['mcq','tfng','fill'], level: 'Cơ bản' | 'Trung cấp' | 'Nâng cao' }"""
        await require_editor(request, kind, test_id)
        user = security.auth_required(request)
        b = await body(request)
        count = js.number(b.get("count")) if b.get("count") is not None else math.nan
        types = [t for t in dict.fromkeys(t for t in (b.get("types") if isinstance(b.get("types"), list) else []) if isinstance(t, str))
                 if t in QUESTION_TYPES]
        topic = b["topic"].strip() if isinstance(b.get("topic"), str) else ""
        level = b["level"] if isinstance(b.get("level"), str) and b["level"] in GENERATE_LEVELS else "Trung cấp"
        if not js.is_integer(count) or count < 1 or count > 15:
            return err("Số câu từ 1 đến 15")
        count = int(count)
        if not types:
            return err("Chọn ít nhất một dạng câu hỏi")
        if len(topic) > 6000:
            return err("Chủ đề hoặc tài liệu tối đa 6000 ký tự")
        section_id = b.get("section_id")
        section = None
        if section_id is not None and section_id != "":
            if not is_id(section_id):
                return err("Phần được chọn không hợp lệ")
            section = await db.query_one(
                f"SELECT id, type, title, instructions, passage, transcript FROM test_sections WHERE id=? AND {k['fk']}=?", [section_id, test_id])
            if not section:
                return err("Phần được chọn không thuộc đề này hoặc đã bị xóa")
        listening = bool(section) and section["type"] == "listening"
        material = str((section["transcript"] if listening else section["passage"]) or "").strip() if section else ""
        if section and not material and not topic:
            return err("Phần nghe chưa có lời thoại (transcript). Hãy nhập transcript trong trình soạn đề hoặc ghi chủ đề để AI tạo câu hỏi."
                       if listening else "Phần đọc chưa có bài đọc. Hãy thêm bài đọc hoặc ghi chủ đề để AI tạo câu hỏi.")
        if not section and len(topic) < 5:
            return err("Nhập chủ đề hoặc nội dung để AI tạo câu hỏi")
        await aisup.require_available(user, "generate")
        test = await db.query_one(f"SELECT title FROM {k['tests']} WHERE id=?", [test_id])
        existing = await db.query(
            f"SELECT question_text FROM {k['questions']} WHERE {k['fk']}=? AND section_id IS NOT DISTINCT FROM ? ORDER BY order_num, id LIMIT 40",
            [test_id, section["id"] if section else None])
        type_names = {"mcq": "trắc nghiệm 4 lựa chọn (mcq)", "tfng": "True/False/Not Given (tfng)", "fill": "điền từ (fill)"}
        if section:
            where = (f"Câu hỏi dành cho phần {'nghe' if listening else 'đọc'}{' \"' + section['title'] + '\"' if section['title'] else ''}"
                     f"{'. Hướng dẫn: ' + section['instructions'] if section['instructions'] else ''}")
        else:
            where = "Câu hỏi lẻ (không kèm bài đọc hay audio)"
        existing_text = ("Các câu đã có, không lặp lại:\n" + "\n".join("- " + str(q["question_text"])[:160] for q in existing)) if existing else ""
        material_text = f"{'Lời thoại' if listening else 'Bài đọc'}:\n{material[:12000]}" if material else ""
        topic_text = f"Yêu cầu, chủ đề của giảng viên:\n{topic}" if topic else ""
        prompt = (f"Đề: {test['title']}\nCần tạo: {count} câu hỏi, trình độ {level} {GENERATE_LEVELS[level]}\n"
                  f"Dạng câu được dùng: {', '.join(type_names[t] for t in types)}{' (chia tương đối đều giữa các dạng)' if len(types) > 1 else ''}\n"
                  f"{where}\n{existing_text}\n\n<tai_lieu>\n{material_text}\n{topic_text}\n</tai_lieu>")

        def mock(_):
            items = []
            for i in range(count):
                t = types[i % len(types)]
                if t == "mcq":
                    items.append({"question_type": "mcq", "question_text": f"AI question {i + 1}: What is the main idea?",
                                  "options": ["A. First", "Second", "Third", "Fourth"], "correct_answer": "B", "accepted_answers": []})
                elif t == "tfng":
                    items.append({"question_type": "tfng", "question_text": f"AI statement {i + 1}.", "options": [], "correct_answer": "not given", "accepted_answers": []})
                else:
                    items.append({"question_type": "fill", "question_text": f"AI gap {i + 1}: The meeting is on ___.", "options": [],
                                  "correct_answer": "", "accepted_answers": ["Monday", "monday"]})
            items.append({"question_type": "mcq", "question_text": "Câu lỗi thiếu đáp án", "options": ["x", "y"], "correct_answer": "D", "accepted_answers": []})
            return {"questions": items}

        result = await aisup.run(user, "generate", {"system": PROMPTS["GENERATE_SYSTEM"], "prompt": prompt, "schema": PROMPTS["GENERATE_SCHEMA"],
                                                    "thinking": "medium", "max_output_tokens": 12000, "mock": mock})
        data = result["data"] if isinstance(result["data"], dict) else {}
        items = generated_to_import_items(data.get("questions"))
        if not items:
            return err("Trợ lý AI chưa tạo được câu hỏi nào, hãy thử lại hoặc ghi rõ yêu cầu hơn.", 502)
        return ok({"items": items})

    async def bulk_questions(request: Request, test_id: str):
        """Thêm nhiều câu một lần; mọi câu phải hợp lệ, lưu trong một transaction."""
        await require_editor(request, kind, test_id)
        b = await body(request)
        items = b.get("questions")
        if not isinstance(items, list) or not items:
            return err("Chưa có câu hỏi nào để thêm")
        if len(items) > BULK_QUESTION_LIMIT:
            return err(f"Mỗi lần nhập tối đa {BULK_QUESTION_LIMIT} câu")
        parsed = [parse_question_input(item if isinstance(item, dict) else {}) for item in items]
        errors = [{"index": i, "message": q["error"]} for i, q in enumerate(parsed) if "error" in q]
        if errors:
            return err(f"Có {len(errors)} câu chưa hợp lệ", 400, {"errors": errors})
        raw = b.get("section_id")
        section_id = None
        if raw is not None and raw != "":
            numeric = (isinstance(raw, (int, float)) and not isinstance(raw, bool)) or (isinstance(raw, str) and re.fullmatch(r"\d+", raw))
            n = float(raw) if numeric else float("nan")
            if not (math.isfinite(n) and n.is_integer() and n > 0):
                return err("Phần được chọn không hợp lệ")
            section_id = int(n)
        async with db.transaction() as conn:
            await conn.query(f"SELECT id FROM {k['tests']} WHERE id=? FOR UPDATE", [test_id])
            if section_id and not await conn.query_one(f"SELECT id FROM test_sections WHERE id=? AND {k['fk']}=?", [section_id, test_id]):
                raise HTTPError("Phần được chọn không thuộc đề này hoặc đã bị xóa")
            next_order = (await conn.query_one(
                f"""SELECT COALESCE(MAX(order_num), 0) + 1 AS next_order FROM {k['questions']}
                    WHERE {k['fk']}=? AND section_id IS NOT DISTINCT FROM ?::int""", [test_id, section_id]))["next_order"]
            values = []
            for i, q in enumerate(parsed):
                values += [test_id, section_id, q["question_type"], q["question_text"], q["option_a"], q["option_b"], q["option_c"],
                           q["option_d"], q["correct_answer"], q["accepted_answers"], next_order + i]
            await conn.query(
                f"""INSERT INTO {k['questions']} ({k['fk']}, section_id, question_type, question_text, option_a, option_b, option_c, option_d,
                                                  correct_answer, accepted_answers, order_num)
                    VALUES {','.join(['(?,?,?,?,?,?,?,?,?,?,?)'] * len(parsed))}""", values)
            await conn.query(f"UPDATE {k['tests']} SET num_questions=(SELECT COUNT(*) FROM {k['questions']} WHERE {k['fk']}=?) WHERE id=?",
                             [test_id, test_id])
        return ok({"imported": len(parsed)}, 201)

    async def delete_question(request: Request, test_id: str, q_id: str):
        await require_editor(request, kind, test_id)
        r = await db.query(f"DELETE FROM {k['questions']} WHERE id=? AND {k['fk']}=?", [q_id, test_id])
        if not r.affected_rows:
            return err("Không tìm thấy câu hỏi", 404)
        await sync_question_count(kind, test_id)
        return ok()

    router.add_api_route(f"{base}/content", content, methods=["GET"])
    router.add_api_route(f"{base}/sections", add_section, methods=["POST"])
    router.add_api_route(f"{base}/sections/{{sid}}", update_section, methods=["PUT"])
    router.add_api_route(f"{base}/sections/{{sid}}", delete_section, methods=["DELETE"])
    router.add_api_route(f"{base}/sections/{{sid}}/audio", upload_audio, methods=["POST"])
    router.add_api_route(f"{base}/sections/{{sid}}/audio", delete_audio, methods=["DELETE"])
    router.add_api_route(f"{base}/questions", add_question, methods=["POST"])
    router.add_api_route(f"{base}/questions/import-template", import_template, methods=["GET"])
    router.add_api_route(f"{base}/questions/import-file", import_file, methods=["POST"])
    router.add_api_route(f"{base}/questions/generate", generate, methods=["POST"])
    router.add_api_route(f"{base}/questions/bulk", bulk_questions, methods=["POST"])
    router.add_api_route(f"{base}/questions/{{q_id}}", delete_question, methods=["DELETE"])


_register("course")
_register("admin")


# ── Câu hỏi và thống kê riêng từng loại đề ───────────────────
@router.get("/api/admin/admin-tests/{id}/questions")
async def admin_test_questions(request: Request, id: str):
    security.role_required(request, "admin")
    return ok(await db.query("SELECT * FROM admin_questions WHERE admin_test_id=? ORDER BY order_num,id", [id]))


@router.delete("/api/admin/admin-tests/{id}/questions")
async def clear_admin_test_questions(request: Request, id: str):
    security.role_required(request, "admin")
    from ..courses import section_audio_files
    audio = await section_audio_files("admin_test_id=?", [id])
    await db.query("DELETE FROM test_sections WHERE admin_test_id=?", [id])
    await db.query("DELETE FROM admin_questions WHERE admin_test_id=?", [id])
    await db.query("UPDATE admin_tests SET num_questions=0 WHERE id=?", [id])
    for a in audio:
        remove_audio_file(a)
    return ok()


@router.get("/api/gv/tests/{id}/stats")
async def gv_test_stats(request: Request, id: str, scope: str | None = None):
    user = security.role_required(request, ["gv", "admin"])
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy bài kiểm tra", 404)
    test = await db.query_one(
        """SELECT t.id, t.title, t.pass_percent, c.id AS course_id, c.title AS course_title, c.teacher_id, l.title AS lecture_title
           FROM tests t JOIN courses c ON c.id=t.course_id LEFT JOIN lectures l ON l.id=t.lecture_id WHERE t.id=?""", [id])
    if not test or (user["role"] == "gv" and test["teacher_id"] != user["id"]):
        return err("Không tìm thấy bài kiểm tra", 404)
    info = {k: v for k, v in test.items() if k != "teacher_id"}
    return ok({"test": info, **(await question_stats("course", test["id"], scope))})


@router.get("/api/admin/admin-tests/{id}/stats")
async def admin_test_stats(request: Request, id: str, scope: str | None = None):
    security.role_required(request, "admin")
    if not re.fullmatch(r"\d+", id):
        return err("Không tìm thấy đề", 404)
    test = await db.query_one(
        """SELECT t.id, t.title, t.type, t.pass_percent, cat.name AS category_name
           FROM admin_tests t LEFT JOIN categories cat ON cat.id=t.category_id WHERE t.id=?""", [id])
    if not test:
        return err("Không tìm thấy đề", 404)
    return ok({"test": test, **(await question_stats("admin", test["id"], scope))})
