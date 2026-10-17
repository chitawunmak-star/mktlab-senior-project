"""ทดสอบ lessons.py — แปลงแถว DB เป็นรูปแบบที่ frontend ใช้"""

import lessons


def test_row_to_lesson_splits_how_steps():
    row = {
        "id": 1, "slug": "s", "title": "t", "category": "c", "difficulty": "ง่าย",
        "what": "w", "why": "y", "how_steps": "a\nb\n\nc",  # บรรทัดว่างต้องถูกตัดทิ้ง
        "payload": "p", "defend": "d", "challenge_id": "cid", "sort_order": 2,
    }
    out = lessons._row_to_lesson(row)
    assert out["how"] == ["a", "b", "c"]
    assert out["challenge_id"] == "cid"
    assert out["sort_order"] == 2
    assert out["difficulty"] == "ง่าย"


def test_row_to_lesson_handles_nulls():
    row = {
        "id": 1, "slug": "s", "title": "t", "category": "c", "difficulty": None,
        "what": None, "why": None, "how_steps": None, "payload": None,
        "defend": None, "challenge_id": None, "sort_order": None,
    }
    out = lessons._row_to_lesson(row)
    assert out["how"] == []
    assert out["challenge_id"] is None
    assert out["sort_order"] == 0
    assert out["what"] == ""
