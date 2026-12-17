# File: tests/languages/test_new_formats.py
"""
Tests for the T-005 new format additions.

Verifies that the SAFE formats from T-004 resolve to a strategy, build
their expected header, and respect first-line insertion rules, while
the AMBIGUOUS formats (.sln, .luau) remain unsupported.
"""

from __future__ import annotations

from pathlib import Path

from context_headers.config import (
    COMMENT_STYLES,
    DECLARATION_EXTS,
    FRONTMATTER_EXTS,
    PYTHON_EXTS,
)
from context_headers.languages.base import HeaderStrategy
from context_headers.languages.factory import get_strategy_for_file
from context_headers.languages.strategies import (
    DeclarationStrategy,
    FrontmatterStrategy,
    PythonStrategy,
)


def test_new_formats_resolve_and_build_expected_header() -> None:
    """Verifies each new extension resolves and builds its expected header.

    Cases:
        .vb, .fsproj, .props, .targets, .jsonc, .mdx, and .pxd
        (plus .env as a standard suffix) each yield a strategy whose
        generated header matches the T-004 recommended token.
    """
    cases: dict[Path, str] = {
        Path("test.vb"): "' File: test.vb\n",
        Path("test.fsproj"): "<!-- File: test.fsproj -->\n",
        Path("test.props"): "<!-- File: test.props -->\n",
        Path("test.targets"): "<!-- File: test.targets -->\n",
        Path("test.jsonc"): "// File: test.jsonc\n",
        Path("test.mdx"): "{/* File: test.mdx */}\n",
        Path("test.pxd"): "# File: test.pxd\n",
        Path("test.env"): "# File: test.env\n",
    }
    for path, expected in cases.items():
        strategy = get_strategy_for_file(path)
        assert strategy is not None, f"Expected a strategy for {path}"
        assert isinstance(strategy, HeaderStrategy)
        assert strategy.get_expected_header(path) == expected


def test_dotfile_names_resolve_through_factory() -> None:
    """Verifies dotfile names resolve through the factory's fallback path.

    Cases:
        .env, .htaccess, and .gitattributes as standalone filenames
        each yield a strategy building a ``# File: ...`` header.
    """
    cases: dict[Path, str] = {
        Path(".env"): "# File: .env\n",
        Path(".htaccess"): "# File: .htaccess\n",
        Path(".gitattributes"): "# File: .gitattributes\n",
    }
    for path, expected in cases.items():
        strategy = get_strategy_for_file(path)
        assert strategy is not None, f"Expected a strategy for {path}"
        assert strategy.get_expected_header(path) == expected


def test_new_formats_routing_groups() -> None:
    """Verifies first-line routing groups and strategy selection.

    Cases:
        .pxd is a Python extension using PythonStrategy, .mdx is a
        frontmatter extension using FrontmatterStrategy, and
        .fsproj/.props/.targets are declaration extensions using
        DeclarationStrategy.
    """
    assert ".pxd" in PYTHON_EXTS
    assert isinstance(get_strategy_for_file(Path("test.pxd")), PythonStrategy)

    assert ".mdx" in FRONTMATTER_EXTS
    assert isinstance(get_strategy_for_file(Path("test.mdx")), FrontmatterStrategy)

    for ext in (".fsproj", ".props", ".targets"):
        assert ext in DECLARATION_EXTS
        path = Path(f"test{ext}")
        assert isinstance(get_strategy_for_file(path), DeclarationStrategy)


def test_fsproj_keeps_xml_declaration_first() -> None:
    """Verifies .fsproj inserts after, not before, an XML declaration.

    Args:
        None.

    Returns:
        None. Asserts the insertion index is after the ``<?xml ...?>`` line.
    """
    strategy = get_strategy_for_file(Path("test.fsproj"))
    assert strategy is not None
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>\n',
        "<Project>\n",
    ]
    assert strategy.get_insertion_index(lines) == 1


def test_mdx_inserts_after_frontmatter() -> None:
    """Verifies .mdx inserts after a leading ``---`` frontmatter block.

    Args:
        None.

    Returns:
        None. Asserts the insertion index is after the closing ``---``.
    """
    strategy = get_strategy_for_file(Path("test.mdx"))
    assert strategy is not None
    lines = [
        "---\n",
        "title: hello\n",
        "---\n",
        "# Heading\n",
    ]
    assert strategy.get_insertion_index(lines) == 3


def test_pxd_inserts_after_encoding_cookie() -> None:
    """Verifies .pxd inserts after a PEP 263 encoding cookie.

    Args:
        None.

    Returns:
        None. Asserts the insertion index is after the coding cookie line.
    """
    strategy = get_strategy_for_file(Path("test.pxd"))
    assert strategy is not None
    lines = [
        "# -*- coding: utf-8 -*-\n",
        "cdef int value\n",
    ]
    assert strategy.get_insertion_index(lines) == 1


def test_sln_and_luau_remain_unsupported() -> None:
    """Verifies .sln and .luau remain unsupported per the T-004 verdict.

    Cases:
        Neither extension is present in COMMENT_STYLES, and the factory
        returns None for both filenames.
    """
    for ext in (".sln", ".luau"):
        assert ext not in COMMENT_STYLES
    assert get_strategy_for_file(Path("test.sln")) is None
    assert get_strategy_for_file(Path("test.luau")) is None
