"""Đổi ngôn ngữ giao diện trên trình duyệt thật."""
import re

from playwright.sync_api import expect

from app import i18n
from app.templating import STATIC_DIR, templates
from tools.page_samples import USER, variants

# Mọi đoạn chữ và thuộc tính hiện trên trang, theo thứ tự
VISIBLE_TEXT = """() => {
  const out = [], walker = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
  for (let n; (n = walker.nextNode());) {
    const el = n.nodeType === 3 ? n.parentElement : n;
    if (el.closest('script, style, [data-lang-switch]')) continue;
    if (n.nodeType === 3) { const t = n.nodeValue.replace(/\\s+/g, ' ').trim(); if (t) out.push(t); }
    else for (const a of ['placeholder', 'title', 'aria-label', 'alt']) if (n.getAttribute(a)) out.push(a + '=' + n.getAttribute(a));
  }
  return out;
}"""


def test_switch_language_and_back(open_page, student):
    page = open_page(student)
    page.goto("/pages/courses.html")
    with page.expect_navigation():
        page.get_by_role("button", name="English").click()
    expect(page.locator("html")).to_have_attribute("lang", "en")
    expect(page.locator("header nav")).to_contain_text("My learning")
    assert student.call("GET", "/api/user/profile")["ui_language"] == "en"
    # Sang máy khác (chưa có cookie): theo lựa chọn đã lưu trong tài khoản
    other = open_page(student)
    other.goto("/pages/my-learning.html")
    expect(other.locator("html")).to_have_attribute("lang", "en")
    with page.expect_navigation():
        page.get_by_role("button", name="Tiếng Việt").click()
    expect(page.locator("header nav")).to_contain_text("Học tập của tôi")
    assert student.call("GET", "/api/user/profile")["ui_language"] == "vi"


def test_choice_from_previous_version_is_kept(page):
    """Bản trước lưu lựa chọn trong localStorage."""
    page.goto("/pages/help.html")
    page.evaluate("localStorage.setItem('engpro_lang', 'en')")
    page.reload()
    expect(page.locator("html")).to_have_attribute("lang", "en")
    expect(page.locator("h1").first).to_have_text("Help center")


def test_learning_in_english(open_page, student, make_course, activate):
    """Chữ do JavaScript thêm vào lúc học và làm bài cũng phải là tiếng Anh."""
    course = make_course()
    student.call("POST", f"/api/user/enroll/{course.id}")
    activate(course)
    student.call("PUT", "/api/user/settings", {"ui_language": "en"})
    page = open_page(student)
    page.goto(f"/pages/course-learn.html?id={course.id}")
    expect(page.locator("#lecture-resources")).to_contain_text("Lesson materials (1)")
    asked = []
    page.on("dialog", lambda d: (asked.append(d.message), d.accept()))
    page.goto(f"/pages/test-take.html?source=course&id={course.test}")
    page.locator("#btn-start").click()
    page.locator('.opt-label[data-key="B"]').click()
    expect(page.locator("#hdr-save")).to_have_text("Saved")
    page.locator("#view-test").get_by_role("button", name="Submit").click()
    page.locator("#btn-confirm-submit").click()
    expect(page.locator("#view-result")).to_be_visible()
    page.locator("#btn-review").click()
    left = page.evaluate("EngProI18n.missing().texts")
    assert [t for t in left if course.title not in t] == []
    assert not i18n._VI.search(asked[0]), asked


def test_browser_translates_like_server(open_page):
    """Bộ dịch trong static/js/i18n.js và trong app/i18n.py phải cho ra cùng một trang."""
    tr = i18n.translator()
    script = tr.client_js + (STATIC_DIR / "js" / "i18n.js").read_text()
    page, body = open_page(), {}
    page.route("**/i18n-check", lambda route: route.fulfill(content_type="text/html; charset=utf-8", body=body["html"]))

    def visible(html):
        body["html"] = html
        page.goto("/i18n-check")
        return page.evaluate(VISIBLE_TEXT)
    for name, contexts in variants("Tên khóa 12").items():
        if name.startswith("dashboard-"):
            continue
        ctx = contexts[-1] if contexts else {}
        html = templates.get_template(f"pages/{name}.html").render({"active": "", "user": USER, **ctx})
        html = re.sub(r"<script\b.*?</script>|<link[^>]*>| src=\"[^\"]*\"", "", html, flags=re.DOTALL)
        in_browser = html.replace('<html lang="vi"', '<html lang="en"').replace("<head>", f"<head><script>{script}</script>")
        assert visible(in_browser) == visible(tr.html(html)), name
