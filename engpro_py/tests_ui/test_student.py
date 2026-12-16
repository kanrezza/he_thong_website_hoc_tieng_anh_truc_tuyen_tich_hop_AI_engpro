"""Luồng của học viên trên trình duyệt thật: đăng ký, ghi danh, học, làm bài, xem kết quả."""
import re

from playwright.sync_api import expect

URL = re.compile


def arrived(page, pattern):
    """Chờ chuyển trang xong và JavaScript của trang mới đã nạp, để cú bấm kế tiếp không rơi vào khoảng trống."""
    page.wait_for_url(URL(pattern), wait_until="load")


def start_test(page, course):
    """Mở bài kiểm tra và bấm Bắt đầu (đề có giờ nên trình duyệt hỏi lại)."""
    page.goto(f"/pages/test-take.html?source=course&id={course.test}")
    page.once("dialog", lambda d: d.accept())
    page.locator("#btn-start").click()
    expect(page.locator("#view-test")).to_be_visible()


def answer(page, choice, word):
    page.locator("#qnav-0").click()
    page.locator(f'.opt-label[data-key="{choice}"]').click()
    page.locator("#btn-next").click()
    page.locator("#fill-input").fill(word)
    expect(page.locator("#ans-count")).to_have_text("2")


def submit(page):
    page.locator("#view-test").get_by_role("button", name="Nộp bài").click()
    expect(page.locator("#submit-msg")).to_have_text("Bạn đã trả lời 2 / 2 câu hỏi.")
    page.locator("#btn-confirm-submit").click()
    expect(page.locator("#view-result")).to_be_visible()


def enrolled(student, course, activate):
    student.call("POST", f"/api/user/enroll/{course.id}")
    activate(course)


def test_full_journey(page, account, make_course, activate):
    """Từ lúc tạo tài khoản đến lúc xem lại bài đã làm, chỉ bấm trên giao diện (admin kích hoạt qua API)."""
    course = make_course(price=500000)
    # Đăng ký tài khoản
    page.goto("/pages/register.html")
    page.locator("#reg-name").fill(account.name)
    page.locator("#reg-email").fill(account.email)
    page.locator("#reg-password").fill(account.password)
    page.locator("#reg-confirm").fill(account.password)
    page.locator("#step-1").get_by_role("button", name="Tiếp").click()
    page.locator("#step-2 .flex.gap-3 button").last.click()
    expect(page.locator("#done-email")).to_have_text(account.email)

    # Khách mở trang riêng tư → đăng nhập → về đúng trang đó
    page.goto("/pages/my-learning.html")
    arrived(page, r"login\.html\?next=my-learning\.html")
    page.locator("#email").fill(account.email)
    page.locator("#password").fill(account.password)
    page.locator("#submit-btn").click()
    expect(page).to_have_url(URL(r"/my-learning\.html"))
    expect(page.locator("#greeting")).to_contain_text(account.name)

    # Đăng ký khóa có phí, chọn chuyển khoản
    page.goto("/pages/courses.html")
    page.locator(f"#course-{course.id}").get_by_role("link", name=course.title).first.click()
    arrived(page, r"course-detail\.html")
    expect(page.locator("#hero-title")).to_have_text(course.title)
    page.locator("#btn-enroll").click()
    page.locator('[data-action="next"]').click()
    expect(page.locator('[data-field="amount"]')).to_contain_text("500.000")
    page.locator('[data-action="confirm"]').click()
    expect(page.locator("#enroll-card")).to_contain_text("đang chờ trung tâm xác nhận")
    activate(course)

    # Vào học: bài 2 còn khóa cho tới khi đạt bài kiểm tra của bài 1
    page.goto(f"/pages/course-learn.html?id={course.id}")
    expect(page.locator("#lecture-title-main")).to_have_text("Bài 1: Hiện tại đơn")
    page.locator("#lec-item-1").click()
    expect(page.locator("#toast-msg")).to_contain_text("để mở khóa")
    expect(page.locator("#lecture-title-main")).to_have_text("Bài 1: Hiện tại đơn")
    page.locator("#lecture-resources").get_by_role("link", name="Làm bài").click()
    arrived(page, r"test-take\.html")

    # Làm bài đúng hết
    page.once("dialog", lambda d: d.accept())
    page.locator("#btn-start").click()
    answer(page, "B", " Watches ")
    submit(page)
    expect(page.locator("#res-score-pct")).to_have_text("100%")
    expect(page.locator("#res-detail")).to_have_text("2 / 2 câu đúng")

    # Về lớp: bài 2 tự mở, học xong thì tiến độ đủ 100%
    page.locator("#btn-back").click()
    expect(page.locator("#lecture-title-main")).to_have_text("Bài 2: Hiện tại tiếp diễn")
    expect(page.locator("#progress-pct")).to_have_text("100%")

    # Lượt làm có trong trang Kết quả và mở lại xem đáp án được
    page.goto("/pages/results.html")
    row = page.locator("#history-rows > div")
    expect(row).to_have_count(1)
    expect(row).to_contain_text("100%")
    row.get_by_role("link", name="Xem lại").click()
    expect(page.locator("#review-list")).to_contain_text("She ___ to school every day.")


