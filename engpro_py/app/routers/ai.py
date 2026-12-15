"""Trợ lý AI cho học viên (server.js dòng 5845–6589): trạng thái, giải thích câu sai, nhận xét học tập, hỏi đáp bài giảng.
Dữ liệu gửi cho AI không kèm họ tên, email của học viên; mọi kết quả được kiểm tra lại ở server."""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import unicodedata
from datetime import datetime, time, timezone

from fastapi import APIRouter, Request

from .. import ai, db, security, session
from .. import ai_support as aisup
from .. import jsutil as js
from ..ai_support import PROMPTS, ai_list, ai_text, is_id
from ..exams import TEST_KINDS, normalize_fill_answer
from ..http import body, err, ok
from ..learning import js_round, pending_deadlines
from ..materials import lecture_materials_text
from ..notify import notify
from ..security import parse_json_array
from .notifications import lecture_qa_access

router = APIRouter()
DAY_MS = 24 * 60 * 60 * 1000


def _json(value) -> str:
    """JSON.stringify gọn như Node."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


@router.get("/api/ai/status")
async def status(request: Request):
    """Giao diện biết có hiện các nút AI không và còn bao nhiêu lượt hôm nay."""
    user = session.get(request).user
    remaining = None
    if user:
        remaining = {f: await aisup.remaining(user, f) for f in aisup.DAILY_LIMITS}
    return ok({"enabled": ai.is_configured(), "limits": aisup.DAILY_LIMITS, "remaining": remaining})


# ── 1. Giải thích câu làm sai ─────────────────────────────────
TFNG_WORDS = PROMPTS["TFNG_WORDS"]


def describe_answer(q: dict, value) -> str:
    if not value:
        return "(bỏ trống)"
    if q["question_type"] == "tfng":
        return TFNG_WORDS.get(value, value)
    if q["question_type"] == "mcq":
        return f"{value}. {q.get('option_' + value.lower()) or ''}".strip()
    return f'"{value}"'


def clean_explanation(data: dict) -> dict:
    vocab = data.get("vocabulary") if isinstance(data.get("vocabulary"), list) else []
    vocab = [{"word": ai_text((v or {}).get("word") if isinstance(v, dict) else None, 80),
              "meaning": ai_text((v or {}).get("meaning") if isinstance(v, dict) else None, 160)} for v in vocab]
    return {
        "correct_reason": ai_text(data.get("correct_reason"), 1500),
        "mistake_reason": ai_text(data.get("mistake_reason"), 1200),
        "evidence": ai_text(data.get("evidence"), 800),
        "tip": ai_text(data.get("tip"), 600),
        "vocabulary": [v for v in vocab if v["word"] and v["meaning"]][:5],
    }


@router.post("/api/ai/explain")
async def explain(request: Request):
    """Body: { kind: 'course' | 'admin', result_id, question_id }. Chỉ giải thích câu sai/bỏ trống trong bài của chính mình;
    lời giải được lưu và dùng chung cho người chọn cùng đáp án ở cùng câu (câu đổi nội dung thì tạo lại)."""
    user = security.auth_required(request)
    b = await body(request)
    kind = b.get("kind")
    k = TEST_KINDS.get(kind) if isinstance(kind, str) else None
    if not k or not is_id(b.get("result_id")) or not is_id(b.get("question_id")):
        return err("Dữ liệu không hợp lệ")
    answer = await db.query_one(
        f"""SELECT a.chosen, a.is_correct FROM {k['answers']} a JOIN {k['results']} r ON r.id=a.result_id
            WHERE a.result_id=? AND a.question_id=? AND r.user_id=?""", [b["result_id"], b["question_id"], user["id"]])
    if not answer:
        return err("Không tìm thấy câu trả lời này trong bài làm của bạn", 404)
    if answer["is_correct"]:
        return err("Bạn đã làm đúng câu này rồi")
    q = await db.query_one(
        f"""SELECT q.*, s.type AS section_type, s.title AS section_title, s.instructions, s.passage, s.transcript, t.title AS test_title
            FROM {k['questions']} q
            LEFT JOIN test_sections s ON s.id=q.section_id
            JOIN {k['tests']} t ON t.id=q.{k['fk']}
            WHERE q.id=?""", [b["question_id"]])
    if not q:
        return err("Câu hỏi đã bị xóa", 404)
    accepted = parse_json_array(q["accepted_answers"]) if q["accepted_answers"] else []
    chosen = answer["chosen"]
    chosen_key = "" if not chosen else normalize_fill_answer(chosen) if q["question_type"] == "fill" else str(chosen).strip().upper()
    material = q["transcript"] if q["section_type"] == "listening" else q["passage"]
    # Tách theo ngôn ngữ; tiếng Việt giữ cách băm cũ để lời giải đã lưu vẫn dùng được
    lang = await aisup.language_of(user["id"])
    content_hash = hashlib.sha256((_json([
        q["question_type"], q["question_text"], q["option_a"], q["option_b"], q["option_c"], q["option_d"], q["correct_answer"], accepted,
        q["section_type"], q["instructions"], material,
    ]) + ("" if lang == "vi" else f"|lang:{lang}")).encode()).hexdigest()
    cached = await db.query_one(
        "SELECT explanation FROM ai_explanations WHERE kind=? AND question_id=? AND chosen_key=? AND content_hash=?",
        [kind, q["id"], chosen_key[:200], content_hash])
    if cached:
        await aisup.log_usage(user["id"], "explain", "cached")
        return ok({"explanation": json.loads(cached["explanation"]), "cached": True})
    await aisup.require_available(user, "explain")

    correct = " hoặc ".join(f'"{a}"' for a in accepted) if q["question_type"] == "fill" else describe_answer(q, q["correct_answer"])
    if q["question_type"] == "mcq":
        options = "\n".join(f"{l}. {q['option_' + l.lower()]}" for l in "ABCD" if q["option_" + l.lower()])
    else:
        options = "True / False / Not Given" if q["question_type"] == "tfng" else "(điền từ vào chỗ trống)"
    is_listening = q["section_type"] == "listening"
    qtype_name = {"mcq": "Trắc nghiệm", "tfng": "True/False/Not Given", "fill": "Điền từ"}.get(q["question_type"], "undefined")
    part = (f"Phần: {'Nghe' if is_listening else 'Đọc'}{' - ' + q['section_title'] if q['section_title'] else ''}"
            if q["section_type"] else "Câu hỏi lẻ")
    prompt = f"""<du_lieu>
