"""Đề thi: nội dung đề, chấm bài, lượt làm bài giữ giờ ở server (server.js dòng 3852–3990, 4340–4720)."""
from __future__ import annotations

import json
import re
import secrets
import sys
from datetime import datetime, timedelta, timezone

from . import db
from . import jsutil as js
from .learning import _aware, complete_lecture, js_round, video_gate_message, week_due_at
from .security import parse_json_array

TEST_KINDS = {
    "course": {"tests": "tests", "questions": "questions", "results": "test_results", "answers": "test_answers", "fk": "test_id"},
    "admin": {"tests": "admin_tests", "questions": "admin_questions", "results": "admin_test_results",
              "answers": "admin_test_answers", "fk": "admin_test_id"},
}
SECTION_TYPES = ["listening", "reading"]
QUESTION_TYPES = ["mcq", "tfng", "fill"]
MCQ_ANSWERS = ["A", "B", "C", "D"]
TFNG_ANSWERS = ["TRUE", "FALSE", "NOT_GIVEN"]
BULK_QUESTION_LIMIT = 300
ATTEMPT_GRACE_S = 30


async def load_test_content(kind: str, test_id, with_answers: bool) -> dict:
    """Các phần và câu hỏi theo thứ tự làm bài; with_answers=False khi gửi đề cho học viên."""
    k = TEST_KINDS[kind]
    sections = await db.query(
        f"""SELECT id, type, title, instructions, passage, max_plays, order_num, audio_duration, audio_size,
                   audio_path IS NOT NULL AS has_audio {', transcript' if with_answers else ''}
            FROM test_sections WHERE {k['fk']}=? ORDER BY order_num, id""", [test_id])
    questions = await db.query(
        f"""SELECT q.id, q.section_id, q.question_type, q.question_text,
                   q.option_a, q.option_b, q.option_c, q.option_d, q.order_num
                   {', q.correct_answer, q.accepted_answers' if with_answers else ''}
            FROM {k['questions']} q LEFT JOIN test_sections s ON s.id = q.section_id
            WHERE q.{k['fk']}=?
            ORDER BY s.order_num NULLS LAST, s.id NULLS LAST, q.order_num, q.id""", [test_id])
    if with_answers:
        for q in questions:
            q["accepted_answers"] = parse_json_array(q["accepted_answers"]) if q["accepted_answers"] else None
    return {"sections": sections, "questions": questions}


def normalize_fill_answer(text) -> str:
    s = re.sub(r"\s+", " ", js.string(text).strip().lower())
    return re.sub(r"[.,;:!?]+$", "", s)


def grade_answers(questions: list, answers: dict) -> dict:
    correct = 0
    review = []
    for q in questions:
        raw = answers.get(str(q["id"]))
        chosen = raw.strip()[:200] if isinstance(raw, str) and raw.strip() else None
        ok = False
        if chosen and q["question_type"] == "fill":
            ok = any(normalize_fill_answer(a) == normalize_fill_answer(chosen) for a in (q["accepted_answers"] or []))
        elif chosen:
            ok = chosen.upper() == q["correct_answer"]
        if ok:
            correct += 1
        review.append({"id": q["id"], "question_type": q["question_type"], "chosen": chosen, "is_correct": ok,
                       "correct_answer": q["correct_answer"], "accepted_answers": q["accepted_answers"]})
    total = len(questions)
    return {"correct": correct, "total": total, "score": js_round(correct / total * 100) if total else 0, "review": review}


async def save_attempt(kind: str, *, user_id, test_id, score, correct, total, passed, review, due_at=None, is_late=False) -> int:
    k = TEST_KINDS[kind]
    async with db.transaction() as conn:
        if kind == "course":
            r = await conn.query(
                """INSERT INTO test_results (user_id, test_id, score, correct, total, passed, due_at, is_late)
                   VALUES (?,?,?,?,?,?,?,?) RETURNING id""",
                [user_id, test_id, score, correct, total, 1 if passed else 0, due_at, 1 if is_late else 0])
        else:
            r = await conn.query(
                f"INSERT INTO {k['results']} (user_id, {k['fk']}, score, correct, total, passed) VALUES (?,?,?,?,?,?) RETURNING id",
                [user_id, test_id, score, correct, total, 1 if passed else 0])
        if review:
            params = []
            for a in review:
                params += [r.insert_id, a["id"], a["chosen"], 1 if a["is_correct"] else 0]
            await conn.query(
                f"INSERT INTO {k['answers']} (result_id, question_id, chosen, is_correct) VALUES {','.join(['(?,?,?,?)'] * len(review))}",
                params)
        return r.insert_id


