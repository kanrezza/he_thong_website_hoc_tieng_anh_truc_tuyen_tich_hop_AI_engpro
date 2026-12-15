"""Gửi email, chuyển từ mailer.js (cùng nội dung, cùng cách chuyển hướng thư khi thử nghiệm).

Chưa cấu hình SMTP thì in thư ra cửa sổ chạy máy chủ, đúng định dạng của bản Node
("📧 ... Tới: ... Tiêu đề: ..."): bộ kiểm thử E2E đọc server.log theo định dạng này để lấy mã xác nhận.
"""
from __future__ import annotations

import asyncio
import html as _html
import os
import sys
from datetime import datetime
from email.message import EmailMessage
from zoneinfo import ZoneInfo

import aiosmtplib

SMTP_HOST = os.environ.get("SMTP_HOST") or "smtp.gmail.com"
SMTP_PORT = int(os.environ.get("SMTP_PORT") or 465)
SMTP_USER = os.environ.get("SMTP_USER") or ""
SMTP_PASS = os.environ.get("SMTP_PASS") or ""
MAIL_FROM = os.environ.get("MAIL_FROM") or f"EngPro <{SMTP_USER}>"
CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL") or ""
REDIRECT_TO = (os.environ.get("MAIL_REDIRECT_TO") or "").strip()
REDIRECT_ONLY = [s.strip().lower() for s in (os.environ.get("MAIL_REDIRECT_ONLY") or "").split(",") if s.strip()]
VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")

NO_REPLY_FOOTER = "Email tự động từ hệ thống EngPro, vui lòng không trả lời email này."

if REDIRECT_TO:
    print(f"📧 Thư gửi tới {', '.join(REDIRECT_ONLY)} được chuyển về {REDIRECT_TO}; thư tới địa chỉ khác gửi thẳng."
          if REDIRECT_ONLY else
          f"📧 Đang ở chế độ thử email: mọi thư đều gửi về {REDIRECT_TO}. Khi chạy thật cho học viên, xóa MAIL_REDIRECT_TO trong .env.",
          file=sys.stderr)


def is_configured() -> bool:
    return bool(SMTP_USER and SMTP_PASS)


def esc(s) -> str:
    return _html.escape("" if s is None else str(s), quote=True).replace("&#x27;", "'")


def layout(title: str, body_html: str, footer: str = NO_REPLY_FOOTER) -> str:
    return f"""<!DOCTYPE html><html lang="vi"><body style="margin:0;background:#f1f4f6;font-family:Arial,Helvetica,sans-serif;color:#181c1e">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="padding:24px 12px">
    <tr><td align="center">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;background:#ffffff;border-radius:16px;overflow:hidden">
        <tr><td style="background:#002045;padding:18px 24px;color:#ffffff;font-size:20px;font-weight:bold">EngPro</td></tr>
        <tr><td style="padding:24px">
          <h1 style="margin:0 0 12px;font-size:18px;color:#002045">{esc(title)}</h1>
          {body_html}
        </td></tr>
        <tr><td style="padding:14px 24px;background:#f7fafc;color:#74777f;font-size:12px">{esc(footer)}</td></tr>
      </table>
    </td></tr>
  </table></body></html>"""


def code_block(code: str) -> str:
    return ('<p style="margin:18px 0;text-align:center"><span style="display:inline-block;padding:12px 22px;background:#f1f4f6;'
            f'border-radius:12px;font-size:30px;font-weight:bold;letter-spacing:8px;color:#002045">{esc(code)}</span></p>')


def _redirected(to: str) -> bool:
    return bool(REDIRECT_TO) and to != REDIRECT_TO and (not REDIRECT_ONLY or str(to).lower() in REDIRECT_ONLY)


async def send_mail(*, to: str, subject: str, text: str, html: str | None = None, reply_to: str | None = None) -> dict:
    if _redirected(to):
        subject = f"[Thử nghiệm, gửi cho {to}] {subject}"
        text = f"(Chế độ thử nghiệm: thư này lẽ ra gửi cho {to})\n\n{text}"
        to = REDIRECT_TO
    if not is_configured():
        body = str(text).replace("\n", "\n   ")
        print(f"\n📧 [Email chưa cấu hình SMTP, chỉ in ra đây]\n   Tới: {to}\n   Tiêu đề: {subject}\n   {body}\n", flush=True)
        return {"logged": True}
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = MAIL_FROM, to, subject
    if reply_to:
        msg["Reply-To"] = reply_to
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    await aiosmtplib.send(msg, hostname=SMTP_HOST, port=SMTP_PORT, use_tls=SMTP_PORT == 465,
                          start_tls=SMTP_PORT != 465, username=SMTP_USER, password=SMTP_PASS)
    return {"sent": True}