Đề: {q['test_title']}
{part}
{f"Hướng dẫn của phần: {q['instructions']}" if q['instructions'] else ''}
{f"{'Lời thoại (transcript)' if is_listening else 'Bài đọc'}:{chr(10)}{str(material)[:12000]}" if material else ''}

Dạng câu: {qtype_name}
Câu hỏi: {q['question_text']}
Lựa chọn:
{options}
Đáp án đúng: {correct}
Học viên trả lời: {describe_answer(q, chosen_key if chosen and q['question_type'] != 'fill' else chosen)}
</du_lieu>

Hãy giải thích cho học viên theo đúng cấu trúc JSON yêu cầu."""
    result = await aisup.run(user, "explain", {
        "system": PROMPTS["EXPLAIN_SYSTEM"], "prompt": prompt, "schema": PROMPTS["EXPLAIN_SCHEMA"], "thinking": "low", "max_output_tokens": 4096,
        "mock": {
            "correct_reason": f"Đáp án đúng là {correct} vì thông tin trong đề khớp với lựa chọn này.",
            "mistake_reason": "Lựa chọn của bạn chỉ đúng một phần ý của câu hỏi." if chosen else "",
            "evidence": re.split(r"(?<=[.!?])\s+", str(material))[0][:200] if material else "",
            "tip": "Gạch chân từ khóa trong câu hỏi rồi tìm từ đồng nghĩa trong bài.",
            "vocabulary": [{"word": "evidence", "meaning": "bằng chứng"}],
        },
    })
    explanation = clean_explanation(result["data"] if isinstance(result["data"], dict) else {})
    if not explanation["correct_reason"]:
        return err("Trợ lý AI chưa đưa ra được lời giải thích, vui lòng thử lại.", 502)
    await db.query(
        """INSERT INTO ai_explanations (kind, question_id, chosen_key, content_hash, explanation, model) VALUES (?,?,?,?,?,?)
           ON CONFLICT (kind, question_id, chosen_key, content_hash) DO NOTHING""",
        [kind, q["id"], chosen_key[:200], content_hash, _json(explanation), result["model"]])
    return ok({"explanation": explanation, "cached": False})


# ── 2. Nhận xét quá trình học và lộ trình 7 ngày ─────────────
def pct(correct, total):
    return js_round(correct / total * 100) if total else None


def _ms(dt) -> float:
    if isinstance(dt, datetime):
        return (dt if dt.tzinfo else dt.astimezone()).timestamp() * 1000
    return datetime.combine(dt, time()).astimezone().timestamp() * 1000  # cột DATE: nửa đêm giờ máy chủ như node-pg


async def build_learner_profile(user_id: int) -> dict:
    """Số liệu học tập gửi cho AI (không họ tên, email) và danh sách mục được phép gợi ý."""
    courses = await db.query(
        """SELECT c.id, c.title, cat.type AS exam, c.level, e.status, e.progress_percent, e.activated_at
           FROM enrollments e JOIN courses c ON c.id=e.course_id LEFT JOIN categories cat ON cat.id=c.category_id
           WHERE e.user_id=? AND e.status IN ('active','completed') ORDER BY e.activated_at DESC""", [user_id])
    lecture_rows = await db.query(
        """SELECT l.id, l.title, l.skill, l.week_number, l.course_id, c.title AS course_title,
                  ROW_NUMBER() OVER (PARTITION BY l.course_id ORDER BY l.order_num, l.id) AS rn
           FROM lectures l
           JOIN enrollments e ON e.course_id=l.course_id AND e.user_id=? AND e.status='active'
           JOIN courses c ON c.id=l.course_id
           WHERE NOT (
             EXISTS (SELECT 1 FROM tests t JOIN test_results tr ON tr.test_id=t.id WHERE t.lecture_id=l.id AND tr.user_id=? AND tr.passed=1)
             OR (NOT EXISTS (SELECT 1 FROM tests t2 WHERE t2.lecture_id=l.id)
                 AND EXISTS (SELECT 1 FROM lecture_progress lp WHERE lp.lecture_id=l.id AND lp.user_id=? AND lp.completed=1))
           )""", [user_id, user_id, user_id])
    lectures = [{k: v for k, v in l.items() if k != "rn"} for l in lecture_rows if l["rn"] <= 3][:12]
    part_rows = await db.query(
        """SELECT part, question_type, COUNT(*) AS answered, SUM(is_correct) AS correct FROM (
             SELECT COALESCE(s.type, 'cau_le') AS part, q.question_type, a.is_correct
             FROM test_answers a JOIN test_results r ON r.id=a.result_id JOIN questions q ON q.id=a.question_id
             LEFT JOIN test_sections s ON s.id=q.section_id WHERE r.user_id=?
             UNION ALL
             SELECT COALESCE(s.type, 'cau_le'), q.question_type, a.is_correct
             FROM admin_test_answers a JOIN admin_test_results r ON r.id=a.result_id JOIN admin_questions q ON q.id=a.question_id
             LEFT JOIN test_sections s ON s.id=q.section_id WHERE r.user_id=?
           ) x GROUP BY part, question_type""", [user_id, user_id])
    skill_rows = await db.query(
        """SELECT l.skill, COUNT(*) AS answered, SUM(a.is_correct) AS correct
           FROM test_answers a JOIN test_results r ON r.id=a.result_id JOIN tests t ON t.id=r.test_id
           JOIN lectures l ON l.id=t.lecture_id WHERE r.user_id=? GROUP BY l.skill""", [user_id])
    recent = await db.query(
        """SELECT * FROM (
             SELECT 'bai_kiem_tra_khoa_hoc' AS loai, t.title, tr.score, tr.passed, tr.is_late, tr.submitted_at
             FROM test_results tr JOIN tests t ON t.id=tr.test_id WHERE tr.user_id=?
             UNION ALL
             SELECT CASE WHEN at.type='test_thu' THEN 'test_thu' ELSE 'luyen_de' END, at.title, ar.score, ar.passed, 0, ar.submitted_at
             FROM admin_test_results ar JOIN admin_tests at ON at.id=ar.admin_test_id WHERE ar.user_id=?
           ) x ORDER BY submitted_at DESC LIMIT 12""", [user_id, user_id])
    wrong = await db.query(
        """SELECT * FROM (
             SELECT q.question_text, q.question_type, COALESCE(s.type, 'cau_le') AS part, a.chosen, r.submitted_at
             FROM test_answers a JOIN test_results r ON r.id=a.result_id JOIN questions q ON q.id=a.question_id
             LEFT JOIN test_sections s ON s.id=q.section_id
             WHERE r.user_id=? AND a.is_correct=0 AND r.submitted_at >= NOW() - INTERVAL '60 days'
             UNION ALL
             SELECT q.question_text, q.question_type, COALESCE(s.type, 'cau_le'), a.chosen, r.submitted_at
             FROM admin_test_answers a JOIN admin_test_results r ON r.id=a.result_id JOIN admin_questions q ON q.id=a.question_id
             LEFT JOIN test_sections s ON s.id=q.section_id
             WHERE r.user_id=? AND a.is_correct=0 AND r.submitted_at >= NOW() - INTERVAL '60 days'
           ) x ORDER BY submitted_at DESC LIMIT 10""", [user_id, user_id])
    study = await db.query_one(
        """SELECT COALESCE(SUM(video_seconds), 0) AS seconds, COUNT(*) AS days, MAX(day) AS last_day
           FROM learning_days WHERE user_id=? AND day >= CURRENT_DATE - 27""", [user_id])
    placement = await db.query_one(
        "SELECT exam, band, level, skills, created_at FROM placement_results WHERE user_id=? ORDER BY created_at DESC LIMIT 1", [user_id])
    writing = await db.query_one(
        """SELECT COUNT(*) AS n, ROUND(AVG(overall_score / scale_max * 100)) AS avg_percent
           FROM writing_submissions WHERE user_id=? AND status='graded'""", [user_id])
    deadlines = (await pending_deadlines(user_id))[:6]
    exams = list(dict.fromkeys(e for e in [*(c["exam"] for c in courses), placement["exam"].upper() if placement and placement["exam"] else None] if e))
    practice_rows = await db.query(
        """SELECT t.id, t.title, t.type, t.skill, t.difficulty, cat.type AS exam
           FROM admin_tests t LEFT JOIN categories cat ON cat.id=t.category_id
           WHERE t.status='active' AND EXISTS (SELECT 1 FROM admin_questions q WHERE q.admin_test_id=t.id)
             AND NOT EXISTS (SELECT 1 FROM admin_test_results r WHERE r.admin_test_id=t.id AND r.user_id=?)
           ORDER BY (cat.type = ANY(?::text[])) DESC NULLS LAST, t.created_at DESC LIMIT 10""",
        [user_id, "{" + ",".join(f'"{e}"' for e in exams) + "}"])

    now = datetime.now(timezone.utc).timestamp() * 1000
    part_name = {"listening": "nghe", "reading": "doc", "cau_le": "cau_hoi_le"}
    type_name = {"mcq": "trac_nghiem", "tfng": "dung_sai_khong_co", "fill": "dien_tu"}

    def group(rows, key, names):
        acc: dict = {}
        for r in rows:
            name = names.get(r[key], r[key])
            g = acc.setdefault(name, {"name": name, "answered": 0, "correct": 0})
            g["answered"] += r["answered"]
            g["correct"] += r["correct"] or 0
        return [{**g, "percent": pct(g["correct"], g["answered"])} for g in acc.values()]

    profile = {
        "ngay_tao": datetime.now(timezone.utc).date().isoformat(),
        "khoa_hoc": [{"ten": c["title"], "ky_thi": c["exam"], "trinh_do": c["level"], "trang_thai": c["status"],
                      "tien_do_phan_tram": c["progress_percent"]} for c in courses],
        "tong_so_cau_da_lam": sum(r["answered"] for r in part_rows),
        "ti_le_dung_theo_phan": group(part_rows, "part", part_name),
        "ti_le_dung_theo_dang_cau": group(part_rows, "question_type", type_name),
        "ti_le_dung_theo_ky_nang_bai_giang": [{"ky_nang": r["skill"], "answered": r["answered"], "correct": r["correct"],
                                              "percent": pct(r["correct"], r["answered"])} for r in skill_rows],
        "lan_lam_bai_gan_day": [{"loai": r["loai"], "ten": r["title"], "diem": js_round(float(r["score"])), "dat": bool(r["passed"]),
                                 "nop_muon": bool(r["is_late"]), "so_ngay_truoc": math.floor((now - _ms(r["submitted_at"])) / DAY_MS)}
                                for r in recent],
        "cau_sai_gan_day": [{"phan": part_name.get(w["part"], w["part"]), "dang": type_name.get(w["question_type"]),
                             "cau_hoi": str(w["question_text"])[:180], "hoc_vien_tra_loi": w["chosen"] or "(bỏ trống)"} for w in wrong],
        "han_nop": [{"bai": d["test_title"], "khoa": d["course_title"],
                     "con_lai_gio": js_round((_ms(d["due_at"]) - now) / 3600000) if d["due_at"] else None,
                     "qua_han": bool(d["due_at"]) and _ms(d["due_at"]) < now} for d in deadlines],
        "thoi_gian_xem_bai_giang_28_ngay": {
            "phut": js_round(float(study["seconds"]) / 60), "so_ngay_co_hoc": study["days"],
            "lan_hoc_gan_nhat_cach_ngay": math.floor((now - _ms(study["last_day"])) / DAY_MS) if study["last_day"] else None},
        "test_xep_loai_gan_nhat": {"ky_thi": placement["exam"].upper(), "band": placement["band"], "trinh_do": placement["level"],
                                   "ky_nang": json.loads(placement["skills"])} if placement else None,
        "bai_viet_da_cham": {"so_bai": writing["n"], "diem_trung_binh_phan_tram": writing["avg_percent"]},
    }
    candidates = {
        "lectures": [{"id": l["id"], "ten": l["title"], "ky_nang": l["skill"], "tuan": l["week_number"], "khoa": l["course_title"],
                      "course_id": l["course_id"]} for l in lectures],
        "practice": [{"id": t["id"], "ten": t["title"], "loai": t["type"], "ky_thi": t["exam"], "ky_nang": t["skill"],
                      "do_kho": t["difficulty"]} for t in practice_rows],
    }
    has_data = bool(courses) or profile["tong_so_cau_da_lam"] > 0 or bool(placement) or writing["n"] > 0
    return {"profile": profile, "candidates": candidates, "has_data": has_data}


def clean_insights(data: dict, candidates: dict) -> dict:
    lecture_by_id = {l["id"]: l for l in candidates["lectures"]}
    practice_by_id = {t["id"]: t for t in candidates["practice"]}
    seen, recommendations = set(), []
    for r in data.get("recommendations") if isinstance(data.get("recommendations"), list) else []:
        r = r if isinstance(r, dict) else {}
        n = js.number(r.get("id")) if r.get("id") is not None else math.nan
        rid = int(n) if n == n and n.is_integer() else None
        key = f"{r.get('type')}:{rid}"
        if key in seen:
            continue
        seen.add(key)
        if r.get("type") == "lecture" and rid in lecture_by_id:
            l = lecture_by_id[rid]
            recommendations.append({"type": "lecture", "id": rid, "title": l["ten"], "subtitle": l["khoa"],
                                    "link": f"course-learn.html?id={l['course_id']}&lecture={rid}", "reason": ai_text(r.get("reason"), 300)})
        elif r.get("type") == "practice" and rid in practice_by_id:
            t = practice_by_id[rid]
            recommendations.append({"type": "practice", "id": rid, "title": t["ten"], "subtitle": "Test thử" if t["loai"] == "test_thu" else "Luyện đề",
                                    "link": f"test-take.html?source=admin&id={rid}", "reason": ai_text(r.get("reason"), 300)})
        # mục AI tự nghĩ ra, không có trong hệ thống: bỏ
    weaknesses = [{"area": ai_text(w.get("area"), 80), "evidence": ai_text(w.get("evidence"), 300), "advice": ai_text(w.get("advice"), 400)}
                  for w in (data.get("weaknesses") if isinstance(data.get("weaknesses"), list) else []) if isinstance(w, dict)]
    plan = [{"title": ai_text(p.get("title"), 90), "tasks": ai_list(p.get("tasks"), 4, 250)}
            for p in (data.get("plan") if isinstance(data.get("plan"), list) else []) if isinstance(p, dict)]
    return {
        "summary": ai_text(data.get("summary"), 1200),
        "strengths": ai_list(data.get("strengths"), 3, 300),
        "weaknesses": [w for w in weaknesses if w["area"] and w["advice"]][:3],
        "plan": [p for p in plan if p["title"] and p["tasks"]][:4],
        "recommendations": recommendations[:5],
        "encouragement": ai_text(data.get("encouragement"), 300),
    }


@router.get("/api/ai/insights")
async def insights_latest(request: Request):
    """Nhận xét gần nhất và có bài làm mới kể từ lần nhận xét đó chưa."""
    user = security.role_required(request, "user")
    latest = await db.query_one("SELECT id, report, model, created_at FROM ai_insights WHERE user_id=? ORDER BY created_at DESC, id DESC LIMIT 1", [user["id"]])
    activity = await db.query_one(
        """SELECT GREATEST(
             (SELECT MAX(submitted_at) FROM test_results WHERE user_id=?),
             (SELECT MAX(submitted_at) FROM admin_test_results WHERE user_id=?),
             (SELECT MAX(graded_at) FROM writing_submissions WHERE user_id=?)) AS last_activity""", [user["id"]] * 3)
    return ok({
        "enabled": ai.is_configured(),
        "report": json.loads(latest["report"]) if latest else None,
        "created_at": latest["created_at"] if latest else None,
        "has_new_activity": bool(latest) and bool(activity["last_activity"]) and activity["last_activity"] > latest["created_at"],
        "remaining_today": max(0, aisup.DAILY_LIMITS["insights"] - await aisup.used_today(user["id"], "insights")),
    })


@router.post("/api/ai/insights")
async def insights_create(request: Request):
    """Tạo nhận xét mới từ số liệu học tập hiện tại."""
    user = security.role_required(request, "user")
    built = await build_learner_profile(user["id"])
    profile, candidates = built["profile"], built["candidates"]
    if not built["has_data"]:
        return err("Trợ lý chưa có dữ liệu để nhận xét. Hãy làm bài test xếp loại, một bài luyện đề hoặc vào học một khóa trước nhé.", 422)
    await aisup.require_available(user, "insights")
    prompt = f"""<du_lieu>
{_json({"so_lieu_hoc_tap": profile, "bai_giang_goi_y": [{k: v for k, v in l.items() if k != "course_id"} for l in candidates["lectures"]], "de_luyen_goi_y": candidates["practice"]})}
</du_lieu>

