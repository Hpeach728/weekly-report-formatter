#!/usr/bin/env python3
"""Validate weekly-report email-manifest.json before sample/final sending."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DIRECT_CONFIRMATION_PATTERNS = (
    r"^\s*确认发送\s*[。.!！]?\s*$",
    r"^\s*确认.+发送\s*[。.!！]?\s*$",
    r"^\s*可以发了\s*[。.!！]?\s*$",
    r"^\s*发送吧\s*[。.!！]?\s*$",
    r"^\s*正式发送\s*[。.!！]?\s*$",
)
NEGATION_TERMS = ("不", "不要", "别", "暂不", "先不", "停止", "取消", "禁止", "不能")


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    sys.exit(1)


def warn(message: str) -> None:
    print(f"WARN: {message}")


def require_dict(value, name: str) -> dict:
    if not isinstance(value, dict):
        fail(f"{name} must be an object")
    return value


def require_list(value, name: str) -> list:
    if not isinstance(value, list):
        fail(f"{name} must be a list")
    return value


def require_text(value, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        fail(f"{name} is required")
    return value.strip()


def validate_email(value: str, name: str) -> None:
    if not EMAIL_RE.match(value):
        fail(f"{name} is not a valid email address: {value!r}")


def validate_email_list(values: list, name: str, allow_empty: bool = False) -> None:
    if not values and not allow_empty:
        fail(f"{name} cannot be empty")
    for idx, value in enumerate(values):
        if not isinstance(value, str):
            fail(f"{name}[{idx}] must be a string")
        validate_email(value.strip(), f"{name}[{idx}]")


def has_direct_confirmation(text: str) -> bool:
    normalized = text.strip()
    if any(term in normalized for term in NEGATION_TERMS):
        return False
    return any(re.match(pattern, normalized) for pattern in DIRECT_CONFIRMATION_PATTERNS)


def file_sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_attachments(data: dict, allow_missing: bool) -> tuple[list[dict], list[str]]:
    if "attachments" in data:
        attachments = require_list(data.get("attachments"), "attachments")
    elif "attachment" in data:
        attachments = [require_dict(data.get("attachment"), "attachment")]
    else:
        fail("attachments or attachment is required")
    if not attachments:
        fail("attachments cannot be empty")

    hashes: list[str] = []
    normalized: list[dict] = []
    seen_paths: set[str] = set()
    for idx, attachment in enumerate(attachments):
        item = require_dict(attachment, f"attachments[{idx}]")
        attachment_path = require_text(item.get("path"), f"attachments[{idx}].path")
        attachment_filename = require_text(item.get("filename"), f"attachments[{idx}].filename")
        if not attachment_filename.lower().endswith(".docx"):
            fail(f"attachments[{idx}].filename must end with .docx")
        if Path(attachment_path).name != attachment_filename:
            fail(f"attachments[{idx}].filename must match basename of path")
        if attachment_path in seen_paths:
            fail(f"duplicate attachment path: {attachment_path}")
        seen_paths.add(attachment_path)
        if not allow_missing and not Path(attachment_path).exists():
            fail(f"attachments[{idx}].path does not exist: {attachment_path}")
        if Path(attachment_path).exists():
            hashes.append(file_sha256(attachment_path))
        normalized.append({"path": attachment_path, "filename": attachment_filename})
    return normalized, hashes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", help="Path to email-manifest.json")
    parser.add_argument("--phase", choices=("sample", "final"), required=True)
    parser.add_argument(
        "--allow-missing-attachment",
        action="store_true",
        help="Allow missing attachment only while drafting; never use before actual send.",
    )
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        fail(f"Cannot read JSON manifest: {exc}")

    phase = require_text(data.get("phase"), "phase")
    if phase != args.phase:
        fail(f"manifest phase {phase!r} does not match --phase {args.phase!r}")

    sender = require_dict(data.get("sender"), "sender")
    sender_name = require_text(sender.get("name"), "sender.name")
    sender_email = require_text(sender.get("email"), "sender.email")
    validate_email(sender_email, "sender.email")

    control_file = require_text(data.get("control_file"), "control_file")
    if not Path(control_file).exists():
        fail(f"control_file does not exist: {control_file}")

    to = require_list(data.get("to"), "to")
    cc = require_list(data.get("cc", []), "cc")
    validate_email_list(to, "to")
    validate_email_list(cc, "cc", allow_empty=True)

    subject = require_text(data.get("subject"), "subject")
    body = require_text(data.get("body"), "body")
    attachments, attachment_hashes = normalize_attachments(data, args.allow_missing_attachment)

    report = require_dict(data.get("report"), "report")
    author = require_text(report.get("author"), "report.author")
    report_date = require_text(report.get("date"), "report.date")
    if author != sender_name:
        warn("report.author differs from sender.name; ensure this is intentional")
    if report_date not in subject:
        warn("report.date is not present in subject")

    confirmation = require_dict(data.get("confirmation"), "confirmation")
    confirmation_required = confirmation.get("required")
    confirmation_received = confirmation.get("received")
    confirmation_text = confirmation.get("text", "")
    if not isinstance(confirmation_required, bool):
        fail("confirmation.required must be boolean")
    if not isinstance(confirmation_received, bool):
        fail("confirmation.received must be boolean")

    source = require_dict(data.get("source"), "source")
    config_file = require_text(source.get("config_file"), "source.config_file")
    if not Path(config_file).exists():
        fail(f"source.config_file does not exist: {config_file}")
    personal_email = require_text(source.get("personal_email"), "source.personal_email")
    mentor_email = source.get("mentor_email", "")
    formal_recipients = source.get("formal_recipients")
    expected_cc = source.get("expected_cc", [])
    sample_sent = source.get("sample_sent", False)
    sample_subject = source.get("sample_subject", "")
    sample_body_sha256 = source.get("sample_body_sha256", "")
    sample_attachment_sha256 = source.get("sample_attachment_sha256", "")
    sample_attachment_sha256_list = source.get("sample_attachment_sha256_list", [])

    validate_email(personal_email, "source.personal_email")
    if formal_recipients is None:
        formal_recipients = [mentor_email] if mentor_email else []
    if not isinstance(formal_recipients, list):
        fail("source.formal_recipients must be a list")
    validate_email_list(formal_recipients, "source.formal_recipients", allow_empty=True)
    if mentor_email:
        if not isinstance(mentor_email, str):
            fail("source.mentor_email must be a string")
        validate_email(mentor_email, "source.mentor_email")
    if not isinstance(expected_cc, list):
        fail("source.expected_cc must be a list")
    validate_email_list(expected_cc, "source.expected_cc", allow_empty=True)

    if args.phase == "sample":
        if len(to) != 1:
            fail("sample email must have exactly one recipient: user's personal email")
        if to[0] != personal_email:
            fail("sample to must match source.personal_email")
        if cc:
            fail("sample email must not have cc recipients")
        if confirmation_received:
            warn("sample manifest has confirmation.received=true; this is usually only for final")

    if args.phase == "final":
        if confirmation_required is not True:
            fail("final email requires confirmation.required=true")
        if not isinstance(sample_sent, bool) or not sample_sent:
            fail("final email requires source.sample_sent=true")
        if not sample_subject:
            fail("final email requires source.sample_subject from reviewed sample")
        if not sample_body_sha256:
            fail("final email requires source.sample_body_sha256 from reviewed sample")
        if not sample_attachment_sha256:
            if not sample_attachment_sha256_list:
                fail("final email requires reviewed sample attachment hash list")
        if sample_attachment_sha256_list:
            if not isinstance(sample_attachment_sha256_list, list):
                fail("source.sample_attachment_sha256_list must be a list")
            if attachment_hashes and attachment_hashes != sample_attachment_sha256_list:
                fail("final attachments differ from reviewed sample attachment hashes")
        if not confirmation_received:
            fail("final email requires confirmation.received=true")
        if not isinstance(confirmation_text, str) or not has_direct_confirmation(confirmation_text):
            fail("final email confirmation.text must contain a direct send instruction")
        if subject != sample_subject:
            fail("final subject must match reviewed sample subject exactly")
        if not formal_recipients:
            fail("final email requires source.formal_recipients")
        if sorted(to) != sorted(formal_recipients):
            fail("final to must exactly match source.formal_recipients")
        if sorted(cc) != sorted(expected_cc):
            fail("final cc must exactly match source.expected_cc")
        if hashlib.sha256(body.encode("utf-8")).hexdigest() != sample_body_sha256:
            fail("final body differs from reviewed sample body hash")
        if not sample_attachment_sha256_list:
            if len(attachment_hashes) == 1 and attachment_hashes[0] != sample_attachment_sha256:
                fail("final attachment differs from reviewed sample attachment hash")
            if len(attachment_hashes) > 1:
                fail("multiple final attachments require source.sample_attachment_sha256_list")
        if "样本" in subject or "审阅" in subject:
            fail("final subject must not contain sample/review marker")

    forbidden_secret_keys = ("password", "token", "secret", "authorization", "auth_code")
    serialized = json.dumps(data, ensure_ascii=False).lower()
    for key in forbidden_secret_keys:
        if key in serialized:
            fail(f"manifest appears to contain secret-like key/text: {key}")

    print(
        "PASS: "
        f"{args.phase} manifest valid; sender={sender_name} <{sender_email}>; "
        f"to={','.join(to)}; cc={','.join(cc) if cc else '(none)'}; "
        f"attachments={len(attachments)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
