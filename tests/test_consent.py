# -*- coding: utf-8 -*-
"""授权校验单元测试：直接 python tests/test_consent.py 或 pytest 均可。"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.consent import ConsentError, validate_consent  # noqa: E402

BASE = {
    "subject_name": "测试对象",
    "subject_status": "living",
    "grantor_name": "测试对象",
    "grantor_relation": "self",
    "consent_basis": "self_recorded",
    "purpose": "creator_voice",
    "signed_at": "2026-12-23",
    "statement": "本人自愿授权使用自己的录音克隆本人声音，用于个人视频配音。",
    "ai_disclosure_ack": True,
    "no_impersonation_ack": True,
}


def ok(c):
    validate_consent(c, Path(tempfile.mkdtemp()))


def bad(c, needle=""):
    try:
        validate_consent(c, Path(tempfile.mkdtemp()))
    except ConsentError as e:
        assert needle in str(e), f"expected {needle!r} in {e!r}"
        return
    raise AssertionError("should have been rejected")


def test_self_living_ok():
    ok(BASE)


def test_living_ex_partner_rejected():
    c = dict(BASE, grantor_relation="ex_partner", grantor_name="前任", consent_basis="self_recorded")
    bad(c, "本人授权")


def test_living_friend_rejected():
    c = dict(BASE, grantor_relation="friend")
    bad(c, "本人授权")


def test_missing_ack_rejected():
    c = dict(BASE, ai_disclosure_ack=False)
    bad(c, "ai_disclosure_ack")
    c = dict(BASE, no_impersonation_ack=False)
    bad(c, "no_impersonation_ack")


def test_deceased_heir_requires_doc():
    d = Path(tempfile.mkdtemp())
    c = dict(BASE, subject_status="deceased", grantor_relation="child",
             grantor_name="女儿", consent_basis="heir_authorization", purpose="memorial",
             consent_doc="authorization.txt")
    try:
        validate_consent(c, d)
        raise AssertionError("missing doc should fail")
    except ConsentError as e:
        assert "授权说明" in str(e), e
    (d / "authorization.txt").write_text("全体继承人同意用于家庭纪念，签名：张三，2026-12-23", encoding="utf-8")
    validate_consent(c, d)


def test_deceased_stranger_rejected():
    d = Path(tempfile.mkdtemp())
    (d / "authorization.txt").write_text("随便一个人写的同意书，用于家庭纪念", encoding="utf-8")
    c = dict(BASE, subject_status="deceased", grantor_relation="friend", grantor_name="朋友",
             consent_basis="heir_authorization", purpose="memorial", consent_doc="authorization.txt")
    bad(c, "配偶")


def test_forbidden_purpose_rejected():
    c = dict(BASE, statement="我想用它冒充前任发消息骗人，这是授权说明")
    bad(c, "用途")


def test_blocklist_rejected():
    import app.config as cfg
    orig = cfg.BLOCKLIST_FILE
    tmp = Path(tempfile.mkdtemp()) / "blocklist.txt"
    tmp.write_text("某知名歌手\n", encoding="utf-8")
    cfg.BLOCKLIST_FILE = tmp
    try:
        c = dict(BASE, subject_name="某知名歌手")
        bad(c, "黑名单")
    finally:
        cfg.BLOCKLIST_FILE = orig


if __name__ == "__main__":
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("PASS", name)
    print(f"all {n} passed")
