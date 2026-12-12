# Course Tracker

A modern dark-mode desktop app for tracking progress through local course folders on Windows.

> **Created by:** OpenCode (an AI assistant), at the request of the project owner.

## Overview

Course Tracker helps you keep track of video courses stored on your computer (for example, downloaded course folders with section directories). You can add multiple courses, mark items as completed, write notes, and see your overall progress.

## Features

- **Dark modern UI** (Tkinter desktop app)
- **Multiple courses**: add several course folders and switch between them with one click
- **Automatic scanning** of course folders (one level of section folders)
- **Tracks file types**: `.mp4`, `.pdf`, `.docx`, `.html`
- **Custom items**: add your own items (projects, quizzes, assignments, etc.) with an optional file/folder path
- **Manual checkboxes** for completion tracking
- **Progress display**: `X/Y items done (Z%)` overall and per section
- **Notes**:
  - per-video notes
  - per-section notes
- **Open files quickly**: click an item to open it with the default Windows app
- **Portable course progress**: progress is saved inside each course folder as `course_progress.json`
- **App settings saved locally**: course list and last opened course are saved in `config.json` next to the app

## Screenshots

_No screenshots included yet. You can add screenshots here after running the app._

## Requirements

- **Windows** (uses the default Windows file opener)
- **Python 3.10+** recommended
- **Tkinter** (included with the standard Python installer from python.org)

No third-party Python packages are required to run the app.

## Run from source

1. Clone or download this repository.
2. Open a terminal in the project folder.
3. Run:

```bat
py -3 main.py
```

## Build a Windows EXE (optional)

If you want a standalone `.exe`:

1. Install PyInstaller:

```bat
py -3 -m pip install -r requirements.txt
```

2. Build:

```bat
build_exe.bat
```

3. The executable will be created at:

```text
dist\CourseTracker.exe
```

When you run the EXE, `config.json` will be created next to the EXE.

## How it works

### Expected course folder structure

The app is designed for a structure like this:

```text
<course-root>/
  01. Course Introduction/
    1. Welcome Message.html
    2. Introduction.mp4
    2. Introduction.vtt
    3. Course Curriculum Overview.mp4
  02. SQL Statement Fundamentals/
    1. Overview of Challenges!.mp4
    2. SELECT Statement.mp4
  03. GROUP BY Statements/
    1. Introduction to GROUP BY.mp4
```

The scanner reads:
- the course root
- one level of section folders
- tracked files inside those section folders

Items are sorted by the leading number in their names (so `2` comes before `10`).

## Data storage

### App config (`config.json`)

Stored next to `main.py` (or next to the built EXE).

Contains:
- the list of course folders you added
- the last opened course

### Course progress (`course_progress.json`)

Stored in the **root of each course folder**.

Contains:
- item completion status (checkboxes)
- video notes
- section notes
- custom items

This makes course progress portable with the course folder.

## Project structure

```text
.
  main.py             # GUI app (Tkinter)
  scanner.py          # Course folder scanning and sorting
  storage.py          # JSON load/save helpers (atomic writes)
  requirements.txt    # Build dependency notes
  build_exe.bat       # Windows build script (PyInstaller)
  README.md
  DOCUMENTATION.md
  LICENSE
  .gitignore
```

## Notes / limitations

- Windows-only (currently uses `os.startfile()` to open files/folders).
- Scans one level of section folders (not deep recursive scanning).
- Progress is linked to a file's relative path. If you rename or move a file, it will appear as a new item.
- Notes are currently supported for videos and sections.

## Documentation

For detailed technical documentation (architecture, JSON schema, and extension guide), see [DOCUMENTATION.md](DOCUMENTATION.md).

## License

This project is released under the MIT License. See [LICENSE](LICENSE).
