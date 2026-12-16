"""Bản dịch tiếng Anh: file .po hợp lệ, máy chủ dịch đúng chỗ và chọn đúng ngôn ngữ. Không cần CSDL."""
import re

import pytest

from app import i18n
from tools.i18n_missing import missing

from .test_pages import HOSTILE, STUDENT, client  # noqa: F401

T = i18n.translator()


def test_po_entries_are_consistent():
    for vi, en in T.entries.items():
        assert vi == i18n.norm(vi) and en == en.strip()
        assert set(re.findall(r"\{\*?(\d)\}", vi)) >= set(re.findall(r"\{(\d)\}", en)), vi
        assert "{*" not in en, vi
    for vi, parts in T.blocks.items():
        assert len(parts) == len(vi.split(" | ")) and all(parts), vi


def test_translated_text_is_not_translated_again():
    """Trang dịch ở máy chủ còn được trình duyệt quét lại, nên bản dịch không được trùng một msgid có nghĩa khác."""
    for en in T.entries.values():
        assert T.text(en) in (None, en)


@pytest.mark.parametrize("vi, en", [
    ("Khóa học", "Courses"), ("  3 phút\n trước ", "3 min ago"), ("1.490.000đ", "1.490.000 VND"),
    ("chia động từ", None), ("IELTS", None), ("2 bài giảng · Nguyễn An", "2 lectures · Nguyễn An"),
])
def test_text(vi, en):
    assert T.text(vi) == en


def test_html_keeps_markup_and_skips_marked_parts():
    page = ('<!DOCTYPE html><p title="Đóng" data-x="a>b">  Khóa học <br>Đăng nhập</p><script>var a = "<p>Khóa học</p>";</script>'
            '<span translate="no">Khóa học</span><span class="material-symbols-outlined">Khóa học</span>'
            '<textarea placeholder="Đóng">Khóa học</textarea><pre>Khóa học</pre><p>&lt;b&gt;Khóa học</p><!-- Khóa học -->')
    assert T.html(page) == ('<!DOCTYPE html><p title="Close" data-x="a>b">  Courses <br>Log in</p><script>var a = "<p>Khóa học</p>";</script>'
                            '<span translate="no">Khóa học</span><span class="material-symbols-outlined">Khóa học</span>'
                            '<textarea placeholder="Close">Khóa học</textarea><pre>Khóa học</pre><p>&lt;b&gt;Khóa học</p><!-- Khóa học -->')


def test_captured_text_stays_escaped():
    """Chữ người dùng nhập lọt vào một mẫu có {*0} vẫn phải được escape khi ghi lại vào trang."""
    html = T.html("<p>quá hạn &lt;img src=x&gt;</p>")
    assert html == "<p>overdue by &lt;img src=x&gt;</p>"


@pytest.mark.parametrize("cookie, account, lang", [
    (None, None, "vi"), ("en", None, "en"), (None, "en", "en"), ("vi", "en", "vi"), ("en", "vi", "en"), ("fr", None, "vi")])
def test_language_choice(client, cookie, account, lang):  # noqa: F811
    client.user = {**STUDENT, "ui_language": account} if account else None
    if cookie:
        client.cookies.set(i18n.COOKIE, cookie)
    html = client.get("/pages/help.html").text
    assert f'<html lang="{lang}"' in html and ("/i18n/en.js" in html) == (lang == "en")
    assert ("Help center" in html) == (lang == "en")
    assert HOSTILE not in html


def test_dashboards_stay_vietnamese(client):  # noqa: F811
    client.user = {**STUDENT, "role": "admin"}
    client.cookies.set(i18n.COOKIE, "en")
    html = client.get("/pages/dashboard-admin.html").text
    assert '<html lang="vi" data-i18n="off"' in html and "Quản lý giảng viên" in html


def test_client_dictionary(client):  # noqa: F811
    res = client.get("/i18n/en.js")
    assert res.status_code == 200 and res.text.startswith("window.ENGPRO_I18N_EN={") and "immutable" in res.headers["cache-control"]


def test_no_untranslated_text():
    """Thêm chữ mới vào trang thì phải thêm bản dịch (xem danh sách: uv run python tools/i18n_missing.py)."""
    assert missing() == {}
