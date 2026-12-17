# File: tests/languages/test_factory.py
"""
Tests for the Strategy Factory.

Verifies that the correct strategy class is instantiated for different
file extensions and naming conventions (e.g., Dockerfiles, Dotfiles).
"""

from __future__ import annotations

from pathlib import Path

from context_headers.config import COMMENT_STYLES
from context_headers.languages.base import HeaderStrategy
from context_headers.languages.factory import get_strategy_for_file
from context_headers.languages.safety import is_ambiguous_ext
from context_headers.languages.strategies import (
    DeclarationStrategy,
    DockerfileStrategy,
    FrontmatterStrategy,
    PhpStrategy,
    PythonStrategy,
    ShebangStrategy,
)


def test_factory_supports_all_config_extensions() -> None:
    """Verifies that EVERY extension in config.py yields a valid strategy.

    This test iterates over the Single Source of Truth (COMMENT_STYLES)
    and ensures that the factory can resolve every key defined there.
    It handles both standard extensions (which are case-insensitive in the factory)
    and dotfiles (which are case-sensitive if they have no prefix).
    """
    for ext in COMMENT_STYLES:
        # Ambiguous extensions are intentionally skipped by the factory.
        if is_ambiguous_ext(ext):
            assert get_strategy_for_file(Path(f"test{ext}")) is None
            continue

        # 1. Attempt as a standard extension (e.g., test.py, test.R)
        # The factory logic lowercases extensions, so 'test.R' becomes '.r'.
        # If '.r' exists in config, this passes.
        path_as_extension = Path(f"test{ext}") if ext.startswith(".") else Path(ext)
        strategy = get_strategy_for_file(path_as_extension)

        # 2. If that failed, attempt as a standalone filename (e.g., .Rprofile)
        # The factory logic preserves case for dotfiles with no extension prefix.
        if strategy is None:
            path_as_filename = Path(ext)
            strategy = get_strategy_for_file(path_as_filename)

        assert strategy is not None, (
            f"Extension/File '{ext}' defined in config but factory returned None "
            f"for both '{path_as_extension}' and '{ext}'."
        )
        assert isinstance(strategy, HeaderStrategy)


