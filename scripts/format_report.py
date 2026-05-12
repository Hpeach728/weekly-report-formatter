#!/usr/bin/env python3
"""Format a weekly report as DOCX with selectable public presets."""
from __future__ import annotations

import argparse
import json
import os
import re
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


PRESETS: dict[str, dict[str, Any]] = {
    "official-gov": {
        "label": "Current official/government-style report",
        "description": "A4, large centered title, SimHei/KaiTi headings, FangSong body, 28.9 pt fixed line spacing.",
        "page_margins_cm": {"top": 3.7, "bottom": 3.5, "left": 2.8, "right": 2.6},
        "title": {"font": "FZXiaoBiaoSongJian-B05S", "size": 22, "bold": True, "align": "center", "space_after": 24},
        "date_title": {"font": "FZXiaoBiaoSongJian-B05S", "size": 22, "bold": True, "align": "center", "space_after": 24},
        "level1": {"font": "SimHei", "size": 14, "bold": True, "line_spacing": 28.9},
        "level2": {"font": "KaiTi_GB2312", "size": 14, "bold": True, "line_spacing": 28.9},
        "body": {"font": "FangSong_GB2312", "size": 14, "line_spacing": 28.9, "first_line_indent_cm": 0.74},
        "signature": {"font": "FangSong_GB2312", "size": 14, "line_spacing": 28.9, "align": "right"},
    },
    "academic-lab": {
        "label": "Academic/lab report",
        "description": "Balanced thesis-lab style: readable title, Song body, moderate 1.5-like spacing.",
        "page_margins_cm": {"top": 2.8, "bottom": 2.6, "left": 2.8, "right": 2.4},
        "title": {"font": "SimHei", "size": 18, "bold": True, "align": "center", "space_after": 18},
        "date_title": {"font": "SimHei", "size": 12, "bold": False, "align": "center", "space_after": 18},
        "level1": {"font": "SimHei", "size": 13, "bold": True, "line_spacing": 24},
        "level2": {"font": "KaiTi_GB2312", "size": 12, "bold": True, "line_spacing": 22},
        "body": {"font": "SimSun", "size": 12, "line_spacing": 22, "first_line_indent_cm": 0.74},
        "signature": {"font": "SimSun", "size": 12, "line_spacing": 22, "align": "right"},
    },
    "business-brief": {
        "label": "Business brief",
        "description": "Compact office style for managers: YaHei headings, tighter spacing, clean margins.",
        "page_margins_cm": {"top": 2.4, "bottom": 2.2, "left": 2.4, "right": 2.4},
        "title": {"font": "Microsoft YaHei", "size": 18, "bold": True, "align": "left", "space_after": 14},
        "date_title": {"font": "Microsoft YaHei", "size": 11, "bold": False, "align": "left", "space_after": 14},
        "level1": {"font": "Microsoft YaHei", "size": 12, "bold": True, "line_spacing": 20},
        "level2": {"font": "Microsoft YaHei", "size": 11, "bold": True, "line_spacing": 18},
        "body": {"font": "Microsoft YaHei", "size": 10.5, "line_spacing": 18, "first_line_indent_cm": 0.0},
        "signature": {"font": "Microsoft YaHei", "size": 10.5, "line_spacing": 18, "align": "right"},
    },
    "project-progress": {
        "label": "Project progress",
        "description": "Suitable for engineering/project weekly updates: strong section hierarchy, medium density.",
        "page_margins_cm": {"top": 2.5, "bottom": 2.5, "left": 2.5, "right": 2.5},
        "title": {"font": "SimHei", "size": 20, "bold": True, "align": "center", "space_after": 16},
        "date_title": {"font": "DengXian", "size": 11, "bold": False, "align": "center", "space_after": 16},
        "level1": {"font": "SimHei", "size": 13, "bold": True, "line_spacing": 22},
        "level2": {"font": "DengXian", "size": 12, "bold": True, "line_spacing": 20},
        "body": {"font": "DengXian", "size": 11, "line_spacing": 20, "first_line_indent_cm": 0.0},
        "signature": {"font": "DengXian", "size": 11, "line_spacing": 20, "align": "right"},
    },
    "minimal-clean": {
        "label": "Minimal clean",
        "description": "Low-decoration, portable Word style for broad audiences and mixed Chinese/English text.",
        "page_margins_cm": {"top": 2.2, "bottom": 2.2, "left": 2.2, "right": 2.2},
        "title": {"font": "SimHei", "size": 16, "bold": True, "align": "left", "space_after": 12},
        "date_title": {"font": "SimSun", "size": 10.5, "bold": False, "align": "left", "space_after": 12},
        "level1": {"font": "SimHei", "size": 12, "bold": True, "line_spacing": 19},
        "level2": {"font": "SimSun", "size": 11, "bold": True, "line_spacing": 18},
        "body": {"font": "SimSun", "size": 10.5, "line_spacing": 18, "first_line_indent_cm": 0.0},
        "signature": {"font": "SimSun", "size": 10.5, "line_spacing": 18, "align": "right"},
    },
}

