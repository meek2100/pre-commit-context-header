# File: tests/languages/test_matrix.py
"""
Generated safety matrix over every ``COMMENT_STYLES`` extension.

Covers header generation, idempotency through ``process_file``,
parse-safety with stdlib parsers, declaration/cookie/frontmatter
insertion points, conditional ``.plist`` handling, and exhaustive
processed/ambiguous classification of extensions.
"""

from __future__ import annotations

import ast
import configparser
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path

import tomllib  # type: ignore[import-not-found]

from context_headers.config import COMMENT_STYLES, PHP_EXTS
from context_headers.core import process_file
from context_headers.languages.factory import get_strategy_for_file
from context_headers.languages.safety import AMBIGUOUS_EXTS

_PROCESSED_EXTS: tuple[str, ...] = tuple(
    sorted(ext for ext in COMMENT_STYLES if ext.lower() not in AMBIGUOUS_EXTS)
)

_XML_PLIST_SAMPLE = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<plist version="1.0"><dict><key>value</key>'
    "<string>1</string></dict></plist>\n"
)


def _representative_path(ext: str) -> Path:
    """Return the canonical path the factory resolves for *ext*.

    Tries ``sample{ext}`` first (a normal suffix), then ``ext`` itself
    for dotfiles such as ``.Rprofile`` whose suffix is empty and whose
    case-sensitive name is the ``COMMENT_STYLES`` key.
    """
    primary = Path(f"sample{ext}")
    if get_strategy_for_file(primary) is not None:
        return primary
    return Path(ext)


def _tmp_path_for_ext(tmp_path: Path, ext: str) -> Path:
    """Return the representative path for *ext* under *tmp_path*."""
    primary = tmp_path / f"sample{ext}"
    if get_strategy_for_file(primary) is not None:
        return primary
    return tmp_path / ext


def _sample_for_ext(ext: str) -> str:
    """Return a minimal sample ``process_file`` can safely process.

    PHP files need an opening tag (``PhpStrategy`` refuses otherwise)
    and ``.plist`` files need XML content (``is_content_safe`` sniffs
    the content); every other processed extension accepts a neutral
    one-line sample.
    """
    if ext.lower() in PHP_EXTS:
        return "<?php\necho 'hi';\n"
    if ext.lower() == ".plist":
        return _XML_PLIST_SAMPLE
    return "content\n"


def _header_line_count(path: Path, text: str) -> int:
    """Count lines in *text* recognised as headers for *path*."""
    strategy = get_strategy_for_file(path)
    assert strategy is not None
    return sum(
        1 for line in text.splitlines(keepends=True) if strategy.is_header_line(line)
    )


def _parse_python(text: str) -> object:
    """Parse *text* as Python source."""
    return ast.parse(text)


def _parse_toml(text: str) -> object:
    """Parse *text* as TOML."""
    return tomllib.loads(text)


def _parse_xml(text: str) -> object:
    """Parse *text* as XML."""
    return ET.fromstring(text)


def _parse_ini(text: str) -> object:
    """Parse *text* as an INI/configparser document."""
    parser = configparser.ConfigParser()
    parser.read_string(text)
    return parser


_PARSE_SAMPLES: dict[str, str] = {
    ".py": "value = 1\n",
    ".pyi": "value: int\n",
    ".toml": "value = 1\n",
    ".xml": "<root><value>1</value></root>\n",
    ".svg": ('<svg xmlns="http://www.w3.org/2000/svg"><rect/></svg>\n'),
    ".xaml": (
        '<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/'
        'presentation"><Grid/></Window>\n'
    ),
    ".xslt": (
        '<xsl:stylesheet version="1.0" '
        'xmlns:xsl="http://www.w3.org/1999/XSL/Transform">'
        '<xsl:template match="/"/></xsl:stylesheet>\n'
    ),
    ".csproj": (
        "<Project><PropertyGroup><TargetFramework>net8.0"
        "</TargetFramework></PropertyGroup></Project>\n"
    ),
    ".vbproj": (
        "<Project><PropertyGroup><TargetFramework>net8.0"
        "</TargetFramework></PropertyGroup></Project>\n"
    ),
    ".plist": _XML_PLIST_SAMPLE,
    ".ini": "[section]\nvalue = 1\n",
    ".cfg": "[section]\nvalue = 1\n",
}

_PARSERS: dict[str, Callable[[str], object]] = {
    ".py": _parse_python,
    ".pyi": _parse_python,
    ".toml": _parse_toml,
    ".xml": _parse_xml,
    ".svg": _parse_xml,
    ".xaml": _parse_xml,
    ".xslt": _parse_xml,
    ".csproj": _parse_xml,
    ".vbproj": _parse_xml,
    ".plist": _parse_xml,
    ".ini": _parse_ini,
    ".cfg": _parse_ini,
}


def test_every_processed_ext_header_is_well_formed() -> None:
    """Verifies strategy resolution and header shape for every ext.

    For each processed extension the expected header must contain
    the posix path exactly once, contain no leftover ``{}``
    placeholder, and be recognised by the strategy's own
    ``is_header_line`` check.
    """
    for ext in _PROCESSED_EXTS:
        path = _representative_path(ext)
        strategy = get_strategy_for_file(path)
        assert strategy is not None, f"No strategy resolved for {ext!r}"
        expected = strategy.get_expected_header(path)
        assert expected.count(path.as_posix()) == 1, ext
        assert "{}" not in expected, ext
        assert strategy.is_header_line(expected) is True, ext


