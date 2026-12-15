"""Luyện viết (server.js dòng 6591–7243): admin soạn đề, học viên nộp bài, AI chấm ở nền theo tiêu chí của kỳ thi,
kèm kiểm tra tính trung thực (trùng bài trong hệ thống, tra cứu web, dấu hiệu dùng AI). Thống kê lượt AI cho admin."""
from __future__ import annotations

import asyncio
import json
import math
import os
import re
import sys
import time

from fastapi import APIRouter, Request

from .. import ai, db, security, session
from .. import ai_support as aisup
from .. import jsutil as js
from ..ai_support import PROMPTS, ai_list, ai_text, is_id
from ..http import body, err, ok
from ..learning import js_round
from ..notify import notify

router = APIRouter()

WRITING_TASKS: dict = PROMPTS["WRITING_TASKS"]
WRITING_MIN_WORDS = 30
WRITING_MAX_CHARS = 12000
PERSONAL_PROMPT_MAX = 30  # mỗi học viên giữ tối đa bấy nhiêu đề riêng
_WORD = re.compile(r"[A-Za-zÀ-ỹ0-9]+(?:['’-][A-Za-zÀ-ỹ0-9]+)*")
_MISSING = object()


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def count_words(text) -> int:
    return len(_WORD.findall(str(text).strip()))


def writing_prompt_input(b: dict, current: dict | None) -> dict:
    def pick(key):
        return current.get(key) if key not in b and current else b.get(key, _MISSING)

    def present(v):
        return v is not _MISSING

    task_type = pick("task_type")
    task = WRITING_TASKS.get(task_type) if isinstance(task_type, str) else None
    if not task:
        return {"error": "Chọn dạng bài viết"}
    title = js.string(pick("title") if present(pick("title")) else None).strip()
    prompt_text = js.string(pick("prompt_text") if present(pick("prompt_text")) else None).strip()
    if not title or len(title) > 200:
        return {"error": "Tên đề từ 1 đến 200 ký tự"}
    if len(prompt_text) < 20 or len(prompt_text) > 5000:
        return {"error": "Nội dung đề từ 20 đến 5000 ký tự"}

    def num(key, default):
        v = pick(key)
        if not present(v) or v == "":
            return default
        return js.number(v) if v is not None else 0.0

    min_words = num("min_words", task["minWords"])
    minutes = num("time_minutes", task["minutes"])
    if not js.is_integer(min_words) or min_words < 20 or min_words > 1000:
        return {"error": "Số từ tối thiểu từ 20 đến 1000"}
    if not js.is_integer(minutes) or minutes < 0 or minutes > 180:
        return {"error": "Thời gian gợi ý từ 0 đến 180 phút"}
    status = pick("status")
    status = status if present(status) and js.truthy(status) else "active"
    if status not in ("active", "draft"):
        return {"error": "Trạng thái không hợp lệ"}
    return {"task_type": task_type, "title": title, "prompt_text": prompt_text, "min_words": int(min_words),
            "time_minutes": int(minutes), "status": status}


def _task_info(task_type: str) -> dict:
    return WRITING_TASKS.get(task_type) or {}


# ── Admin: đề viết, thống kê AI, bài cần xem lại ─────────────
@router.get("/api/admin/writing-prompts")
async def admin_prompts(request: Request):
    security.role_required(request, "admin")
    rows = await db.query(
        """SELECT p.*, (SELECT COUNT(*) FROM writing_submissions s WHERE s.prompt_id=p.id AND s.status='graded') AS submissions,
                  (SELECT ROUND(AVG(s.overall_score), 1) FROM writing_submissions s WHERE s.prompt_id=p.id AND s.status='graded') AS avg_score
           FROM writing_prompts p WHERE p.status <> 'personal' ORDER BY p.created_at DESC""")
    return ok([{**r, "task_label": _task_info(r["task_type"]).get("label"), "scale_max": _task_info(r["task_type"]).get("scaleMax")} for r in rows])


@router.post("/api/admin/writing-prompts")
async def admin_create_prompt(request: Request):
    admin = security.role_required(request, "admin")
    inp = writing_prompt_input(await body(request), None)
    if inp.get("error"):
        return err(inp["error"])
    r = await db.query(
        """INSERT INTO writing_prompts (task_type, title, prompt_text, min_words, time_minutes, status, created_by)
           VALUES (?,?,?,?,?,?,?) RETURNING id""",
        [inp["task_type"], inp["title"], inp["prompt_text"], inp["min_words"], inp["time_minutes"], inp["status"], admin["id"]])
    return ok({"id": r.insert_id}, 201)


