# Subagent / Reviewer Protocol

Use this reference when an independent reviewer or subagent is available. The
reviewer is a control surface, not a co-sender.

## Rules

- Do not send email.
- Do not edit files.
- Do not infer missing addresses, names, or recipients.
- Score from evidence in the control file, manifest, config, source, and
  generated paths.
- Treat missing evidence as a failure, not as permission to guess.

## Prompt Template: Plan Gate

```text
You are a plan reviewer for a weekly-report formatting/email harness.
Do not send email. Do not edit files.

Read:
- <weekly-report-control.md>
- references/harness.md plan scorecard

Task:
1. Check whether the plan identifies the report source, author, date/week,
   selected format preset, email mode, validation steps, and confirmation gates.
2. Check that no bundled personal name/email is used as a default.
3. Check that missing email fields are marked for user confirmation.
4. Return pass/fail, score out of 10, critical failures, and exact evidence.

Passing threshold: 9/10 with no critical failures.
```

## Prompt Template: Research

```text
You are a research-only checker for a weekly-report workflow.
Do not send email. Do not edit files.

Inputs:
- Control file: <path>
- Email manifest, if present: <path>
- Config files to inspect: <paths>
- Source/rewrite/docx paths: <paths>

Task:
1. Extract author, report date/week, selected preset, sender, review recipient,
   formal recipients, cc, subject, body, and attachment paths from the files.
2. Compare fields across control file, manifest, and config.
3. Report mismatches, missing fields, and evidence lines/paths.
4. If an email address is missing or ambiguous, say "requires user confirmation".
```

## Prompt Template: Sample Preflight

```text
You are a preflight reviewer for a weekly-report SAMPLE email.
Do not send email. Do not edit files.

Read:
- <weekly-report-control.md>
- <email-manifest.json>
- references/harness.md sample scorecard
- references/emails.md sample contract

Return:
- Pass/fail
- Score out of 100
- Critical failures, if any
- Evidence for sender, to, cc, subject, body, attachments, hashes, and preset
- Required repairs before sample send
```

## Prompt Template: Final Preflight

```text
You are a preflight reviewer for a weekly-report FORMAL email.
Do not send email. Do not edit files.

Read:
- <weekly-report-control.md>
- <email-manifest.json>
- references/harness.md final 10-point scorecard
- references/emails.md formal contract
- the user's exact confirmation text

Task:
1. Verify the final send facts against the reviewed sample and latest user
   confirmation.
2. Confirm recipients, cc, sender, subject, body, and attachment hashes.
3. Check that validation and dry run passed.
4. Return pass/fail, score out of 10, critical failures, evidence, and repairs.

Passing threshold: 10/10 with no critical failures.
```

## Critical Failure Rules

- Missing fields fail.
- Mismatched email addresses are critical until the user explicitly confirms the
  change.
- Vague confirmation fails.
- Missing attachment is critical.
- Changed attachment hash without user approval is critical.
- Leaked SMTP/IMAP password, token, or app password is critical.
- A final score below 10/10 blocks formal sending.

## Fallback

Independent reviewer/subagent capability is available when the active
environment exposes a reviewer/subagent tool and invoking it will not send
email, mutate production data, require new credentials, or violate user
privacy.

If no independent reviewer/subagent is available:

- The main agent may use the same scorecards as a disclosed self-check for
  planning, rewriting, formatting, and sample preparation.
- For real formal sending, disclose the fallback and ask the user for explicit
  permission before proceeding.
- The final-send threshold remains 10/10 with no critical failures.