def send_later(coro, error_label: str) -> None:
    """Gửi thư chạy nền, lỗi chỉ ghi log (tương ứng `.catch(e => console.error(...))` của bản Node)."""
    async def runner():
        try:
            await coro
        except Exception as e:  # noqa: BLE001
            print(f"{error_label}: {e}", file=sys.stderr, flush=True)
    asyncio.get_running_loop().create_task(runner())


def _now_vi() -> str:
    d = datetime.now(VN_TZ)  # giống toLocaleString('vi-VN'): 08:05:03 5/1/2026
    return f"{d:%H:%M:%S} {d.day}/{d.month}/{d.year}"


def _today_vi() -> str:
    d = datetime.now(VN_TZ)
    return f"{d.day}/{d.month}/{d.year}"


# ── Các mẫu email ─────────────────────────────────────────────
def send_reset_code(to, name, code, minutes):
    return send_mail(
        to=to, subject=f"{code} là mã đặt lại mật khẩu EngPro",
        text=f"Chào {name},\n\nMã đặt lại mật khẩu của bạn là: {code}\nMã có hiệu lực trong {minutes} phút.\n\n"
             "Nếu bạn không yêu cầu đặt lại mật khẩu, hãy bỏ qua email này; mật khẩu của bạn vẫn giữ nguyên.",
        html=layout("Đặt lại mật khẩu", f"""
      <p style="margin:0 0 8px">Chào {esc(name)},</p>
      <p style="margin:0">Dùng mã dưới đây để đặt lại mật khẩu tài khoản EngPro. Mã có hiệu lực trong {minutes} phút.</p>
      {code_block(code)}
      <p style="margin:0;color:#43474e;font-size:13px">Nếu bạn không yêu cầu đặt lại mật khẩu, hãy bỏ qua email này; mật khẩu của bạn vẫn giữ nguyên.</p>"""),
    )


def send_change_password_code(to, name, code, minutes):
    return send_mail(
        to=to, subject=f"{code} là mã xác nhận đổi mật khẩu EngPro",
        text=f"Chào {name},\n\nMã xác nhận đổi mật khẩu của bạn là: {code}\nMã có hiệu lực trong {minutes} phút. "
             "Nhập mã trong mục Đổi mật khẩu ở trang Cài đặt tài khoản.\n\n"
             "Nếu bạn không yêu cầu đổi mật khẩu, đừng đưa mã này cho ai và hãy đăng xuất các thiết bị lạ trong Cài đặt tài khoản.",
        html=layout("Xác nhận đổi mật khẩu", f"""
      <p style="margin:0 0 8px">Chào {esc(name)},</p>
      <p style="margin:0">Nhập mã dưới đây trong mục Đổi mật khẩu ở trang Cài đặt tài khoản. Mã có hiệu lực trong {minutes} phút.</p>
      {code_block(code)}
      <p style="margin:0;color:#43474e;font-size:13px">Nếu bạn không yêu cầu đổi mật khẩu, đừng đưa mã này cho ai và hãy đăng xuất các thiết bị lạ trong Cài đặt tài khoản.</p>"""),
    )


def send_verify_code(to, name, code, minutes):
    return send_mail(
        to=to, subject=f"{code} là mã xác nhận email EngPro",
        text=f"Chào {name},\n\nMã xác nhận email của bạn là: {code}\nMã có hiệu lực trong {minutes} phút. "
             "Nhập mã trong trang Cài đặt tài khoản để hoàn tất.",
        html=layout("Xác nhận địa chỉ email", f"""
      <p style="margin:0 0 8px">Chào {esc(name)},</p>
      <p style="margin:0">Nhập mã dưới đây trong trang Cài đặt tài khoản để xác nhận email. Mã có hiệu lực trong {minutes} phút.</p>
      {code_block(code)}
      <p style="margin:0;color:#43474e;font-size:13px">Email đã xác nhận giúp bạn lấy lại tài khoản khi quên mật khẩu.</p>"""),
    )