@router.put("/api/admin/writing-prompts/{id}")
async def admin_update_prompt(request: Request, id: str):
    security.role_required(request, "admin")
    if not is_id(id):
        return err("Không tìm thấy đề", 404)
    current = await db.query_one("SELECT * FROM writing_prompts WHERE id=?", [id])
    if not current:
        return err("Không tìm thấy đề", 404)
    inp = writing_prompt_input(await body(request), current)
    if inp.get("error"):
        return err(inp["error"])
    await db.query("UPDATE writing_prompts SET task_type=?, title=?, prompt_text=?, min_words=?, time_minutes=?, status=? WHERE id=?",
                   [inp["task_type"], inp["title"], inp["prompt_text"], inp["min_words"], inp["time_minutes"], inp["status"], current["id"]])
    return ok()


@router.delete("/api/admin/writing-prompts/{id}")
async def admin_delete_prompt(request: Request, id: str):
    security.role_required(request, "admin")
    if not is_id(id):
        return err("Không tìm thấy đề", 404)
    used = await db.query_one("SELECT COUNT(*) AS n FROM writing_submissions WHERE prompt_id=?", [id])
    if used["n"]:
        return err("Đề đã có học viên nộp bài nên không xóa được. Hãy chuyển sang trạng thái nháp để ẩn đề.", 409)
    r = await db.query("DELETE FROM writing_prompts WHERE id=?", [id])
    if not r.affected_rows:
        return err("Không tìm thấy đề", 404)
    return ok()


@router.get("/api/admin/ai-usage")
async def admin_ai_usage(request: Request):
    """Số lượt AI theo tính năng hôm nay và 30 ngày, token, lỗi gần đây."""
    security.role_required(request, "admin")
    by_feature = await db.query(
        """SELECT feature,
                  COUNT(*) FILTER (WHERE status='ok' AND created_at >= date_trunc('day', NOW())) AS today,
                  COUNT(*) FILTER (WHERE status='ok') AS calls,
                  COUNT(*) FILTER (WHERE status='cached') AS cached,
                  COUNT(*) FILTER (WHERE status='error') AS errors,
                  COUNT(*) FILTER (WHERE guard IN ('answer','do_work')) AS guarded,
                  COUNT(DISTINCT user_id) FILTER (WHERE status='ok') AS users,
                  COALESCE(SUM(input_tokens), 0) AS input_tokens,
                  COALESCE(SUM(output_tokens), 0) AS output_tokens
           FROM ai_usage WHERE created_at >= NOW() - INTERVAL '30 days' GROUP BY feature""")
    recent_errors = await db.query(
        """SELECT a.feature, a.error_code, a.created_at, u.name AS user_name
           FROM ai_usage a LEFT JOIN users u ON u.id=a.user_id
           WHERE a.status='error' ORDER BY a.created_at DESC LIMIT 8""")
    writing = await db.query_one(
        """SELECT COUNT(*) FILTER (WHERE status='graded') AS graded, COUNT(*) FILTER (WHERE status='failed') AS failed
           FROM writing_submissions""")
    zero = {"today": 0, "calls": 0, "cached": 0, "errors": 0, "guarded": 0, "users": 0, "input_tokens": 0, "output_tokens": 0}
    features = [{"feature": f, "label": aisup.FEATURE_LABELS[f], "daily_limit": aisup.DAILY_LIMITS[f], **zero,
                 **next((r for r in by_feature if r["feature"] == f), {})} for f in aisup.DAILY_LIMITS]
    return ok({
        "enabled": ai.is_configured(), "model": ai.model_name(), "features": features,
        "daily_total": aisup.DAILY_TOTAL, "total_today": await aisup.total_today(),
        "recent_errors": [{**e, "error_code": e["error_code"] or "unknown"} for e in recent_errors],
        "writing": writing,
    })


@router.get("/api/admin/writing-flags")
async def admin_writing_flags(request: Request):
    """Bài viết có dấu hiệu trùng lặp hoặc có thể dùng AI."""
    security.role_required(request, "admin")
    rows = await db.query(
        """SELECT s.id, s.overall_score, s.scale_max, s.word_count, s.created_at, s.integrity,
                  u.name AS user_name, u.email AS user_email, p.title AS prompt_title
           FROM writing_submissions s JOIN users u ON u.id=s.user_id JOIN writing_prompts p ON p.id=s.prompt_id
           WHERE s.integrity IS NOT NULL
             AND (s.integrity::jsonb->>'similarity_level' IN ('vua','cao') OR s.integrity::jsonb->>'ai_likelihood' IN ('vua','cao'))
           ORDER BY s.created_at DESC LIMIT 50""")
    out = []
    for r in rows:
        integrity = r.pop("integrity")
        out.append({**r, "integrity": json.loads(integrity)})
    return ok(out)


