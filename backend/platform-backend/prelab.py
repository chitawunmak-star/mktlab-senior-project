"""
prelab.py — คำถามก่อนเข้า Lab (pre-lab gate)

  - get_question(cid) : สุ่มคำถาม 1 ข้อของด่านนั้น (ไม่ส่งเฉลย)
  - verify(cid)       : ตรวจคำตอบที่ผู้เล่นส่งมา (เทียบเฉลยที่ server)

ถ้าด่านไม่มีคำถาม -> คืน {"question": null} = frontend ข้าม gate เข้า lab เลย
"""

import random
import re

from flask import request, jsonify

import prelab_questions as bank


def _public(q: dict) -> dict:
    """
    ตัดเฉลยออก เหลือเฉพาะสิ่งที่ frontend ต้องใช้แสดง
    ตัวเลือก (choice) จะถูกสลับตำแหน่งทุกครั้ง โดยแต่ละตัวพก 'key' = index เดิม
    ไว้ -> ผู้เล่นส่ง key กลับมา server เทียบ key กับเฉลย (ตำแหน่งสลับได้ แต่ตรวจถูก)
    """
    out = {"id": q["id"], "type": q["type"], "prompt": q["prompt"]}
    if q["type"] == "choice":
        opts = [{"key": i, "text": t} for i, t in enumerate(q.get("choices", []))]
        random.shuffle(opts)
        out["choices"] = opts
    return out


def get_question(cid: str):
    """GET /challenges/<cid>/prelab — สุ่มคำถาม 1 ข้อ (ไม่มีเฉลย)"""
    questions = bank.PRELAB_QUESTIONS.get(cid)
    if not questions:
        return jsonify({"question": None}), 200
    return jsonify({"question": _public(random.choice(questions))}), 200


def _norm(s: str) -> str:
    """ปรับข้อความให้เทียบง่าย: ตัวพิมพ์เล็ก + ตัดช่องว่างหัวท้าย + ยุบช่องว่างซ้ำ"""
    return " ".join((s or "").strip().lower().split())


def verify(cid: str):
    """POST /challenges/<cid>/prelab/verify — ตรวจคำตอบ (body: question_id, answer)"""
    data = request.get_json(silent=True) or {}
    qid = data.get("question_id")
    ans = data.get("answer")

    questions = bank.PRELAB_QUESTIONS.get(cid) or []
    q = next((x for x in questions if x["id"] == qid), None)
    if not q:
        return jsonify({"error": "ไม่พบคำถามนี้"}), 404

    correct = False
    if q["type"] == "choice":
        # ans = key (index เดิมของตัวเลือก ที่ frontend ส่งกลับมา)
        try:
            correct = int(ans) == int(q["answer"])
        except (ValueError, TypeError):
            correct = False
    else:  # command / text — เช็คได้ 2 ทาง: regex pattern หรือ list คำตอบ
        user = _norm(ans if isinstance(ans, str) else "")
        if user:
            # 1) regex pattern (สำหรับคำตอบไม่ตายตัว เช่น ' or 1=1 / ' or 2=2)
            pattern = q.get("pattern")
            if pattern and re.search(pattern, user):
                correct = True
            else:
                # 2) เทียบกับ list คำตอบที่รับได้ (exact หรือ contains)
                accepted = q.get("answer")
                accepted = accepted if isinstance(accepted, list) else ([accepted] if accepted else [])
                match = q.get("match", "exact")
                for a in accepted:
                    na = _norm(a)
                    if not na:
                        continue
                    if (match == "contains" and na in user) or user == na:
                        correct = True
                        break

    resp = {"correct": correct}
    if not correct and q.get("hint"):
        resp["hint"] = q["hint"]
    return jsonify(resp), 200
