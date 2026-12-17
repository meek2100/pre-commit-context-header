# File: src/context_headers/languages/safety.py
"""
Safety predicates for ambiguous extensions and container formats.

An extension is ambiguous when the configured comment token is valid
for at least one major language that uses the extension but invalid
for another. Such files are skipped rather than risk breaking them.
Container formats (for example ``.plist``) need content sniffing in
addition to the extension check.
"""

from __future__ import annotations

from pathlib import Path

__all__ = [
    "AMBIGUOUS_EXTS",
    "is_ambiguous_ext",
    "is_content_safe",
]

AMBIGUOUS_EXTS: frozenset[str] = frozenset(
    {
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
)

# Table of extensions whose safety depends on content, mapped to the
# content prefixes that are safe for that format. ``.plist`` accepts an
# XML comment only for XML plists. Binary (``bplist00``) and JSON
# (``{`` / ``[``) plists start with none of these prefixes and are
# therefore unsafe. Add one entry per container format to extend this.
_SAFE_CONTENT_PREFIXES: dict[str, tuple[str, ...]] = {
    ".plist": ("<?xml", "<!DOCTYPE plist", "<plist"),
}

_UNSAFE_CONTENT_PREFIXES: dict[str, tuple[str, ...]] = {
    ".plist": ("bplist00", "{", "["),
}


def is_ambiguous_ext(ext: str) -> bool:
    """Return whether *ext* is an ambiguous extension.

    Args:
        ext: File extension to check, including the leading dot.

    Returns:
        True if the extension is in ``AMBIGUOUS_EXTS`` (compared
        case-insensitively), otherwise False.
    """
    return ext.lower() in AMBIGUOUS_EXTS


def is_content_safe(path: Path, text: str) -> bool:
    """Return whether inserting a header into *path* is content-safe.

    Args:
        path: Path of the file whose content is being considered.
        text: Text content of the file.

    Returns:
        True by default. For ``.plist`` files, True only when the
        first non-blank content is an XML plist (starts with
        ``<?xml``, ``<!DOCTYPE plist``, or ``<plist``); False for
        binary (``bplist00``) or JSON (``{`` / ``[``) plists and for
        any other ``.plist`` content.
    """
    ext = path.suffix.lower()
    safe_prefixes = _SAFE_CONTENT_PREFIXES.get(ext)
    if safe_prefixes is None:
        return True

    stripped = text.lstrip()
    if stripped.startswith(safe_prefixes):
        return True
    if stripped.startswith(_UNSAFE_CONTENT_PREFIXES.get(ext, ())):
        return False
    return False
