"""scanner.py - Course folder scanning for Course Tracker.

This module scans a course folder and returns a structured list of sections
and trackable items. It contains no UI code.

Expected course layout (one level of section folders):
    Course Root/
        01. Section Name/
            1. Lesson.mp4
            1. Lesson.vtt
            2. Notes.pdf
        02. Another Section/
            ...

Rules:
- Only one level of section folders is scanned (plus root-level tracked files).
- Tracked file types: .mp4, .pdf, .docx, .html (configurable via TRACKED_EXTENSIONS).
- Items/sections are ordered by the leading number in their name (natural-ish sort),
  falling back to case-insensitive alphabetical order.
- Each item gets a stable ID based on its relative path from the course root.
  This ID is used as the key in course_progress.json.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import List

# File types the app tracks. Edit this set to support more formats.
TRACKED_EXTENSIONS = {".mp4", ".pdf", ".docx", ".html"}
# Extensions considered "video" (these get a Note button in the UI).
VIDEO_EXTENSIONS = {".mp4"}


@dataclass
class CourseItem:
    """A single trackable file inside a course section."""

    id: str          # Relative path from course root (forward slashes). Used as progress key.
    name: str        # File name (e.g. "2. Introduction.mp4").
    rel_path: str    # Same as id; kept explicit for readability.
    abs_path: str    # Absolute path on disk (used to open the file).
    ext: str         # Lowercase extension including dot (e.g. ".mp4").
    is_video: bool   # True when the file is a video type.
    section: str     # Section display name.


@dataclass
class CourseSection:
    """A section folder (or a virtual section) containing trackable items."""

    name: str        # Display name (folder name).
    rel_path: str    # Folder name relative to course root ("" for root-level virtual section).
    abs_path: str    # Absolute folder path.
    items: List[CourseItem] = field(default_factory=list)


def _leading_number_sort_key(text: str) -> tuple:
    """Sort key that respects leading numbers like '1.', '2.', '10.'.

    Examples:
        '2. Intro'  -> (0, 2, -1, '2. intro')
        '10. LIMIT' -> (0, 10, -1, '10. limit')
        'notes'     -> (1, 0, 0, 'notes')   (no leading number -> after numbered items)
    """
    match = re.match(r"\s*(\d+)(?:\.(\d+))?", text)
    if match:
        primary = int(match.group(1))
        secondary = int(match.group(2)) if match.group(2) is not None else -1
        return (0, primary, secondary, text.lower())
    return (1, 0, 0, text.lower())


def _is_tracked_file(filename: str) -> bool:
    return os.path.splitext(filename)[1].lower() in TRACKED_EXTENSIONS


def scan_course(course_root: str) -> List[CourseSection]:
    """Scan *course_root* and return a list of CourseSection objects.

    Returns an empty list if the folder does not exist or cannot be read.
    """
    sections: List[CourseSection] = []
    if not os.path.isdir(course_root):
        return sections

    try:
        root_entries = os.listdir(course_root)
    except OSError:
        return sections

    # Collect immediate subdirectories (sections).
    dir_names = [
        entry for entry in root_entries
        if os.path.isdir(os.path.join(course_root, entry))
    ]
    dir_names.sort(key=_leading_number_sort_key)

    # Build sections from subdirectories.
    for dir_name in dir_names:
        abs_dir = os.path.join(course_root, dir_name)
        items = _scan_folder_for_items(abs_dir, section_name=dir_name, rel_dir=dir_name)
        sections.append(
            CourseSection(
                name=dir_name,
                rel_path=dir_name.replace("\\", "/"),
                abs_path=abs_dir,
                items=items,
            )
        )

    # Also pick up tracked files placed directly in the course root.
    # If there are section folders, show root files in a virtual "(Course Files)" section.
    # If there are no section folders, show them as a single section named after the course.
    root_files = [
        f for f in root_entries
        if os.path.isfile(os.path.join(course_root, f)) and _is_tracked_file(f)
    ]
    if root_files:
        root_files.sort(key=_leading_number_sort_key)
        root_items = _items_from_filenames(course_root, "", root_files, "(Course Files)" if dir_names else (os.path.basename(course_root.rstrip("\\/")) or course_root))
        if dir_names:
            sections.insert(
                0,
                CourseSection(
                    name="(Course Files)",
                    rel_path="",
                    abs_path=course_root,
                    items=root_items,
                ),
            )
        else:
            sections.append(
                CourseSection(
                    name=os.path.basename(course_root.rstrip("\\/")) or course_root,
                    rel_path="",
                    abs_path=course_root,
                    items=root_items,
                )
            )

    return sections


def _scan_folder_for_items(abs_dir: str, section_name: str, rel_dir: str) -> List[CourseItem]:
    """Return tracked items from a single section folder."""
    try:
        entries = os.listdir(abs_dir)
    except OSError:
        entries = []

    filenames = [
        f for f in entries
        if os.path.isfile(os.path.join(abs_dir, f)) and _is_tracked_file(f)
    ]
    filenames.sort(key=_leading_number_sort_key)
    return _items_from_filenames(abs_dir, rel_dir, filenames, section_name)


def _items_from_filenames(abs_dir: str, rel_dir: str, filenames: List[str], section_name: str) -> List[CourseItem]:
    items: List[CourseItem] = []
    for filename in filenames:
        ext = os.path.splitext(filename)[1].lower()
        rel_path = filename if not rel_dir else f"{rel_dir}/{filename}"
        rel_path = rel_path.replace("\\", "/")
        items.append(
            CourseItem(
                id=rel_path,
                name=filename,
                rel_path=rel_path,
                abs_path=os.path.join(abs_dir, filename),
                ext=ext,
                is_video=ext in VIDEO_EXTENSIONS,
                section=section_name,
            )
        )
    return items
