# File: tests/test_config_sync.py
"""
Tests for configuration synchronization.

Verifies that the pre-commit hooks configuration matches the internal
Python configuration (Single Source of Truth enforcement).
"""

from __future__ import annotations

import re
from pathlib import Path

from context_headers.config import ALWAYS_SKIP_FILENAMES


def _load_exclude_pattern() -> re.Pattern[str]:
    """Loads and compiles the exclude regex from .pre-commit-hooks.yaml.

    Returns:
        The compiled exclude pattern from the hook definition.
    """
    hooks_path = Path(__file__).parents[1] / ".pre-commit-hooks.yaml"
    content = hooks_path.read_text(encoding="utf-8")
    lines = content.splitlines()
    start = next(
        index for index, line in enumerate(lines) if line.strip().startswith("exclude:")
    )
    pattern_lines = [line.strip() for line in lines[start + 1 :] if line.strip()]
    return re.compile("\n".join(pattern_lines))


def test_hooks_yaml_matches_config_exclusions() -> None:
    """Verifies that .pre-commit-hooks.yaml excludes all files in ALWAYS_SKIP_FILENAMES.

    The pre-commit hook definition contains a regex 'exclude' field that must
    mirror the internal Python set to ensure performance optimization.
    """
    hooks_path = Path(__file__).parents[1] / ".pre-commit-hooks.yaml"
    content = hooks_path.read_text(encoding="utf-8")

    # The exclusion list in the YAML is a regex. Filenames typically have dots escaped.
    # We verify that every filename in the config python set appears in the YAML.
    # To be robust, we escape the filename for regex matching (handling the dot).

    for filename in ALWAYS_SKIP_FILENAMES:
        # In the regex inside YAML, 'package-lock.json' is likely written as 'package-lock\.json'.
        # We construct the expected pattern:
        expected_pattern = filename.replace(".", r"\.")

        # We ensure this pattern exists in the file content.
        assert expected_pattern in content, (
            f"Filename '{filename}' from config.py is missing in .pre-commit-hooks.yaml exclude list. "
            f"Expected pattern '{expected_pattern}' not found."
        )


def test_hooks_yaml_exclude_matches_top_level_and_nested_lockfiles() -> None:
    """Verifies the exclude regex matches lockfiles at any depth."""
    hooks_path = Path(__file__).parents[1] / ".pre-commit-hooks.yaml"
    content = hooks_path.read_text(encoding="utf-8")
    assert "(?x)^(.*/)?(" in content

    pattern = _load_exclude_pattern()
    for filename in ALWAYS_SKIP_FILENAMES:
        assert pattern.search(filename), (
            f"Filename '{filename}' should be excluded at the top level."
        )
        assert pattern.search(f"sub/{filename}"), (
            f"Nested filename 'sub/{filename}' should be excluded."
        )


def test_hooks_yaml_exclude_matches_json_family_at_any_depth() -> None:
    """Verifies the exclude regex still covers json, geojson, and map files."""
    pattern = _load_exclude_pattern()
    for path in (
        "data.json",
        "sub/data.json",
        "data.geojson",
        "sub/data.geojson",
        "bundle.map",
        "sub/bundle.map",
    ):
        assert pattern.search(path), f"Path '{path}' should be excluded."


def test_hooks_yaml_exclude_does_not_match_svg() -> None:
    """Verifies that .svg files are no longer excluded by the hook."""
    pattern = _load_exclude_pattern()
    assert pattern.search("icon.svg") is None
    assert pattern.search("sub/icon.svg") is None
