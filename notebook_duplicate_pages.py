"""Narrow, facsimile-verified duplicate notebook leaves.

Original reader records and their stable paths are kept. The metadata is
recomputed from source reading rows, never written back to the DOCX.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence
from warnings import warn


@dataclass(frozen=True)
class Pair:
    archive_number: str
    museum_file: str
    canonical_part: str
    duplicate_part: str
    pdf_page: int
    next_missing: tuple[int, int] | None = None


VERIFIED_PAIRS = (
    Pair("98", "90", "intro-57", "intro-57-2", 60, (58, 32070)),
    Pair("172", "80", "intro-18", "intro-18-2", 20, (19, 17638)),
    Pair("231а", "163", "intro-77", "intro-77-2", 77, (78, 14526)),
    Pair("231а", "163", "intro-102", "intro-102-2", 103),
)


def annotate_notebook_duplicate_pages(book: Mapping, rows: Sequence[dict], parts: Sequence[str]) -> dict[int, int]:
    """Mark only verified, unchanged pairs; fail open on later source edits.

    Marks are row indexes, not book, archive, forum or physical page numbers.
    The duplicate row remains available for direct links and annotations.
    """
    if book.get("kind") != "archive-notebook":
        return {}
    if len(rows) != len(parts):
        raise ValueError("Each notebook row needs a stable part")
    for row in rows:
        row.pop("readerDuplicateOf", None)
    archive = book.get("archive") or {}
    book_number = str(archive.get("archiveNumber", ""))
    museum_file = str(archive.get("museumFile", "")).lstrip("0")
    tagged = {}
    for pair in VERIFIED_PAIRS:
        if (book_number, museum_file) != (pair.archive_number, pair.museum_file):
            continue
        candidates = [i for i, part in enumerate(parts) if part in (pair.canonical_part, pair.duplicate_part)]
        if not candidates:
            continue
        if len(candidates) == 2:
            first, second = candidates
            a, b = rows[first], rows[second]
            if (
                (parts[first], parts[second]) == (pair.canonical_part, pair.duplicate_part)
                and second == first + 1
                and not a.get("omitFromReader") and not b.get("omitFromReader")
                and a.get("navLabel") == b.get("navLabel")
                and a.get("title") == b.get("title")
                and isinstance(a.get("text"), str) and a["text"].strip()
                and a["text"] == b.get("text")
                and (a.get("notes") or []) == (b.get("notes") or [])
            ):
                b["readerDuplicateOf"] = first
                tagged[second] = first
                continue
        warn(f"Notebook {book_number}: recheck {pair.canonical_part}/{pair.duplicate_part}; both routes kept in navigation.")
    return tagged


def canonical_reader_index(row: Mapping, index: int) -> int:
    return row.get("readerDuplicateOf", index)

def notebook_lacunae(book: Mapping, parts: Sequence[str], duplicates: Mapping[int, int]) -> dict[int, dict]:
    """Expose independently verified gaps only until their real route exists."""
    result = {}
    archive = book.get("archive") or {}
    identity = str(archive.get("archiveNumber", "")), str(archive.get("museumFile", "")).lstrip("0")
    for duplicate, canonical in duplicates.items():
        for pair in VERIFIED_PAIRS:
            if not pair.next_missing or identity != (pair.archive_number, pair.museum_file):
                continue
            if parts[duplicate] != pair.duplicate_part or parts[canonical] != pair.canonical_part:
                continue
            label, post = pair.next_missing
            if f"intro-{label}" in parts:
                continue
            result[canonical] = {
                "label": label,
                "scan": f"https://roerichsmuseum.website.yandexcloud.net/EIR/EIR-{int(pair.museum_file):03}.pdf#page={pair.pdf_page+1}",
                "forum": f"https://urusvati.group/viewtopic.php?p={post}#p{post}",
            }
    return result
