"""ทดสอบ catalog.py — อ่านคลังด่านจาก DB (ใช้ fake cursor) + fallback"""

import catalog


class FakeCursor:
    def __init__(self, rows):
        self._rows = rows

    def execute(self, *a, **k):
        pass

    def fetchall(self):
        return self._rows


class FakeConn:
    def __init__(self, rows):
        self._rows = rows

    def cursor(self, dictionary=False):
        return FakeCursor(self._rows)

    def close(self):
        pass


def _use_rows(monkeypatch, rows):
    monkeypatch.setattr(catalog.db, "get_conn", lambda: FakeConn(rows))


def test_all_challenges_from_db(monkeypatch):
    rows = [{"id": "a", "title": "A", "category": "X", "difficulty": 2,
             "description": "d", "available": 1, "sort_order": 1}]
    _use_rows(monkeypatch, rows)
    out = catalog.all_challenges()
    assert out[0]["id"] == "a"
    assert out[0]["difficulty"] == 2
    assert out[0]["available"] is True     # 1 -> True


def test_get_found_and_missing(monkeypatch):
    rows = [{"id": "a", "title": "A", "category": "X", "difficulty": 1,
             "description": "", "available": 0, "sort_order": 1}]
    _use_rows(monkeypatch, rows)
    assert catalog.get("a")["id"] == "a"
    assert catalog.get("nope") is None


def test_categories_distinct_in_order(monkeypatch):
    rows = [
        {"id": "a", "title": "A", "category": "X", "difficulty": 1, "description": "", "available": 1, "sort_order": 1},
        {"id": "b", "title": "B", "category": "X", "difficulty": 1, "description": "", "available": 1, "sort_order": 2},
        {"id": "c", "title": "C", "category": "Y", "difficulty": 1, "description": "", "available": 1, "sort_order": 3},
    ]
    _use_rows(monkeypatch, rows)
    assert catalog.categories() == ["X", "Y"]


def test_fallback_when_db_errors(monkeypatch):
    def boom():
        raise RuntimeError("ตาราง challenges ยังไม่มี")
    monkeypatch.setattr(catalog.db, "get_conn", boom)
    ids = {c["id"] for c in catalog.all_challenges()}
    assert {"sqli-login", "suid-privesc", "stored-xss", "idor-files"} <= ids