def parse_question_input(body: dict) -> dict:
    qtype = body.get("question_type") or "mcq"
    text = js.string(body.get("question_text") or "").strip()
    if qtype not in QUESTION_TYPES:
        return {"error": "Dạng câu hỏi không hợp lệ"}
    if not text:
        return {"error": "Thiếu nội dung câu hỏi"}
    q = {"question_type": qtype, "question_text": text, "option_a": None, "option_b": None, "option_c": None, "option_d": None,
         "correct_answer": None, "accepted_answers": None}
    if qtype == "mcq":
        for key in "abcd":
            q["option_" + key] = js.string(body.get("option_" + key) or "").strip() or None
        if not q["option_a"] or not q["option_b"]:
            return {"error": "Câu trắc nghiệm cần ít nhất đáp án A và B"}
        if not q["option_c"] and q["option_d"]:
            return {"error": "Điền đáp án C trước khi điền đáp án D"}
        if any(o and len(o) > 500 for o in (q["option_a"], q["option_b"], q["option_c"], q["option_d"])):
            return {"error": "Mỗi đáp án tối đa 500 ký tự"}
        answer = js.string(body.get("correct_answer") or "").upper()
        if answer not in MCQ_ANSWERS or not q["option_" + answer.lower()]:
            return {"error": "Chọn đáp án đúng trong các đáp án đã điền"}
        q["correct_answer"] = answer
    elif qtype == "tfng":
        answer = js.string(body.get("correct_answer") or "").upper()
        if answer not in TFNG_ANSWERS:
            return {"error": "Chọn đáp án True, False hoặc Not Given"}
        q["correct_answer"] = answer
    else:
        acc = body.get("accepted_answers")
        raw = acc if isinstance(acc, list) else js.string(acc or "").split("\n")
        accepted = list(dict.fromkeys(a for a in (js.string(x).strip() for x in raw) if a))
        if not accepted:
            return {"error": "Nhập ít nhất một đáp án được chấp nhận"}
        if any(len(a) > 200 for a in accepted):
            return {"error": "Mỗi đáp án tối đa 200 ký tự"}
        q["accepted_answers"] = json.dumps(accepted, ensure_ascii=False, separators=(",", ":"))
    return q


IELTS_BANDS = [(39, 9), (37, 8.5), (35, 8), (32, 7.5), (30, 7), (26, 6.5), (23, 6), (18, 5.5), (16, 5), (13, 4.5),
               (10, 4), (8, 3.5), (6, 3), (4, 2.5), (2, 2), (1, 1), (0, 0)]


def estimate_exam_score(exam_type, skill, correct, total) -> dict | None:
    """Điểm quy đổi ước tính theo thang điểm kỳ thi (chỉ để tham khảo)."""
    if not total or total < 10:
        return None
    exam = js.string(exam_type).upper()
    sk = js.string(skill).lower()
    if sk in ("writing", "speaking"):
        return None
    ratio = correct / total
    part = "Listening" if sk == "listening" else "Reading" if sk == "reading" else None
    round5 = lambda n: js_round(n / 5) * 5  # noqa: E731
    if exam == "IELTS":
        raw = js_round(ratio * 40)
        band = next(b for lo, b in IELTS_BANDS if raw >= lo)
        return {"exam": exam, "label": f"Band {part} ước tính" if part else "Band IELTS ước tính", "value": f"{band:.1f}", "scale": "0 – 9.0"}
    if exam == "TOEIC":
        if part:
            return {"exam": exam, "label": f"Điểm {part} ước tính", "value": str(max(5, round5(ratio * 495))), "scale": "5 – 495"}
        return {"exam": exam, "label": "Điểm TOEIC ước tính", "value": str(max(10, round5(ratio * 990))), "scale": "10 – 990"}
    if exam == "TOEFL":
        if part:
            return {"exam": exam, "label": f"Điểm {part} ước tính", "value": str(js_round(ratio * 30)), "scale": "0 – 30"}
        return {"exam": exam, "label": "Điểm TOEFL iBT ước tính", "value": str(js_round(ratio * 120)), "scale": "0 – 120"}
    return None


