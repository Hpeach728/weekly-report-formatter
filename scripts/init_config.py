#!/usr/bin/env python3
"""Create a private weekly-report formatter config with an interactive wizard."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from format_report import PRESETS


DEFAULT_BODY = "您好：\n\n附件为本周工作周报，请查阅。"


def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{prompt}{suffix}: ").strip()
    return value or default


def ask_bool(prompt: str, default: bool = False) -> bool:
    default_text = "y" if default else "n"
    while True:
        value = ask(f"{prompt} (y/n)", default_text).lower()
        if value in {"y", "yes", "true", "1", "是"}:
            return True
        if value in {"n", "no", "false", "0", "否"}:
            return False
        print("Please answer y or n.")


def ask_list(prompt: str, default: list[str] | None = None) -> list[str]:
    default = default or []
    value = ask(prompt, ",".join(default))
    return [item.strip() for item in value.split(",") if item.strip()]


def choose_preset(default: str = "official-gov") -> str:
    print("\nBuilt-in format presets:")
    for name, preset in PRESETS.items():
        marker = "*" if name == default else " "
        print(f" {marker} {name}: {preset['label']}")
    while True:
        value = ask("Choose default format preset", default)
        if value in PRESETS:
            return value
        print("Unknown preset. Please choose one of: " + ", ".join(PRESETS))


def build_config() -> dict:
    print("Weekly Report Formatter first-run wizard")
    print("No passwords are written unless you explicitly choose to store them. Environment variables are safer.\n")

    author = ask("Report author/display name", "Your Name")
    weekly_dir = ask("Weekly reports output directory", "./weekly_reports")
    weekly_dir_clean = weekly_dir.rstrip("/").rstrip("\\")
    preset = choose_preset()

    config = {
        "user_info": {
            "name": author,
            "email": "",
            "personal_email": "",
            "formal_recipients": [],
            "cc_emails": [],
        },
        "paths": {
            "weekly_reports_dir": weekly_dir,
            "submitted_dir": f"{weekly_dir_clean}/submitted",
            "templates_dir": "./templates",
        },
        "preferences": {
            "format_preset": preset,
            "auto_add_signature": ask_bool("Automatically append signature if missing", True),
        },
        "email": {
            "enabled": False,
            "sample_review_enabled": False,
            "formal_send_enabled": False,
            "subject_template": "{author}周报-{date}",
            "body": DEFAULT_BODY,
        },
    }

    if not ask_bool("\nConfigure email sending and mailbox review now", False):
        print("\nEmail stages will stay disabled. The skill will generate DOCX files and skip sample/final sending.")
        return config

    sender_email = ask("Sender email address")
    personal_email = ask("Personal/review email address", sender_email)
    formal_recipients = ask_list("Formal recipient email(s), comma-separated")
    cc_emails = ask_list("CC email(s), comma-separated")

    config["user_info"].update(
        {
            "email": sender_email,
            "personal_email": personal_email,
            "formal_recipients": formal_recipients,
            "cc_emails": cc_emails,
        }
    )
    config["email"].update(
        {
            "enabled": True,
            "sample_review_enabled": True,
            "formal_send_enabled": ask_bool("Allow formal sending after all gates pass", False),
            "subject_template": ask("Email subject template", "{author}周报-{date}"),
            "body": ask("Email body; use \\n for line breaks", DEFAULT_BODY.replace("\n", "\\n")).replace("\\n", "\n"),
            "smtp": {
                "name": author,
                "email": sender_email,
                "smtp_server": ask("SMTP server", "smtp.example.com"),
                "smtp_port": int(ask("SMTP port", "465")),
                "smtp_ssl": ask_bool("Use SMTP SSL", True),
                "auth_code_env": ask("SMTP password/app-password environment variable", "WEEKLY_REPORT_SMTP_AUTH_CODE"),
            },
        }
    )

    if ask_bool("Configure IMAP inbox review for delivered sample emails", False):
        config["email"]["imap"] = {
            "enabled": True,
            "imap_server": ask("IMAP server", "imap.example.com"),
            "imap_port": int(ask("IMAP port", "993")),
            "imap_ssl": ask_bool("Use IMAP SSL", True),
            "username": ask("IMAP username", personal_email),
            "password_env": ask("IMAP password/app-password environment variable", "WEEKLY_REPORT_IMAP_PASSWORD"),
            "mailbox": ask("IMAP mailbox", "INBOX"),
        }
    else:
        config["email"]["imap"] = {"enabled": False}

    return config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="weekly-report-config.json", help="Config file to create")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite an existing config file")
    args = parser.parse_args()

    output = Path(args.output).expanduser()
    if output.exists() and not args.overwrite:
        raise SystemExit(f"Config already exists: {output}. Use --overwrite to replace it.")

    config = build_config()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nConfig written: {output}")
    print("Keep this file private if it contains email addresses or provider settings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
