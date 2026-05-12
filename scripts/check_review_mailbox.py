#!/usr/bin/env python3
"""Inspect a delivered sample email through IMAP without sending mail."""
from __future__ import annotations

import argparse
import imaplib
import json
import os
from email import message_from_bytes
from email.header import decode_header
from email.message import Message
from pathlib import Path


def load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def decode_text(value: str | None) -> str:
    if not value:
        return ""
    parts: list[str] = []
    for payload, charset in decode_header(value):
        if isinstance(payload, bytes):
            parts.append(payload.decode(charset or "utf-8", errors="replace"))
        else:
            parts.append(payload)
    return "".join(parts)


def attachment_names(message: Message) -> list[str]:
    names: list[str] = []
    for part in message.walk():
        disposition = (part.get("Content-Disposition") or "").lower()
        if "attachment" not in disposition:
            continue
        names.append(decode_text(part.get_filename()) or "(unnamed)")
    return names


def resolve_password(imap_info: dict) -> str:
    for env_name in (imap_info.get("password_env"), "WEEKLY_REPORT_IMAP_PASSWORD", "IMAP_PASSWORD"):
        if env_name and os.environ.get(env_name):
            return os.environ[env_name]
    for key in ("password", "app_password", "auth_code"):
        value = imap_info.get(key)
        if isinstance(value, str) and value:
            return value
    raise RuntimeError("IMAP password not found. Set password_env in config and export that environment variable.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", help="Sample email-manifest.json to match")
    parser.add_argument("--config", help="Private config path; defaults to manifest source.config_file")
    parser.add_argument("--limit", type=int, default=20, help="Number of recent messages to inspect")
    args = parser.parse_args()

    manifest = load_json(args.manifest)
    config_path = args.config or manifest.get("source", {}).get("config_file")
    if not config_path:
        raise SystemExit("No config path supplied and manifest source.config_file is missing.")
    config = load_json(config_path)
    imap_info = config.get("email", {}).get("imap", {})
    if not imap_info.get("enabled", False):
        raise SystemExit("IMAP review is disabled in config.")

    server = imap_info.get("imap_server")
    port = int(imap_info.get("imap_port", 993))
    username = imap_info.get("username")
    mailbox = imap_info.get("mailbox", "INBOX")
    if not server or not username:
        raise SystemExit("email.imap.imap_server and email.imap.username are required.")
    password = resolve_password(imap_info)

    client_cls = imaplib.IMAP4_SSL if imap_info.get("imap_ssl", True) else imaplib.IMAP4
    with client_cls(server, port) as client:
        client.login(username, password)
        client.select(mailbox)
        typ, data = client.search(None, "ALL")
        if typ != "OK":
            raise SystemExit("IMAP search failed.")
        message_ids = data[0].split()[-args.limit :]
        target_subject = manifest["subject"]
        matches = []
        for message_id in reversed(message_ids):
            typ, fetched = client.fetch(message_id, "(RFC822)")
            if typ != "OK" or not fetched or not fetched[0]:
                continue
            message = message_from_bytes(fetched[0][1])
            subject = decode_text(message.get("Subject"))
            if subject != target_subject:
                continue
            matches.append(
                {
                    "subject": subject,
                    "from": decode_text(message.get("From")),
                    "to": decode_text(message.get("To")),
                    "cc": decode_text(message.get("Cc")),
                    "attachments": attachment_names(message),
                }
            )

    if not matches:
        print(f"NO MATCH: no recent message with subject {target_subject!r}")
        return 1

    latest = matches[0]
    print("PASS: delivered sample found")
    print(f"Subject: {latest['subject']}")
    print(f"From: {latest['from']}")
    print(f"To: {latest['to']}")
    print(f"Cc: {latest['cc'] or '(none)'}")
    print("Attachments: " + (", ".join(latest["attachments"]) if latest["attachments"] else "(none)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
