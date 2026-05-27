#!/usr/bin/env python3
"""审计 Obsidian 学习 Wiki 的卡片质量和链接健康度。"""

from __future__ import annotations

import argparse
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


WIKILINK_RE = re.compile(r"!?\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


@dataclass
class CardIssue:
    path: Path
    message: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="审计 Obsidian 学习 Wiki 卡片，检查薄卡、来源可追溯性和断开的双链。",
        add_help=False,
    )
    parser._positionals.title = "位置参数"
    parser._optionals.title = "可选参数"
    parser.add_argument("-h", "--help", action="help", help="显示帮助信息并退出。")
    parser.add_argument("--vault", required=True, help="Obsidian vault 根目录的绝对路径。")
    parser.add_argument(
        "--wiki-dir",
        required=True,
        help="Wiki 文件夹路径。可以是相对 vault 的路径，也可以是绝对路径。",
    )
    parser.add_argument(
        "--min-words",
        type=int,
        default=350,
        help="卡片低于该 token 数时标记为薄卡。默认：350。",
    )
    parser.add_argument(
        "--require-sections",
        default="evidence,source",
        help="必须包含的小节关键词，用英文逗号分隔。默认：evidence,source。",
    )
    return parser.parse_args()


def resolve_wiki_dir(vault: Path, wiki_dir_arg: str) -> Path:
    wiki_dir = Path(wiki_dir_arg).expanduser()
    if not wiki_dir.is_absolute():
        wiki_dir = vault / wiki_dir
    return wiki_dir.resolve()


def markdown_files(root: Path) -> list[Path]:
    ignored = {".obsidian", ".git", ".trash", "node_modules"}
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ignored and not d.startswith(".")]
        for filename in filenames:
            if filename.endswith(".md"):
                files.append(Path(dirpath) / filename)
    return sorted(files)


def build_note_index(vault: Path) -> dict[str, list[Path]]:
    index: dict[str, list[Path]] = {}
    for path in markdown_files(vault):
        stem = path.stem
        index.setdefault(stem, []).append(path)
        try:
            relative_no_suffix = str(path.relative_to(vault).with_suffix(""))
            index.setdefault(relative_no_suffix, []).append(path)
        except ValueError:
            pass
    return index


def build_file_index(vault: Path) -> dict[str, list[Path]]:
    ignored = {".obsidian", ".git", ".trash", "node_modules"}
    index: dict[str, list[Path]] = {}
    for dirpath, dirnames, filenames in os.walk(vault):
        dirnames[:] = [d for d in dirnames if d not in ignored and not d.startswith(".")]
        for filename in filenames:
            path = Path(dirpath) / filename
            index.setdefault(filename, []).append(path)
            try:
                index.setdefault(str(path.relative_to(vault)), []).append(path)
            except ValueError:
                pass
    return index


def strip_frontmatter(text: str) -> tuple[str, str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return "", text
    return match.group(1), text[match.end() :]


def token_count(text: str) -> int:
    # 对英文、代码式 token 和中文文本都能给出可用的近似计数。
    latin_tokens = re.findall(r"[A-Za-z0-9_]+(?:[-'][A-Za-z0-9_]+)?", text)
    cjk_chars = re.findall(r"[\u4e00-\u9fff]", text)
    return len(latin_tokens) + len(cjk_chars)


def has_section(text: str, keywords: list[str]) -> bool:
    headings = [line.lower() for line in text.splitlines() if line.startswith("#")]
    return any(any(keyword in heading for keyword in keywords) for heading in headings)


def audit_card(
    path: Path,
    vault: Path,
    note_index: dict[str, list[Path]],
    file_index: dict[str, list[Path]],
    min_words: int,
    required_sections: list[str],
) -> tuple[list[CardIssue], Counter[str]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    frontmatter, body = strip_frontmatter(text)
    issues: list[CardIssue] = []
    stats: Counter[str] = Counter()

    count = token_count(body)
    stats["tokens"] = count
    if count < min_words:
        issues.append(CardIssue(path, f"薄卡：{count} tokens，最低要求 {min_words}"))

    if not frontmatter:
        issues.append(CardIssue(path, "缺少 YAML frontmatter"))
    elif "source_notes" not in frontmatter and "sources" not in frontmatter:
        issues.append(CardIssue(path, "frontmatter 缺少 source_notes 或 sources 字段"))

    section_keyword_map = {
        "evidence": ["evidence", "source", "sources", "evidence sources", "evidence table", "证据", "来源"],
        "source": ["source links", "sources", "references", "来源", "链接"],
        "review": ["self-test", "review", "checklist", "复习", "检查"],
        "mistake": ["mistake", "pitfall", "failure", "误区", "易错"],
        "application": ["apply", "application", "practice", "project", "应用", "实践"],
    }
    for section in required_sections:
        keywords = section_keyword_map.get(section, [section])
        if not has_section(body, keywords):
            issues.append(CardIssue(path, f"缺少必要小节关键词：{section}"))

    links = WIKILINK_RE.findall(text)
    stats["wikilinks"] = len(links)
    for link in links:
        target = link.strip()
        if not target:
            continue
        if target in note_index or target in file_index:
            continue
        # Obsidian 可能解析无扩展名笔记路径、相对附件路径或裸文件名。
        note_candidate = (vault / f"{target}.md").resolve()
        file_candidate = (vault / target).resolve()
        if not note_candidate.exists() and not file_candidate.exists():
            issues.append(CardIssue(path, f"无法解析的双链：[[{target}]]"))

    return issues, stats


def main() -> int:
    args = parse_args()
    vault = Path(args.vault).expanduser().resolve()
    wiki_dir = resolve_wiki_dir(vault, args.wiki_dir)
    required_sections = [item.strip().lower() for item in args.require_sections.split(",") if item.strip()]

    if not vault.exists() or not vault.is_dir():
        print(f"错误：vault 不存在或不是目录：{vault}", file=sys.stderr)
        return 2
    if not wiki_dir.exists() or not wiki_dir.is_dir():
        print(f"错误：wiki 目录不存在或不是目录：{wiki_dir}", file=sys.stderr)
        return 2
    try:
        wiki_dir.relative_to(vault)
    except ValueError:
        print(f"错误：wiki 目录必须位于 vault 内：{wiki_dir}", file=sys.stderr)
        return 2

    cards = markdown_files(wiki_dir)
    note_index = build_note_index(vault)
    file_index = build_file_index(vault)
    all_issues: list[CardIssue] = []
    totals: Counter[str] = Counter()

    for card in cards:
        issues, stats = audit_card(card, vault, note_index, file_index, args.min_words, required_sections)
        all_issues.extend(issues)
        totals.update(stats)

    title_counts = Counter(path.stem.lower().strip() for path in cards)
    duplicate_titles = [title for title, count in title_counts.items() if count > 1]

    print("Obsidian 学习 Wiki 审计")
    print(f"Vault：{vault}")
    print(f"Wiki 目录：{wiki_dir}")
    print(f"卡片数：{len(cards)}")
    print(f"总 token 数：{totals['tokens']}")
    print(f"已检查双链数：{totals['wikilinks']}")
    print(f"问题数：{len(all_issues) + len(duplicate_titles)}")

    if duplicate_titles:
        print("\n疑似重复标题：")
        for title in duplicate_titles:
            print(f"- {title}")

    if all_issues:
        print("\n卡片问题：")
        for issue in all_issues:
            relative = issue.path.relative_to(vault)
            print(f"- {relative}: {issue.message}")

    return 1 if all_issues or duplicate_titles else 0


if __name__ == "__main__":
    raise SystemExit(main())
