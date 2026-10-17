"""ทดสอบ auth.py — JWT และการแฮชรหัสผ่าน (ไม่แตะ DB)"""

import datetime

import jwt
import auth


def test_token_roundtrip_carries_admin():
    token = auth.make_token(7, "alice", True)
    payload = auth.decode_token(token)
    assert payload["user_id"] == 7
    assert payload["username"] == "alice"
    assert payload["is_admin"] is True


def test_token_default_not_admin():
    payload = auth.decode_token(auth.make_token(1, "bob"))
    assert payload["is_admin"] is False


def test_tampered_or_garbage_token_rejected():
    token = auth.make_token(1, "bob")
    assert auth.decode_token(token + "x") is None
    assert auth.decode_token("not-a-token") is None


def test_expired_token_rejected():
    payload = {
        "user_id": 1, "username": "x", "is_admin": False,
        "exp": datetime.datetime.utcnow() - datetime.timedelta(hours=1),
    }
    expired = jwt.encode(payload, auth.JWT_SECRET, algorithm=auth.JWT_ALGO)
    assert auth.decode_token(expired) is None


def test_password_hash_and_verify():
    h = auth.hash_password("secret123")
    assert h != "secret123"               # ไม่เก็บ plaintext
    assert auth.verify_password("secret123", h)
    assert not auth.verify_password("wrong", h)


def test_verify_password_bad_hash_is_false():
    # hash เสีย/ว่าง ต้องไม่ throw แต่คืน False
    assert auth.verify_password("x", "") is False
    assert auth.verify_password("x", "not-a-bcrypt-hash") is False
