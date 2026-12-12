# Course Tracker (Dark Modern Version) — Full Documentation

This document explains how the app works, how it is structured, how data is stored, and how to safely modify or extend it in the future. It is written so you can come back later and create new versions confidently.

---

## 1. Purpose

This project is a **Windows desktop app** (Python + Tkinter) for tracking progress through local course folders.

It was designed for a course layout like this:

```text
C:\Courses\ The Complete SQL Bootcamp 
├── 01. Course Introduction
│     1. Welcome Message.html
│     2. Introduction.mp4
│     2. Introduction.vtt
│     ...
├── 02. SQL Statement Fundamentals
│     1. Overview of Challenges!.mp4
│     ...
└── 03. GROUP BY Statements
      ...
```

The app lets you:
- add multiple courses,
- see sections and lessons in order,
- check off completed items,
- write notes for videos and sections,
- save progress inside each course folder.

---

## 2. Features (current version)

### Course management
- Add multiple course folders.
- Switch courses with a single click.
- Remove a course from the app list (does **not** delete course files).
- Open the current course folder in Windows Explorer.
- Refresh/rescan the current course.

### Tracking
- Scans one level of section folders.
- Tracks file types: `.mp4`, `.pdf`, `.docx`, `.html`.
- Supports manually added **custom items** (name + optional file/folder path).
- Manual checkbox completion (no auto-complete).
- Progress shown as `X/Y items done (Z%)`:
  - overall progress
  - per-section progress
- Progress counts **all tracked items** (including custom items).

### Notes
- Notes are supported for:
  - **videos** (per video)
  - **sections** (per section)
- Notes are **not** stored for PDF/DOCX/HTML/custom items in this version.
- Notes are saved in the course's `course_progress.json`.

### Opening files
- Clicking an item name (or the **Open** button) opens it with the default Windows application.
- Custom items with a path can also be opened.
- Custom items with no path do nothing when opened.

### UI
- Dark modern theme (dark palette, styled ttk widgets, card layout).
- Sidebar course list.
- Progress bars (overall + per section).
- Scrollable content area.
- Simple hover feedback on item rows.

---

## 3. Project structure

```text
dark-modern-version/
  main.py            # GUI application (Tkinter) + app logic
  scanner.py         # Course folder scanning / ordering / item model
  storage.py         # JSON load/save helpers (atomic writes)
  requirements.txt   # Dependency notes (runtime uses stdlib; PyInstaller for builds)
  build_exe.bat      # Windows build script for PyInstaller
  README.md          # Quick start / usage summary
  DOCUMENTATION.md   # This detailed documentation
```

### Runtime-generated files (not source code)
- `config.json` — created next to `main.py` (or next to the EXE). Stores app-level settings.
- `__pycache__/` — Python bytecode cache (can be ignored/deleted).

### Per-course generated file (stored in the course folder)
- `course_progress.json` — created inside the selected course root folder. Stores progress and notes for that course.

---

## 4. Requirements and how to run

## 4.1 Requirements
- Windows (the app uses `os.startfile()` to open files/folders).
- Python 3.10+ recommended.
- Tkinter (included with standard Windows Python installer from python.org).

No third-party packages are required to run the app.

## 4.2 Run from source
From PowerShell or Command Prompt:

```bat
cd /d "S:\course tracker\dark-modern-version"
py -3 main.py
```

## 4.3 Build a Windows EXE
Install PyInstaller:

```bat
py -3 -m pip install -r requirements.txt
```

Build:

```bat
cd /d "S:\course tracker\dark-modern-version"
build_exe.bat
```

Result:

```text
dist\CourseTracker.exe
```

Notes:
- Build on a Windows machine.
- The EXE uses the folder it lives in for `config.json`.
- Each course still stores its own `course_progress.json` in that course's root folder.

---

## 5. Architecture overview

The app is intentionally small and split into 3 Python modules:

1. **`scanner.py` (data discovery)**
   - Reads the course folder structure from disk.
   - Produces section/item objects.
   - Knows which file types are tracked and how to sort them.

2. **`storage.py` (persistence)**
   - Loads/saves JSON safely.
   - Uses atomic writes to reduce corruption risk.

