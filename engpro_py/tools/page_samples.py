"""Dữ liệu mẫu cho các trang Jinja2, đúng hình dạng các hàm *_data() trả về. Dùng ở render_pages.py và pytest.

`text` được đặt vào mọi chỗ người dùng nhập được, để test có thể truyền HTML độc hại vào.
"""
from datetime import datetime, timedelta, timezone

from app import views

USER = {"id": 1, "name": "Học viên", "email": "hv@example.com", "role": "user", "avatar": None}
NOW = datetime.now(timezone.utc)


def course(text="Khóa thử", **over) -> dict:
    return {"id": 1, "title": text, "description": text, "level": "Cơ bản", "band_from": "4.0", "band_to": "5.5", "price": 1490000,
            "status": "active", "category_name": "IELTS Mastery", "category_type": "IELTS", "teacher_name": text,
            "student_count": 3, "lecture_count": 2, "avg_rating": 4.5, "rating_count": 2, "enroll_status": None, **over}


def courses(text="Khóa thử") -> list[dict]:
    states = [None, "pending", "active", "rejected"]
    return [course(text, id=i + 1, enroll_status=s) for i, s in enumerate(states)] + [
        course(text, id=9, price=0, rating_count=0, category_type="TOEIC", band_from=None, band_to=None)]


def enrollments(text="Khóa thử") -> list[dict]:
    return [{**course(text, id=i + 1), "enrollment_id": i + 10, "enroll_status": status, "enrolled_at": NOW, "progress_percent": 0,
             "vnpay_status": vnpay, "vnpay_transaction_no": None, "vnpay_txn_ref": "T1"}
            for i, (status, vnpay) in enumerate([("active", "paid"), ("pending", "failed"), ("pending", None), ("rejected", None), ("paused", None)])]


def learning(text="Khóa thử") -> dict:
    due = NOW + timedelta(days=1)

    def item(kind, due_at):
        return {"kind": kind, "lecture_id": 1, "lecture_title": text, "number": 1, "has_video": True, "duration_minutes": 10,
                "test_title": text, "due_at": due_at}
    rows = [("active", 40, item("test", due)), ("active", 0, item("lecture", None)), ("active", 0, None), ("active", 100, None),
            ("completed", 100, None), ("pending", 0, None), ("rejected", 0, None), ("paused", 0, None)]
    return {
        "courses": [{**course(text, id=i + 1), "enroll_status": status, "progress_percent": pct, "done_lectures": pct // 50,
                     "enrolled_at": NOW, "next": nxt} for i, (status, pct, nxt) in enumerate(rows)],
        "deadlines": [{"course_id": 1, "lecture_id": 1, "test_title": text, "week": 1, "course_title": text, "due_at": NOW + timedelta(days=d)}
                      for d in (-1, 1, 5, 30)],
        "activity": {"today": "2026-12-15", "days": ["2026-12-14"],
                     "last28": {"active_days": 1, "video_minutes": 20, "lectures_completed": 1, "attempts": 2}},
    }


def results(text="Đề thử") -> tuple[dict, list]:
    attempts = [{"id": i, "kind": "course" if t == "course" else "admin", "test_type": t, "test_title": text, "group_title": text, "submitted_at": NOW,
                 "is_late": late, "passed": ok, "score": 66.5, "correct": 2, "total": 3, "has_detail": detail}
                for i, (t, late, ok, detail) in enumerate([("course", True, True, True), ("test_thu", False, False, False), ("luyen_de", False, True, True)])]
    data = {"summary": {"attempts": 3, "tests_done": 3, "avg_score": 66, "pass_rate": 67}, "attempts": attempts,
            "by_part": {"listening": {"answered": 10, "correct": 4}, "reading": {"answered": 10, "correct": 9}},
            "by_type": {"mcq": {"answered": 20, "correct": 13}}}
    placement = [{"exam": "ielts", "label": "IELTS", "band": "5.5", "level": "Trung cấp", "correct": 12, "total": 20, "created_at": NOW,
                  "skills": [{"cat": "Ngữ pháp", "correct": 5, "total": 8}]} for _ in range(2)]
    return data, placement


EMPTY_RESULTS = ({"summary": {"attempts": 0, "tests_done": 0, "avg_score": None, "pass_rate": None}, "attempts": [], "by_part": {}, "by_type": {}}, [])
EMPTY_LEARNING = {"courses": [], "deadlines": [], "activity": {"today": "2026-12-15", "days": [], "last28": {
    "active_days": 0, "video_minutes": 0, "lectures_completed": 0, "attempts": 0}}}


