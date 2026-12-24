"""Remove document protection from DOCX archives.

The module is pure Python and Tk-free. A ``.docx`` file is a ZIP archive of
XML parts; only the XML parts that contain the selected protection element are
rewritten, every other part is copied byte-for-byte with its original
``ZipInfo`` metadata.
"""

from __future__ import annotations

import os
import re
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple

DOCUMENT_PROTECTION = "documentProtection"
PERMISSION_START = "permStart"
PERMISSION_END = "permEnd"
TAG_NAMES: Tuple[str, ...] = (
    DOCUMENT_PROTECTION,
    PERMISSION_START,
    PERMISSION_END,
)
OUTPUT_SUFFIX = "_unprotected"

OLE_SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
ENCRYPTED_MESSAGE = "encrypted or legacy document is not supported"


class DocxError(Exception):
    """Raised when a file cannot be read as a DOCX archive."""


@dataclass(frozen=True)
class ProtectionTags:
    """Which protection elements to remove from a DOCX file."""

    document_protection: bool = True
    permission_ranges: bool = False

    def selected_names(self) -> Tuple[str, ...]:
        """Return the XML element names chosen by the user, in a fixed order."""
        names = []
        if self.document_protection:
            names.append(DOCUMENT_PROTECTION)
        if self.permission_ranges:
            names.append(PERMISSION_START)
            names.append(PERMISSION_END)
        return tuple(names)

    @property
    def any_selected(self) -> bool:
        """True when at least one tag type is selected."""
        return bool(self.selected_names())


@dataclass(frozen=True)
class FileResult:
    """Outcome of processing one DOCX file."""

    source: Path
    output: Optional[Path] = None
    removed: Dict[str, int] = field(default_factory=dict)
    modified_entries: Tuple[str, ...] = ()
    error: Optional[str] = None

    @property
    def total_removed(self) -> int:
        """Total number of removed elements across all selected tags."""
        return sum(self.removed.values())

    @property
    def changed(self) -> bool:
        """True when at least one element was removed."""
        return self.total_removed > 0

    @property
    def ok(self) -> bool:
        """True when processing finished without an error."""
        return self.error is None


def output_name_for(source: Path) -> str:
    """Return the default result file name for ``source``."""
    return f"{source.stem}{OUTPUT_SUFFIX}{source.suffix}"


def output_path_for(source: Path) -> Path:
    """Return the default result path next to the original file."""
    return source.with_name(output_name_for(source))


def _tag_pattern(tag: str) -> re.Pattern[bytes]:
    """Build a byte pattern matching ``tag`` in self-closing or paired form.

    The pattern accepts an optional namespace prefix (the closing tag must use
    the same prefix), attributes with quoted values (quotes may contain ``>``
    or ``/``), and arbitrary content between paired tags.
    """
    name = re.escape(tag.encode("ascii"))
    return re.compile(
        rb"<(?P<prefix>(?:[A-Za-z_][A-Za-z0-9_.-]*:)?)"
        + name
        + rb"\b(?:[^<>\"']|\"[^\"]*\"|'[^']*')*?"
        rb"(?:/>|>.*?</(?P=prefix)"
        + name
        + rb"\s*>)",
        re.DOTALL,
    )


_TAG_PATTERNS: Dict[str, re.Pattern[bytes]] = {
    name: _tag_pattern(name) for name in TAG_NAMES
}


def remove_tags(
    xml_bytes: bytes, selected: Sequence[str]
) -> Tuple[bytes, Dict[str, int]]:
    """Remove the selected protection elements from one XML part.

    Returns the cleaned bytes and a mapping of element name to removal count.
    """
    cleaned = xml_bytes
    counts: Dict[str, int] = {}
    for name in selected:
        cleaned, count = _TAG_PATTERNS[name].subn(b"", cleaned)
        if count:
            counts[name] = count
    return cleaned, counts


def _write_updated_archive(
    source: Path, destination: Path, changed: Dict[str, bytes]
) -> None:
    """Write a new ZIP archive with ``changed`` entries replaced, atomically."""
    handle_fd, tmp_name = tempfile.mkstemp(
        prefix=".docx-unlocker-", suffix=".tmp", dir=str(destination.parent)
    )
    os.close(handle_fd)
    try:
        with zipfile.ZipFile(source, "r") as src, zipfile.ZipFile(
            tmp_name, "w"
        ) as out:
            out.comment = src.comment
            for info in src.infolist():
                if info.filename in changed:
                    out.writestr(info, changed[info.filename])
                else:
                    with src.open(info) as stream:
                        out.writestr(info, stream.read())
        os.replace(tmp_name, destination)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def unprotect_file(
    source: Path,
    tags: ProtectionTags,
    dest: Optional[Path] = None,
) -> FileResult:
    """Remove the selected protection elements from ``source``.

    The original file is never modified. When at least one element is removed,
    a copy with cleaned XML parts is written to ``dest`` (by default
    ``<stem>_unprotected.docx`` next to the source); an existing destination is
    replaced atomically. When nothing is found, no file is written.

    Raises:
        ValueError: when ``tags`` selects no element at all.
        DocxError: when ``source`` is not a readable DOCX archive or is an
            encrypted/legacy OLE container.
        OSError: when the result cannot be written.
    """
    source = Path(source)
    selected = tags.selected_names()
    if not selected:
        raise ValueError("no protection tags selected")

    destination = Path(dest) if dest is not None else output_path_for(source)

    try:
        with source.open("rb") as stream:
            header = stream.read(len(OLE_SIGNATURE))
        if header == OLE_SIGNATURE:
            raise DocxError(ENCRYPTED_MESSAGE)
        with zipfile.ZipFile(source, "r") as archive:
            changed: Dict[str, bytes] = {}
            total_counts: Dict[str, int] = {}
            modified_entries = []
            for info in archive.infolist():
                if not info.filename.lower().endswith(".xml"):
                    continue
                original = archive.read(info)
                cleaned, counts = remove_tags(original, selected)
                if counts:
                    changed[info.filename] = cleaned
                    modified_entries.append(info.filename)
                    for name, count in counts.items():
                        total_counts[name] = total_counts.get(name, 0) + count
    except DocxError:
        raise
    except (zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError, OSError) as exc:
        raise DocxError(str(exc) or exc.__class__.__name__) from exc

    if not changed:
        return FileResult(source=source)

    _write_updated_archive(source, destination, changed)
    return FileResult(
        source=source,
        output=destination,
        removed=total_counts,
        modified_entries=tuple(modified_entries),
    )