3. **`main.py` (UI + application logic)**
   - Loads config and progress.
   - Renders the interface.
   - Handles user actions (add course, toggle checkbox, edit notes, add custom item, open files).
   - Calls `scanner.py` to refresh the view.
   - Calls `storage.py` through helper functions to persist data.

This separation makes it easier to change the UI without breaking scanning/storage, and vice versa.

---

## 6. Module details

## 6.1 `storage.py`

### Responsibility
Low-level JSON persistence with safe defaults.

### Functions
- `load_json(path, default)`
  - Returns parsed JSON data.
  - If the file does not exist or JSON is invalid, returns `default`.
  - Uses `utf-8-sig` when reading (tolerates BOM).

- `save_json(path, data)`
  - Writes JSON atomically.
  - Creates parent folder if needed.
  - Writes to a temp file in the same directory, then replaces the target with `os.replace()`.

### Why atomic writes matter
If the app crashes or is closed while saving, atomic replacement prevents leaving a half-written `course_progress.json`.

---

## 6.2 `scanner.py`

### Responsibility
Scan a course folder and return ordered sections/items.

### Constants
- `TRACKED_EXTENSIONS = {".mp4", ".pdf", ".docx", ".html"}`
  - Files with these extensions are shown/tracked.
- `VIDEO_EXTENSIONS = {".mp4"}`
  - Items considered videos (get a note button).

### Data classes
- `CourseItem`
  - `id`: relative path from course root (forward slashes), used as the progress key
  - `name`: filename
  - `rel_path`: same as `id`
  - `abs_path`: absolute path on disk
  - `ext`: lowercase extension (e.g. `.mp4`)
  - `is_video`: bool
  - `section`: section display name

- `CourseSection`
  - `name`: section display name
  - `rel_path`: folder name relative to course root (or `""`)
  - `abs_path`: absolute folder path
  - `items`: list of `CourseItem`

### Key functions
- `scan_course(course_root)`
  - Main entry point.
  - Returns `List[CourseSection]`.
  - Handles:
    - missing/unreadable folder -> empty list
    - one level of section folders
    - tracked files directly in the root

- `_leading_number_sort_key(text)`
  - Sorts by leading number (e.g. `1, 2, 10`) instead of plain alphabetical order.
  - Falls back to case-insensitive name sort when no number exists.

- `_is_tracked_file(filename)`
  - Checks extension against `TRACKED_EXTENSIONS`.

### Scan rules (important)
- Only **immediate subfolders** of the course root are treated as sections.
- Only files **directly inside** those section folders are scanned (no deep recursion).
- Root-level tracked files are also supported:
  - if section folders exist, they appear under a virtual section named `(Course Files)`
  - if no section folders exist, root files are returned as a single section named after the course folder

### Item IDs (very important)
The item ID is the file's **relative path from the course root** using forward slashes, for example:

```text
01. Course Introduction/2. Introduction.mp4
```

This ID is used as the key in `course_progress.json`. If the file is renamed or moved, the ID changes.

---

## 6.3 `main.py`

### Responsibility
The main application: UI, state, event handling, and persistence orchestration.

### Major areas

#### Constants / palette
- App constants (`APP_NAME`, file names, etc.)
- `P` color palette dictionary (dark theme tokens)

#### Path/config helpers
- `app_dir()` — returns where `config.json` is stored
  - source run: folder containing `main.py`
  - frozen EXE: folder containing the EXE
- `config_path()`, `load_config()`, `save_config()`

#### Progress helpers
- `default_progress()`
- `load_progress(course_root)`
- `save_progress(course_root, data)`

#### Utility helpers
- `open_path(path)` (Windows `os.startfile`)
- `pct(done, total)`
- `fmt_progress(done, total)`

#### UI classes
- `NoteDialog` — modal dialog to edit a note
- `AddCustomItemDialog` — modal dialog to add a custom item
- `ScrollableFrame` — canvas + frame + scrollbar container
- `_FakeSection` — small helper for sections that exist only in saved custom items
- `CourseTrackerApp` — main window and app logic

#### Entry point
- `main()` creates `CourseTrackerApp` and starts `mainloop()`

---

## 7. Data files and schemas

## 7.1 `config.json` (app-level)

**Location:** next to `main.py` (or next to the `.exe`)

**Purpose:** remembers which courses you added and which one was last opened.

### Schema (current)