def course_detail(text="Khóa thử", me=None, **over) -> dict:
    lecture = {"title": text, "description": text, "skill": "Listening", "has_video": True, "video_duration": 5400, "duration_minutes": 10,
               "material_count": 1, "test_count": 1, "question_count": 5}
    return {
        "course": {**course(text), "objectives": [text], "preview": False, "due_weekday": 7, "due_time": "21:00:00", **over},
        "stats": {"lecture_count": 2, "video_seconds": 5400, "weeks": 1, "material_count": 1, "test_count": 1, "student_count": 3},
        "lectures": [{**lecture, "week_number": 1}, {**lecture, "week_number": None, "has_video": False}],
        "teacher": {"name": text, "avatar": None, "bio": text, "specialty": text, "avg_rating": 4.5, "rating_count": 2, "student_count": 3, "course_count": 1},
        "rating": {"average": 4.5, "count": 2}, "me": me,
    }


def reviews(text="Hay", staff=False) -> dict:
    rows = [{"id": i, "rating": 4, "comment": text, "user_name": text, "user_avatar": None, "is_mine": i == 1, "teacher_reply": text if i == 1 else None,
             "created_at": NOW - timedelta(days=1), "updated_at": NOW, **({"hidden": i == 2} if staff else {})} for i in (1, 2)]
    return {"rows": rows, "total": 12, "can_reply": staff, "can_moderate": staff,
            "summary": {"average": 4.5, "count": 12, "distribution": {"5": 6, "4": 6, "3": 0, "2": 0, "1": 0}}}


def viewer(status=None, review=None, role="user", allowed=True, is_teacher=False, text="Hay") -> dict:
    return {"role": role, "is_teacher": is_teacher, "enroll_status": status, "progress_percent": 40,
            "review": {"rating": 4, "comment": text, "hidden": True} if review else None,
            "review_permission": {"allowed": allowed, "reason": None if allowed else "Học ít nhất 1 bài giảng để đánh giá."}}


def profile(text="Học viên", **over) -> dict:
    return {**USER, "name": text, "phone": text, "email_verified": False, "sound_effects": 1, "email_reminders": 0, "ai_language": "en",
            "totp_enabled": False, "recovery_codes_left": 0, "stats": {"total": 3, "active_count": 1, "completed_count": 1}, **over}


def exam_tests(text="Đề thử", viewer=True) -> list[dict]:
    """Đề test thử / luyện đề: chưa làm, đang làm dở, đã làm, hết lượt."""
    mine = [(0, None, None, False, 0), (1, 80, True, True, 3), (2, 40, False, False, 0), (2, 66.5, True, False, 2)]
    return [{"id": i, "title": text, "type": "test_thu", "skill": "reading", "difficulty": level, "description": text, "duration_minutes": minutes,
             "num_questions": 10, "question_count": 10, "pass_percent": 60, "max_attempts": limit, "category_name": text, "category_type": exam,
             "listening_sections": 1, "reading_sections": 1, "taker_count": 4,
             **({"attempts_used": used, "best_score": best, "last_score": best, "last_passed": ok, "last_submitted_at": NOW, "in_progress": doing}
                if viewer else {})}
            for i, ((used, best, ok, doing, limit), exam, level, minutes) in enumerate(
                zip(mine, ("IELTS", "TOEFL", "TOEIC", None), ("easy", "medium", "hard", None), (20, 0, 10, None)), 1)]


def writing_prompts(text="Đề viết", viewer=True) -> dict:
    """Hai đề của trung tâm và một đề học viên tự tạo chưa viết bài nào."""
    rows = [{"id": i, "task_type": "ielts_task2", "title": text, "prompt_text": text * 40, "min_words": 250, "time_minutes": 40, "created_at": NOW,
             "mine": i == 3, "exam": exam, "task_label": exam + " Writing", "scale_max": scale,
             **({"my_submissions": n, "my_best": 6.5 if n else None, "my_latest_id": latest} if viewer else {})}
            for i, exam, scale, n, latest in ((1, "IELTS", 9, 2, 5), (2, "TOEIC", 5, 0, 6), (3, "IELTS", 9, 0, None))]
    return {"enabled": viewer, "prompts": rows if viewer else rows[:2]}