def send_password_changed(to, name):
    time = _now_vi()
    return send_mail(
        to=to, subject="Mật khẩu EngPro của bạn vừa được đặt lại",
        text=f"Chào {name},\n\nMật khẩu tài khoản EngPro của bạn vừa được đặt lại lúc {time}.\n"
             "Nếu không phải bạn, hãy đặt lại mật khẩu ngay và liên hệ trung tâm.",
        html=layout("Mật khẩu đã được đặt lại", f"""
      <p style="margin:0 0 8px">Chào {esc(name)},</p>
      <p style="margin:0">Mật khẩu tài khoản EngPro của bạn vừa được đặt lại lúc <b>{esc(time)}</b>.</p>
      <p style="margin:12px 0 0;color:#43474e;font-size:13px">Nếu không phải bạn, hãy đặt lại mật khẩu ngay và liên hệ trung tâm.</p>"""),
    )


def send_deadline_reminder(to, name, items: list[dict]):
    lines = "\n".join(
        f"- {i['test_title']} (khóa {i['course_title']}): hạn {i['due_text']}, {i['left_text']}"
        + (f"\n  {i['link']}" if i.get("link") else "") for i in items)
    rows = "".join(f"""
    <tr><td style="padding:10px 0;border-top:1px solid #e5e7eb">
      <p style="margin:0;font-weight:bold;color:#002045">{esc(i['test_title'])}</p>
      <p style="margin:2px 0 0;font-size:13px;color:#43474e">Khóa {esc(i['course_title'])}</p>
      <p style="margin:4px 0 0;font-size:13px;color:#b45309">Hạn {esc(i['due_text'])} · {esc(i['left_text'])}</p>
      {f'<p style="margin:8px 0 0"><a href="{esc(i["link"])}" style="display:inline-block;padding:8px 14px;background:#0061a5;color:#ffffff;border-radius:8px;text-decoration:none;font-size:13px;font-weight:bold">Làm bài ngay</a></p>' if i.get('link') else ''}
    </td></tr>""" for i in items)
    return send_mail(
        to=to,
        subject=f"Sắp đến hạn nộp: {items[0]['test_title']}" if len(items) == 1 else f"Bạn có {len(items)} bài sắp đến hạn nộp",
        text=f"Chào {name},\n\nCác bài kiểm tra sau sắp đến hạn nộp:\n{lines}\n\n"
             "Quá hạn bạn vẫn nộp được nhưng bài sẽ được ghi nhận là nộp muộn.\nKhông muốn nhận email này? Tắt trong Cài đặt tài khoản.",
        html=layout("Sắp đến hạn nộp bài", f"""
      <p style="margin:0 0 8px">Chào {esc(name)},</p>
      <p style="margin:0">Các bài kiểm tra sau sắp đến hạn nộp. Quá hạn bạn vẫn nộp được nhưng bài sẽ được ghi nhận là nộp muộn.</p>
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:12px">{rows}</table>
      <p style="margin:14px 0 0;color:#74777f;font-size:12px">Không muốn nhận email này? Tắt mục "Email nhắc hạn nộp bài" trong Cài đặt tài khoản.</p>"""),
    )


async def send_contact_notice(message: dict):
    to = CONTACT_EMAIL or SMTP_USER
    if not to:
        return {"skipped": True}
    return await send_mail(
        to=to, reply_to=message["email"],
        subject=f"[Liên hệ EngPro] {message['topic_label']} – {message['name']}",
        text=f"Người gửi: {message['name']} <{message['email']}>\nChủ đề: {message['topic_label']}\n\n{message['message']}",
        html=layout("Tin nhắn liên hệ mới", f"""
      <p style="margin:0 0 6px"><b>Người gửi:</b> {esc(message['name'])} &lt;{esc(message['email'])}&gt;</p>
      <p style="margin:0 0 12px"><b>Chủ đề:</b> {esc(message['topic_label'])}</p>
      <p style="margin:0;white-space:pre-line;background:#f7fafc;border-radius:12px;padding:12px">{esc(message['message'])}</p>""",
                    "Bấm Trả lời để phản hồi thẳng cho người gửi. Tin nhắn cũng được lưu ở mục Liên hệ trong trang quản trị để đánh dấu đã xử lý."),
    )


