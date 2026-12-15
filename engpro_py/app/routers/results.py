"""Kiểm tra xếp trình độ, lịch sử làm bài, trang Học tập của tôi (server.js dòng 4846–5054, 5410–5529)."""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

from fastapi import APIRouter, Request

from .. import db, security, session
from ..exams import TEST_KINDS, estimate_exam_score, load_test_content
from ..http import HTTPError, body, err, ok
from ..learning import js_round, pending_deadlines, week_due_at
from .. import jsutil as js

router = APIRouter()

PLACEMENT = json.loads((Path(__file__).resolve().parent.parent / "data" / "placement.json").read_text(encoding="utf-8"))
LEVEL_ORDER = ["Cơ bản", "Trung cấp", "Nâng cao"]


def _level_index(level) -> int:
    return LEVEL_ORDER.index(level) if level in LEVEL_ORDER else -1


@router.get("/api/placement/{exam}")
async def placement_questions(exam: str):
    data = PLACEMENT.get(exam)
    if not data:
        return err("Kỳ thi không hợp lệ", 404)
    return ok({"exam": exam, "label": data["label"], "total": len(data["questions"]),
               "questions": [{"id": q["id"], "cat": q["cat"], "text": q["text"], "opts": q["opts"]} for q in data["questions"]]})


async def suggest_courses(exam: dict, level: str, user_id) -> list:
    """Khóa gợi ý: cùng kỳ thi, ưu tiên đúng trình độ rồi tới trình độ gần nhất."""
    rows = await db.query(
        f"""SELECT c.id, c.title, c.level, c.band_from, c.band_to, c.price, u.name AS teacher_name,
                   (SELECT COUNT(*) FROM lectures WHERE course_id=c.id) AS lecture_count
                   {', (SELECT status FROM enrollments WHERE course_id=c.id AND user_id=? LIMIT 1) AS enroll_status' if user_id else ''}
            FROM courses c JOIN categories cat ON cat.id=c.category_id JOIN users u ON u.id=c.teacher_id
            WHERE c.status='active' AND cat.type=?""", [user_id, exam["category"]] if user_id else [exam["category"]])
    target = _level_index(level)
    ranked = sorted(({**c, "level_match": c["level"] == level, "_d": abs(_level_index(c["level"]) - target)} for c in rows),
                    key=lambda c: (c["_d"], -c["lecture_count"], -c["id"]))
    return [{k: v for k, v in c.items() if k != "_d"} for c in ranked[:3]]


@router.post("/api/placement/{exam_key}/submit")
async def placement_submit(request: Request, exam_key: str):
    """Body: { answers: { "ielts-1": 1, ... } }. Học viên đã đăng nhập thì kết quả được lưu."""
    exam = PLACEMENT.get(exam_key)
    if not exam:
        return err("Kỳ thi không hợp lệ", 404)
    data = (await body(request)).get("answers")
    if not isinstance(data, dict):
        return err("Dữ liệu không hợp lệ")
    answers, skills, correct = {}, {}, 0
    for q in exam["questions"]:
        chosen = data.get(q["id"])
        valid = js.is_integer(chosen) and 0 <= chosen < len(q["opts"])
        if valid:
            answers[q["id"]] = int(chosen)
        skill = skills.setdefault(q["cat"], {"cat": q["cat"], "correct": 0, "total": 0})
        skill["total"] += 1
        if valid and chosen == q["ans"]:
            skill["correct"] += 1
            correct += 1
    total = len(exam["questions"])
    tier = next((b for b in exam["bands"] if b["min"] <= correct <= b["max"]), exam["bands"][0])
    user = session.get(request).user
    result_id = None
    if user and user["role"] == "user":
        saved = await db.query(
            """INSERT INTO placement_results (user_id, exam, correct, total, band, level, skills, answers)
               VALUES (?,?,?,?,?,?,?,?) RETURNING id""",
            [user["id"], exam_key, correct, total, tier["band"], tier["level"],
             json.dumps(list(skills.values()), ensure_ascii=False, separators=(",", ":")),
             json.dumps(answers, ensure_ascii=False, separators=(",", ":"))])
        result_id = saved.insert_id
    return ok({
        "exam": exam_key, "label": exam["label"], "correct": correct, "total": total, "percent": js_round(correct / total * 100),
        "answered": len(answers), "band": tier["band"], "level": tier["level"], "desc": tier["desc"],
        "skills": list(skills.values()),
        "courses": await suggest_courses(exam, tier["level"], user["id"] if user and user["role"] == "user" else None),
        "saved": bool(result_id), "result_id": result_id, "login_required": not user,
    })


