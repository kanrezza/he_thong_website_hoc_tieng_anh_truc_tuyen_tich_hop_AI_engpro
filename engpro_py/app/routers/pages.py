"""Trang HTML dựng ở máy chủ. URL giữ như bản cũ (/pages/x.html) vì thông báo, email và các trang khác đều trỏ tới đó.

Trang chưa chuyển sang Jinja2 vẫn do StaticFiles("/pages") trong main.py phục vụ.
"""
import sys

from fastapi import APIRouter, Request

from ..templating import current_user, render
from .payments import find_payment
from .public import home_data

router = APIRouter(include_in_schema=False)
GET = ["GET", "HEAD"]


def _simple_page(name: str) -> None:
    """Trang không cần dữ liệu riêng ngoài người đang đăng nhập."""
    async def page(request: Request):
        return await render(request, f"pages/{name}.html")
    router.add_api_route(f"/pages/{name}.html", page, methods=GET, name=f"page-{name}")


for _name in ("help", "contact", "login", "register", "forgot-password"):
    _simple_page(_name)


@router.api_route("/", methods=GET)
@router.api_route("/index.html", methods=GET)
async def home(request: Request):
    try:
        data = await home_data()
    except Exception as e:  # noqa: BLE001  CSDL trục trặc thì trang chủ vẫn mở được, chỉ thiếu số liệu
        print("Không lấy được số liệu trang chủ:", e, file=sys.stderr, flush=True)
        data = {"stats": None, "reviews": []}
    return await render(request, "pages/home.html", **data)


@router.api_route("/pages/payment-result.html", methods=GET)
async def payment_result(request: Request, ref: str = "", error: str = ""):
    user = await current_user(request)
    payment = None
    if error == "signature":
        state = "bad_signature"
    elif not user:
        state = "login"
    else:
        payment = await find_payment(ref, user["id"])
        state = "not_found" if not payment else payment["status"] if payment["status"] in ("paid", "failed") else "pending"
    return await render(request, "pages/payment-result.html", user=user, state=state, ref=ref, payment=payment)
