# -*- coding: utf-8 -*-
"""授权校验：声音克隆的硬门槛。

设计原则（详见 docs/伦理与合规.md）：
- 在世的人：只有「本人授权」才允许（grantor_relation == "self"）。
  前任、朋友、同事、家人代授权一律拒绝。
- 已故的人：须由配偶 / 子女 / 父母 / 兄弟姐妹 / 孙辈 / 遗产管理人授权，
  并附签署的授权说明文件；本人去世前留有录音授权的也可（consent_basis == "self_recorded"）。
- 公众人物 / 影视角色：不提供克隆（blocklist）。
- 所有生成内容默认标注“AI 合成”。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import config


class ConsentError(ValueError):
    """授权材料不完整或不符合规则。"""


REQUIRED_FIELDS = (
    "subject_name",
    "subject_status",
    "grantor_name",
    "grantor_relation",
    "purpose",
    "signed_at",
    "statement",
)

LIVING_ALLOWED_GRANTORS = {"self"}

DECEASED_ALLOWED_GRANTORS = {
    "self",
    "spouse",
    "child",
    "parent",
    "sibling",
    "grandchild",
    "grandparent",
    "heir",
    "estate_admin",
}

ALLOWED_PURPOSES = {"memorial", "personal_companion", "creator_voice"}


def _blocklist() -> set[str]:
    names: set[str] = set()
    f = config.BLOCKLIST_FILE
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                names.add(line)
    return names


def validate_consent(consent: dict[str, Any], voice_dir: Path) -> None:
    """校验一份 consent.json；不合法时抛 ConsentError（带中文原因）。"""
    if not isinstance(consent, dict):
        raise ConsentError("consent.json 必须是一个 JSON 对象")

    for key in REQUIRED_FIELDS:
        if not str(consent.get(key, "")).strip():
            raise ConsentError(f"授权文件缺少必填字段：{key}")

    if consent.get("ai_disclosure_ack") is not True:
        raise ConsentError("必须勾选 ai_disclosure_ack：同意所有输出内容标注为 AI 合成")
    if consent.get("no_impersonation_ack") is not True:
        raise ConsentError("必须勾选 no_impersonation_ack：不得用于冒充真人身份欺骗他人")

    status = str(consent["subject_status"]).strip().lower()
    if status not in ("living", "deceased"):
        raise ConsentError("subject_status 只能是 living 或 deceased")

    purpose = str(consent["purpose"]).strip().lower()
    if purpose not in ALLOWED_PURPOSES:
        raise ConsentError(f"purpose 只能是 {sorted(ALLOWED_PURPOSES)} 之一")

    relation = str(consent["grantor_relation"]).strip().lower()
    basis = str(consent.get("consent_basis", "")).strip().lower()

    if status == "living":
        if relation not in LIVING_ALLOWED_GRANTORS:
            raise ConsentError(
                "在世者的声音只接受本人授权（grantor_relation 必须为 self）；"
                "前任、朋友、同事、亲属代授权一律不允许。"
            )
        if basis != "self_recorded":
            raise ConsentError("在世者授权必须为本人录音/签署授权（consent_basis = self_recorded）")
    else:
        if relation not in DECEASED_ALLOWED_GRANTORS:
            raise ConsentError(
                "已故者须由配偶/子女/父母/兄弟姐妹/孙辈/遗产管理人授权"
                "（grantor_relation 不在允许范围）。"
            )
        if basis == "self_recorded":
            pass  # 生前留有本人授权
        elif basis == "heir_authorization":
            doc = str(consent.get("consent_doc", "")).strip()
            if not doc:
                raise ConsentError("亲属授权须提供 consent_doc（签署的授权说明文件路径）")
            p = Path(doc)
            if not p.is_absolute():
                p = voice_dir / doc
            if not p.exists() or p.stat().st_size < 16:
                raise ConsentError(f"授权说明文件不存在或为空：{doc}")
        else:
            raise ConsentError(
                "consent_basis 只能是 self_recorded（本人生前授权）或 heir_authorization（亲属授权）"
            )

    statement = str(consent["statement"]).strip()
    if len(statement) < 10:
        raise ConsentError("statement 太短：请写清授权范围与用途（至少 10 个字）")

    # 明确拒绝的用途（文字层面的硬拦截，防止把工具改成冒充工具）
    forbidden = ("冒充", "欺骗", "诈骗", "骚扰", "前任", "ex", "stalk", "fraud")
    hay = (statement + " " + str(consent.get("notes", ""))).lower()
    for word in forbidden:
        if word in hay:
            raise ConsentError(f"授权说明里出现不支持的用途关键词：{word}")

    names = _blocklist()
    subject = str(consent["subject_name"]).strip()
    aliases = consent.get("aliases") or []
    candidates = {subject} | {str(a).strip() for a in aliases if str(a).strip()}
    hit = candidates & names
    if hit:
        raise ConsentError(f"该名称在公众人物/角色黑名单中，禁止克隆：{', '.join(sorted(hit))}")


def load_consent(voice_dir: Path) -> dict[str, Any]:
    f = voice_dir / "consent.json"
    if not f.exists():
        raise ConsentError(f"缺少授权文件：{f}")
    try:
        consent = json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ConsentError(f"consent.json 不是合法 JSON：{e}")
    validate_consent(consent, voice_dir)
    return consent