async def placement_data(user_id: int) -> list:
    rows = await db.query(
        """SELECT id, exam, correct, total, band, level, skills, created_at
           FROM placement_results WHERE user_id=? ORDER BY created_at DESC, id DESC LIMIT 50""", [user_id])
    return [{**r, "label": PLACEMENT.get(r["exam"], {}).get("label") or r["exam"],
                "skills": json.loads(r["skills"]) if isinstance(r["skills"], str) else r["skills"]} for r in rows]


@router.get("/api/user/placement-results")
async def placement_results(request: Request):
    return ok(await placement_data(security.role_required(request, "user")["id"]))


async def learning_data(uid: int) -> dict:
    """Khóa đã đăng ký kèm bài học tiếp theo, và hoạt động học (ngày có học, 4 tuần gần đây)."""
    courses = await db.query(
        """SELECT c.id, c.title, c.price, cat.name AS category_name, cat.type AS category_type,
                  u.name AS teacher_name, e.id AS enrollment_id, e.status AS enroll_status, e.enrolled_at,
                  e.activated_at, c.due_weekday, c.due_time
           FROM enrollments e JOIN courses c ON c.id = e.course_id
           LEFT JOIN categories cat ON cat.id = c.category_id LEFT JOIN users u ON u.id = c.teacher_id
           WHERE e.user_id = ? ORDER BY e.enrolled_at DESC""", [uid])
    ids = [c["id"] for c in courses]
    lectures, tests = [], []
    if ids:
        lectures = await db.query(
            "SELECT id, course_id, title, video_path, duration_minutes, week_number FROM lectures WHERE course_id IN (?) ORDER BY order_num, id", [ids])
        tests = await db.query("SELECT id, course_id, lecture_id, title, duration_minutes FROM tests WHERE course_id IN (?)", [ids])
    passed = {r["test_id"] for r in await db.query("SELECT DISTINCT test_id FROM test_results WHERE user_id=? AND passed=1", [uid])}
    watched = {r["lecture_id"] for r in await db.query("SELECT lecture_id FROM lecture_progress WHERE user_id=? AND completed=1", [uid])}
    deadlines = await pending_deadlines(uid)
    for course in courses:
        lst = [l for l in lectures if l["course_id"] == course["id"]]
        learning = course["enroll_status"] in ("active", "completed")
        done = 0
        course["next"] = None
        for index, lec in enumerate(lst):
            test = next((t for t in tests if t["lecture_id"] == lec["id"]), None)
            finished = test["id"] in passed if test else lec["id"] in watched
            due_at = week_due_at(course["activated_at"], lec["week_number"], course["due_weekday"], course["due_time"]) if learning else None
            if finished:
                done += 1
                continue
            if course["next"]:
                continue
            need_video = bool(lec["video_path"]) and lec["id"] not in watched
            course["next"] = {
                "lecture_id": lec["id"], "number": index + 1, "lecture_title": lec["title"],
                "kind": "lecture" if need_video or not test else "test",
                "has_video": bool(lec["video_path"]),
                "test_title": test["title"] if test and not need_video else None,
                "duration_minutes": lec["duration_minutes"] if need_video or not test else test["duration_minutes"],
                "week": lec["week_number"],
                "due_at": due_at if test else None,
            }
        course["lecture_count"] = len(lst)
        course["done_lectures"] = done
        course["progress_percent"] = js_round(done / len(lst) * 100) if lst else 0
    day_rows = await db.query(
        """SELECT to_char(day, 'YYYY-MM-DD') AS day FROM (
             SELECT day FROM learning_days WHERE user_id = ? AND video_seconds > 0
             UNION SELECT submitted_at::date FROM test_results WHERE user_id = ?
             UNION SELECT submitted_at::date FROM admin_test_results WHERE user_id = ?
           ) d WHERE day >= CURRENT_DATE - 365 ORDER BY day""", [uid, uid, uid])
    stats = await db.query_one(
        """SELECT
             (SELECT COALESCE(SUM(video_seconds), 0) FROM learning_days WHERE user_id = ? AND day > CURRENT_DATE - 28) AS video_seconds,
             (SELECT COUNT(*) FROM lecture_progress WHERE user_id = ? AND completed = 1 AND watched_at > NOW() - INTERVAL '28 days') AS lectures_completed,
             (SELECT COUNT(*) FROM test_results WHERE user_id = ? AND submitted_at > NOW() - INTERVAL '28 days')
             + (SELECT COUNT(*) FROM admin_test_results WHERE user_id = ? AND submitted_at > NOW() - INTERVAL '28 days') AS attempts""",
        [uid, uid, uid, uid])
    today = (await db.query_one("SELECT to_char(CURRENT_DATE, 'YYYY-MM-DD') AS today"))["today"]
    days = [r["day"] for r in day_rows]
    since = (date.fromisoformat(today) - timedelta(days=27)).isoformat()
    return {
        "courses": courses, "deadlines": deadlines,
        "activity": {
            "today": today, "days": days,
            "last28": {"active_days": sum(1 for d in days if d >= since), "lectures_completed": stats["lectures_completed"],
                       "attempts": stats["attempts"], "video_minutes": js_round(stats["video_seconds"] / 60)},
        },
    }