@router.get("/api/admin/writing/{id}")
async def admin_writing_detail(request: Request, id: str):
    security.role_required(request, "admin")
    if not is_id(id):
        return err("Không tìm thấy bài viết", 404)
    owner = await db.query_one("SELECT user_id FROM writing_submissions WHERE id=?", [id])
    if not owner:
        return err("Không tìm thấy bài viết", 404)
    return ok(await writing_submission_view(id, owner["user_id"]))


# ── Đề viết cho học viên ─────────────────────────────────────
async def prompts_data(viewer: dict | None) -> dict:
    """Đề đang mở, kèm số lần nộp và điểm cao nhất của người đang đăng nhập."""
    mine_cols = """, (SELECT COUNT(*) FROM writing_submissions s WHERE s.prompt_id=p.id AND s.user_id=? AND s.status='graded') AS my_submissions,
                 (SELECT MAX(s.overall_score) FROM writing_submissions s WHERE s.prompt_id=p.id AND s.user_id=? AND s.status='graded') AS my_best,
                 (SELECT s.id FROM writing_submissions s WHERE s.prompt_id=p.id AND s.user_id=? ORDER BY s.created_at DESC, s.id DESC LIMIT 1) AS my_latest_id"""
    rows = await db.query(
        f"""SELECT p.id, p.task_type, p.title, p.prompt_text, p.min_words, p.time_minutes, p.created_at, p.status
                   {mine_cols if viewer else ''}
            FROM writing_prompts p
            WHERE p.status='active' {"OR (p.status='personal' AND p.created_by=?)" if viewer else ''}
            ORDER BY (p.status='personal') DESC, p.created_at DESC""",
        [viewer["id"]] * 4 if viewer else [])
    out = []
    for r in rows:
        status = r.pop("status")
        t = WRITING_TASKS[r["task_type"]]
        out.append({**r, "mine": status == "personal", "exam": t["exam"], "task_label": t["label"], "scale_max": t["scaleMax"]})
    return {"enabled": ai.is_configured(), "prompts": out}


@router.get("/api/writing/prompts")
async def prompts(request: Request):
    return ok(await prompts_data(session.get(request).user))


def can_see_prompt(prompt: dict, viewer: dict | None) -> bool:
    """Đề công khai ai cũng xem; đề riêng chỉ chủ nhân và admin."""
    return (prompt["status"] == "active" or (viewer or {}).get("role") == "admin"
            or (prompt["status"] == "personal" and viewer is not None and prompt["created_by"] == viewer.get("id")))


async def prompt_data(viewer: dict | None, id: str) -> dict | None:
    """Một đề viết kèm các lần đã viết của người đang đăng nhập."""
    if not is_id(id):
        return None
    p = await db.query_one("SELECT id, task_type, title, prompt_text, min_words, time_minutes, status, created_by FROM writing_prompts WHERE id=?", [id])
    if not p or not can_see_prompt(p, viewer):
        return None
    task = WRITING_TASKS[p["task_type"]]
    history = []
    if viewer:
        history = await db.query(
            """SELECT id, word_count, status, overall_score, scale_max, created_at FROM writing_submissions
               WHERE prompt_id=? AND user_id=? ORDER BY created_at DESC LIMIT 20""", [p["id"], viewer["id"]])
    return {"prompt": {**p, "exam": task["exam"], "task_label": task["label"], "scale_max": task["scaleMax"], "criteria": task["criteria"]},
            "history": history, "enabled": ai.is_configured()}


@router.get("/api/writing/prompts/{id}")
async def prompt_detail(request: Request, id: str):
    data = await prompt_data(session.get(request).user, id)
    return ok(data) if data else err("Không tìm thấy đề", 404)


