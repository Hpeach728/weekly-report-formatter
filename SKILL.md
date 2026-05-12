---
name: weekly-report-formatter
description: >-
  Weekly report rewriting, DOCX formatting, optional sample-email review, and
  controlled formal email sending. Use when the user asks to write, polish,
  format, inspect, preview, or send a weekly report. Must follow a harness
  workflow: first-run private configuration, plan review score 9/10 before
  execution, selectable Word format presets, optional mailbox-based sample
  inspection, explicit user confirmation, deterministic manifest validation,
  and final independent reviewer/subagent score 10/10 before any formal email
  is sent.
---

# Weekly Report Formatter

Encoding note: this skill is UTF-8. On Windows, read Markdown with
`Get-Content -Encoding UTF8`.

This skill is a **harness-controlled workflow**, not a casual writing helper.
It may produce a local DOCX only, or it may continue into sample/final email
sending when the user has configured email. Treat every external email as
irreversible.

## Non-Negotiable Rules

- Never use addresses, names, greetings, or paths guessed from the skill files.
  They must come from the user's message or a private config file.
- Never store SMTP/IMAP passwords, app passwords, tokens, or authorization codes
  in `SKILL.md`, references, manifests, reviewer prompts, committed files, or
  final responses.
- If email is disabled in config, stop after local DOCX generation and report
  that sample/final email stages are disabled.
- Never send a formal email until the user explicitly authorizes it with a
  direct instruction such as `确认发送`, `可以发了`, `发送吧`, or an equivalent
  latest instruction.
- `好的`, `收到`, `看到了`, `没问题`, silence, or approval of the DOCX alone is
  not formal-send authorization.
- Formal send requires final validation plus reviewer/subagent score **10/10**
  with no critical failures.

## First Run

If no private config is available, help the user run the wizard:

```bash
python scripts/init_config.py --output weekly-report-config.json
```

The wizard asks for:

- author/display name
- output directory
- default format preset
- whether to append a signature
- whether to configure email sending
- optional SMTP settings for sample/final sends
- optional IMAP settings for checking the delivered sample as the recipient sees it

When email is not configured, the workflow is document-only: rewrite, format,
validate the generated file exists, and skip all email-send commands.

## Format Presets

The script supports five built-in presets. Read `references/format_presets.md`
when the user wants to choose or compare styles.

```bash
python scripts/format_report.py --list-presets
```

Default preset is `official-gov`, which preserves the original uploaded skill's
format: A4, official margins, large centered title, SimHei/KaiTi headings, and
FangSong body with fixed 28.9 pt line spacing.

Use a preset explicitly when needed:

```bash
python scripts/format_report.py weekly-report.txt "Author Name" --preset official-gov --config weekly-report-config.json
```

## Harness Workflow

```text
User weekly report source
  -> Load/create private config
  -> Goal, identity, format, and email contract
  -> Plan gate: reviewer/subagent or fallback score >= 9/10
  -> weekly-report-control.md
  -> Rewrite report from source
  -> Format DOCX with selected preset
  -> Optional sample email manifest and sample preflight
  -> Optional send sample only to user's review mailbox
  -> Optional IMAP mailbox inspection of delivered sample
  -> Wait for explicit user confirmation
  -> Final manifest validation and 10/10 reviewer/subagent review
  -> Send formal email exactly as manifest says
  -> Report evidence and scores
```

## Control Files

Create or update these under the weekly report work directory for every
non-trivial run:

- `weekly-report-control.md`: human-readable contract, plan, stage checklist,
  format preset, scores, and uncertainties.
- `email-manifest.json`: machine-checkable email facts. Create it only when the
  run includes sample or formal email.

`weekly-report-control.md` must contain:

- source summary and report date
- author name exactly as it appears in the DOCX
- selected format preset
- output paths for source, rewritten txt, and generated DOCX
- email mode: disabled, sample-only, or sample+formal
- sender display name/email when email is enabled
- personal/review email when sample review is enabled
- formal recipient list and CC list when formal sending is enabled
- subject, body, attachment paths, and expected filenames when email is enabled
- explicit confirmation requirement
- plan review score and final review score
- known uncertainties requiring user confirmation

## Context Discipline

Load references only when needed:

- Harness gates and scorecards: `references/harness.md`
- Format choices: `references/format_presets.md`
- Email fields and manifest schema: `references/emails.md`
- Rewrite style: `references/writing_style.md`
- Reviewer/subagent prompts: `references/subagent_review.md`
- Formatting script internals: inspect `scripts/format_report.py` only when
  debugging the script or adding a new preset.