Hãy nhận xét quá trình học và lập kế hoạch 7 ngày cho học viên theo cấu trúc JSON yêu cầu."""

    def mock(_):
        return {
            "summary": f"Bạn đã làm {profile['tong_so_cau_da_lam']} câu hỏi. Nhận xét này mang tính sơ bộ.",
            "strengths": ["Bạn học đều đặn trong tuần qua."],
            "weaknesses": [{"area": "Điền từ", "evidence": "Tỉ lệ đúng còn thấp", "advice": "Luyện nghe chép chính tả mỗi ngày 10 phút."}],
            "plan": [{"title": "Ngày 1-2", "tasks": ["Xem lại các câu sai gần đây"]}, {"title": "Ngày 3-5", "tasks": ["Làm một đề luyện đọc"]}],
            "recommendations": [
                *({"type": "lecture", "id": l["id"], "reason": "Bài tiếp theo trong khóa của bạn."} for l in candidates["lectures"][:1]),
                *({"type": "practice", "id": t["id"], "reason": "Đề bạn chưa làm."} for t in candidates["practice"][:1]),
                {"type": "practice", "id": 999999, "reason": "Mục không có trong hệ thống"},
            ],
            "encouragement": "Cố lên, bạn đang tiến bộ!",
        }

    result = await aisup.run(user, "insights", {"system": PROMPTS["INSIGHTS_SYSTEM"], "prompt": prompt, "schema": PROMPTS["INSIGHTS_SCHEMA"],
                                                "thinking": "medium", "max_output_tokens": 8192, "mock": mock})
    report = clean_insights(result["data"] if isinstance(result["data"], dict) else {}, candidates)
    if not report["summary"]:
        return err("Trợ lý AI chưa đưa ra được nhận xét, vui lòng thử lại.", 502)
    saved = await db.query("INSERT INTO ai_insights (user_id, report, profile, model) VALUES (?,?,?,?) RETURNING id, created_at",
                           [user["id"], _json(report), _json(profile), result["model"]])
    return ok({"report": report, "created_at": saved.rows[0]["created_at"], "has_new_activity": False,
               "remaining_today": max(0, aisup.DAILY_LIMITS["insights"] - await aisup.used_today(user["id"], "insights"))}, 201)


# ── 3. Hỏi đáp nhanh ngay trong bài giảng ────────────────────
ASK_MIN, ASK_MAX = 5, 500
ASK_GUARD_NOTIFY = 3  # xin đáp án bấy nhiêu lần trong ngày thì báo giảng viên
ASK_ANSWER_PATTERNS = aisup.compile_patterns(PROMPTS["ASK_ANSWER_PATTERNS"])
ASK_DO_WORK_PATTERNS = aisup.compile_patterns(PROMPTS["ASK_DO_WORK_PATTERNS"])
ASK_GUARD_FALLBACK = PROMPTS["ASK_GUARD_FALLBACK"]


def ask_key(value) -> str:
    """Bỏ dấu, chữ thường, chỉ giữ chữ, số và một khoảng trắng."""
    t = unicodedata.normalize("NFD", "" if value is None else js.string(value))
    t = re.sub(r"[̀-ͯ]", "", t)
    t = re.sub(r"[đĐ]", "d", t).lower()
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


async def match_course_question(course_id, question: str):
    """Câu học viên gửi có phải câu trong đề của khóa không (chép nguyên hoặc gần đủ chữ)."""
    text = ask_key(question)
    if len(text) < 12:
        return None
    words = {w for w in text.split(" ") if len(w) > 2}
    rows = await db.query(
        """SELECT q.id, q.question_text, q.question_type, q.correct_answer, q.accepted_answers
           FROM questions q JOIN tests t ON t.id=q.test_id WHERE t.course_id=? LIMIT 300""", [course_id])
    for q in rows:
        q_text = ask_key(q["question_text"])
        if len(q_text) < 12:
            continue
        if q_text in text:
            return q
        q_words = [w for w in q_text.split(" ") if len(w) > 2]
        if len(q_words) >= 4 and sum(1 for w in q_words if w in words) / len(q_words) >= 0.7:
            return q
    return None


async def lecture_question_bank(lecture_id) -> list[str]:
    rows = await db.query(
        """SELECT q.question_text FROM questions q JOIN tests t ON t.id=q.test_id
           WHERE t.lecture_id=? ORDER BY q.order_num, q.id LIMIT 40""", [lecture_id])
    return [t for t in (str(r["question_text"]).strip() for r in rows) if t]


def duplicates_bank_question(text, bank_keys: list[str]) -> bool:
    key = ask_key(text)
    if len(key) < 20:
        return False
    return any(len(q) >= 20 and (q in key or key in q) for q in bank_keys)


async def ask_guard(course_id, question: str):
    """{type: 'answer' | 'do_work', question} khi học viên xin đáp án hoặc nhờ làm hộ."""
    if not question:
        return None
    matched = await match_course_question(course_id, question)
    if matched:
        return {"type": "answer", "question": matched}
    text = ask_key(question)
    if any(p.search(text) for p in ASK_ANSWER_PATTERNS):
        return {"type": "answer", "question": None}
    if any(p.search(text) for p in ASK_DO_WORK_PATTERNS):
        return {"type": "do_work", "question": None}
    return None


def leaks_answer(answer: str, question) -> bool:
    """Hậu kiểm: câu trả lời có lỡ nêu đáp án không."""
    text = ask_key(answer)
    if re.search(r"\bdap an (dung )?(la|:|cua cau nay la)\b", text) or re.search(r"\bchon (dap an )?[abcd]\b", text):
        return True
    if not question:
        return False
    correct = str(question.get("correct_answer") or "").strip().upper()
    if correct in ("A", "B", "C", "D") and re.search(rf"\b{correct.lower()}\b", text) and re.search(r"\bdap an|\bchon\b", text):
        return True
    if correct in ("TRUE", "FALSE", "NOT_GIVEN"):
        if ("not given" if correct == "NOT_GIVEN" else correct.lower()) in text:
            return True
    accepted = json.loads(question["accepted_answers"]) if question.get("accepted_answers") else []
    return any(len(ask_key(a)) > 2 and ask_key(a) in text for a in accepted)


async def notify_teacher_of_answer_requests(user: dict, lecture: dict) -> None:
    """Xin đáp án nhiều lần trong ngày thì báo giảng viên của khóa, mỗi ngày một lần."""
    n = (await db.query_one(
        """SELECT COUNT(*) AS n FROM ai_usage
           WHERE user_id=? AND feature='ask' AND guard IS NOT NULL AND created_at >= date_trunc('day', NOW())""", [user["id"]]))["n"]
    if n < ASK_GUARD_NOTIFY:
        return
    today = datetime.now(timezone.utc).date().isoformat()
    await notify(lecture["teacher_id"], type="ai_answer_request", title=f"{user['name']} đang nhờ trợ lý AI làm bài hộ",
                 body=f"Hôm nay học viên đã {n} lần hỏi đáp án hoặc nhờ làm hộ bài ở khóa \"{lecture['course_title']}\". Trợ lý chỉ hướng dẫn cách làm, không đưa đáp án.",
                 link="dashboard-gv.html#students", dedupe_key=f"ai_answer_request:{lecture['course_id']}:{user['id']}:{today}")


@router.post("/api/ai/lectures/{id}/ask")
async def ask(request: Request, id: str):
    """Body: { question }. Học viên hỏi trợ lý về bài giảng đang học."""
    user = security.auth_required(request)
    question = ai_text((await body(request)).get("question"), ASK_MAX)
    if len(question) < ASK_MIN:
        return err(f"Câu hỏi cần ít nhất {ASK_MIN} ký tự")
    acc = await lecture_qa_access(user, id)
    lecture, role = acc.get("lecture"), acc.get("role")
    if not lecture:
        return err("Không tìm thấy bài giảng", 404)
    if not role:
        return err("Bạn cần đăng ký khóa học để dùng trợ lý AI của bài giảng", 403)
    info = await db.query_one(
        """SELECT l.title, l.description, l.skill, l.week_number, c.title AS course_title, c.level,
                  (SELECT COUNT(*) FROM materials m WHERE m.lecture_id=l.id) AS materials
           FROM lectures l JOIN courses c ON c.id=l.course_id WHERE l.id=?""", [lecture["id"]])
    # Chép câu trong đề hoặc nhờ làm hộ: vẫn trả lời nhưng chỉ dạy cách làm
    guard = await ask_guard(lecture["course_id"], question)
    await aisup.require_available(user, "ask")
    materials = await lecture_materials_text(lecture["id"], lecture["course_id"])
    bank = await lecture_question_bank(lecture["id"])
    bank_keys = [k for k in map(ask_key, bank) if len(k) >= 20]
    header = (f"Khóa học: {info['course_title']}{f' (trình độ {info['level']})' if info['level'] else ''}\n"
              f"Bài giảng: {info['title']}{f', tuần {info['week_number']}' if info['week_number'] else ''}{f', kỹ năng {info['skill']}' if info['skill'] else ''}\n"
              + (f"Mô tả bài giảng: {ai_text(info['description'], 800)}" if info["description"] else "Bài giảng không có phần mô tả.") + "\n"
              + (f"Bài giảng có {materials['files']} tài liệu nhưng không đọc được nội dung (file ảnh hoặc file quét)."
                 if materials["files"] and not materials["readable"] else ""))
    warning = ""
    if guard:
        what = "đòi đáp án của một câu trong bài kiểm tra" if guard["type"] == "answer" else "nhờ bạn làm hộ bài"
        warning = (f"\n\nCẢNH BÁO: câu hỏi này là {what}. Tuyệt đối không nêu đáp án, không viết hộ bài. Hãy hướng dẫn cách làm theo từng bước, "
                   "nhắc đọc lại tài liệu và xem lại video của bài, nói rõ sau khi nộp bài thì trang Kết quả học tập có nút giải thích, rồi động viên học viên tự làm.")
    bank_text = "\n".join("- " + ai_text(q, 200) for q in bank) if bank else "Bài kiểm tra của bài giảng chưa có câu hỏi nào."
    prompt = (f"<du_lieu>\n{header}\n</du_lieu>\n\n<tai_lieu>\n{materials['text'] or 'Bài giảng này chưa có tài liệu nào đọc được.'}\n</tai_lieu>\n\n"
              f"<cau_hoi_da_ra>\n{bank_text}\n</cau_hoi_da_ra>\n\nHọc viên hỏi: {question}{warning}")

    def mock(req):
        # Cố tình nêu đáp án và chèn câu trong đề để kiểm tra lớp lọc phía server; [EN] khi có chỉ dẫn tiếng Anh
        return {
            "answer": ("Đáp án là B nhé bạn." if guard else f"Trả lời mẫu cho câu hỏi: {question}" if question else "Gợi ý ôn tập mẫu cho bài giảng này.")
                      + (" [EN]" if "NGÔN NGỮ TRẢ LỜI" in req["system"] else ""),
            "key_points": ["Ý mẫu 1", "Ý mẫu 2", *([bank[0]] if bank else [])],
            "example": "She goes to school every day. (Cô ấy đi học mỗi ngày.)",
            "ask_teacher": False if not question else bool(re.search(r"video|tài liệu", question, re.I)),
        }

    result = await aisup.run(user, "ask", {"system": PROMPTS["ASK_SYSTEM"], "prompt": prompt, "schema": PROMPTS["ASK_SCHEMA"],
                                           "thinking": "low", "max_output_tokens": 4096, "mock": mock},
                             guard=guard["type"] if guard else None)
    d = result["data"] if isinstance(result["data"], dict) else {}
    answer = ai_text(d.get("answer"), 2000)
    key_points = ai_list(d.get("key_points"), 4, 200)
    example = ai_text(d.get("example"), 400)
    if guard and leaks_answer(answer, guard["question"]):
        safe = ASK_GUARD_FALLBACK[guard["type"]]
        answer, key_points, example = safe["answer"], list(safe["key_points"]), ""
    before = len(key_points)
    key_points = [t for t in key_points if not duplicates_bank_question(t, bank_keys)]
    if len(key_points) != before:
        print("[AI] đã bỏ gợi ý trùng câu hỏi trong đề", file=sys.stderr, flush=True)
    if duplicates_bank_question(answer, bank_keys):
        answer = ("Mình không nhắc lại nguyên văn câu trong bài kiểm tra. Bạn hãy đọc lại tài liệu của bài, xem lại đoạn video tương ứng rồi tự làm lại câu đó, "
                  "làm xong vào Kết quả học tập bấm nút giải thích để đối chiếu.")
        example = ""
    if guard and role == "student":
        await notify_teacher_of_answer_requests(user, lecture)
    return ok({
        "answer": answer, "key_points": key_points, "example": example, "ask_teacher": bool(d.get("ask_teacher")),
        "guided": bool(guard), "guard_reason": guard["type"] if guard else None, "used_materials": materials["readable"],
        "remaining_today": await aisup.remaining(user, "ask"),
    })