# ── Lượt làm bài ─────────────────────────────────────────────
def parse_json_object(text) -> dict:
    try:
        v = json.loads(text) if isinstance(text, str) else text
    except (TypeError, ValueError):
        return {}
    return js.obj(v) if isinstance(v, dict) else {}


def shuffled(lst: list) -> list:
    out = list(lst)
    for i in range(len(out) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        out[i], out[j] = out[j], out[i]
    return out


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def attempt_expired(attempt: dict) -> bool:
    d = attempt["deadline_at"]
    return bool(d) and now_utc() > _aware(d) + timedelta(seconds=ATTEMPT_GRACE_S)


async def load_takeable_test(kind: str, test_id, user: dict) -> dict:
    """Đề học viên được làm, kèm kiểm tra quyền. Trả về {test} hoặc {status, message, data}."""
    if not re.fullmatch(r"\d+", js.string(test_id)):
        return {"status": 404, "message": "Không tìm thấy bài thi"}
    if kind == "course":
        t = await db.query_one(
            """SELECT t.id, t.title, t.duration_minutes, t.pass_percent, t.max_attempts, t.shuffle_questions, t.shuffle_options,
                      t.course_id, t.lecture_id, c.title AS course_title, c.due_weekday, c.due_time, l.week_number
               FROM tests t JOIN courses c ON c.id=t.course_id LEFT JOIN lectures l ON l.id=t.lecture_id
               WHERE t.id=?""", [test_id])
        if not t:
            return {"status": 404, "message": "Không tìm thấy bài kiểm tra"}
        enroll = await db.query_one(
            "SELECT activated_at FROM enrollments WHERE user_id=? AND course_id=? AND status IN ('active','completed')",
            [user["id"], t["course_id"]])
        if not enroll:
            return {"status": 403, "message": "Bạn chưa đăng ký hoặc chưa được duyệt vào khóa học này"}
        gate = await video_gate_message(user["id"], t["lecture_id"])
        if gate:
            return {"status": 409, "message": gate, "data": {"course_id": t["course_id"]}}
        t["due_at"] = week_due_at(enroll["activated_at"], t["week_number"], t["due_weekday"], t["due_time"])
        return {"test": t}
    t = await db.query_one(
        """SELECT at.id, at.title, at.type, at.duration_minutes, at.pass_percent, at.max_attempts,
                  at.shuffle_questions, at.shuffle_options, cat.name AS category_name
           FROM admin_tests at LEFT JOIN categories cat ON cat.id=at.category_id
           WHERE at.id=? AND at.status='active'""", [test_id])
    if not t:
        return {"status": 404, "message": "Không tìm thấy bài thi"}
    return {"test": t}


async def attempt_summary(kind: str, test_id, max_attempts, user_id) -> dict:
    k = TEST_KINDS[kind]
    stats = await db.query_one(
        f"SELECT COUNT(*) AS used, MAX(score) AS best_score FROM {k['results']} WHERE user_id=? AND {k['fk']}=?", [user_id, test_id])
    open_ = await db.query_one(
        f"SELECT id, started_at, deadline_at, saved_at FROM test_attempts WHERE user_id=? AND {k['fk']}=? AND submitted_at IS NULL",
        [user_id, test_id])
    mx = max_attempts or 0
    return {
        "used": stats["used"], "max": mx, "left": max(0, mx - stats["used"]) if mx else None,
        "best_score": stats["best_score"], "open": open_ or None,
        "can_start": bool(open_) or not mx or stats["used"] < mx,
    }


def attempt_questions(questions: list, attempt: dict) -> list:
    """Câu hỏi theo thứ tự của lượt làm; đáp án trắc nghiệm đổi chỗ theo thứ tự đã xáo."""
    by_id = {q["id"]: q for q in questions}
    option_orders = parse_json_object(attempt["option_orders"])
    out = []
    for qid in parse_json_array(attempt["question_order"]):
        q = by_id.get(qid)
        if not q:
            continue
        order = option_orders.get(str(q["id"]))
        if q["question_type"] != "mcq" or not isinstance(order, list):
            out.append(q)
            continue
        shown = {**q, "option_a": None, "option_b": None, "option_c": None, "option_d": None}
        for i, letter in enumerate(order[:4]):
            shown["option_" + "abcd"[i]] = q.get("option_" + js.string(letter).lower())
        out.append(shown)
    return out


def sanitize_attempt_answers(data, attempt: dict) -> dict:
    allowed = {js.string(x) for x in parse_json_array(attempt["question_order"])}
    if not isinstance(data, dict):
        return {}
    return js.obj({k: v[:200] for k, v in data.items() if k in allowed and isinstance(v, str) and v.strip()})


async def open_attempt(kind: str, test: dict, user_id, questions: list) -> dict:
    k = TEST_KINDS[kind]

    async def find_open():
        return await db.query_one(f"SELECT * FROM test_attempts WHERE user_id=? AND {k['fk']}=? AND submitted_at IS NULL",
                                  [user_id, test["id"]])
    existing = await find_open()
    if existing:
        return {"attempt": existing, "resumed": True}
    used = (await db.query_one(f"SELECT COUNT(*) AS used FROM {k['results']} WHERE user_id=? AND {k['fk']}=?",
                               [user_id, test["id"]]))["used"]
    if test["max_attempts"] > 0 and used >= test["max_attempts"]:
        return {"exhausted": True}
    # Phần nghe/đọc giữ thứ tự; chỉ xáo câu hỏi lẻ
    standalone = [q for q in questions if not q["section_id"]]
    ordered = [q for q in questions if q["section_id"]] + (shuffled(standalone) if test["shuffle_questions"] else standalone)
    order = [q["id"] for q in ordered]
    option_orders = {}
    if test["shuffle_options"]:
        for q in questions:
            if q["question_type"] == "mcq":
                option_orders[str(q["id"])] = shuffled([l for l in "ABCD" if q["option_" + l.lower()]])
    try:
        created = await db.query(
            f"""INSERT INTO test_attempts (user_id, {k['fk']}, deadline_at, question_order, option_orders)
                VALUES (?, ?, CASE WHEN ?::int > 0 THEN NOW() + make_interval(mins => ?::int) END, ?, ?) RETURNING *""",
            [user_id, test["id"], test["duration_minutes"], test["duration_minutes"],
             json.dumps(order, separators=(",", ":")), json.dumps(option_orders, separators=(",", ":"))])
        return {"attempt": created.rows[0], "resumed": False}
    except Exception as e:  # noqa: BLE001
        if getattr(e, "sqlstate", None) == "23505":
            raced = await find_open()
            if raced:
                return {"attempt": raced, "resumed": True}
        raise


async def finish_attempt(attempt: dict, submitted: dict | None) -> dict | None:
    """Nộp một lượt: chấm, lưu kết quả. submitted=None khi server tự nộp do hết giờ. None nếu đã nộp trước đó."""
    kind = "course" if attempt["test_id"] else "admin"
    test_id = attempt["test_id"] or attempt["admin_test_id"]
    expired = attempt_expired(attempt)
    shown_answers = submitted if (not expired and submitted) else parse_json_object(attempt["answers"])
    claim = await db.query(
        "UPDATE test_attempts SET submitted_at=NOW(), time_expired=?, answers=? WHERE id=? AND submitted_at IS NULL",
        [1 if expired else 0, json.dumps(shown_answers, ensure_ascii=False, separators=(",", ":")), attempt["id"]])
    if not claim.affected_rows:
        return None
    try:
        content = await load_test_content(kind, test_id, True)
        sections, questions = content["sections"], content["questions"]
        by_id = {q["id"]: q for q in questions}
        asked = [by_id[i] for i in parse_json_array(attempt["question_order"]) if i in by_id]
        option_orders = parse_json_object(attempt["option_orders"])
        original = {}
        for q in asked:
            value = shown_answers.get(str(q["id"]))
            if not isinstance(value, str) or not value.strip():
                continue
            order = option_orders.get(str(q["id"]))
            if q["question_type"] == "mcq" and isinstance(order, list):
                idx = "ABCD".find(value.strip().upper())
                original[str(q["id"])] = order[idx] if 0 <= idx < len(order) else None
            else:
                original[str(q["id"])] = value
        graded = grade_answers(asked, original)
        correct, total, score, review = graded["correct"], graded["total"], graded["score"], graded["review"]

        due_at, is_late, progress = None, False, None
        if kind == "course":
            test = await db.query_one(
                """SELECT t.pass_percent, t.course_id, t.lecture_id, c.due_weekday, c.due_time, l.week_number
                   FROM tests t JOIN courses c ON c.id=t.course_id LEFT JOIN lectures l ON l.id=t.lecture_id WHERE t.id=?""", [test_id])
            enroll = await db.query_one("SELECT activated_at FROM enrollments WHERE user_id=? AND course_id=?",
                                        [attempt["user_id"], test["course_id"]])
            due_at = week_due_at(enroll and enroll["activated_at"], test["week_number"], test["due_weekday"], test["due_time"])
            submitted_at = _aware(attempt["deadline_at"]) if expired else now_utc()
            is_late = bool(due_at) and submitted_at > due_at
        else:
            test = await db.query_one(
                """SELECT at.pass_percent, at.skill, cat.type AS category_type FROM admin_tests at
                   LEFT JOIN categories cat ON cat.id=at.category_id WHERE at.id=?""", [test_id])
        passed = score >= (test["pass_percent"] or 60)
        result_id = await save_attempt(kind, user_id=attempt["user_id"], test_id=test_id, score=score, correct=correct, total=total,
                                       passed=passed, review=review, due_at=due_at, is_late=is_late)
        await db.query("UPDATE test_attempts SET result_id=? WHERE id=?", [result_id, attempt["id"]])
        if kind == "course" and passed and test["lecture_id"]:
            progress = await complete_lecture(attempt["user_id"], test["lecture_id"], test["course_id"])
        strip = ("correct_answer", "accepted_answers")
        return {
            "kind": kind, "test_id": test_id, "result_id": result_id,
            "score": score, "correct": correct, "total": total, "passed": passed, "pass_percent": test["pass_percent"], "review": review,
            "sections": [s for s in sections if any(q["section_id"] == s["id"] for q in asked)],
            "questions": [{k: v for k, v in q.items() if k not in strip} for q in asked],
            "progress_percent": progress, "due_at": due_at, "is_late": is_late, "time_expired": expired,
            "estimate": estimate_exam_score(test["category_type"], test["skill"], correct, total) if kind == "admin" else None,
        }
    except Exception:
        try:
            await db.query("UPDATE test_attempts SET submitted_at=NULL, time_expired=0 WHERE id=? AND result_id IS NULL", [attempt["id"]])
        except Exception:  # noqa: BLE001
            pass
        raise


async def finalize_expired_attempts(user_id=None) -> int:
    """Tự nộp các lượt đã hết giờ (quá cả thời gian cho phép) mà học viên chưa nộp."""
    rows = await db.query(
        f"""SELECT * FROM test_attempts
            WHERE submitted_at IS NULL AND deadline_at < NOW() - INTERVAL '{ATTEMPT_GRACE_S} seconds'
            {'AND user_id=?' if user_id else ''} ORDER BY deadline_at LIMIT 200""", [user_id] if user_id else [])
    for attempt in rows:
        try:
            await finish_attempt(attempt, None)
        except Exception as e:  # noqa: BLE001
            print("Không tự nộp được lượt làm bài", attempt["id"], e, file=sys.stderr, flush=True)
    return len(rows)


async def question_stats(kind: str, test_id, scope) -> dict:
    """Thống kê từng câu hỏi: tỉ lệ đúng, đáp án hay chọn, phân bố điểm."""
    k = TEST_KINDS[kind]
    first_only = scope == "first"
    results = (f"SELECT DISTINCT ON (user_id) id, user_id, score, passed FROM {k['results']} WHERE {k['fk']}=? ORDER BY user_id, submitted_at, id"
               if first_only else f"SELECT id, user_id, score, passed FROM {k['results']} WHERE {k['fk']}=?")
    content = await load_test_content(kind, test_id, True)
    sections, questions = content["sections"], content["questions"]
    summary = await db.query_one(
        f"""SELECT COUNT(*) AS attempts, COUNT(DISTINCT user_id) AS students, ROUND(AVG(score)) AS avg_score,
                   COUNT(*) FILTER (WHERE passed=1) AS passed FROM ({results}) r""", [test_id])
    buckets = await db.query(f"SELECT LEAST(FLOOR(score / 20), 4)::int AS bucket, COUNT(*) AS n FROM ({results}) r GROUP BY 1", [test_id])
    answers = await db.query(
        f"""SELECT a.question_id, a.chosen, a.is_correct, COUNT(*) AS n
            FROM {k['answers']} a JOIN ({results}) r ON r.id = a.result_id
            GROUP BY a.question_id, a.chosen, a.is_correct""", [test_id])
    type_by_id = {q["id"]: q["question_type"] for q in questions}
    tally: dict = {}
    for row in answers:
        entry = tally.setdefault(row["question_id"], {"answered": 0, "correct": 0, "skipped": 0, "choices": {}})
        entry["answered"] += row["n"]
        if row["is_correct"]:
            entry["correct"] += row["n"]
        if row["chosen"] is None:
            entry["skipped"] += row["n"]
        else:
            key = normalize_fill_answer(row["chosen"]) if type_by_id.get(row["question_id"]) == "fill" else js.string(row["chosen"]).strip().upper()
            choice = entry["choices"].setdefault(key, {"answer": key, "count": 0, "is_correct": bool(row["is_correct"])})
            choice["count"] += row["n"]
    section_by_id = {s["id"]: s for s in sections}
    lst = []
    for index, q in enumerate(questions):
        entry = tally.get(q["id"]) or {"answered": 0, "correct": 0, "skipped": 0, "choices": {}}
        section = section_by_id.get(q["section_id"]) if q["section_id"] else None
        choices = sorted(entry["choices"].values(), key=lambda c: -c["count"])
        lst.append({
            "id": q["id"], "number": index + 1, "question_type": q["question_type"], "question_text": q["question_text"],
            "section": {"id": section["id"], "type": section["type"], "title": section["title"]} if section else None,
            "options": {l: q["option_" + l.lower()] for l in "ABCD" if q["option_" + l.lower()]} if q["question_type"] == "mcq" else None,
            "correct_answer": q["correct_answer"], "accepted_answers": q["accepted_answers"],
            "answered": entry["answered"], "correct": entry["correct"], "skipped": entry["skipped"],
            "wrong": entry["answered"] - entry["correct"] - entry["skipped"],
            "correct_rate": js_round(entry["correct"] / entry["answered"] * 100) if entry["answered"] else None,
            "choices": choices[:5] if q["question_type"] == "fill" else choices,
        })
    bucket_n = {b["bucket"]: b["n"] for b in buckets}
    return {
        "scope": "first" if first_only else "all",
        "summary": {
            "attempts": summary["attempts"], "students": summary["students"], "avg_score": summary["avg_score"],
            "pass_rate": js_round(summary["passed"] / summary["attempts"] * 100) if summary["attempts"] else None,
        },
        "score_distribution": [{"from": b * 20, "to": 100 if b == 4 else b * 20 + 19, "count": bucket_n.get(b, 0)} for b in range(5)],
        "questions": lst,
    }
