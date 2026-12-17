# File: tests/test_core_safety.py
"""
Tests for the core safety wiring in process_file.

Verifies that XML plists receive a header, binary and JSON plists are
skipped by content sniffing, ambiguous extensions warn on stderr, and
merely unsupported extensions are skipped silently.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from context_headers.core import process_file


def test_xml_plist_gets_header(tmp_path: Path) -> None:
    """Verifies that an XML plist receives a context header.

    Args:
        tmp_path: Temporary directory provided by pytest.
    """
    f = tmp_path / "Info.plist"
    original = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0">\n</plist>\n'
    )
    f.write_text(original, encoding="utf-8")

    assert process_file(str(f), fix_mode=True)

    content = f.read_text(encoding="utf-8")
    assert content.startswith(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<!-- File: {f.as_posix()} -->\n'
    )
    assert content.endswith('<plist version="1.0">\n</plist>\n')

    # Idempotency: a second run makes no further changes.
    assert not process_file(str(f), fix_mode=True)
    assert f.read_text(encoding="utf-8") == content


def test_binary_plist_is_skipped(tmp_path: Path) -> None:
    """Verifies that a binary (bplist00) plist is skipped unchanged.

    Args:
        tmp_path: Temporary directory provided by pytest.
    """
    f = tmp_path / "Info.plist"
    original = "bplist00\xd0\x01\x02\x03payload\n"
    f.write_text(original, encoding="utf-8")

    assert not process_file(str(f), fix_mode=True)
    assert f.read_text(encoding="utf-8") == original


def test_json_plist_is_skipped(tmp_path: Path) -> None:
    """Verifies that a JSON plist is skipped unchanged.

    Args:
        tmp_path: Temporary directory provided by pytest.
    """
    f = tmp_path / "Info.plist"
    original = '{"key": "value"}\n'
    f.write_text(original, encoding="utf-8")

    assert not process_file(str(f), fix_mode=True)
    assert f.read_text(encoding="utf-8") == original


def test_ambiguous_ext_warns_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Verifies that an ambiguous extension warns exactly once on stderr.

    Args:
        tmp_path: Temporary directory provided by pytest.
        capsys: Pytest fixture capturing stdout and stderr.
    """
    f = tmp_path / "module.m"
    original = "// Objective-C or Mathematica code\n"
    f.write_text(original, encoding="utf-8")

    assert not process_file(str(f), fix_mode=True)

    captured = capsys.readouterr()
    expected = (
        f"Skipping {f.as_posix()}: ambiguous format '.m' (no safe comment syntax)\n"
    )
    assert captured.err == expected
    assert captured.out == ""
    assert f.read_text(encoding="utf-8") == original


def test_unsupported_ext_is_silent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Verifies that a merely unsupported extension is silent.

    Args:
        tmp_path: Temporary directory provided by pytest.
        capsys: Pytest fixture capturing stdout and stderr.
    """
    f = tmp_path / "image.png"
    original = "not really a png\n"
    f.write_text(original, encoding="utf-8")

    assert not process_file(str(f), fix_mode=True)

    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out == ""
    assert f.read_text(encoding="utf-8") == original


def test_unsupported_json_ext_is_silent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Verifies that an unsupported .json file is silent.

    Args:
        tmp_path: Temporary directory provided by pytest.
        capsys: Pytest fixture capturing stdout and stderr.
    """
    f = tmp_path / "data.json"
    original = '{"key": "value"}\n'
    f.write_text(original, encoding="utf-8")

    assert not process_file(str(f), fix_mode=True)

    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out == ""
    assert f.read_text(encoding="utf-8") == original