```json
{
  "courses": [
    "G:\\Courses\\Course A",
    "G:\\Courses\\Course B"
  ],
  "last_course": "G:\\Courses\\Course A"
}
```

### Fields
- `courses` (string[]) — list of course root folder paths.
- `last_course` (string) — last opened course path.

### Notes
- The app normalizes paths with `os.path.normpath()`.
- Duplicates are removed case-insensitively.

---

## 7.2 `course_progress.json` (per course, source of truth)

**Location:** inside the selected course root folder

Example:
```text
G:\Courses\Udemy - SQL Bootcamp\course_progress.json
```

**Purpose:** stores progress and notes for that specific course.

### Schema (current)

```json
{
  "version": 1,
  "items": {
    "01. Course Introduction/2. Introduction.mp4": {
      "done": true,
      "note": "Watched this. Good overview."
    },
    "01. Course Introduction/1. Welcome Message.html": {
      "done": true
    }
  },
  "sections": {
    "01. Course Introduction": {
      "note": "Start here. Setup notes..."
    }
  },
  "custom_items": [
    {
      "id": "custom:9f7f4c8f4c1d4b8b9f1f2e3a4b5c6d7e",
      "section": "03. GROUP BY Statements",
      "name": "Practice exercises",
      "path": "G:\\Courses\\...\\03. GROUP BY Statements\\practice.sql",
      "done": false
    }
  ]
}
```

### Fields

#### Top-level
- `version` (number) — schema version (currently `1`).
- `items` (object/map) — keyed by scanned item ID (relative file path).
- `sections` (object/map) — keyed by section name.
- `custom_items` (array) — manually added items.

#### `items[<item_id>]`
- `done` (boolean) — whether the item is completed.
- `note` (string, optional) — note text (used for videos in the UI).

#### `sections[<section_name>]`
- `note` (string) — section note.

#### `custom_items[]`
- `id` (string) — unique custom item ID (prefixed with `custom:`).
- `section` (string) — section name the item belongs to.
- `name` (string) — display name.
- `path` (string) — optional absolute file/folder path.
- `done` (boolean) — completion state.

### Important behavior
- The file is created/updated when you make changes (toggle, save note, add/delete custom item).
- Unknown/missing fields are tolerated (the code uses defaults).
- The app rewrites the file in a normalized form when saving.

---

## 8. How scanning and progress matching work

## 8.1 Scanning
On load/refresh, the app:
1. Reads the selected course folder from disk (`scanner.scan_course()`).
2. Loads saved progress (`course_progress.json`).
3. Renders sections and items.

The UI is driven by the **current scan result** plus saved progress/custom items.

## 8.2 Matching saved progress to files
For scanned files, progress is looked up by `item.id` (relative path).

Example:
- File: `02. SQL Statement Fundamentals/10. SELECT WHERE - Part Two.mp4`
- Progress key: `02. SQL Statement Fundamentals/10. SELECT WHERE - Part Two.mp4`

This is simple and stable as long as file names/folders do not change.

## 8.3 What happens if files change?
- **Renamed/moved file:** appears as a new unchecked item (old progress remains under the old key).
- **Deleted file:** no longer scanned, so it disappears from the UI (its old saved entry may remain in JSON).
- **New file added:** appears automatically on refresh/load.

This is a deliberate tradeoff for simplicity.

---

## 9. UI design (dark modern) and how it is built

## 9.1 Toolkit
The app uses **Tkinter + ttk** (standard library).

- `tk` widgets are used for layout/colors in many places (Frames, Labels, Listbox, Text).
- `ttk` widgets are used for styled controls (Buttons, Progressbar, Combobox, Scrollbar, Checkbutton).

## 9.2 Theme
The app uses the ttk `clam` theme when available because it is easier to style consistently than the default Windows theme.

## 9.3 Color palette
All main colors are defined in the `P` dictionary near the top of `main.py`.

Examples:
- `P["app_bg"]` — main background
- `P["sidebar"]` — sidebar background
- `P["surface"]` — cards
- `P["accent"]` — primary accent
- `P["text"]` / `P["muted"]` — text colors

To restyle the app, start by editing `P`.

## 9.4 Main layout
- **Left sidebar**: course list + actions (add/remove/open/refresh)
- **Main area**:
  - header (course name + path)
  - overall progress card (progress bar + totals)
  - scrollable section cards
