#!/usr/bin/env python3
"""Send a weekly-report email from email-manifest.json via SMTP."""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import smtplib
import subprocess
import sys
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path


def load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def get_attachments(manifest: dict) -> list[dict]:
    if "attachments" in manifest:
        attachments = manifest["attachments"]
    else:
        attachments = [manifest["attachment"]]
    if not isinstance(attachments, list) or not attachments:
        raise ValueError("manifest must contain attachments[] or attachment")
    return attachments


def resolve_auth_code(sender_info: dict) -> str:
    for env_name in (
        sender_info.get("auth_code_env"),
        sender_info.get("password_env"),
        "WEEKLY_REPORT_SMTP_AUTH_CODE",
        "SMTP_AUTH_CODE",
    ):
        if env_name and os.environ.get(env_name):
            return os.environ[env_name]
    for key in ("auth_code", "smtp_password", "password"):
        value = sender_info.get(key)
        if isinstance(value, str) and value:
            return value
    raise RuntimeError(
        "SMTP authorization code not found. Set WEEKLY_REPORT_SMTP_AUTH_CODE "
        "or provide sender_info.auth_code in a private config file."
    )


def resolve_sender_info(config: dict) -> tuple[dict, dict]:
    """Return (email_config, smtp_config), accepting both new and legacy config shapes."""
    email_config = config.get("email", {})
    smtp_config = email_config.get("smtp") or config.get("sender_info", {})
    return email_config, smtp_config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", help="Path to email-manifest.json")
    parser.add_argument("--phase", choices=("sample", "final"), required=True)
    parser.add_argument("--config", help="Private SMTP config path; defaults to manifest source.config_file")
    parser.add_argument("--dry-run", action="store_true", help="Validate and print send facts without sending")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    validator = root / "scripts" / "validate_email_manifest.py"
    subprocess.run([sys.executable, str(validator), args.manifest, "--phase", args.phase], check=True)

    manifest = load_json(args.manifest)
    source = manifest["source"]
    config_path = args.config or source["config_file"]
    config = load_json(config_path)
    email_config, sender_info = resolve_sender_info(config)

    msg = EmailMessage()
    sender_name = manifest["sender"]["name"]
    sender_email = manifest["sender"]["email"]
    msg["From"] = formataddr((sender_name, sender_email))
    msg["To"] = ", ".join(manifest["to"])
    if manifest.get("cc"):
        msg["Cc"] = ", ".join(manifest["cc"])
    msg["Subject"] = manifest["subject"]
    msg.set_content(manifest["body"])

    for attachment in get_attachments(manifest):
        path = Path(attachment["path"])
        filename = attachment["filename"]
        ctype, _ = mimetypes.guess_type(str(path))
        if ctype is None:
            ctype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        maintype, subtype = ctype.split("/", 1)
        msg.add_attachment(path.read_bytes(), maintype=maintype, subtype=subtype, filename=filename)

    recipients = list(manifest["to"]) + list(manifest.get("cc", []))
    print(
        f"Prepared {args.phase} email: from={sender_name} <{sender_email}>; "
        f"to={','.join(manifest['to'])}; cc={','.join(manifest.get('cc', [])) or '(none)'}; "
        f"attachments={len(get_attachments(manifest))}"
    )
    if args.dry_run:
        print("Dry run: not sent")
        return 0

    if not email_config.get("enabled", bool(sender_info)):
        raise RuntimeError(
            "Email sending is disabled in config. Run scripts/init_config.py to configure email, "
            "or keep using --dry-run/local DOCX generation."
        )
    if args.phase == "sample" and not email_config.get("sample_review_enabled", True):
        raise RuntimeError("Sample email review is disabled in config.")
    if args.phase == "final" and not email_config.get("formal_send_enabled", False):
        raise RuntimeError(
            "Formal sending is disabled in config. Set email.formal_send_enabled=true only after "
            "you want this project to be capable of real final delivery."
        )

    smtp_server = sender_info.get("smtp_server")
    smtp_port = int(sender_info.get("smtp_port", 465))
    smtp_ssl = bool(sender_info.get("smtp_ssl", True))
    smtp_user = sender_info.get("email") or manifest["sender"]["email"]
    auth_code = resolve_auth_code(sender_info)

    if not smtp_server:
        raise RuntimeError("sender_info.smtp_server is required")

    if smtp_ssl:
        with smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=30) as smtp:
            smtp.login(smtp_user, auth_code)
            smtp.send_message(msg, from_addr=smtp_user, to_addrs=recipients)
    else:
        with smtplib.SMTP(smtp_server, smtp_port, timeout=30) as smtp:
            smtp.starttls()
            smtp.login(smtp_user, auth_code)
            smtp.send_message(msg, from_addr=smtp_user, to_addrs=recipients)

    print("Sent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
