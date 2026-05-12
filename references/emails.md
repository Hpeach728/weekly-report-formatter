# Email Control and `email-manifest.json`

Use this reference when preparing sample or formal weekly-report email. The
manifest is the single source of truth for send facts. Do not send from memory
or partial config reads.

## Configuration

Create a private config with:

```bash
python scripts/init_config.py --output weekly-report-config.json
```

Config lookup order:

1. Explicit `--config <path>`.
2. Environment variable `WEEKLY_REPORT_CONFIG`.
3. `./weekly-report-config.json`.
4. `~/.weekly-report-formatter/config.json`.

If `email.enabled` is `false`, skip sample and formal sending. Generate the
DOCX only.

Required sender fields when sending:

- `email.smtp.name`
- `email.smtp.email`
- `email.smtp.smtp_server`
- `email.smtp.smtp_port`
- `email.smtp.smtp_ssl`
- `email.smtp.auth_code_env` or another private password source

Optional IMAP review fields:

- `email.imap.enabled`
- `email.imap.imap_server`
- `email.imap.imap_port`
- `email.imap.imap_ssl`
- `email.imap.username`
- `email.imap.password_env`
- `email.imap.mailbox`

Never expose SMTP/IMAP passwords, app passwords, tokens, or authorization codes
in user-facing messages, manifests, committed files, or reviewer prompts.

## Example Private Config Shape

```json
{
  "user_info": {
    "name": "Your Name",
    "email": "sender@example.com",
    "personal_email": "review@example.com",
    "formal_recipients": ["leader@example.com"],
    "cc_emails": []
  },
  "paths": {
    "weekly_reports_dir": "./weekly_reports",
    "submitted_dir": "./weekly_reports/submitted",
    "templates_dir": "./templates"
  },
  "preferences": {
    "format_preset": "official-gov",
    "auto_add_signature": true
  },
  "email": {
    "enabled": true,
    "sample_review_enabled": true,
    "formal_send_enabled": false,
    "subject_template": "{author}周报-{date}",
    "body": "您好：\n\n附件为本周工作周报，请查阅。",
    "smtp": {
      "name": "Your Name",
      "email": "sender@example.com",
      "smtp_server": "smtp.example.com",
      "smtp_port": 465,
      "smtp_ssl": true,
      "auth_code_env": "WEEKLY_REPORT_SMTP_AUTH_CODE"
    },
    "imap": {
      "enabled": false
    }
  }
}
```

## Manifest Schema

Create `email-manifest.json` before sending any sample or formal email.

```json
{
  "phase": "sample",
  "control_file": "./weekly_reports/weekly-report-control.md",
  "sender": {
    "name": "Your Name",
    "email": "sender@example.com"
  },
  "to": ["review@example.com"],
  "cc": [],
  "subject": "Your Name周报-2026.05.10",
  "body": "您好：\n\n附件为本周工作周报，请查阅。",
  "attachments": [
    {
      "path": "./weekly_reports/Your Name周报-2026.05.10.docx",
      "filename": "Your Name周报-2026.05.10.docx"
    }
  ],
  "report": {
    "author": "Your Name",
    "date": "2026.05.10"
  },
  "confirmation": {
    "required": true,
    "received": false,
    "text": ""
  },
  "source": {
    "config_file": "./weekly-report-config.json",
    "personal_email": "review@example.com",
    "formal_recipients": ["leader@example.com"],
    "expected_cc": [],
    "sample_sent": false,
    "sample_subject": "",
    "sample_body_sha256": "",
    "sample_attachment_sha256_list": []
  }
}
```

Legacy `source.mentor_email` is still accepted by the validator, but new
manifests should use `source.formal_recipients`.

For formal sending, change:

- `phase` to `final`
- `to` to exactly the formal recipient list
- `cc` to exactly the configured/user-confirmed CC list
- `confirmation.received` to `true`
- `confirmation.text` to the user's exact send instruction
- `source.sample_sent` to `true`
- `source.sample_subject`, `source.sample_body_sha256`, and
  `source.sample_attachment_sha256_list` to the exact reviewed sample values

## Sample Email Contract

Sample phase is for user review only:

- To: user's personal/review email only.
- CC: empty.
- Subject: exactly the same subject intended for formal email unless the user
  explicitly requests a sample marker.
- Body: exactly the same body intended for formal email.
- Attachments: generated/provided `.docx` files. For multiple weekly reports,
  include all files in `attachments[]`.

If the sample recipient is not the user's personal/review email, stop.

## Optional IMAP Review

When configured, inspect the delivered sample:

```bash
python scripts/check_review_mailbox.py email-manifest.json --config weekly-report-config.json
```

This checks recent mailbox messages and reports subject, from, to, cc, and
attachment filenames. It does not send email.

## Formal Email Contract

Formal phase is irreversible:

- To: exact `source.formal_recipients`.
- CC: exact `source.expected_cc`.
- Subject/body: exact reviewed sample/contract unless the user approved a
  change.
- Attachments: exact `.docx` files reviewed in the sample stage unless the user
  asked for replacements.

Any difference from the sample must be shown to the user and confirmed before
sending.

## Validation Commands

Before sample:

```bash
python scripts/validate_email_manifest.py email-manifest.json --phase sample
python scripts/send_manifest_email.py email-manifest.json --phase sample --dry-run
```

Before final:

```bash
python scripts/validate_email_manifest.py email-manifest.json --phase final
python scripts/send_manifest_email.py email-manifest.json --phase final --dry-run
```

Use `--allow-missing-attachment` only while drafting a manifest before the DOCX
exists. Never use it before an actual send.

For final sending, the validator requires:

- `control_file` exists.
- `source.config_file` exists.
- `source.personal_email`, `source.formal_recipients`, and
  `source.expected_cc` are present and valid; `expected_cc` may be empty.
- `source.sample_sent` is `true`.
- `confirmation.required` is `true`.
- sample subject, body, and attachment hashes match final subject, body, and
  attachments.
- final confirmation text is a direct standalone instruction such as
  `确认发送`. Negated phrases such as `不要确认发送` fail.
- final `to` exactly matches `source.formal_recipients`.
- final `cc` exactly matches `source.expected_cc`.

## Critical Failures

These block sending:

- Missing or invalid sender email.
- Sample `to` is not exactly the review email.
- Sample has any CC.
- Formal confirmation is missing or vague.
- Formal `to`/`cc` differs from the contract without explicit user approval.
- Subject is empty or uses the wrong report date.
- Body is empty or not the approved body.
- Attachment is missing, not `.docx`, or path does not exist.
- Any SMTP/IMAP secret appears in a user-facing message, manifest, or reviewer
  prompt.
