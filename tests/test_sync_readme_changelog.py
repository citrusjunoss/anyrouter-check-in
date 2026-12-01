import pytest

from scripts.sync_readme_changelog import (
	END_MARKER,
	START_MARKER,
	ChangelogEntry,
	format_latest_changelog_block,
	parse_latest_changelog_entry,
	sync_readme_file,
	sync_readme_text,
)


def test_parse_release_please_linked_heading_and_bullet_summary():
	changelog = """# Changelog

## [1.3.0](https://github.com/citrusjunoss/anyrouter-check-in/compare/v1.2.0...v1.3.0) (2026-12-10)

### 新特性

* **auth:** support NewAPI v1 bearer-token check-ins ([a13f5a6](https://github.com/citrusjunoss/anyrouter-check-in/commit/a13f5a6))
* another feature
"""

	entry = parse_latest_changelog_entry(changelog)

	assert entry == ChangelogEntry(
		version='v1.3.0',
		date='2026-12-10',
		title='auth: support NewAPI v1 bearer-token check-ins',
	)


def test_parse_keep_a_changelog_heading_with_version_date_and_title():
	changelog = """# Changelog

## [Unreleased]

## [1.2.0] - 2026-12-01 - AnyRouter / NewAPI v1 改版适配

### Added

- 适配 NewAPI v1
"""

	entry = parse_latest_changelog_entry(changelog)

	assert entry == ChangelogEntry(
		version='v1.2.0',
		date='2026-12-01',
		title='AnyRouter / NewAPI v1 改版适配',
	)


def test_parse_date_only_heading():
	changelog = """# Changelog

## [2026-12-01] - AnyRouter 改版适配

- 更新签到接口
"""

	entry = parse_latest_changelog_entry(changelog)

	assert entry == ChangelogEntry(
		version=None,
		date='2026-12-01',
		title='AnyRouter 改版适配',
	)


def test_sync_readme_text_replaces_marker_block():
	readme = f"""# Title

{START_MARKER}
> old content
{END_MARKER}

## Usage
"""
	entry = ChangelogEntry(version='v1.2.0', date='2026-12-01', title='AnyRouter / NewAPI v1 改版适配')

	updated = sync_readme_text(readme, entry)

	assert format_latest_changelog_block(entry) in updated
	assert '> old content' not in updated
	assert '## Usage' in updated


def test_sync_readme_text_raises_when_markers_missing():
	entry = ChangelogEntry(version='v1.2.0', date='2026-12-01', title='Test')

	with pytest.raises(ValueError, match='missing markers'):
		sync_readme_text('# Readme without markers\n', entry)


def test_sync_readme_file_check_and_write(tmp_path):
	changelog = tmp_path / 'CHANGELOG.md'
	readme = tmp_path / 'README.md'

	changelog.write_text('# Changelog\n\n## [1.2.0] - 2026-12-01 - NewAPI v1 适配\n', encoding='utf-8')
	readme.write_text(f'{START_MARKER}\n> stale\n{END_MARKER}\n', encoding='utf-8')

	assert sync_readme_file(changelog, readme, check=True) is True
	assert '> stale' in readme.read_text(encoding='utf-8')

	assert sync_readme_file(changelog, readme, check=False) is True
	assert 'v1.2.0 · 2026-12-01' in readme.read_text(encoding='utf-8')
	assert sync_readme_file(changelog, readme, check=True) is False
