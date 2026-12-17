# File: tests/languages/test_safety.py
"""
Tests for the language safety predicates.

Verifies the ambiguous-extension set and the ``.plist`` content
sniffing used to avoid inserting a header into a file whose format
does not accept the configured comment token.
"""

from __future__ import annotations

from pathlib import Path

from context_headers.config import COMMENT_STYLES
from context_headers.languages.safety import (
    AMBIGUOUS_EXTS,
    is_ambiguous_ext,
    is_content_safe,
)


def test_ambiguous_exts_membership() -> None:
    """Verifies every ambiguous extension from the research is listed."""
    expected = {
        ".m",
        ".v",
        ".mod",
        ".s",
        ".pp",
        ".pro",
        ".t",
        ".p",
        ".pas",
        ".st",
        ".vcl",
        ".com",
        ".pls",
        ".inc",
        ".diff",
        ".f",
        ".rst",
        ".gbr",
        ".cob",
        ".cbl",
        ".lhs",
        ".lidr",
    }
    assert AMBIGUOUS_EXTS == frozenset(expected)
    for ext in expected:
        assert is_ambiguous_ext(ext) is True


def test_ambiguous_ext_is_case_insensitive() -> None:
    """Verifies extension checks ignore case."""
    assert is_ambiguous_ext(".M") is True
    assert is_ambiguous_ext(".V") is True
    assert is_ambiguous_ext(".COB") is True
    assert is_ambiguous_ext(".LHS") is True


def test_ambiguous_ext_rejects_unambiguous() -> None:
    """Verifies ordinary extensions are not flagged ambiguous."""
    assert is_ambiguous_ext(".py") is False
    assert is_ambiguous_ext(".go") is False
    assert is_ambiguous_ext(".unknown") is False
    assert is_ambiguous_ext("") is False


def test_plist_xml_is_safe() -> None:
    """Verifies an XML-declaration plist accepts a header."""
    text = '<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0">\n'
    assert is_content_safe(Path("Info.plist"), text) is True


def test_plist_doctype_is_safe() -> None:
    """Verifies a DOCTYPE plist accepts a header."""
    text = '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "x">\n'
    assert is_content_safe(Path("Info.plist"), text) is True


def test_plist_bare_plist_tag_is_safe() -> None:
    """Verifies a bare ``<plist>`` document accepts a header."""
    assert is_content_safe(Path("Info.plist"), "<plist>\n</plist>\n") is True


def test_plist_leading_blank_lines_are_skipped() -> None:
    """Verifies blank lines before the XML content do not matter."""
    text = '\n\n  <?xml version="1.0"?>\n<plist>\n'
    assert is_content_safe(Path("Info.plist"), text) is True


def test_plist_binary_is_unsafe() -> None:
    """Verifies a binary plist does not accept a header."""
    assert is_content_safe(Path("Info.plist"), "bplist00\xd0\x01\x02") is False


def test_plist_json_object_is_unsafe() -> None:
    """Verifies a JSON-object plist does not accept a header."""
    assert is_content_safe(Path("Info.plist"), '{"key": "value"}') is False


def test_plist_json_array_is_unsafe() -> None:
    """Verifies a JSON-array plist does not accept a header."""
    assert is_content_safe(Path("Info.plist"), '["a", "b"]') is False


def test_plist_unknown_content_is_unsafe() -> None:
    """Verifies only verifiably XML plists are safe."""
    assert is_content_safe(Path("Info.plist"), "") is False
    assert is_content_safe(Path("Info.plist"), "not a plist") is False


def test_non_plist_is_safe_by_default() -> None:
    """Verifies non-plist files are safe regardless of content."""
    assert is_content_safe(Path("main.py"), "# comment\n") is True
    assert is_content_safe(Path("main.py"), "bplist00") is True
    assert is_content_safe(Path("data.json"), '{"key": 1}') is True
    assert is_content_safe(Path("notes.txt"), "") is True


def test_plist_extension_is_case_insensitive() -> None:
    """Verifies the ``.plist`` check ignores extension case."""
    assert is_content_safe(Path("Info.PLIST"), "<plist>\n") is True
    assert is_content_safe(Path("Info.PLIST"), "bplist00") is False


def test_every_comment_style_has_exactly_one_placeholder() -> None:
    """Verifies every COMMENT_STYLES template has exactly one ``{}``."""
    for ext, template in COMMENT_STYLES.items():
        assert template.count("{}") == 1, (
            f"Extension '{ext}' template {template!r} must contain "
            "exactly one '{}' placeholder."
        )