# ── Chấm bài ─────────────────────────────────────────────────
def writing_schema(task: dict) -> dict:
    return {
        "type": "object",
        "properties": {
            "criteria": {
                "type": "array",
                "description": f"Đúng {len(task['criteria'])} mục theo thứ tự: {'; '.join(task['criteria'])}",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "score": {"type": "number", "description": f"Từ 0 đến {task['scaleMax']}, bước {task['step']}"},
                        "comment": {"type": "string", "description": "Nhận xét 2 đến 3 câu, có ví dụ từ bài"},
                    },
                    "required": ["name", "score", "comment"],
                },
            },
            "overall_comment": {"type": "string", "description": "Nhận xét tổng quát 2 đến 4 câu"},
            "strengths": {"type": "array", "items": {"type": "string"}},
            "improvements": {"type": "array", "items": {"type": "string"}},
            "corrections": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"original": {"type": "string"}, "corrected": {"type": "string"}, "explanation": {"type": "string"}},
                    "required": ["original", "corrected", "explanation"],
                },
            },
            "sample_paragraph": {"type": "string"},
            "integrity": {
                "type": "object",
                "description": "Dấu hiệu bài có thể do công cụ AI viết, chỉ để tham khảo",
                "properties": {
                    "ai_likelihood": {"type": "string", "enum": ["thap", "vua", "cao"]},
                    "signals": {"type": "array", "items": {"type": "string"}, "description": "1 đến 4 dấu hiệu quan sát được trong bài"},
                    "note": {"type": "string", "description": "Một câu trung lập, không buộc tội"},
                },
                "required": ["ai_likelihood", "signals", "note"],
            },
        },
        "required": ["criteria", "overall_comment", "strengths", "improvements", "corrections", "sample_paragraph", "integrity"],
    }


def round_to_step(value: float, step: float) -> float:
    return js_round(value / step) * step


def ielts_overall_band(average: float) -> float:
    """Trung bình các tiêu chí: lẻ dưới .25 làm tròn xuống, từ .25 lên .5, từ .75 lên số nguyên kế tiếp."""
    whole = math.floor(average + 1e-9)
    fraction = average - whole
    if fraction < 0.25 - 1e-9:
        return whole
    if fraction < 0.75 - 1e-9:
        return whole + 0.5
    return whole + 1


def clean_writing_result(data: dict, task: dict, essay: str) -> dict | None:
    by_index = data.get("criteria") if isinstance(data.get("criteria"), list) else []
    criteria = []
    for i, name in enumerate(task["criteria"]):
        item = by_index[i] if i < len(by_index) and isinstance(by_index[i], dict) else {}
        raw = js.number(item["score"]) if "score" in item else math.nan
        score = min(task["scaleMax"], max(0, round_to_step(raw, task["step"]))) if math.isfinite(raw) else None
        criteria.append({"name": name, "score": score, "comment": ai_text(item.get("comment"), 700)})
    if any(c["score"] is None for c in criteria):
        return None
    average = sum(c["score"] for c in criteria) / len(criteria)
    overall = ielts_overall_band(average) if task["exam"] == "IELTS" else round_to_step(average, task["step"])
    normalized = re.sub(r"\s+", " ", essay)
    corrections = []
    for c in data.get("corrections") if isinstance(data.get("corrections"), list) else []:
        c = c if isinstance(c, dict) else {}
        item = {"original": ai_text(c.get("original"), 400), "corrected": ai_text(c.get("corrected"), 400), "explanation": ai_text(c.get("explanation"), 400)}
        # Chỉ giữ lỗi trích đúng từ bài viết (tránh AI bịa câu không có trong bài)
        if item["original"] and item["corrected"] and re.sub(r"\s+", " ", item["original"]) in normalized:
            corrections.append(item)
    return {
        "overall_score": min(task["scaleMax"], overall),
        "criteria": criteria,
        "overall_comment": ai_text(data.get("overall_comment"), 1200),
        "strengths": ai_list(data.get("strengths"), 4, 300),
        "improvements": ai_list(data.get("improvements"), 5, 300),
        "corrections": corrections[:8],
        "sample_paragraph": ai_text(data.get("sample_paragraph"), 2000),
    }


# Kiểm tra tính trung thực: so trùng (thuật toán), tra cứu web (Gemini + Google Search), dấu hiệu AI (mô hình nhận xét)
SHINGLE_SIZE = 8         # so trùng theo cụm 8 từ liên tiếp
SIMILARITY_MIN = 15      # dưới mức này coi như trùng ngẫu nhiên
ESSAY_COMPARE_LIMIT = 200


def essay_words(text) -> list[str]:
    t = re.sub(r"[^a-z0-9\s']", " ", str(text or "").lower())
    return [w for w in re.sub(r"\s+", " ", t).strip().split(" ") if w]


def shingles(text) -> set[str]:
    words = essay_words(text)
    return {" ".join(words[i:i + SHINGLE_SIZE]) for i in range(len(words) - SHINGLE_SIZE + 1)}