## Step 0 - Contract

Before writing or formatting, establish:

1. Report author.
2. Report date or week.
3. Desired format preset, or default from config.
4. Whether email is disabled, sample-only, or sample+formal.
5. If email is enabled: sender, review mailbox, formal recipients, CC, subject,
   body, and attachments.
6. Any phrases or facts that must not be changed.

If a required identity/email field is missing or conflicts between config and
the latest user message, stop and ask the user. Do not infer addresses from
names.

## Step 1 - Plan Gate, 9/10 Required

Before rewriting or formatting, write a short execution plan into
`weekly-report-control.md`, then run an independent reviewer/subagent check when
the environment supports it. The plan may proceed only if it scores **9/10 or
higher** with no critical failure.

If no independent reviewer/subagent is available, apply the same plan rubric as
a disclosed self-check. For email-enabled runs, prefer pausing for user
confirmation when the fallback score is below 10/10.

Read `references/harness.md` and `references/subagent_review.md` for the exact
plan scorecard and prompt.

## Step 2 - Save Source and Rewrite

Save the user's original report as a UTF-8 text file. Rewrite only the report
content:

- merge fragmented notes into coherent weekly-report prose
- preserve technical facts, dates, equipment names, parameters, data, and
  conclusions
- do not invent work, reasons, results, recipients, or attachments
- use the author from the control contract for the signature

Read `references/writing_style.md` only when rewriting is needed.

## Step 3 - Format DOCX

Run:

```bash
python scripts/format_report.py <content_file> [author] --config <private-config> --preset <preset>
```

After generation:

- verify the file exists
- verify the filename and selected preset are recorded in the control file
- if email is disabled, stop here and report document evidence

## Step 4 - Optional Sample Email Gate

Before sending a sample:

1. Build `email-manifest.json` with `phase: "sample"`.
2. Ensure `to` contains only the user's personal/review email.
3. Ensure `cc` is empty.
4. Ensure subject, body, and attachments are exactly the same as the intended
   formal email unless the user explicitly wants a sample marker.
5. Run:

```bash
python scripts/validate_email_manifest.py email-manifest.json --phase sample
python scripts/send_manifest_email.py email-manifest.json --phase sample --dry-run
```

6. Score sample preflight with the harness rubric.
7. Send the sample only if the score passes and email sample review is enabled.

When IMAP review is configured, inspect the delivered sample:

```bash
python scripts/check_review_mailbox.py email-manifest.json --config weekly-report-config.json
```

Use this to confirm the recipient-facing subject, sender, recipients, and
attachment filenames match the manifest.

## Step 5 - Formal Send Gate, 10/10 Required

Formal send starts only after the user's explicit confirmation.

Before sending:

1. Update `email-manifest.json` with `phase: "final"`.
2. Record the user's exact confirmation text.
3. Confirm formal recipients and CC match the latest contract.
4. Confirm sender, subject, body, and attachments match the reviewed sample
   unless the user explicitly approved a change.
5. Run manifest validation and a dry run.
6. Run independent reviewer/subagent preflight when available.
7. Final score must be **10/10** with no critical failures.

If reviewer/subagent tools are unavailable, disclose the fallback and ask for
explicit permission before using self-check for a real formal send.

Actual send command:

```bash
python scripts/send_manifest_email.py email-manifest.json --phase final --config weekly-report-config.json
```

## Final Response After Any Send

Include:

- phase: sample or final
- sender name/email
- to and CC
- subject
- attachment path(s)
- validation command result
- reviewer type: independent reviewer/subagent or disclosed self-check fallback
- score

Never expose hidden config secrets.

## Resources

- `references/harness.md`: workflow gates and scorecards.
- `references/format_presets.md`: the five built-in Word formats.
- `references/emails.md`: email config and manifest schema.
- `references/writing_style.md`: generic rewrite style guide.
- `references/subagent_review.md`: reviewer/subagent prompts and scoring.
- `scripts/init_config.py`: first-run private config wizard.
- `scripts/format_report.py`: Word formatting script.
- `scripts/validate_email_manifest.py`: deterministic manifest validation.
- `scripts/send_manifest_email.py`: SMTP sender.
- `scripts/check_review_mailbox.py`: optional IMAP sample inspection.
