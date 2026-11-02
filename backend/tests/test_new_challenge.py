"""ทดสอบ challenge_scaffold.py — ตัวช่วย scaffold (อ่าน port, แทรก marker, playable)

(logic ย้ายจาก new_challenge.py มาอยู่ challenge_scaffold.py แล้ว ใช้ร่วมกับหน้า upload)
"""

import challenge_scaffold as cs


def test_existing_web_ports_reads_real_docker_client():
    ports = cs.existing_web_ports()
    # ด่านเว็บเดิมต้องอยู่ครบ
    assert {5000, 5001, 5002} <= ports


def test_insert_before_marker_and_idempotent(tmp_path):
    f = tmp_path / "x.txt"
    f.write_text("line1\n# MARKER here\nline3\n", encoding="utf-8")

    ok = cs.insert_before_marker(f, "MARKER", "NEWBLOCK\n", dup_check="NEWBLOCK")
    assert ok is True
    txt = f.read_text(encoding="utf-8")
    assert txt.index("NEWBLOCK") < txt.index("# MARKER")   # แทรกเหนือ marker

    # รันซ้ำ: เจอ dup_check -> ไม่แทรกซ้ำ
    ok2 = cs.insert_before_marker(f, "MARKER", "NEWBLOCK\n", dup_check="NEWBLOCK")
    assert ok2 is False
    assert f.read_text(encoding="utf-8").count("NEWBLOCK") == 1


def test_add_to_builtin_playable(tmp_path, monkeypatch):
    cat = tmp_path / "catalog.py"
    cat.write_text('BUILTIN_PLAYABLE = {"a", "b"}\n', encoding="utf-8")
    monkeypatch.setattr(cs, "CATALOG", cat)

    cs._add_to_builtin_playable("c")
    assert '"c"' in cat.read_text(encoding="utf-8")

    # รันซ้ำไม่เพิ่มซ้ำ
    cs._add_to_builtin_playable("c")
    assert cat.read_text(encoding="utf-8").count('"c"') == 1

    # ถอดออก (ใช้ตอน rollback)
    cs._remove_from_builtin_playable("c")
    assert '"c"' not in cat.read_text(encoding="utf-8")
