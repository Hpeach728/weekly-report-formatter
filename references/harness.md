# Weekly Report Harness

Use this reference when running the weekly-report skill. The harness controls
document production and any optional email sending.

## Meaning

For this skill, harness means:

1. **Goal contract**: who the report is from, what week it covers, which format
   preset is used, and whether email is disabled or enabled.
2. **Plan gate**: before execution, the plan must be reviewed and score at
   least 9/10.
3. **Control files**: `weekly-report-control.md` and, when email is enabled,
   `email-manifest.json`.
4. **Evidence preservation**: original source, rewritten text, generated DOCX,
   config source, sample evidence, and confirmation text.
5. **Send gates**: sample-only gate, optional delivered-mailbox inspection,
   explicit confirmation gate, and final 10/10 preflight.
6. **Independent checking**: reviewer/subagent whenever available; disclosed
   self-check fallback only when independent review is unavailable.

## Mandatory Score Gate 1: Plan Review, 10 Points

Run this after writing the plan and before rewriting/formatting. Passing
requires **9/10+** and no critical failure.

| Area | Points | Checks |
|---|---:|---|
| Goal and scope | 2 | Report date/week, source, and requested deliverable are clear. |
| Identity and privacy | 2 | Author and any email identities come from user/config, not bundled defaults. |
| Format choice | 2 | Selected preset is named and suitable, or uncertainty is marked for user choice. |
| Email mode | 2 | Email is clearly disabled, sample-only, or sample+formal; missing email fields are not guessed. |
| Safety gates | 2 | Control file, validation commands, reviewer/subagent plan, and confirmation requirement are listed. |

Critical plan failures:

- Uses a bundled personal name or email as a default.
- Plans to send an email without a private config and explicit send mode.
- Omits the final explicit-confirmation requirement.
- Omits attachment evidence for an email-enabled run.
- Omits reviewer/subagent or disclosed fallback.

## Control Packet Checklist

Before sample email or final send, ensure `weekly-report-control.md` records:

- author and report date/week
- selected format preset
- source/rewrite/DOCX paths
- email mode
- sender, review recipient, formal recipients, and CC when email is enabled
- subject and body when email is enabled
- attachment path(s)
- score results
- unresolved uncertainties

## Sample Preflight Scorecard, 100 Points

Score before sending the sample. Passing requires **90/100+** and no critical
failure.

| Area | Points | Checks |
|---|---:|---|
| Manifest validity | 25 | JSON parses; required fields exist; validation script passes. |
| Sample isolation | 25 | `to` is only personal/review email; `cc` is empty. |
| Attachments | 20 | Every `.docx` exists; filenames match manifest; paths are recorded. |
| Content | 15 | Subject/body match the intended formal email; no secrets included. |
| Traceability | 15 | Control file, config source, preset, and sample hashes are recorded. |

Critical sample failures:

- Sample is addressed to formal recipients.
- CC is not empty.
- Attachment missing.
- Body or subject missing.
- Validation script fails.
- Any secret appears in the manifest or prompt.

## Optional Delivered-Mailbox Check

When IMAP review is configured, check the delivered sample after sending:

- subject matches manifest
- sender matches manifest
- review recipient is correct
- no unexpected CC appears
- attachment filenames match manifest

This check is evidence for what the leader/formal recipient would see, because
the sample should use the same subject, body, and attachments as the formal
message.

## Mandatory Score Gate 2: Final Send Review, 10 Points

Run this after user confirmation and before formal sending. Passing requires
**10/10** and no critical failure.

| Area | Points | Checks |
|---|---:|---|
| Confirmation | 2 | User gave a direct, latest formal-send instruction and it is recorded. |
| Recipients | 2 | `to` exactly matches formal recipients; `cc` exactly matches expected CC. |
| Sender | 1 | Sender name/email match private config and manifest. |
| Subject/body | 2 | Match reviewed sample/contract; no accidental sample marker unless approved. |
| Attachments | 2 | Same reviewed DOCX hash(es), or replacements were explicitly approved. |
| Validation evidence | 1 | Manifest validation and dry run passed; reviewer/subagent evidence is recorded. |

Critical final failures:

- No explicit formal-send confirmation.
- Recipient/CC mismatch.
- Sender mismatch.
- Missing or changed attachment without approval.
- Subject/body differs from reviewed sample without approval.
- Validation script fails.
- Reviewer/subagent score is below 10/10.
- Any secret appears in manifest, prompt, or final response.

## Mandatory Handoff Report

After sample or formal send, report:

- phase: sample or final
- sender name/email
- to and CC
- subject
- attachment path(s)
- manifest validation result
- reviewer type and score
- skipped checks and why

Never report SMTP/IMAP credentials or hidden secrets.