- **Status bar**: shows load/save/config messages

## 9.5 Section cards
Each section card shows:
- section name
- section progress (`X/Y items done`)
- progress bar + percent
- `Section note` button
- note preview (if present)
- tracked items and custom items

## 9.6 Dialogs
- `NoteDialog`: multiline text editor for a note
- `AddCustomItemDialog`: section picker + name + optional path

---

## 10. Important implementation details

## 10.1 Windows-only behavior
`open_path()` uses `os.startfile()`, which is Windows-specific. This is why the app is currently Windows-only.

## 10.2 Config and progress are saved on changes
The app saves:
- config when courses are added/removed/selected
- course progress when a checkbox changes, a note is saved, or a custom item is added/deleted

This means you usually do not need a manual "Save" button.

## 10.3 Atomic JSON writes
`storage.save_json()` writes to a temp file and replaces the target file. This protects against partial writes.

## 10.4 Sorting by leading number
Both sections and files are sorted using a number-aware key (`_leading_number_sort_key`) so `10` comes after `2`.

## 10.5 Custom items
Custom items are stored in `course_progress.json` under `custom_items`.

- They can be attached to any section name.
- They count toward progress.
- They may optionally include a file/folder path.
- They can be deleted from the UI.

A custom item ID is generated as `custom:<uuid_hex>`.

## 10.6 Section notes
Section notes are stored by section display name in `progress["sections"][section_name]["note"]`.

## 10.7 Video notes
Video notes are stored by scanned file ID in `progress["items"][item_id]["note"]`.
Only items with `is_video == True` show a note button in the UI.

## 10.8 Scroll wheel handling
`ScrollableFrame` binds mouse wheel events and scrolls only when the mouse pointer is over the scroll area. This prevents unwanted scrolling interactions outside the content area.

## 10.9 Hover effect limitation
The row hover effect is implemented with Tkinter event bindings and background color changes. It gives visual feedback, but ttk widgets inside the row (like buttons) keep their ttk styling.

---

## 11. How to customize / extend the app

This section is the most useful for future versions.

## 11.1 Change tracked file types
In `scanner.py`:

```python
TRACKED_EXTENSIONS = {".mp4", ".pdf", ".docx", ".html"}
VIDEO_EXTENSIONS = {".mp4"}
```