def test_login_errors_and_logout(page, student, account):
    page.goto("/pages/login.html")
    page.locator("#email").fill(account.email)
    page.locator("#password").fill("sai-mat-khau")
    page.locator("#submit-btn").click()
    expect(page.locator("#error-alert")).to_be_visible()
    expect(page).to_have_url(URL(r"login\.html"))
    page.locator("#password").fill(account.password)
    page.locator("#submit-btn").click()
    expect(page.locator("#auth-user")).to_be_visible()
    page.evaluate("doLogout()")
    expect(page.locator("#auth-user")).to_be_hidden()
    page.goto("/pages/profile.html")
    expect(page).to_have_url(URL(r"login\.html\?next=profile\.html"))


def test_register_validates_before_sending(page):
    page.goto("/pages/register.html")
    page.locator("#reg-name").fill("Học Viên")
    page.locator("#reg-email").fill("hv@example.com")
    page.locator("#reg-password").fill("matkhau123")
    page.locator("#reg-confirm").fill("khac-mat-khau")
    page.locator("#step-1").get_by_role("button", name="Tiếp").click()
    expect(page.locator("#step1-error-msg")).to_have_text("Mật khẩu xác nhận không khớp.")
    expect(page.locator("#step-2")).to_be_hidden()


def test_answers_survive_reload(open_page, student, make_course, activate):
    """Tải lại giữa chừng: làm tiếp đúng lượt cũ, đáp án đã lưu còn nguyên."""
    course = make_course()
    enrolled(student, course, activate)
    page = open_page(student)
    start_test(page, course)
    page.locator('.opt-label[data-key="B"]').click()
    expect(page.locator("#hdr-save")).to_have_text("Đã lưu")
    page.reload()
    page.locator("#btn-start").click()
    expect(page.locator("#resume-note")).to_be_visible()
    expect(page.locator(".opt-label.selected")).to_have_attribute("data-key", "B")
    expect(page.locator("#ans-count")).to_have_text("1")


def test_failed_attempt_and_attempt_limit(open_page, student, make_course, activate):
    """Làm sai: chưa đạt, xem được đáp án đúng, hết lượt thì không bắt đầu lại được và bài 2 vẫn khóa."""
    course = make_course(max_attempts=1)
    enrolled(student, course, activate)
    page = open_page(student)
    start_test(page, course)
    answer(page, "A", "watches")
    submit(page)
    expect(page.locator("#res-score-pct")).to_have_text("50%")
    expect(page.locator("#res-wrong")).to_have_text("1")
    expect(page.locator("#btn-retake")).to_be_hidden()
    page.locator("#btn-review").click()
    expect(page.locator("#review-list")).to_contain_text("goes")
    page.goto(f"/pages/test-take.html?source=course&id={course.test}")
    expect(page.locator("#btn-start")).to_be_disabled()
    page.goto(f"/pages/course-learn.html?id={course.id}")
    page.locator("#lec-item-1").click()
    expect(page.locator("#toast-msg")).to_contain_text("để mở khóa")


def test_ask_question_under_lecture(open_page, student, teacher, make_course, activate):
    course = make_course()
    enrolled(student, course, activate)
    page = open_page(student)
    page.goto(f"/pages/course-learn.html?id={course.id}")
    question = 'Khi nào thêm "es"? <b>đậm</b>'
    page.locator('[id^="qa-ask-"]').fill(question)
    page.get_by_role("button", name="Gửi câu hỏi").click()
    expect(page.locator("#lecture-qa")).to_contain_text(question)   # hiện nguyên văn, không thành thẻ HTML
    assert question in str(teacher.call("GET", "/api/gv/questions?status=open"))


def test_free_course_skips_payment(open_page, student, make_course, activate):
    """Khóa miễn phí không có bước chuyển khoản, nhưng vẫn chờ trung tâm kích hoạt."""
    course = make_course(price=0)
    page = open_page(student)
    page.goto(f"/pages/course-detail.html?id={course.id}")
    page.locator("#btn-enroll").click()
    page.locator('[data-action="next"]').click()
    expect(page.locator('[data-step="2"]')).to_be_hidden()
    expect(page.locator("#enroll-card")).to_contain_text("đang chờ trung tâm xác nhận")
    activate(course)
    page.reload()
    page.locator("#enroll-card").get_by_role("link", name="Tiếp tục học").click()
    expect(page.locator("#lecture-title-main")).to_have_text("Bài 1: Hiện tại đơn")
    page.goto("/pages/my-learning.html")
    expect(page.locator("#panel-progress")).to_contain_text(course.title)