def overlap_percent(mine: set, other: set) -> int:
    if not mine or not other:
        return 0
    return js_round(sum(1 for s in mine if s in other) / len(mine) * 100)


async def check_essay_similarity(*, user_id, prompt_id, essay, prompt_text, submission_id) -> dict:
    """So với đề bài, bài cũ của chính học viên và bài của học viên khác."""
    mine = shingles(essay)
    if len(mine) < 5:
        return {"checked": True, "matches": []}
    matches = []
    from_prompt = overlap_percent(mine, shingles(prompt_text))
    if from_prompt >= SIMILARITY_MIN:
        matches.append({"type": "prompt", "percent": from_prompt, "label": "chép lại đề bài"})
    rows = await db.query(
        """SELECT s.id, s.user_id, s.essay, u.name AS user_name, p.title AS prompt_title
           FROM writing_submissions s JOIN users u ON u.id=s.user_id JOIN writing_prompts p ON p.id=s.prompt_id
           WHERE s.id <> ? AND (s.prompt_id=? OR s.user_id=?)
           ORDER BY s.id DESC LIMIT ?""", [submission_id or 0, prompt_id, user_id, ESSAY_COMPARE_LIMIT])
    for row in rows:
        percent = overlap_percent(mine, shingles(row["essay"]))
        if percent < SIMILARITY_MIN:
            continue
        own = row["user_id"] == user_id
        matches.append({"type": "own" if own else "other", "percent": percent, "submission_id": row["id"],
                        "label": f"trùng bài cũ của chính bạn ở đề \"{row['prompt_title']}\"" if own else f"trùng bài của học viên khác ({row['user_name']})"})
    severity = {"other": 3, "prompt": 2, "own": 1}
    matches.sort(key=lambda m: (-m["percent"], -severity[m["type"]]))
    return {"checked": True, "matches": matches[:3]}


_web_check_paused_until = 0.0  # hết hạn mức thì nghỉ một tiếng rồi mới thử lại


async def check_web_plagiarism(user: dict, essay: str) -> dict:
    global _web_check_paused_until
    if os.environ.get("AI_WEB_PLAGIARISM") == "off":
        return {"checked": False, "reason": "đã tắt trong cấu hình"}
    if time.time() * 1000 < _web_check_paused_until:
        return {"checked": False, "reason": "tài khoản Google chưa có hạn mức tra cứu web"}
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", str(essay))]
    sentences = sorted((s for s in sentences if len(essay_words(s)) >= 12), key=len, reverse=True)[:3]
    if not sentences:
        return {"checked": False, "reason": "bài quá ngắn để tra cứu"}
    try:
        result = await aisup.run_background(user, "writing", {
            "system": "Bạn kiểm tra đạo văn. Dùng công cụ tìm kiếm để xem các câu được đưa có xuất hiện gần như nguyên văn trong bài mẫu, blog hay tài liệu trên mạng không. Chỉ liệt kê câu thực sự tìm thấy nguồn, không suy đoán.",
            "prompt": "Các câu cần kiểm tra:\n" + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(sentences)),
            "schema": PROMPTS["WEB_CHECK_SCHEMA"], "tools": [{"type": "google_search"}], "thinking": "low", "max_output_tokens": 2000,
            "mock": lambda _: {"found": []},
        }, guard="web_check")  # ghi riêng, không trừ vào lượt chấm bài của học viên
        data = result["data"] if isinstance(result["data"], dict) else {}
        found = []
        for x in data.get("found") if isinstance(data.get("found"), list) else []:
            x = x if isinstance(x, dict) else {}
            item = {"quote": ai_text(x.get("quote"), 300), "source": ai_text(x.get("source"), 200)}
            if item["quote"] and item["source"] and item["quote"][:40] in essay:
                found.append(item)
        return {"checked": True, "found": found[:5]}
    except Exception as e:  # noqa: BLE001
        quota = getattr(e, "code", None) == "quota"
        if quota:
            _web_check_paused_until = time.time() * 1000 + 60 * 60 * 1000
        return {"checked": False, "reason": "tài khoản Google chưa có hạn mức tra cứu web" if quota else "không tra cứu được lúc này"}