Examples:
- Add MKV videos: add `".mkv"` to both sets (or just to tracked if you don't want video notes).
- Track `.txt` files: add `".txt"` to `TRACKED_EXTENSIONS`.

You may also want to update:
- badge colors in `main.py` (`_render_file_item`)
- README/docs text

## 11.2 Change the color theme
In `main.py`, edit the `P` palette.

Recommended approach:
- copy `main.py` to a new version folder
- change only palette values first
- test contrast/readability (text, muted text, selected rows, buttons)

## 11.3 Add notes for PDFs/HTML/DOCX too
Currently note buttons are shown only for videos (`if item.is_video:` in `main.py`).

To support notes for all tracked files:
1. In `main.py`, show the note button for every file item (or for selected extensions).
2. Keep using `_item_state(item.id)["note"]` (same storage shape).
3. Optionally rename dialog text from "Video note" to "Item note".

No schema change is required because `items[<id>].note` already works.

## 11.4 Add a "notes" field for custom items
Current schema stores custom item `done` but no custom note.

To add it:
1. Extend normalization in `load_progress()` to keep a `note` field.
2. Add a Note button in `_render_custom_item()`.
3. Save note into the custom item dict.
4. (Optional) bump `version` to `2` and keep backward compatibility.

## 11.5 Support deeper folder nesting
Current scanner only reads one level of section folders.

To support nested folders, you would need to redesign `scanner.scan_course()` (e.g. recursive walk) and decide how to:
- name sections
- build stable IDs
- display hierarchy in the UI

This is a larger change; keep the old version as backup.

## 11.6 Change where config is stored
`app_dir()` decides config location. You could change it to:
- `%APPDATA%` (per-user settings)
- a custom path

Be careful not to break the "portable EXE" behavior unless intended.

## 11.7 Add search / filters
Possible future UI features:
- search box (filter by file name)
- "show incomplete only" toggle
- "videos only" filter

These can be implemented in `main.py` by filtering `rendered_sections` / items before rendering.

## 11.8 Add export/import
You can export progress by copying `course_progress.json` (already in the course folder).
A future feature could add buttons to:
- export notes to `.txt` / `.md`
- import/merge progress

## 11.9 Improve rename/move resilience
Current IDs are path-based. To handle renames better, you could store extra metadata (size/mtime/hash) and attempt matching. This adds complexity and should be versioned carefully.

---

## 12. Creating multiple versions safely (recommended workflow)

Since you want multiple versions in the future, use this process:

1. **Copy the whole folder** (e.g. `dark-modern-version` -> `dark-modern-v2`).
2. Make changes in the new folder only.
3. Update `APP_VERSION` in `main.py` (and README title/notes).
4. Keep `course_progress.json` schema backward-compatible when possible.
5. If you change the schema:
   - bump the `version` field
   - write migration/default-handling code in `load_progress()`
   - test opening old `course_progress.json` files
6. Run a syntax check:
   ```bat
   py -3 -m py_compile main.py scanner.py storage.py
   ```
7. Test manually:
   - add course
   - toggle items
   - save video note
   - save section note
   - add/delete custom item
   - close/reopen app and confirm data persists

### Tip: keep data compatibility
Because progress is stored in each course folder, different app versions can share the same course progress file if the schema stays compatible. That is convenient, but be careful with breaking changes.

---

## 13. Manual test checklist

Use this checklist after edits:

- [ ] App launches without errors
- [ ] Add course folder works
- [ ] Sections appear in numeric order
- [ ] Items appear in numeric order
- [ ] MP4/PDF/DOCX/HTML files are listed
- [ ] Clicking item opens it in default Windows app
- [ ] Checkbox state persists after restart
- [ ] Video note saves and persists
- [ ] Section note saves and persists
- [ ] Custom item add/delete works
- [ ] Overall and section percentages update correctly
- [ ] `config.json` is created next to app
- [ ] `course_progress.json` is created in course root

---

## 14. Known limitations

- **Windows-only** (uses `os.startfile`).
- **One-level section scan** (no deep nested lesson folders).
- **Path-based item IDs**: renaming/moving a file breaks the link to old saved progress.
- **No note for non-video files/custom items** (by design in this version).
- **Tkinter styling limits**: some widget behaviors/colors depend on the Windows/ttk theme.
- **No automatic tests** yet (manual testing only).

---

## 15. Troubleshooting

## App does not start
- Make sure Python is installed and Tkinter is available.
- Run from terminal to see the error:
  ```bat
  py -3 main.py
  ```

## A course folder shows "not found"
- The folder may have been moved/renamed.
- Remove it from the list and add the new path.

## Progress did not save
- Check that you have write permission to the course folder.
- The app saves progress in `course_progress.json` inside the course root.

## File opens but wrong app is used
- Windows default app association controls this. Change the default app in Windows settings.

## Item lost its checkbox/note after rename
- This happens because the saved key is the old relative path.
- Re-check the new item and copy the note if needed.

---

## 16. Design decisions (why it is built this way)

- **Tkinter**: no external UI dependency, easy to run on Windows with standard Python.
- **JSON files**: human-readable, easy to inspect/edit/debug.
- **Per-course `course_progress.json`**: progress stays with the course folder (portable with the course).
- **Separate `config.json`**: app-level settings stay with the app, not inside every course.
- **Atomic writes**: safer persistence.
- **Simple scanner (one level)**: matches the target course structure and keeps logic predictable.
- **Path-based IDs**: simple and transparent; easy to debug in JSON.

---

## 17. Suggested next improvements (future versions)

- Add note support for all tracked files (not only videos).
- Add a search/filter box.
- Add "hide completed" toggle.
- Add right-click context menu (open folder, copy path, mark done).
- Add keyboard shortcuts.
- Add light/dark theme switch.
- Add export notes to Markdown.
- Add migration support for renamed files.
- Add automated tests for scanner/storage logic.

---

## 18. Quick reference

### Run
```bat
cd /d "S:\course tracker\dark-modern-version"
py -3 main.py
```

### Build EXE
```bat
py -3 -m pip install -r requirements.txt
build_exe.bat
```

### Data locations
- App config: `./config.json` (next to app/EXE)
- Course progress: `<course_root>/course_progress.json`