def send_contact_reply(to, name, info: dict):
    has_account, link = info.get("has_account"), info.get("link")
    return send_mail(
        to=to, subject="EngPro đã trả lời tin nhắn của bạn",
        text=f"Chào {name},\n\nTrung tâm EngPro đã trả lời tin nhắn của bạn:\n\n{info['reply']}\n\n---\n"
             f"Tin nhắn của bạn: {info['original']}\n\n"
             + (f"Xem và hỏi thêm tại: {link}" if has_account else "Bạn có thể trả lời thẳng email này nếu cần hỏi thêm."),
        html=layout("Trung tâm đã trả lời tin nhắn của bạn", f"""
      <p style="margin:0 0 8px">Chào {esc(name)},</p>
      <p style="margin:0 0 12px">Trung tâm EngPro đã trả lời tin nhắn liên hệ của bạn:</p>
      <p style="margin:0;white-space:pre-line;background:#eef6ff;border-left:4px solid #0061a5;border-radius:8px;padding:12px">{esc(info['reply'])}</p>
      <p style="margin:16px 0 4px;font-size:12px;color:#74777f">Tin nhắn bạn đã gửi</p>
      <p style="margin:0;white-space:pre-line;font-size:13px;color:#43474e;background:#f7fafc;border-radius:8px;padding:10px">{esc(info['original'])}</p>
      {f'<p style="margin:16px 0 0"><a href="{esc(link)}" style="display:inline-block;padding:10px 16px;background:#0061a5;color:#ffffff;border-radius:8px;text-decoration:none;font-size:13px;font-weight:bold">Xem và hỏi thêm trên EngPro</a></p>' if has_account and link else ''}""",
                    "Bạn cũng xem được cuộc trao đổi này ở mục Liên hệ trung tâm trong menu tài khoản." if has_account
                    else "Cần hỏi thêm, bạn trả lời thẳng email này là trung tâm nhận được."),
    )


def send_course_completed(to, name, info: dict):
    date = _today_vi()
    stats = [("Bài giảng đã học", f"{info['lectures']}")]
    if info.get("tests_passed") is not None:
        stats.append(("Bài kiểm tra đã đạt", f"{info['tests_passed']}"))
    if info.get("avg_score") is not None:
        stats.append(("Điểm trung bình", f"{info['avg_score']}%"))
    stats.append(("Ngày hoàn thành", date))
    stat_cells = '<td style="width:6px"></td>'.join(f"""
    <td style="padding:10px 6px;text-align:center;background:#f1f4f6;border-radius:10px">
      <div style="font-size:18px;font-weight:bold;color:#002045">{esc(value)}</div>
      <div style="font-size:11px;color:#43474e;margin-top:2px">{esc(label)}</div>
    </td>""" for label, value in stats)

    def button(href, text, primary):
        if not href:
            return ""
        style = "background:#0061a5;color:#ffffff" if primary else "background:#ffffff;color:#0061a5;border:1px solid #0061a5"
        return (f'<a href="{esc(href)}" style="display:inline-block;margin:4px 6px 4px 0;padding:10px 16px;border-radius:8px;'
                f'text-decoration:none;font-size:13px;font-weight:bold;{style}">{esc(text)}</a>')

    extra = (f", đạt {info['tests_passed']} bài kiểm tra" if info.get("tests_passed") is not None else "") + \
            (f", điểm trung bình {info['avg_score']}%" if info.get("avg_score") is not None else "")
    return send_mail(
        to=to, subject=f"Chúc mừng bạn đã hoàn thành khóa {info['course_title']}!",
        text=f"""Chào {name},

Chúc mừng bạn đã hoàn thành khóa {info['course_title']}. Giảng viên {info['teacher_name']} đã xác nhận kết quả học tập của bạn vào ngày {date}.

Bạn đã học {info['lectures']} bài giảng{extra}.

Xem lại kết quả: {info.get('results_link') or ''}
Đánh giá khóa học: {info.get('review_link') or ''}""",
        html=layout("Chúc mừng bạn đã hoàn thành khóa học!", f"""
      <p style="margin:0 0 8px">Chào {esc(name)},</p>
      <p style="margin:0">Chúc mừng bạn đã hoàn thành khóa <b>{esc(info['course_title'])}</b>. Giảng viên <b>{esc(info['teacher_name'])}</b> đã xác nhận kết quả học tập của bạn. Đây là thành quả của cả một chặng kiên trì, cảm ơn bạn đã học cùng EngPro.</p>
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:18px 0"><tr>{stat_cells}</tr></table>
      <p style="margin:0 0 12px">Bạn có thể xem lại toàn bộ kết quả, và nếu thấy khóa học hữu ích, hãy dành một phút đánh giá để giúp những học viên sau chọn khóa phù hợp.</p>
      <p style="margin:0">{button(info.get('results_link'), 'Xem kết quả học tập', True)}{button(info.get('review_link'), 'Đánh giá khóa học', False)}</p>
      <p style="margin:16px 0 0;color:#43474e;font-size:13px">Muốn học tiếp? Ghé mục Khóa học để chọn chặng tiếp theo cho mục tiêu của bạn.</p>"""),
    )