def test_enroll_button_does_not_wait_for_session_check(open_page, student, make_course):
    """Mạng chậm, /api/auth/me chưa trả lời: học viên đã đăng nhập bấm Đăng ký không bị đẩy về trang đăng nhập."""
    course = make_course()
    page = open_page(student)
    page.route("**/api/auth/me", lambda route: None)   # không bao giờ trả lời
    page.goto(f"/pages/course-detail.html?id={course.id}")
    page.locator("#btn-enroll").click()
    page.locator('[data-action="next"]').click()
    expect(page.locator('[data-field="note"]')).not_to_be_empty()


def test_guest_enroll_goes_to_login(page, make_course):
    course = make_course()
    page.goto(f"/pages/course-detail.html?id={course.id}")
    page.locator("#btn-enroll").click()
    arrived(page, rf"login\.html\?next=course-detail\.html%3Fid%3D{course.id}$")


def test_placement_test_saves_result_after_login(page, student, account):
    """Khách làm test xếp loại, đăng nhập sau thì kết quả vẫn được lưu."""
    page.goto("/pages/placement-test.html")
    expect(page.locator("#start-btn")).to_be_disabled()
    page.locator("#btn-ielts").click()
    page.locator("#start-btn").click()
    for i in range(20):
        expect(page.locator("#q-counter")).to_have_text(f"{i + 1} / 20")
        page.locator("#q-options button").first.click()
        page.locator("#btn-next").click()
    expect(page.locator("#result-score")).to_have_text(URL(r"^\d+ / 20$"))
    score = page.locator("#result-score").inner_text().replace(" ", "")
    page.locator("#save-status a").first.click()
    arrived(page, r"login\.html")
    page.locator("#email").fill(account.email)
    page.locator("#password").fill(account.password)
    page.locator("#submit-btn").click()
    expect(page).to_have_url(URL(r"placement-test\.html"))
    expect(page.locator("#screen-result")).to_be_visible()
    page.goto("/pages/results.html")
    expect(page.locator("#placement-list")).to_contain_text(score.split("/")[0])


def test_practice_test(open_page, student, admin, category):
    test = admin.call("POST", "/api/admin/admin-tests", {"title": "Luyện đề giao diện", "type": "luyen_de", "category_id": category,
                                                        "duration_minutes": 0, "num_questions": 1})["id"]
    admin.call("POST", f"/api/admin/admin-tests/{test}/questions",
               {"question_type": "tfng", "question_text": "The sun rises in the east.", "correct_answer": "TRUE"})
    page = open_page(student)
    page.goto("/pages/practice.html")
    page.locator(f'a[href*="source=admin"][href*="id={test}"]').first.click()
    arrived(page, r"test-take\.html")
    page.on("dialog", lambda d: d.accept())
    page.locator("#btn-start").click()
    page.locator('.opt-label[data-key="TRUE"]').click()
    page.locator("#view-test").get_by_role("button", name="Nộp bài").click()
    page.locator("#btn-confirm-submit").click()
    expect(page.locator("#res-score-pct")).to_have_text("100%")


def test_writing_is_graded(open_page, student, admin):
    """Bài viết lưu nháp khi tải lại trang, nộp xong thì hiện kết quả chấm (AI mẫu)."""
    prompt = admin.call("POST", "/api/admin/writing-prompts", {
        "task_type": "ielts_task2", "title": "Online learning", "status": "active",
        "prompt_text": "Some people prefer online lessons to classroom lessons. Discuss both views and give your opinion."})["id"]
    page = open_page(student)
    page.goto(f"/pages/writing-task.html?id={prompt}")
    expect(page.locator("#btn-submit")).to_be_disabled()
    essay = "Technology helps students learn faster because online lessons are easy to review at home. " * 22
    page.locator("#essay").fill(essay)
    page.reload()
    expect(page.locator("#essay")).to_have_value(essay)
    page.on("dialog", lambda d: d.accept())
    page.locator("#btn-submit").click()
    expect(page).to_have_url(URL(r"submission=\d+"))
    expect(page.locator("#result-box")).to_have_attribute("data-status", "graded", timeout=30_000)


def test_teacher_and_admin_pages_are_closed_to_students(open_page, student):
    page = open_page(student)
    for role in ("gv", "admin"):
        page.goto(f"/pages/dashboard-{role}.html")
        expect(page).to_have_url(URL(r"/index\.html$"))


def test_student_pages_fit_phone(open_page, student, make_course, activate):
    """Điện thoại 375px: không trang nào bị tràn ngang."""
    course = make_course()
    enrolled(student, course, activate)
    page = open_page(student, width=375, height=740)
    wide = []
    for path in ("index.html", "pages/courses.html", f"pages/course-detail.html?id={course.id}", "pages/my-learning.html",
                 f"pages/course-learn.html?id={course.id}", f"pages/test-take.html?source=course&id={course.test}", "pages/results.html",
                 "pages/purchases.html", "pages/profile.html", "pages/practice.html", "pages/mock-test.html", "pages/placement-test.html", "pages/writing.html"):
        page.goto("/" + path, wait_until="load")
        if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
            wide.append(path)
    assert wide == []
