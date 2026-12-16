"""Tạo dữ liệu demo để trình bày.

Từ thư mục gốc dự án:
    npm run demo -- --video <file.mp4> --doc <file.docx>   tạo dữ liệu demo
    npm run demo -- --remove                               xóa toàn bộ dữ liệu demo, kể cả file đã chép vào uploads/
Không dùng npm: uv run --project engpro_py python engpro_py/tools/demo.py <tùy chọn>

Tùy chọn khi tạo: --ielts-teacher <email> giảng viên đứng tên khóa IELTS (mặc định hoang@gmail.com),
                  --teacher <email> giảng viên đứng tên khóa TOEIC, TOEFL.

Tạo 5 khóa học IELTS, TOEIC, TOEFL. Mỗi khóa 3 bài giảng dùng chung một video và một tài liệu, mỗi bài giảng có một bài
kiểm tra. Thêm 3 đề test thử và 3 đề luyện. Nội dung nằm trong tools/demo_data.json.
KHÔNG tạo học viên hay giảng viên ảo: khóa học đứng tên các tài khoản giảng viên có sẵn, số học viên và đánh giá là của
người dùng thật. Chỉ thêm dữ liệu mới, không sửa hay xóa dữ liệu có sẵn.
"""
import argparse
import asyncio
import json
import secrets
import shutil
import sys
import time
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engpro_py"))
UPLOADS = ROOT / "uploads"
DATA = json.loads((Path(__file__).parent / "demo_data.json").read_text(encoding="utf-8"))
COURSES, ADMIN_TESTS, PASSAGES = DATA["courses"], DATA["admin_tests"], DATA["passages"]
COURSE_TITLES = [c["title"] for c in COURSES]
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

# Tài khoản mẫu của phiên bản cũ (có giảng viên, học viên ảo @example.com): lệnh --remove vẫn dọn nếu còn sót
LEGACY_DEMO_EMAILS = [
    "thu.giangvien@example.com", "bao.giangvien@example.com", "hoang.giangvien@example.com",
    "lan.hocvien@example.com", "khoa.hocvien@example.com", "anh.hocvien@example.com", "ha.hocvien@example.com",
]


class DemoError(Exception):
    """Lỗi báo cho người chạy, không cần in dấu vết."""


def days_ago(days: int) -> datetime:
    """19 giờ của một ngày trong quá khứ; số phút đổi theo ngày cho tự nhiên."""
    return (datetime.now().astimezone() - timedelta(days=days)).replace(hour=19, minute=days * 7 % 60, second=0, microsecond=0)


def stored_name(prefix: str, suffix: str) -> str:
    return f"{prefix}{time.time_ns() // 1_000_000}_{secrets.token_hex(6)}{suffix}"


async def pick_teachers(db, ielts_email: str | None, other_email: str | None) -> dict[str, int]:
    """Giảng viên đứng tên khóa demo: tài khoản có sẵn, không tạo tài khoản mới."""
    rows = await db.query("SELECT id, email FROM users WHERE role='gv' AND status='active' AND deleted_at IS NULL ORDER BY id")
    if not rows:
        raise DemoError("Cần ít nhất một tài khoản giảng viên đang hoạt động để đứng tên các khóa demo.")
    ids = {r["email"]: r["id"] for r in rows}

    def by_email(email: str) -> int:
        if email.lower() not in ids:
            raise DemoError(f"Không có giảng viên đang hoạt động với email {email}")
        return ids[email.lower()]
    ielts = by_email(ielts_email) if ielts_email else ids.get("hoang@gmail.com", rows[0]["id"])
    other = by_email(other_email) if other_email else next((r["id"] for r in rows if r["id"] != ielts), rows[0]["id"])
    return {"ielts": ielts, "other": other}