def build_integrity(similarity: dict, web: dict, ai_signals) -> dict:
    top = similarity["matches"][0] if similarity["matches"] else None
    if top and top["percent"] >= 40:
        level = "cao"
    elif (top and top["percent"] >= SIMILARITY_MIN) or web.get("found"):
        level = "vua"
    else:
        level = "thap"
    sig = ai_signals if isinstance(ai_signals, dict) else {}
    return {
        "similarity_level": level,
        "matches": similarity["matches"],
        "web": {"checked": bool(web.get("checked")), "reason": web.get("reason") or None, "found": web.get("found") or []},
        "ai_likelihood": sig.get("ai_likelihood") if sig.get("ai_likelihood") in ("thap", "vua", "cao") else "thap",
        "ai_signals": ai_list(sig.get("signals"), 4, 200),
        "note": ai_text(sig.get("note"), 300),
    }


async def grade_writing_submission(user: dict, submission: dict, prompt: dict):
    """Chấm ở nền; xong thì cập nhật bài và báo qua chuông."""
    task = WRITING_TASKS[prompt["task_type"]]
    ai_prompt = f"""Dạng bài: {task['label']}
Thang điểm: 0 đến {task['scaleMax']}, bước {task['step']}
Tiêu chí (chấm theo đúng thứ tự): {'; '.join(task['criteria'])}
Số từ tối thiểu của đề: {prompt['min_words']}
Số từ của bài: {submission['word_count']}

Đề bài:
{prompt['prompt_text']}

<bai_viet>
{submission['essay']}
</bai_viet>"""

    def mock(_):
        return {
            "criteria": [{"name": name, "score": 6 + (0.5 if i == 0 else 0) if task["scaleMax"] == 9 else 3, "comment": f"Nhận xét mẫu cho {name}."}
                         for i, name in enumerate(task["criteria"])],
            "overall_comment": "Bài viết rõ ý nhưng cần thêm ví dụ cụ thể.",
            "strengths": ["Bố cục rõ ràng"],
            "improvements": ["Dùng thêm từ nối đa dạng"],
            "corrections": [
                {"original": " ".join([w for w in re.split(r"\s+", submission["essay"])][:4]), "corrected": "Sửa mẫu", "explanation": "Giải thích mẫu"},
                {"original": "câu không có trong bài viết", "corrected": "x", "explanation": "phải bị loại"},
            ],
            "sample_paragraph": "A sample improved paragraph.",
            "integrity": {"ai_likelihood": "thap", "signals": ["Có lỗi chia động từ và ví dụ cá nhân cụ thể, giống bài tự viết"],
                          "note": "Chưa thấy dấu hiệu rõ của công cụ AI."},
        }

    try:
        result = await aisup.run_background(user, "writing", {"system": PROMPTS["WRITING_SYSTEM"], "prompt": ai_prompt, "schema": writing_schema(task),
                                                              "thinking": "medium", "max_output_tokens": 12000, "mock": mock})
    except Exception as e:  # noqa: BLE001
        return await fail_writing_submission(user, submission, prompt,
                                             e.message if isinstance(e, ai.AiError) else "Chấm bài chưa thành công, bạn có thể bấm chấm lại.")
    data = result["data"] if isinstance(result["data"], dict) else {}
    graded = clean_writing_result(data, task, submission["essay"])
    if not graded:
        return await fail_writing_submission(user, submission, prompt, "Trợ lý AI trả về điểm không hợp lệ, bạn có thể bấm chấm lại.")
    overall_score = graded.pop("overall_score")
    integrity = None
    try:  # lỗi ở bước kiểm tra trung thực không được làm hỏng kết quả chấm
        similarity = await check_essay_similarity(
            user_id=user["id"], prompt_id=prompt.get("prompt_id") if prompt.get("prompt_id") is not None else prompt.get("id"),
            essay=submission["essay"], prompt_text=prompt["prompt_text"], submission_id=submission["id"])
        web = await check_web_plagiarism(user, submission["essay"])
        integrity = build_integrity(similarity, web, data.get("integrity"))
    except Exception as e:  # noqa: BLE001
        print("Không kiểm tra được tính trung thực của bài viết:", e, file=sys.stderr, flush=True)
    await db.query(
        "UPDATE writing_submissions SET status='graded', overall_score=?, scale_max=?, result=?, integrity=?, error=NULL, model=?, graded_at=NOW() WHERE id=?",
        [overall_score, task["scaleMax"], _json(graded), _json(integrity) if integrity else None, result["model"], submission["id"]])
    score_text = js.string(float(overall_score))
    await notify(user["id"], type="writing_graded",
                 title=f"Đã chấm xong bài viết \"{prompt.get('title') or prompt.get('prompt_title') or 'Luyện viết'}\"",
                 body=f"Điểm ước tính {score_text}/{task['scaleMax']}. Bấm để xem nhận xét và phần sửa lỗi.",
                 link=f"writing-task.html?submission={submission['id']}", dedupe_key=f"writing_graded:{submission['id']}")
    return True


