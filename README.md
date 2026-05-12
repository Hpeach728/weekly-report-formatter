# Weekly Report Formatter Skill

把零散周报内容改写、排版成 Word，并在需要时通过受控 harness 发送样本邮件和正式邮件。

这个项目适合公开使用：仓库内不包含个人姓名、导师邮箱、学校邮箱、SMTP 密码或 IMAP 密码。所有身份、路径、收件人和邮件服务配置都通过本地私有配置文件提供。

## What It Does

- 将周报草稿改写为更连贯的正式周报。
- 生成 `.docx` 文件。
- 内置 5 种 Word 排版 preset。
- 可选发送样本邮件到自己的审阅邮箱。
- 可选通过 IMAP 检查样本邮件在收件箱里看到的主题、收件人和附件。
- 用户明确确认后，才允许准备正式发送。
- 正式发送前必须通过 manifest 校验和 reviewer/subagent 10/10 评分。

## Quick Start

```bash
pip install -r requirements.txt
python scripts/init_config.py --output weekly-report-config.json
python scripts/format_report.py weekly-report.txt "Your Name" --config weekly-report-config.json
```

列出格式：

```bash
python scripts/format_report.py --list-presets
```

## Built-in Formats

| Preset | Use case |
|---|---|
| `official-gov` | 当前原始格式：公文式 A4、方正小标宋标题、黑体/楷体标题、仿宋正文。 |
| `academic-lab` | 实验室、导师、课题组周报，正式但更易读。 |
| `business-brief` | 领导/经理快速浏览，紧凑清爽。 |
| `project-progress` | 工程项目进展、里程碑、阻塞项。 |
| `minimal-clean` | 通用公开版，低装饰，适合中英文混排。 |

## Email Safety

邮件默认关闭。首次运行向导里不配置邮件时，skill 只生成本地 Word 文件，样本邮件和正式发送阶段会被跳过。

如果启用邮件，密码建议放进环境变量：

```bash
$env:WEEKLY_REPORT_SMTP_AUTH_CODE="your-app-password"
$env:WEEKLY_REPORT_IMAP_PASSWORD="your-imap-app-password"
```

正式发送需要：

- 样本邮件先发送到自己的审阅邮箱。
- 用户明确回复类似“确认发送”。
- `email-manifest.json` 校验通过。
- 邮件正文、主题、收件人、抄送和附件全部复核。
- reviewer/subagent 最终评分达到 10/10。

## Harness Gates

项目内置两个关键评分环节：

1. **计划门禁：9/10 才执行**
   在改写/排版前，先写出执行计划并由 reviewer/subagent 或披露的 fallback 自检评分。身份、格式、邮件模式、确认门禁缺失都会扣分或阻断。

2. **正式发送门禁：10/10 才发送**
   用户确认后，再检查正式邮件的收件人、抄送、发件人、主题、正文、附件 hash、manifest 校验和 dry-run 证据。任何关键失败都禁止发送。

详细评分细则见 `references/harness.md` 和 `references/subagent_review.md`。

## Private Files

不要提交这些文件：

- `weekly-report-config.json`
- `.env`
- 生成的 `weekly_reports/`
- 包含真实邮箱、密码、token、导师或领导信息的 manifest/control 文件

`.gitignore` 已默认排除常见私有文件。