@router.get("/api/user/learning")
async def my_learning(request: Request):
    return ok(await learning_data(security.role_required(request, "user")["id"]))


async def results_data(uid: int) -> dict:
    """Lịch sử làm bài và tỉ lệ đúng theo kỹ năng, theo dạng câu."""
    attempts = await db.query(
        """SELECT 'course' AS kind, tr.id, tr.test_id, t.title AS test_title, 'course' AS test_type,
                  c.title AS group_title, tr.score, tr.correct, tr.total, tr.passed, tr.submitted_at, tr.is_late,
                  EXISTS (SELECT 1 FROM test_answers a WHERE a.result_id = tr.id) AS has_detail
           FROM test_results tr JOIN tests t ON t.id = tr.test_id JOIN courses c ON c.id = t.course_id
           WHERE tr.user_id = ?
           UNION ALL
           SELECT 'admin', ar.id, ar.admin_test_id, adt.title, adt.type,
                  cat.name, ar.score, ar.correct, ar.total, ar.passed, ar.submitted_at, 0,
                  EXISTS (SELECT 1 FROM admin_test_answers a WHERE a.result_id = ar.id)
           FROM admin_test_results ar JOIN admin_tests adt ON adt.id = ar.admin_test_id LEFT JOIN categories cat ON cat.id = adt.category_id
           WHERE ar.user_id = ?
           ORDER BY submitted_at DESC""", [uid, uid])
    rows = await db.query(
        """SELECT part, question_type, COUNT(*) AS answered, SUM(is_correct) AS correct FROM (
             SELECT COALESCE(s.type, 'other') AS part, q.question_type, a.is_correct
             FROM test_answers a JOIN test_results r ON r.id = a.result_id JOIN questions q ON q.id = a.question_id
             LEFT JOIN test_sections s ON s.id = q.section_id WHERE r.user_id = ?
             UNION ALL
             SELECT COALESCE(s.type, 'other'), q.question_type, a.is_correct
             FROM admin_test_answers a JOIN admin_test_results r ON r.id = a.result_id JOIN admin_questions q ON q.id = a.question_id
             LEFT JOIN test_sections s ON s.id = q.section_id WHERE r.user_id = ?
           ) x GROUP BY part, question_type""", [uid, uid])

    def tally(key):
        acc: dict = {}
        for r in rows:
            e = acc.setdefault(r[key], {"answered": 0, "correct": 0})
            e["answered"] += r["answered"]
            e["correct"] += r["correct"]
        return js.obj(acc)
    scores = [a["score"] for a in attempts]
    return {
        "summary": {
            "attempts": len(attempts),
            "tests_done": len({f"{a['kind']}{a['test_id']}" for a in attempts}),
            "avg_score": js_round(sum(scores) / len(scores)) if scores else None,
            "pass_rate": js_round(sum(1 for a in attempts if a["passed"]) / len(attempts) * 100) if attempts else None,
        },
        "by_part": tally("part"), "by_type": tally("question_type"), "attempts": attempts,
    }