async def fail_writing_submission(user: dict, submission: dict, prompt: dict, message: str):
    await db.query("UPDATE writing_submissions SET status='failed', error=? WHERE id=?", [str(message)[:200], submission["id"]])
    await notify(user["id"], type="writing_graded", title="Bài viết chưa chấm được",
                 body=f"{message} Mở bài viết rồi bấm nút chấm lại giúp mình nhé.",
                 link=f"writing-task.html?submission={submission['id']}", dedupe_key=f"writing_failed:{submission['id']}:{int(time.time() * 1000)}")
    return None


_tasks: set = set()


def start_writing_grading(user: dict, submission: dict, prompt: dict) -> None:
    """Chấm ở nền, lỗi bất ngờ cũng không làm sập tiến trình."""
    async def runner():
        try:
            await grade_writing_submission(user, submission, prompt)
        except Exception as e:  # noqa: BLE001
            print("Lỗi khi chấm bài viết:", e, file=sys.stderr, flush=True)
            try:
                await fail_writing_submission(user, submission, prompt, "Chấm bài bị gián đoạn, bạn có thể bấm chấm lại.")
            except Exception:  # noqa: BLE001
                pass
    task = asyncio.get_running_loop().create_task(runner())
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


async def writing_submission_view(id, user_id) -> dict | None:
    s = await db.query_one(
        """SELECT s.*, p.title AS prompt_title, p.task_type, p.prompt_text, p.min_words
           FROM writing_submissions s JOIN writing_prompts p ON p.id=s.prompt_id WHERE s.id=? AND s.user_id=?""", [id, user_id])
    if not s:
        return None
    result, integrity = s.pop("result"), s.pop("integrity")
    t = WRITING_TASKS[s["task_type"]]
    return {**s, "task_label": t["label"], "exam": t["exam"],
            "result": json.loads(result) if result else None, "integrity": json.loads(integrity) if integrity else None}


async def release_stuck_writing_submissions() -> None:
    """Bài kẹt ở trạng thái đang chấm quá 10 phút (máy chủ khởi động lại giữa chừng) thì cho chấm lại."""
    try:
        r = await db.query(
            """UPDATE writing_submissions SET status='failed', error=?
               WHERE status='grading' AND created_at < NOW() - INTERVAL '10 minutes'""", ["Chấm bài bị gián đoạn, bạn có thể bấm chấm lại."])
        if r.affected_rows:
            print(f"⚠️  {r.affected_rows} bài viết bị kẹt khi đang chấm, đã chuyển sang trạng thái chấm lại được", flush=True)
    except Exception as e:  # noqa: BLE001
        print("Không quét được bài viết bị kẹt:", e, file=sys.stderr, flush=True)


# ── Học viên: đề tự nhập, nộp bài, chấm lại, lịch sử ─────────
@router.post("/api/writing/prompts/mine")
async def create_personal_prompt(request: Request):
    """Học viên tự nhập đề rồi viết theo đề đó; đề riêng chỉ chính học viên thấy."""
    user = security.role_required(request, "user")
    inp = writing_prompt_input({**(await body(request)), "status": "active"}, None)
    if inp.get("error"):
        return err(inp["error"])
    n = (await db.query_one("SELECT COUNT(*) AS n FROM writing_prompts WHERE created_by=? AND status='personal'", [user["id"]]))["n"]
    if n >= PERSONAL_PROMPT_MAX:
        return err(f"Bạn đang có {n} đề tự nhập, hãy xóa bớt đề cũ trước khi thêm đề mới.", 409)
    if security.rate_limited(f"writing-prompt:{user['id']}", 10, 60 * 60 * 1000):
        return err("Bạn tạo đề quá nhanh, thử lại sau ít phút nhé.", 429)
    r = await db.query(
        """INSERT INTO writing_prompts (task_type, title, prompt_text, min_words, time_minutes, status, created_by)
           VALUES (?,?,?,?,?,'personal',?) RETURNING id""",
        [inp["task_type"], inp["title"], inp["prompt_text"], inp["min_words"], inp["time_minutes"], user["id"]])
    return ok({"id": r.insert_id}, 201)