def my_writing(text="Đề viết") -> list[dict]:
    return [{"id": i, "prompt_id": 4, "word_count": 260, "status": status, "overall_score": 6 if status == "graded" else None, "scale_max": 9,
             "created_at": NOW - timedelta(days=i), "prompt_title": text, "task_type": "ielts_task2", "mine": True, "task_label": "IELTS Writing Task 2",
             "exam": "IELTS"} for i, status in enumerate(["graded", "failed", "grading", "graded", "graded", "graded"], 1)]


def submission(text="Bài viết", status="graded") -> dict:
    done = status == "graded"
    result = {"overall_comment": text, "criteria": [{"name": "Task Response", "score": 6, "comment": text}], "strengths": [text], "improvements": [],
              "corrections": [{"original": text, "corrected": text, "explanation": text}], "sample_paragraph": text}
    integrity = {"similarity_level": "vua", "ai_likelihood": "cao", "matches": [{"percent": 45, "label": text}],
                 "web": {"checked": True, "found": [{"quote": text, "source": text}]}, "ai_signals": [text], "note": text}
    return {"id": 1, "prompt_id": 2, "prompt_title": text, "task_type": "ielts_task2", "prompt_text": text, "min_words": 250, "essay": f"A {text} B",
            "word_count": 260, "status": status, "error": text if status == "failed" else None, "overall_score": 6 if done else None,
            "scale_max": 9 if done else None, "created_at": NOW, "task_label": "IELTS Writing Task 2", "exam": "IELTS",
            "result": result if done else None, "integrity": integrity if done else None}


