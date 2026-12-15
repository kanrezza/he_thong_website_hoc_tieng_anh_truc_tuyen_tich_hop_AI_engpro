"""Các hàm phải cho kết quả giống hệt bản Node: ép kiểu kiểu JS, thứ tự khóa object, JSON số, chấm bài, điểm quy đổi."""
import math

from app import jsutil as js
from app.exams import estimate_exam_score, grade_answers, normalize_fill_answer, parse_question_input
from app.http import dumps
from app.learning import js_round


def test_number_like_js():
    assert js.number(None) == 0 and js.number("") == 0 and js.number(" 12 ") == 12 and js.number(True) == 1
    assert math.isnan(js.number("abc")) and math.isnan(js.number("infinity")) and js.number("1e3") == 1000
    assert js.is_integer(3) and not js.is_integer("3") and not js.is_integer(True) and not js.is_integer(1.5)


def test_object_key_order_and_numbers():
    assert list(js.obj({"10": 1, "b": 2, "2": 3})) == ["2", "10", "b"]
    assert dumps({"a": 4.0, "b": float("nan"), "c": 1.5}) == '{"a":4,"b":null,"c":1.5}'
    assert js_round(2.5) == 3 and js_round(-2.5) == -2


def test_grade_and_fill():
    qs = [{"id": 1, "question_type": "mcq", "correct_answer": "B", "accepted_answers": None},
          {"id": 2, "question_type": "fill", "correct_answer": None, "accepted_answers": ["The Grand"]},
          {"id": 3, "question_type": "tfng", "correct_answer": "TRUE", "accepted_answers": None}]
    r = grade_answers(qs, {"1": "b", "2": "  the   grand. ", "3": ""})
    assert (r["correct"], r["total"], r["score"]) == (2, 3, 67)
    assert r["review"][2]["chosen"] is None
    assert normalize_fill_answer(" Hello  World!! ") == "hello world"


def test_question_input_and_estimate():
    assert parse_question_input({"question_text": "x", "option_a": "a", "option_b": "b", "correct_answer": "c"})["error"]
    fill = parse_question_input({"question_type": "fill", "question_text": "x", "accepted_answers": "3\nthree\n3"})
    assert fill["accepted_answers"] == '["3","three"]'
    assert estimate_exam_score("IELTS", "listening", 30, 40)["value"] == "7.0"
    assert estimate_exam_score("TOEIC", None, 50, 100)["value"] == "495"
    assert estimate_exam_score("IELTS", "writing", 30, 40) is None


def test_vnpay_sign_data_matches_node():
    """Chuỗi ký giống vnpay.js signData (đã đối chiếu với Node): bỏ hash và null, giữ rỗng, dấu cách thành +."""
    from app import vnpay
    params = {"vnp_B": "a b&c=đ", "vnp_A": "", "vnp_C": "(x)!*~'", "vnp_SecureHash": "zz", "vnp_N": None, "vnp_Amount": 150000}
    assert vnpay.sign_data(params) == "vnp_A=&vnp_Amount=150000&vnp_B=a+b%26c%3D%C4%91&vnp_C=(x)!*~'"
    assert vnpay.ascii_text("Khóa học Đặc biệt #1 – IELTS!") == "Khoa hoc Dac biet 1 IELTS"


def test_question_import_rows_match_node():
    from app.question_import import parse_rows
    rows = [{"Loại câu": "Đúng/Sai", "Nội dung": "Coffee was grown", "Đáp án": "Không có thông tin"},
            {"question": "q", "A": "1", "B": "2", "D": "4", "answer": "b"},
            {"Câu hỏi": "(B) test", "A": "x", "B": "y", "Đáp án": "(b) y"}]
    assert parse_rows(rows) == [
        {"line": 2, "question": {"question_type": "tfng", "question_text": "Coffee was grown", "correct_answer": "NOT_GIVEN"}},
        {"line": 3, "error": "Có đáp án D nhưng thiếu đáp án C"},
        {"line": 4, "question": {"question_type": "mcq", "question_text": "(B) test", "option_a": "x", "option_b": "y",
                                 "option_c": None, "option_d": None, "correct_answer": "B"}},
    ]