@router.delete("/api/writing/prompts/mine/{id}")
async def delete_personal_prompt(request: Request, id: str):
    user = security.role_required(request, "user")
    if not is_id(id):
        return err("Không tìm thấy đề", 404)
    p = await db.query_one("SELECT id FROM writing_prompts WHERE id=? AND created_by=? AND status='personal'", [id, user["id"]])
    if not p:
        return err("Không tìm thấy đề", 404)
    used = await db.query_one("SELECT COUNT(*) AS n FROM writing_submissions WHERE prompt_id=?", [p["id"]])
    if used["n"]:
        return err("Bạn đã viết bài theo đề này nên không xóa được, giữ lại để xem điểm cũ nhé.", 409)
    await db.query("DELETE FROM writing_prompts WHERE id=?", [p["id"]])
    return ok()


@router.post("/api/writing/prompts/{id}/submit")
async def submit(request: Request, id: str):
    """Body: { essay }. Lưu bài, trả về ngay với trạng thái đang chấm, AI chấm ở nền rồi báo qua chuông."""
    user = security.role_required(request, "user")
    if not is_id(id):
        return err("Không tìm thấy đề", 404)
    b = await body(request)
    if not isinstance(b.get("essay"), str):
        return err("Thiếu bài viết")
    essay = b["essay"].replace("\r", "").strip()
    words = count_words(essay)
    if len(essay) > WRITING_MAX_CHARS:
        return err(f"Bài viết tối đa {WRITING_MAX_CHARS} ký tự")
    if words < WRITING_MIN_WORDS:
        return err(f"Bài viết cần ít nhất {WRITING_MIN_WORDS} từ để chấm")
    prompt = await db.query_one("SELECT * FROM writing_prompts WHERE id=?", [id])
    if not prompt or not can_see_prompt(prompt, user) or prompt["status"] == "draft":
        return err("Không tìm thấy đề", 404)
    await aisup.require_available(user, "writing")
    created = await db.query("INSERT INTO writing_submissions (user_id, prompt_id, essay, word_count) VALUES (?,?,?,?) RETURNING id",
                             [user["id"], prompt["id"], essay, words])
    submission = {"id": created.insert_id, "essay": essay, "word_count": words}
    view = await writing_submission_view(submission["id"], user["id"])
    start_writing_grading(user, submission, prompt)
    return ok(view, 201)


@router.post("/api/user/writing/{id}/regrade")
async def regrade(request: Request, id: str):
    """Chấm lại bài chưa chấm được (lỗi mạng, hết lượt tạm thời)."""
    user = security.role_required(request, "user")
    if not is_id(id):
        return err("Không tìm thấy bài viết", 404)
    s = await db.query_one(
        """SELECT s.id AS submission_id, s.essay, s.word_count, s.status AS submission_status,
                  s.prompt_id, p.task_type, p.prompt_text, p.min_words, p.title AS prompt_title
           FROM writing_submissions s JOIN writing_prompts p ON p.id=s.prompt_id
           WHERE s.id=? AND s.user_id=?""", [id, user["id"]])
    if not s:
        return err("Không tìm thấy bài viết", 404)
    if s["submission_status"] == "graded":
        return err("Bài viết đã được chấm", 409)
    await aisup.require_available(user, "writing")
    await db.query("UPDATE writing_submissions SET status='grading', error=NULL WHERE id=?", [s["submission_id"]])
    submission = {"id": s["submission_id"], "essay": s["essay"], "word_count": s["word_count"]}
    view = await writing_submission_view(submission["id"], user["id"])
    start_writing_grading(user, submission, s)
    return ok(view)


async def my_writing_data(user_id: int) -> list:
    rows = await db.query(
        """SELECT s.id, s.prompt_id, s.word_count, s.status, s.overall_score, s.scale_max, s.created_at,
                  p.title AS prompt_title, p.task_type, (p.status = 'personal') AS mine
           FROM writing_submissions s JOIN writing_prompts p ON p.id=s.prompt_id WHERE s.user_id=? ORDER BY s.created_at DESC LIMIT 200""",
        [user_id])
    return [{**r, "task_label": WRITING_TASKS[r["task_type"]]["label"], "exam": WRITING_TASKS[r["task_type"]]["exam"]} for r in rows]


@router.get("/api/user/writing")
async def my_writing(request: Request):
    return ok(await my_writing_data(security.role_required(request, "user")["id"]))


@router.get("/api/user/writing/{id}")
async def my_writing_detail(request: Request, id: str):
    user = security.role_required(request, "user")
    if not is_id(id):
        return err("Không tìm thấy bài viết", 404)
    view = await writing_submission_view(id, user["id"])
    if not view:
        return err("Không tìm thấy bài viết", 404)
    return ok(view)