@router.get("/api/user/results")
async def my_results(request: Request):
    return ok(await results_data(security.role_required(request, "user")["id"]))


async def result_data(user_id: int, kind: str, id: str) -> dict:
    """Xem lại một lần làm bài (kind: course | admin), cùng dạng dữ liệu với lúc nộp bài. Không xem được thì ném HTTPError."""
    k = TEST_KINDS.get(kind)
    if not k:
        raise HTTPError("Không tìm thấy", 404)
    result = await db.query_one(
        f"""SELECT id, {k['fk']} AS test_id, score, correct, total, passed, submitted_at {', due_at, is_late' if kind == 'course' else ''}
            FROM {k['results']} WHERE id=? AND user_id=?""", [id, user_id])
    if not result:
        raise HTTPError("Không tìm thấy lần làm bài này", 404)
    test = await db.query_one(
        "SELECT id, title, pass_percent, course_id, lecture_id FROM tests WHERE id=?" if kind == "course" else
        """SELECT at.id, at.title, at.type, at.skill, at.pass_percent, cat.type AS category_type
           FROM admin_tests at LEFT JOIN categories cat ON cat.id=at.category_id WHERE at.id=?""", [result["test_id"]])
    answers = await db.query(f"SELECT question_id, chosen, is_correct FROM {k['answers']} WHERE result_id=?", [result["id"]])
    if not answers:
        raise HTTPError("Lần làm bài này được làm trước khi hệ thống lưu từng câu trả lời nên không xem lại được.", 422)
    by_q = {a["question_id"]: a for a in answers}
    content = await load_test_content(kind, result["test_id"], True)
    answered = [q for q in content["questions"] if q["id"] in by_q]
    review = [{"id": q["id"], "question_type": q["question_type"], "chosen": by_q[q["id"]]["chosen"],
               "is_correct": bool(by_q[q["id"]]["is_correct"]), "correct_answer": q["correct_answer"],
               "accepted_answers": q["accepted_answers"]} for q in answered]
    n_correct = result["correct"] if result["correct"] is not None else sum(1 for r in review if r["is_correct"])
    n_total = result["total"] if result["total"] is not None else len(review)
    return {
        "test": test, "submitted_at": result["submitted_at"],
        "due_at": result.get("due_at"), "is_late": bool(result.get("is_late")),
        "score": result["score"], "correct": n_correct, "total": n_total,
        "passed": bool(result["passed"]), "pass_percent": test["pass_percent"],
        "estimate": estimate_exam_score(test["category_type"], test["skill"], n_correct, n_total) if kind == "admin" else None,
        "sections": [s for s in content["sections"] if any(q["section_id"] == s["id"] for q in answered)],
        "questions": [{k2: v for k2, v in q.items() if k2 not in ("correct_answer", "accepted_answers")} for q in answered],
        "review": review,
    }


@router.get("/api/user/results/{kind}/{id}")
async def result_detail(request: Request, kind: str, id: str):
    return ok(await result_data(security.role_required(request, "user")["id"], kind, id))