DEFAULT_CONFIG: dict[str, Any] = {
    "user_info": {
        "name": "Your Name",
        "email": "",
        "personal_email": "",
        "formal_recipients": [],
        "cc_emails": [],
    },
    "paths": {
        "weekly_reports_dir": "./weekly_reports",
        "submitted_dir": "./weekly_reports/submitted",
        "templates_dir": "./templates",
    },
    "preferences": {
        "format_preset": "official-gov",
        "auto_add_signature": True,
    },
    "email": {
        "enabled": False,
        "sample_review_enabled": False,
        "formal_send_enabled": False,
    },
}


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def default_config_candidates() -> list[Path]:
    candidates: list[Path] = []
    env_path = os.environ.get("WEEKLY_REPORT_CONFIG")
    if env_path:
        candidates.append(Path(env_path))
    candidates.append(Path.cwd() / "weekly-report-config.json")
    candidates.append(Path.home() / ".weekly-report-formatter" / "config.json")
    return candidates


def load_config(config_path: str | None = None) -> tuple[dict[str, Any], Path | None]:
    if config_path:
        path = Path(config_path).expanduser()
        if not path.exists():
            raise FileNotFoundError(f"Config file does not exist: {path}")
        return deep_merge(DEFAULT_CONFIG, json.loads(path.read_text(encoding="utf-8-sig"))), path

    for path in default_config_candidates():
        if path.exists():
            return deep_merge(DEFAULT_CONFIG, json.loads(path.read_text(encoding="utf-8-sig"))), path
    return deepcopy(DEFAULT_CONFIG), None


def resolve_path(path_value: str, config_path: Path | None) -> Path:
    path = Path(path_value).expanduser()
    if path.is_absolute():
        return path
    base = config_path.parent if config_path else Path.cwd()
    return (base / path).resolve()


def set_font(run, font_name: str, font_size: float, bold: bool = False) -> None:
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font_name)


def alignment(value: str):
    return {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
    }.get(value, WD_ALIGN_PARAGRAPH.LEFT)


def apply_paragraph_style(paragraph, spec: dict[str, Any], *, indent: bool = False) -> None:
    paragraph.alignment = alignment(spec.get("align", "left"))
    paragraph.paragraph_format.space_before = Pt(spec.get("space_before", 0))
    paragraph.paragraph_format.space_after = Pt(spec.get("space_after", 0))
    if "line_spacing" in spec:
        paragraph.paragraph_format.line_spacing = Pt(spec["line_spacing"])
    if indent:
        paragraph.paragraph_format.first_line_indent = Cm(spec.get("first_line_indent_cm", 0))


def add_styled_paragraph(doc: Document, text: str, spec: dict[str, Any], *, indent: bool = False):
    paragraph = doc.add_paragraph()
    apply_paragraph_style(paragraph, spec, indent=indent)
    run = paragraph.add_run(text)
    set_font(run, spec["font"], spec["size"], spec.get("bold", False))
    return paragraph


def get_last_sunday() -> datetime:
    today = datetime.now()
    days_since_sunday = (today.weekday() + 1) % 7
    return today - timedelta(days=days_since_sunday)


def format_date_filename(date: datetime) -> str:
    return date.strftime("%Y.%m.%d")


def is_level1(line: str) -> bool:
    return bool(re.match(r"^([一二三四五六七八九十]+、|\d+[、.]\s*)", line))


def is_level2(line: str) -> bool:
    return bool(re.match(r"^(（[一二三四五六七八九十]+）|\([一二三四五六七八九十0-9]+\)|\d+\.\d+)", line))


