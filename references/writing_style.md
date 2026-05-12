# Weekly Report Writing Style

Use this reference only when rewriting the user's raw weekly-report notes.

## Goals

Rewrite fragmented notes into clear weekly-report prose while preserving facts.
The output should be formal enough for workplace, school, lab, or project
reporting, but it should not sound inflated.

## Core Rules

1. Start each major section with the time scope when natural, such as "本周...".
2. Merge short fragments into coherent paragraphs.
3. Add neutral connectors when useful, such as "同时", "但是存在问题：",
   "实验过程：", "目前进展为：", or "下一步计划为：".
4. Preserve technical content exactly: parameters, equipment names, titles,
   dates, sample IDs, software versions, and measured data.
5. Do not invent work, results, causes, conclusions, meetings, approvals, or
   future plans.
6. Do not end a paragraph with a dangling comma or incomplete sentence.
7. Use the author from `weekly-report-control.md`; never use a bundled default
   personal name.

## Heading Merge Rule

Raw note labels ending with a colon, such as `设备确认：` or `存在问题：`, do not
need to become independent headings. Merge them into the following paragraph
when that improves readability.

## Example

Raw:

```text
一、本周工作总结
电源设备确认与调整：
情况核实：在实验室群内询问了关于可编程电源的维护负责情况，确认该电源已损坏较长时间且目前无人负责维修。
应对措施：由于实验不能等，目前暂改用普通的直流电源。
存在问题：该直流电源仅支持恒流或恒压模式，无法满足实验所需的"恒功率"需求。
```

Rewritten:

```text
一、本周工作总结

本周对实验室电源设备进行确认与调整，在实验室内询问了关于可编程电源的维护负责情况，确认该电源已损坏较长时间且目前无人负责维修。由于实验不能等，目前暂改用普通的直流电源。但是存在问题：该直流电源仅支持恒流或恒压模式，无法满足实验所需的"恒功率"需求。
```

## Self Check

After rewriting:

1. Every major heading has at least one coherent paragraph.
2. Technical facts are traceable to the raw source.
3. No unsupported results, promises, reasons, or evaluations were added.
4. Signature uses the control-contract author.
5. The rewritten content is saved to the txt file used for DOCX formatting.
