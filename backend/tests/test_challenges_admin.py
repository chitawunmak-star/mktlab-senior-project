"""ทดสอบ challenges_admin.py — validation ของ id และการอ่าน body"""

from flask import Flask

import challenges_admin as ca


def test_id_regex_accepts_valid():
    assert ca._ID_RE.match("sqli-login")
    assert ca._ID_RE.match("a1")
    assert ca._ID_RE.match("my-new-challenge-2")


def test_id_regex_rejects_invalid():
    assert not ca._ID_RE.match("A-Upper")    # ตัวพิมพ์ใหญ่
    assert not ca._ID_RE.match("-start")     # ขึ้นต้นด้วย -
    assert not ca._ID_RE.match("x")          # สั้นไป (ต้องอย่างน้อย 2)
    assert not ca._ID_RE.match("bad id")     # มีเว้นวรรค
    assert not ca._ID_RE.match("under_score")  # _ ไม่อนุญาต


def _parse(body):
    app = Flask(__name__)
    with app.test_request_context(json=body):
        return ca._parse_body()


def test_parse_body_clamps_and_normalizes():
    v = _parse({"id": "  CSRF-Test ", "title": " t ", "category": "c",
                "difficulty": 9, "available": True, "sort_order": "3"})
    assert v["id"] == "csrf-test"       # strip + lower
    assert v["title"] == "t"
    assert v["difficulty"] == 3         # clamp 1..3
    assert v["available"] is True
    assert v["sort_order"] == 3


def test_parse_body_defaults():
    v = _parse({})
    assert v["difficulty"] == 1
    assert v["available"] is False
    assert v["sort_order"] == 0
    assert v["id"] == ""


def test_parse_body_difficulty_floor():
    v = _parse({"difficulty": 0})
    assert v["difficulty"] == 1         # ต่ำกว่า 1 -> 1