def test_factory_selects_correct_strategy() -> None:
    """Verifies that the factory returns the correct Strategy class for various extensions."""
    # Existing
    assert isinstance(get_strategy_for_file(Path("test.py")), PythonStrategy)
    assert isinstance(get_strategy_for_file(Path("test.xml")), DeclarationStrategy)
    assert isinstance(get_strategy_for_file(Path("test.sh")), ShebangStrategy)

    # CSS maps to DeclarationStrategy (for @charset protection)
    assert isinstance(get_strategy_for_file(Path("test.css")), DeclarationStrategy)

    # XML-like Safety Checks
    # These must map to DeclarationStrategy to prevent header insertion before <?xml ... ?>
    assert isinstance(get_strategy_for_file(Path("icon.svg")), DeclarationStrategy)
    assert isinstance(get_strategy_for_file(Path("ui.xaml")), DeclarationStrategy)
    assert isinstance(
        get_strategy_for_file(Path("transform.xslt")), DeclarationStrategy
    )

    # Check Dockerfile fix
    assert isinstance(get_strategy_for_file(Path("Dockerfile")), DockerfileStrategy)
    # Check Dockerfile variants
    assert isinstance(get_strategy_for_file(Path("Dockerfile.dev")), DockerfileStrategy)
    assert isinstance(
        get_strategy_for_file(Path("Dockerfile.prod")), DockerfileStrategy
    )
    # Check Dockerfile case sensitivity
    assert isinstance(get_strategy_for_file(Path("dockerfile")), DockerfileStrategy)
    assert isinstance(get_strategy_for_file(Path("DOCKERFILE")), DockerfileStrategy)

    # Check Makefile fix
    assert isinstance(get_strategy_for_file(Path("Makefile")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("makefile")), ShebangStrategy)

    # PHP (Modern & Legacy)
    assert isinstance(get_strategy_for_file(Path("test.php")), PhpStrategy)
    assert isinstance(get_strategy_for_file(Path("test.phtml")), PhpStrategy)
    assert isinstance(get_strategy_for_file(Path("test.php3")), PhpStrategy)
    assert isinstance(get_strategy_for_file(Path("test.php4")), PhpStrategy)
    assert isinstance(get_strategy_for_file(Path("test.phps")), PhpStrategy)

    # Frontmatter
    assert isinstance(get_strategy_for_file(Path("test.astro")), FrontmatterStrategy)
    assert isinstance(get_strategy_for_file(Path("test.md")), FrontmatterStrategy)

    # Web & Markup (Declaration Strategy)
    assert isinstance(get_strategy_for_file(Path("test.svelte")), DeclarationStrategy)
    assert isinstance(get_strategy_for_file(Path("test.vue")), DeclarationStrategy)
    assert isinstance(get_strategy_for_file(Path("test.xhtml")), DeclarationStrategy)
    assert isinstance(get_strategy_for_file(Path("test.razor")), DeclarationStrategy)
    assert isinstance(get_strategy_for_file(Path("test.cshtml")), DeclarationStrategy)

    # Verify ColdFusion uses DeclarationStrategy (Safety Check for Doctype)
    assert isinstance(get_strategy_for_file(Path("test.cfm")), DeclarationStrategy)
    assert isinstance(get_strategy_for_file(Path("test.cfc")), DeclarationStrategy)

    # Verify new XML types
    assert isinstance(get_strategy_for_file(Path("info.plist")), DeclarationStrategy)
    assert isinstance(get_strategy_for_file(Path("setup.wxs")), DeclarationStrategy)
    assert isinstance(
        get_strategy_for_file(Path("project.csproj")), DeclarationStrategy
    )
    assert isinstance(
        get_strategy_for_file(Path("project.vbproj")), DeclarationStrategy
    )

    # Scripts / Shebangs
    assert isinstance(get_strategy_for_file(Path("test.ps1")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("test.lua")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("test.rb")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("test.pl")), ShebangStrategy)

    # New Modern Languages
    assert isinstance(get_strategy_for_file(Path("test.mojo")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("test.go")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("test.rs")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("test.zig")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("test.nim")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("test.gleam")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("test.odin")), ShebangStrategy)

    # Config / Infra
    assert isinstance(get_strategy_for_file(Path("test.tf")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("test.toml")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("test.yaml")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path("test.bat")), ShebangStrategy)
    # Note: .wasm is binary and thus not supported (factory returns None).

    # Dotfiles (Explicitly in config or via name)
    assert isinstance(get_strategy_for_file(Path(".bashrc")), ShebangStrategy)
    assert isinstance(get_strategy_for_file(Path(".gitignore")), ShebangStrategy)
    # Check case-sensitive dotfile support explicitly
    assert isinstance(get_strategy_for_file(Path(".Rprofile")), ShebangStrategy)


def test_factory_supports_containerfile() -> None:
    """Verifies that Containerfile is treated as a Dockerfile."""
    path = Path("Containerfile")
    strategy = get_strategy_for_file(path)
    assert isinstance(strategy, DockerfileStrategy)


def test_factory_returns_none_for_unsupported() -> None:
    """Verifies that the factory returns None for unsupported or binary files."""
    assert get_strategy_for_file(Path("test.unknown")) is None
    # Binary exclusions (or simply not in config)
    assert get_strategy_for_file(Path("test.json")) is None
    assert get_strategy_for_file(Path("test.class")) is None
    assert get_strategy_for_file(Path("test.pyc")) is None


def test_factory_returns_none_for_ambiguous_exts() -> None:
    """Verifies the factory skips ambiguous extensions (.m/.v/.cob)."""
    assert get_strategy_for_file(Path("test.m")) is None
    assert get_strategy_for_file(Path("test.v")) is None
    assert get_strategy_for_file(Path("test.cob")) is None


def test_factory_still_returns_strategy_for_normal_ext() -> None:
    """Verifies a normal extension still yields a strategy."""
    assert isinstance(get_strategy_for_file(Path("test.py")), PythonStrategy)
    assert isinstance(get_strategy_for_file(Path("test.go")), ShebangStrategy)