async def add_questions(tx, kind: str, owner_id: int, passage: str | None, keys: list[str]) -> None:
    """Câu hỏi của một đề: phần đọc (nếu có) trước, câu hỏi lẻ sau. kind: 'course' | 'admin'."""
    table, owner = ("questions", "test_id") if kind == "course" else ("admin_questions", "admin_test_id")
    items = []
    if passage:
        p = PASSAGES[passage]
        section = (await tx.query(
            f"INSERT INTO test_sections ({owner}, type, title, instructions, passage, order_num) VALUES (?,?,?,?,?,1) RETURNING id",
            [owner_id, "reading", p["title"], p["instructions"], p["passage"]])).insert_id
        items = [(section, q) for q in p["questions"]]
    items += [(None, DATA["questions"][k]) for k in keys]
    for order, (section, q) in enumerate(items, 1):
        fill = q["type"] == "fill"
        await tx.query(
            f"""INSERT INTO {table} ({owner}, section_id, question_type, question_text, option_a, option_b, option_c, option_d,
                                     correct_answer, accepted_answers, order_num) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            [owner_id, section, q["type"], q["text"], *q.get("options", [None] * 4), None if fill else q["answer"],
             json.dumps(q["accepted"], ensure_ascii=False, separators=(",", ":")) if fill else None, order])


def question_count(item: dict) -> int:
    passage = item.get("passage")
    return (len(PASSAGES[passage]["questions"]) if passage else 0) + len(item.get("qs", []))


async def seed(db, video: Path, doc: Path, ielts_teacher: str | None = None, other_teacher: str | None = None) -> dict:
    if (await db.query_one("SELECT COUNT(*) AS n FROM courses WHERE title IN (?)", [COURSE_TITLES]))["n"]:
        raise DemoError("Đã có dữ liệu demo. Chạy lại với --remove trước nếu muốn tạo lại.")
    teachers = await pick_teachers(db, ielts_teacher, other_teacher)
    copied: list[Path] = []   # file đã chép, xóa lại nếu có lỗi giữa chừng

    def copy(source: Path, folder: str, name: str) -> None:
        target = UPLOADS / folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        copied.append(target)
        shutil.copyfile(source, target)

    counts = {"courses": len(COURSES), "lectures": 0, "admin_tests": len(ADMIN_TESTS)}
    try:
        async with db.transaction() as tx:
            categories = {}
            for c in await tx.query("SELECT id, type FROM categories ORDER BY id"):
                categories.setdefault(c["type"], c["id"])

            for c in COURSES:
                age, teacher = c["published"], teachers[c["teacher"]]
                course_id = (await tx.query(
                    """INSERT INTO courses (category_id, teacher_id, title, band_from, band_to, level, description, objectives, price, status,
                                            submitted_at, reviewed_at, published_at, due_weekday, due_time, created_at, updated_at)
                       VALUES (?,?,?,?,?,?,?,?,?,'active',?,?,?,7,'20:00',?,?) RETURNING id""",
                    [categories.get(c["category"]), teacher, c["title"], c["band_from"], c["band_to"], c["level"], c["description"], c["objectives"],
                     c["price"], days_ago(age + 1), days_ago(age), days_ago(age), days_ago(age + 5), days_ago(age)])).insert_id
                for n, lecture in enumerate(c["lectures"], 1):
                    created = days_ago(age + 3)
                    lecture_id = (await tx.query(
                        """INSERT INTO lectures (course_id, title, skill, duration_minutes, description, order_num, week_number, created_at)
                           VALUES (?,?,?,1,?,?,?,?) RETURNING id""",
                        [course_id, lecture["title"], lecture["skill"],
                         f"Bài {n} của khóa {c['title']}. Xem video, đọc tài liệu đính kèm rồi làm bài kiểm tra cuối bài.",
                         n, lecture["week"], created])).insert_id
                    video_name = stored_name(f"lec{lecture_id}_", video.suffix.lower() or ".mp4")
                    copy(video, "videos", video_name)
                    await tx.query("UPDATE lectures SET video_path=?, video_size=? WHERE id=?", [video_name, video.stat().st_size, lecture_id])
                    doc_name = stored_name("", doc.suffix.lower())
                    copy(doc, "materials", doc_name)
                    await tx.query(
                        """INSERT INTO materials (course_id, lecture_id, teacher_id, filename, filepath, filesize, filetype, created_at)
                           VALUES (?,?,?,?,?,?,?,?)""",
                        [course_id, lecture_id, teacher, unicodedata.normalize("NFC", doc.name), f"uploads/materials/{doc_name}",
                         doc.stat().st_size, DOCX, created])
                    test_id = (await tx.query(
                        """INSERT INTO tests (course_id, lecture_id, title, duration_minutes, num_questions, pass_percent, created_at)
                           VALUES (?,?,?,15,?,60,?) RETURNING id""",
                        [course_id, lecture_id, f"Kiểm tra bài {n}: {lecture['title']}"[:200], question_count(lecture), created])).insert_id
                    await add_questions(tx, "course", test_id, lecture.get("passage"), lecture.get("qs", []))
                    counts["lectures"] += 1

            for t in ADMIN_TESTS:
                test_id = (await tx.query(
                    """INSERT INTO admin_tests (title, type, category_id, skill, difficulty, description, duration_minutes, num_questions,
                                                pass_percent, status, created_at)
                       VALUES (?,?,?,?,?,?,?,?,60,'active',?) RETURNING id""",
                    [t["title"], t["type"], categories.get(t["category"]), t["skill"], t["difficulty"], t["description"], t["duration"],
                     question_count(t), days_ago(45)])).insert_id
                await add_questions(tx, "admin", test_id, t.get("passage"), t["qs"])
    except BaseException:
        for path in copied:
            path.unlink(missing_ok=True)
        raise
    return counts


async def remove(db) -> dict:
    courses = [r["id"] for r in await db.query("SELECT id FROM courses WHERE title IN (?)", [COURSE_TITLES])]
    files: list[Path] = []
    async with db.transaction() as tx:
        if courses:
            for r in await tx.query("SELECT video_path FROM lectures WHERE course_id IN (?) AND video_path IS NOT NULL", [courses]):
                files.append(UPLOADS / "videos" / Path(r["video_path"]).name)
            for r in await tx.query("SELECT filepath FROM materials WHERE course_id IN (?)", [courses]):
                files.append(UPLOADS / "materials" / Path(r["filepath"]).name)
            await tx.query("DELETE FROM courses WHERE id IN (?)", [courses])
        tests = await tx.query("DELETE FROM admin_tests WHERE title IN (?)", [[t["title"] for t in ADMIN_TESTS]])
        users = await tx.query("DELETE FROM users WHERE email IN (?)", [LEGACY_DEMO_EMAILS])
    for path in files:
        path.unlink(missing_ok=True)
    return {"courses": len(courses), "admin_tests": tests.affected_rows, "files": len(files), "users": users.affected_rows}


async def run(args) -> None:
    from app import db   # nạp sau khi đã đọc .env
    await db.open()
    try:
        try:
            await db.query("SELECT 1")
        except psycopg.Error as e:
            raise DemoError("không kết nối được PostgreSQL, kiểm tra các biến PG* hoặc DATABASE_URL trong .env") from e
        if args.remove:
            r = await remove(db)
            print(f"Đã xóa dữ liệu demo: {r['courses']} khóa học, {r['admin_tests']} đề test thử / luyện đề, {r['files']} file trong uploads/"
                  + (f", {r['users']} tài khoản mẫu còn sót của phiên bản cũ." if r["users"] else "."))
        else:
            r = await seed(db, args.video, args.doc, args.ielts_teacher, args.teacher)
            print(f"Đã tạo dữ liệu demo: {r['courses']} khóa học, {r['lectures']} bài giảng (mỗi bài có video, tài liệu và bài kiểm tra), "
                  f"{r['admin_tests']} đề test thử / luyện đề. Không tạo tài khoản nào.")
    finally:
        await db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo hoặc xóa dữ liệu demo của EngPro.")
    parser.add_argument("--video", type=Path, help="video dùng chung cho các bài giảng")
    parser.add_argument("--doc", type=Path, help="tài liệu .docx dùng chung cho các bài giảng")
    parser.add_argument("--ielts-teacher", metavar="EMAIL", help="giảng viên đứng tên khóa IELTS (mặc định hoang@gmail.com)")
    parser.add_argument("--teacher", metavar="EMAIL", help="giảng viên đứng tên khóa TOEIC, TOEFL")
    parser.add_argument("--remove", action="store_true", help="xóa toàn bộ dữ liệu demo")
    args = parser.parse_args()
    if not args.remove and not (args.video and args.video.is_file() and args.doc and args.doc.is_file()):
        parser.error("cần đường dẫn video và tài liệu có thật: --video <file.mp4> --doc <file.docx>")
    load_dotenv(ROOT / ".env", override=False)
    try:
        asyncio.run(run(args))
    except DemoError as e:
        sys.exit(f"Lỗi: {e}")


if __name__ == "__main__":
    main()
