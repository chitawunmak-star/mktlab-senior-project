"""
prelab.py — คำถามก่อนเข้า Lab (pre-lab gate)

  - get_question(cid) : สุ่มคำถาม 1 ข้อของด่านนั้น (ไม่ส่งเฉลย)
  - verify(cid)       : ตรวจคำตอบที่ผู้เล่นส่งมา (เทียบเฉลยที่ server)

ถ้าด่านไม่มีคำถาม -> คืน {"question": null} = frontend ข้าม gate เข้า lab เลย
"""

import random

from flask import request, jsonify

import prelab_questions as bank


def _public(q: dict) -> dict:
    """ตัดเฉลยออก เหลือเฉพาะสิ่งที่ frontend ต้องใช้แสดง"""
    out = {"id": q["id"], "type": q["type"], "prompt": q["prompt"]}
    if q["type"] == "choice":
        out["choices"] = q.get("choices", [])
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
        try:
            correct = int(ans) == int(q["answer"])
        except (ValueError, TypeError):
            correct = False
    else:  # command / text
        user = _norm(ans if isinstance(ans, str) else "")
        accepted = q["answer"] if isinstance(q["answer"], list) else [q["answer"]]
        match = q.get("match", "exact")
        if user:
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