def learn(text="Bài giảng", lectures=3, passed=(), weeks=True) -> dict:
    """Khóa đang học: bài 1 và 2 có bài kiểm tra, bài 3 không có."""
    rows = [{"id": i, "title": text, "skill": "Reading", "description": text, "duration_minutes": 10 if i == 1 else None, "video_path": "a.mp4",
             "video_duration": 600, "week_number": (i + 1) // 2 if weeks else None, "due_at": NOW + timedelta(days=2 * i - 3) if weeks else None}
            for i in range(1, lectures + 1)]
    return {"course": course(text), "lectures": rows, "enrollment": {"progress_percent": 33}, "passed_test_ids": list(passed), "video_complete_percent": 80,
            "tests": [{"id": 10 + i, "lecture_id": i, "title": text, "duration_minutes": 10, "num_questions": 5, "pass_percent": 60} for i in (1, 2)],
            "materials": [{"id": 1, "lecture_id": 1, "filename": text, "filepath": "uploads/a.pdf", "filetype": "pdf", "filesize": 10, "description": text}],
            "lecture_progress": [{"lecture_id": 3, "completed": 1, "watched_seconds": 600, "last_position": 5}]}


def test_info(text="Bài kiểm tra", source="course", used=0, limit=0, open_left=None, minutes=20, **test) -> dict:
    """Thông tin trước khi làm bài. open_left: số giây còn lại của lượt đang dở (-1 là lượt không giới hạn giờ)."""
    opened = None if open_left is None else {
        "id": 1, "started_at": NOW, "deadline_at": None if open_left < 0 else NOW + timedelta(seconds=open_left), "saved_at": NOW}
    where = {"course_id": 1, "lecture_id": 2, "course_title": text, "due_at": NOW - timedelta(days=1)} if source == "course" else {
        "type": "luyen_de", "category_name": text}
    return {
        "test": {"id": 1, "title": text, "duration_minutes": minutes, "pass_percent": 60, "max_attempts": limit, "shuffle_questions": 1, "shuffle_options": 1,
                 **where, **test},
        "question_count": 10, "section_count": 2, "server_now": NOW,
        "attempts": {"used": used, "max": limit, "left": limit - used if limit else None, "best_score": 66.5 if used else None, "open": opened,
                     "can_start": bool(opened) or not limit or used < limit},
        "last_result": {"id": 9, "score": 66.5, "passed": True, "submitted_at": NOW, "time_expired": True} if used else None,
    }


test_info.__test__ = False  # tên bắt đầu bằng test_ nhưng không phải test


def gv_stats(text="Khóa thử") -> dict:
    return {"total_students": 3, "total_courses": 2, "per_course": [
        {"id": 1, "title": text, "status": "active", "student_count": 3, "avg_progress": 33.3},
        {"id": 2, "title": text, "status": "draft", "student_count": 1, "avg_progress": None}]}


def variants(text="Mẫu") -> dict[str, list[dict]]:
    """{tên template: [ngữ cảnh...]}. Ngữ cảnh không có `user` thì dựng cho cả khách lẫn học viên."""
    payment = {"course_id": 1, "course_title": text, "amount": 1490000, "txn_ref": "T1", "transaction_no": "1", "message": None}
    user, teacher = {**USER, "name": text}, {**USER, "name": text, "role": "gv"}

    def detail(me=None, staff=False, stars=0, **over):
        return {**views.course_view(course_detail(text, me, **over)), "reviews": reviews(text, staff), "stars_filter": stars}

    def take(source, **over):
        info = test_info(text, source, **over)
        return {"user": user, "page_title": text, "error": None, "intro": views.take_view(source, info),
                "page_data": {"source": source, "ai_enabled": True, "info": info, "back": "courses.html"}}
    task = {"error": None, "submission": None, "history": [], "enabled": True}
    prompt = {**writing_prompts(text)["prompts"][0], "criteria": [text]}

    def graded(status):
        found = submission(text, status)
        return {**task, "user": user, "p": {**found, "title": text, "time_minutes": None, "criteria": None}, "submission": views.submission_view(found)}
    return {
        "home": [{"stats": None, "reviews": []},
                 {"stats": {"courses": 1, "practice_tests": 2},
                  "reviews": [{"user_name": text, "rating": 5, "course_id": 1, "course_title": text, "comment": text}]}],
        "payment-result": [{"state": s, "ref": "T1", "payment": payment}
                           for s in ("bad_signature", "login", "paid", "failed", "pending", "not_found")],
        "courses": [{"filter": "all", "courses": courses(text)}, {"filter": "toeic", "courses": []}],
        "course-detail": [
            detail(), detail(viewer("active", review=True, text=text)), detail(viewer("completed")), detail(viewer("pending", allowed=False)),
            detail(viewer("rejected", allowed=False), stars=4), detail(viewer(role="gv", is_teacher=True), staff=True),
            detail(viewer(role="admin"), staff=True, status="pending", preview=True)],
        "my-learning": [{"user": teacher}] + [{"user": user, **views.learning_view(d)} for d in (learning(text), EMPTY_LEARNING)],
        "purchases": [{"user": user, "vnpay_enabled": on, **views.purchases_view(rows, USER["email"])}
                      for on, rows in ((True, enrollments(text)), (False, []))],
        "results": [{"user": teacher}] + [{"user": user, **views.results_view(*r)} for r in (results(text), EMPTY_RESULTS)],
        "profile": [{"user": user, "p": profile(text)},
                    {"user": user, "p": profile(text, avatar="uploads/a.jpg", email_verified=True, totp_enabled=True, recovery_codes_left=8)}],
        "mock-test": [{"user": user, **views.tests_view(exam_tests(text), "ALL")}, {"user": None, **views.tests_view(exam_tests(text, False), "TOEFL")},
                      views.tests_view([], "")],
        "practice": [{"user": user, **views.tests_view(exam_tests(text), "")}, {"user": None, **views.tests_view(exam_tests(text, False), "TOEIC")},
                     views.tests_view([], "")],
        "placement-test": [{"last": None}, {"user": user, "last": {**results(text)[1][0], "label": text}}],
        "writing": [{"user": user, **views.writing_view(writing_prompts(text), my_writing(text))}, {"user": None, **views.writing_view(writing_prompts(text, False), [])},
                    views.writing_view({"enabled": False, "prompts": []}, [])],
        "writing-task": [{**task, "p": prompt}, {**task, "enabled": False, "p": prompt, "history": my_writing(text)}, {**task, "error": text},
                         graded("graded"), graded("grading"), graded("failed")],
        "course-learn": [{"user": user, **views.learn_view(d, [{"id": 1, "lecture_id": 1, "content": text, "updated_at": NOW, "teacher_name": text}], True)}
                         for d in (learn(text), learn(text, passed=[11], weeks=False), learn(text, lectures=0))],
        "test-take": [
            take("course"), take("course", used=1, limit=2, open_left=95), take("course", used=1, open_left=0), take("admin", minutes=0, open_left=-1),
            take("admin", used=2, limit=2), {"user": user, "page_title": text, "intro": None, "error": {"title": text, "message": text, "back": "courses.html"}},
            {"user": user, "page_title": text, "intro": None, "error": None,
             "page_data": {"source": "course", "ai_enabled": False, "result_id": 1, "result": {"test": {"title": text}}}}],
        "dashboard-gv": [{"user": teacher, "ov": views.gv_overview(d, 2)} for d in (gv_stats(text), {"total_students": 0, "total_courses": 0, "per_course": []})],
        "dashboard-admin": [{"user": {**user, "role": "admin"}}],
    }
