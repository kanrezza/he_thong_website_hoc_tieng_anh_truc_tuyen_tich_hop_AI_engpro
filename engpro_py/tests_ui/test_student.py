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