def test_process_file_idempotent_for_every_processed_ext(
    tmp_path: Path,
) -> None:
    """Verifies two ``process_file`` fix runs leave exactly one header.

    A small sample is written per processed extension, processed
    twice in fix mode, and the bytes after the second run must be
    identical to those after the first, with exactly one recognised
    header line.
    """
    for ext in _PROCESSED_EXTS:
        path = _tmp_path_for_ext(tmp_path, ext)
        path.write_text(_sample_for_ext(ext), encoding="utf-8")

        assert process_file(str(path), fix_mode=True) is True, ext
        after_first = path.read_bytes()
        assert _header_line_count(path, after_first.decode("utf-8")) == 1, ext

        assert process_file(str(path), fix_mode=True) is False, ext
        after_second = path.read_bytes()
        assert after_second == after_first, ext
        assert _header_line_count(path, after_second.decode("utf-8")) == 1, ext


def test_header_insertion_preserves_parseability(tmp_path: Path) -> None:
    """Verifies a header keeps a minimal sample parseable by stdlib.

    Only formats with a stdlib parser are mapped, in ``_PARSERS``;
    each sample must parse both before and after header insertion.
    """
    for ext in sorted(_PARSE_SAMPLES):
        parser = _PARSERS[ext]
        sample = _PARSE_SAMPLES[ext]
        parser(sample)

        path = tmp_path / f"sample{ext}"
        path.write_text(sample, encoding="utf-8")
        assert process_file(str(path), fix_mode=True) is True, ext

        processed = path.read_text(encoding="utf-8")
        parser(processed)
        assert _header_line_count(path, processed) == 1, ext


def test_xml_declaration_stays_first(tmp_path: Path) -> None:
    """Verifies ``.xml`` keeps ``<?xml ...?>`` on the first line."""
    path = tmp_path / "sample.xml"
    declaration = '<?xml version="1.0" encoding="UTF-8"?>\n'
    path.write_text(declaration + "<root/>\n", encoding="utf-8")

    assert process_file(str(path), fix_mode=True) is True

    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    assert lines[0] == declaration
    strategy = get_strategy_for_file(path)
    assert strategy is not None
    assert lines[1] == strategy.get_expected_header(path)
    _parse_xml(path.read_text(encoding="utf-8"))


def test_python_encoding_cookie_stays_first(tmp_path: Path) -> None:
    """Verifies ``.py`` inserts its header after an encoding cookie."""
    path = tmp_path / "sample.py"
    cookie = "# -*- coding: utf-8 -*-\n"
    path.write_text(cookie + "value = 1\n", encoding="utf-8")

    assert process_file(str(path), fix_mode=True) is True

    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    assert lines[0] == cookie
    strategy = get_strategy_for_file(path)
    assert strategy is not None
    assert lines[1] == strategy.get_expected_header(path)
    _parse_python(path.read_text(encoding="utf-8"))


def test_frontmatter_stays_first(tmp_path: Path) -> None:
    """Verifies ``.md``/``.mdx`` insert after leading ``---`` frontmatter."""
    for ext in (".md", ".mdx"):
        path = tmp_path / f"sample{ext}"
        frontmatter = "---\ntitle: sample\n---\n"
        path.write_text(frontmatter + "# Heading\n", encoding="utf-8")

        assert process_file(str(path), fix_mode=True) is True, ext

        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        assert lines[:3] == [
            "---\n",
            "title: sample\n",
            "---\n",
        ], ext
        strategy = get_strategy_for_file(path)
        assert strategy is not None
        assert lines[3] == strategy.get_expected_header(path), ext


def test_xml_plist_is_processed(tmp_path: Path) -> None:
    """Verifies an XML ``.plist`` receives exactly one header."""
    path = tmp_path / "Info.plist"
    path.write_text(_XML_PLIST_SAMPLE, encoding="utf-8")

    assert process_file(str(path), fix_mode=True) is True

    processed = path.read_text(encoding="utf-8")
    assert _header_line_count(path, processed) == 1
    _parse_xml(processed)


def test_binary_plist_is_untouched(tmp_path: Path) -> None:
    """Verifies a ``bplist00`` binary plist is left byte-identical."""
    path = tmp_path / "Info.plist"
    original = b"bplist00\x00\x01\x02content\n"
    path.write_bytes(original)

    assert process_file(str(path), fix_mode=True) is False
    assert path.read_bytes() == original


def test_json_plist_is_untouched(tmp_path: Path) -> None:
    """Verifies a JSON ``.plist`` is left byte-identical."""
    for index, content in enumerate(['{"key": "value"}\n', '["value"]\n']):
        path = tmp_path / f"Info{index}.plist"
        path.write_text(content, encoding="utf-8")

        assert process_file(str(path), fix_mode=True) is False, content
        assert path.read_text(encoding="utf-8") == content


def test_every_ext_is_processed_or_ambiguous() -> None:
    """Verifies every ``COMMENT_STYLES`` ext has no third state.

    Each extension in ``COMMENT_STYLES`` must either resolve to a
    strategy through the factory or be listed in ``AMBIGUOUS_EXTS``
    (in which case the factory must refuse it, including dotfiles
    and other extensions without a usable strategy).
    """
    processed: set[str] = set()
    for ext in COMMENT_STYLES:
        strategy = get_strategy_for_file(_representative_path(ext))
        if strategy is not None:
            processed.add(ext)
        else:
            assert ext.lower() in AMBIGUOUS_EXTS, (
                f"Extension {ext!r} has no strategy and is not in "
                "AMBIGUOUS_EXTS: silent third state"
            )

    ambiguous_in_styles = {
        ext for ext in COMMENT_STYLES if ext.lower() in AMBIGUOUS_EXTS
    }
    assert processed.isdisjoint(ambiguous_in_styles)
    assert set(COMMENT_STYLES) - processed == ambiguous_in_styles
    assert processed == set(_PROCESSED_EXTS)
