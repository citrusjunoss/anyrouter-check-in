#!/usr/bin/env python3
"""从 CHANGELOG.md 同步最新一条更新到 README.md 锚点区块。"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

START_MARKER = '<!-- LATEST_CHANGELOG_START -->'
END_MARKER = '<!-- LATEST_CHANGELOG_END -->'

_LINKED_VERSION_HEADING_RE = re.compile(
	r'^##\s+\[(v?\d+\.\d+\.\d+[^\]]*)\]\([^)]+\)\s*\((\d{4}-\d{2}-\d{2})\)(?:\s*-\s*(.+))?$'
)
_PLAIN_VERSION_HEADING_RE = re.compile(
	r'^##\s+\[?(v?\d+\.\d+\.\d+[^\]\s]*)\]?\s*(?:\((\d{4}-\d{2}-\d{2})\)|-\s*(\d{4}-\d{2}-\d{2}))(?:\s*-\s*(.+))?$'
)
_DATE_ONLY_HEADING_RE = re.compile(r'^##\s+\[?(\d{4}-\d{2}-\d{2})\]?(?:\s*-\s*(.+))?$')
_UNRELEASED_RE = re.compile(r'^##\s+\[?unreleased\]?$', re.I)
_TRAILING_COMMIT_LINK_RE = re.compile(r'\s*\(\[[0-9a-f]{7,40}\]\([^)]+\)\)\s*$')
_MARKDOWN_LINK_RE = re.compile(r'\[([^\]]+)\]\([^)]+\)')


@dataclass(frozen=True)
class ChangelogEntry:
	version: str | None
	date: str
	title: str


def _normalize_version(raw: str | None) -> str | None:
	if not raw:
		return None
	cleaned = raw.strip()
	if not cleaned:
		return None
	return cleaned if cleaned.startswith('v') else f'v{cleaned}'


def _clean_summary_text(text: str) -> str:
	cleaned = text.strip()
	cleaned = _TRAILING_COMMIT_LINK_RE.sub('', cleaned)
	cleaned = _MARKDOWN_LINK_RE.sub(r'\1', cleaned)
	cleaned = cleaned.replace('**', '')
	cleaned = re.sub(r'\s+', ' ', cleaned).strip()
	return cleaned.rstrip('。. ')


def _parse_heading(line: str) -> tuple[str | None, str, str] | None:
	stripped = line.strip()
	if _UNRELEASED_RE.match(stripped):
		return None

	match = _LINKED_VERSION_HEADING_RE.match(stripped)
	if match:
		return _normalize_version(match.group(1)), match.group(2), (match.group(3) or '').strip()

	match = _PLAIN_VERSION_HEADING_RE.match(stripped)
	if match:
		date = match.group(2) or match.group(3)
		return _normalize_version(match.group(1)), date, (match.group(4) or '').strip()

	match = _DATE_ONLY_HEADING_RE.match(stripped)
	if match:
		return None, match.group(1), (match.group(2) or '').strip()

	return None


def parse_latest_changelog_entry(changelog_text: str) -> ChangelogEntry:
	"""解析 CHANGELOG.md 中最新一条非 Unreleased 记录。"""
	lines = changelog_text.splitlines()
	for index, line in enumerate(lines):
		if not line.startswith('## '):
			continue
		parsed = _parse_heading(line)
		if parsed is None:
			continue

		version, date, heading_title = parsed
		title = _clean_summary_text(heading_title)
		if not title:
			for subline in lines[index + 1 :]:
				if subline.startswith('## '):
					break
				bullet_match = re.match(r'^\s*[-*]\s+(.+)$', subline)
				if bullet_match:
					title = _clean_summary_text(bullet_match.group(1))
					if title:
						break
		if not title:
			title = '版本更新'
		return ChangelogEntry(version=version, date=date, title=title)

	raise ValueError('No valid release entry found in CHANGELOG.md')


def format_latest_changelog_block(entry: ChangelogEntry) -> str:
	"""生成写入 README 锚点区间的最新更新内容。"""
	meta = f'{entry.version} · {entry.date}' if entry.version else entry.date
	return f'{START_MARKER}\n> 最近更新（{meta}）：**{entry.title}** — 查看完整记录 [CHANGELOG.md](CHANGELOG.md)\n{END_MARKER}'


def sync_readme_text(readme_text: str, entry: ChangelogEntry) -> str:
	"""将最新更新块替换进 README 文本中的标记区间。"""
	pattern = re.compile(
		rf'{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}',
		re.DOTALL,
	)
	replacement = format_latest_changelog_block(entry)
	updated, count = pattern.subn(lambda _: replacement, readme_text, count=1)
	if count == 0:
		raise ValueError(f'README.md is missing markers {START_MARKER} ... {END_MARKER}')
	return updated


def sync_readme_file(changelog_path: Path, readme_path: Path, *, check: bool = False) -> bool:
	"""同步 CHANGELOG.md 最新条目到 README.md；返回内容是否发生变化。"""
	changelog_text = changelog_path.read_text(encoding='utf-8')
	readme_text = readme_path.read_text(encoding='utf-8')
	entry = parse_latest_changelog_entry(changelog_text)
	updated_readme = sync_readme_text(readme_text, entry)

	changed = updated_readme != readme_text
	if changed and not check:
		readme_path.write_text(updated_readme, encoding='utf-8')
	return changed


def main(argv: list[str] | None = None) -> int:
	parser = argparse.ArgumentParser(description='Sync latest CHANGELOG.md entry into README.md')
	parser.add_argument('--changelog', type=Path, default=Path('CHANGELOG.md'))
	parser.add_argument('--readme', type=Path, default=Path('README.md'))
	parser.add_argument('--check', action='store_true', help='Exit non-zero if README.md is out of date')
	args = parser.parse_args(argv)

	changed = sync_readme_file(args.changelog, args.readme, check=args.check)
	if args.check:
		if changed:
			print('README.md latest changelog block is out of date')
			return 1
		print('README.md latest changelog block is up to date')
		return 0

	if changed:
		print(f'Updated {args.readme} from {args.changelog}')
	else:
		print(f'{args.readme} is already up to date')
	return 0


if __name__ == '__main__':
	sys.exit(main())