def split_title(lines: list[str]) -> tuple[list[tuple[str, str]], list[str]]:
    if not lines:
        return [("title", "周报")], []

    first_line = lines[0].strip()
    title_match = re.match(r"^(周报|Weekly Report)\s*[（(]([\d./\-—~ 至]+)[）)]$", first_line, flags=re.IGNORECASE)
    if title_match:
        return [("title", title_match.group(1)), ("date_title", f"（{title_match.group(2)}）")], lines[1:]
    if first_line in ("周报", "Weekly Report"):
        return [("title", first_line)], lines[1:]
    return [("title", "周报")], lines


def format_report(
    content: str,
    author: str | None = None,
    custom_filename: str | None = None,
    *,
    config: dict[str, Any] | None = None,
    config_path: Path | None = None,
    output_dir: str | None = None,
    preset_name: str | None = None,
) -> str:
    config = deep_merge(DEFAULT_CONFIG, config or {})
    author = author or config["user_info"].get("name") or "Your Name"
    preset_name = preset_name or config["preferences"].get("format_preset", "official-gov")
    if preset_name not in PRESETS:
        raise ValueError(f"Unknown preset {preset_name!r}. Use --list-presets to see options.")
    preset = PRESETS[preset_name]

    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    margins = preset["page_margins_cm"]
    section.top_margin = Cm(margins["top"])
    section.bottom_margin = Cm(margins["bottom"])
    section.left_margin = Cm(margins["left"])
    section.right_margin = Cm(margins["right"])

    body_spec = preset["body"]
    style = doc.styles["Normal"]
    style.font.name = body_spec["font"]
    style._element.rPr.rFonts.set(qn("w:eastAsia"), body_spec["font"])
    style.font.size = Pt(body_spec["size"])

    lines = content.strip().splitlines()
    title_parts, body_lines = split_title(lines)
    for part_name, text in title_parts:
        add_styled_paragraph(doc, text, preset[part_name])

    for raw_line in body_lines:
        line = raw_line.strip()
        if not line:
            paragraph = doc.add_paragraph()
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(0)
            continue
        if is_level2(line):
            add_styled_paragraph(doc, line, preset["level2"])
        elif is_level1(line):
            add_styled_paragraph(doc, line, preset["level1"])
        else:
            add_styled_paragraph(doc, line, body_spec, indent=True)

    if config["preferences"].get("auto_add_signature", True):
        last_non_empty_line = next((line.strip() for line in reversed(lines) if line.strip()), "")
        if last_non_empty_line != author:
            doc.add_paragraph()
            doc.add_paragraph()
            add_styled_paragraph(doc, author, preset["signature"])

    if custom_filename:
        filename = custom_filename if custom_filename.lower().endswith(".docx") else custom_filename + ".docx"
    else:
        filename = f"{author}周报-{format_date_filename(get_last_sunday())}.docx"

    output_root = resolve_path(output_dir or config["paths"]["weekly_reports_dir"], config_path)
    output_root.mkdir(parents=True, exist_ok=True)
    filepath = output_root / filename
    doc.save(filepath)
    return str(filepath)


def print_presets() -> None:
    for name, preset in PRESETS.items():
        print(f"{name}: {preset['label']} - {preset['description']}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("content_file", nargs="?", help="UTF-8 text file containing the weekly report")
    parser.add_argument("author", nargs="?", help="Author name to use in the signature and default filename")
    parser.add_argument("--config", help="Private config path. Defaults to WEEKLY_REPORT_CONFIG, ./weekly-report-config.json, or ~/.weekly-report-formatter/config.json")
    parser.add_argument("--preset", choices=sorted(PRESETS), help="Formatting preset to use")
    parser.add_argument("--output-dir", help="Output directory for generated DOCX")
    parser.add_argument("--filename", help="Output DOCX filename")
    parser.add_argument("--list-presets", action="store_true", help="Print built-in formatting presets and exit")
    args = parser.parse_args()

    if args.list_presets:
        print_presets()
        return 0
    if not args.content_file:
        parser.error("content_file is required unless --list-presets is used")

    config, config_path = load_config(args.config)
    content = Path(args.content_file).read_text(encoding="utf-8-sig")
    filepath = format_report(
        content,
        args.author,
        args.filename,
        config=config,
        config_path=config_path,
        output_dir=args.output_dir,
        preset_name=args.preset,
    )
    print(f"Document generated: {filepath}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
