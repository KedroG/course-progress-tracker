import os
import sys
import uuid
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from scanner import scan_course
from storage import load_json, save_json

APP_NAME = "Course Tracker"
APP_VERSION = "1.0.0"
CONFIG_FILE = "config.json"
PROGRESS_FILE = "course_progress.json"

# ---------------------------------------------------------------------------
# Dark theme palette
# ---------------------------------------------------------------------------
# Centralized color tokens. Change these to restyle the whole app.
P = {
    "app_bg":       "#0F172A",  # main window background
    "sidebar":      "#111C2E",  # sidebar background
    "sidebar_2":    "#16243A",  # sidebar list / inputs
    "sidebar_sel":  "#243A5A",  # selected course row
    "sidebar_text": "#EAF1FB",  # primary text on sidebar
    "sidebar_muted":"#9AAAC2",  # secondary text on sidebar
    "surface":      "#182235",  # cards / panels
    "surface_2":    "#1D2A40",  # slightly lighter surface
    "surface_3":    "#22314A",  # hover / inputs
    "border":       "#2C3E59",  # subtle borders
    "border_soft":  "#22324A",
    "text":         "#E6EDF7",  # primary text
    "muted":        "#93A4BC",  # secondary text
    "muted_2":      "#7F90A8",
    "accent":       "#6C8BFF",  # primary accent (indigo-blue)
    "accent_hover": "#5A7AF2",
    "accent_soft":  "#22345E",  # accent tint background
    "success":      "#34D399",  # done / positive
    "success_soft": "#163B34",
    "warn":         "#FBBF24",
    "danger":       "#F87171",
    "danger_soft":  "#3A2028",
    "input_bg":     "#111B2B",
    "white":        "#FFFFFF",
}


def app_dir() -> str:
    """Return the folder where config should be stored.

    - When running as a PyInstaller EXE: the EXE's folder.
    - When running as source: this file's folder.
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def config_path() -> str:
    return os.path.join(app_dir(), CONFIG_FILE)


def load_config() -> dict:
    data = load_json(config_path(), {})
    if not isinstance(data, dict):
        data = {}
    data.setdefault("courses", [])
    data.setdefault("last_course", "")

    # Normalize course paths and remove duplicates (case-insensitive on Windows).
    courses: list[str] = []
    seen: set[str] = set()
    for p in data.get("courses", []):
        if isinstance(p, str):
            norm = os.path.normpath(p)
            key = norm.lower()
            if norm and key not in seen:
                seen.add(key)
                courses.append(norm)
    data["courses"] = courses

    last = data.get("last_course", "")
    data["last_course"] = os.path.normpath(last) if isinstance(last, str) and last else ""
    return data


def save_config(cfg: dict) -> None:
    save_json(config_path(), cfg)


def default_progress() -> dict:
    return {"version": 1, "items": {}, "sections": {}, "custom_items": []}


def load_progress(course_root: str) -> dict:
    """Load per-course progress from <course_root>/course_progress.json."""
    path = os.path.join(course_root, PROGRESS_FILE)
    data = load_json(path, default_progress())
    if not isinstance(data, dict):
        data = default_progress()

    data.setdefault("version", 1)
    data.setdefault("items", {})
    data.setdefault("sections", {})
    data.setdefault("custom_items", [])

    if not isinstance(data.get("items"), dict):
        data["items"] = {}
    if not isinstance(data.get("sections"), dict):
        data["sections"] = {}
    if not isinstance(data.get("custom_items"), list):
        data["custom_items"] = []

    # Normalize custom items so the UI can rely on the shape.
    cleaned: list[dict] = []
    for ci in data["custom_items"]:
        if not isinstance(ci, dict):
            continue
        name = str(ci.get("name", "")).strip()
        section = str(ci.get("section", "")).strip()
        if not name:
            continue
        cid = str(ci.get("id", "")).strip() or f"custom:{uuid.uuid4().hex}"
        raw_path = ci.get("path", "")
        path_val = str(raw_path).strip() if isinstance(raw_path, (str, int, float)) else ""
        cleaned.append(
            {
                "id": cid,
                "section": section,
                "name": name,
                "path": path_val,
                "done": bool(ci.get("done", False)),
            }
        )
    data["custom_items"] = cleaned
    return data


def save_progress(course_root: str, data: dict) -> None:
    save_json(os.path.join(course_root, PROGRESS_FILE), data)


def open_path(path: str) -> None:
    """Open a file or folder with the default Windows application."""
    if not path:
        return
    if not os.path.exists(path):
        messagebox.showerror("Not found", f"File or folder not found:\n{path}")
        return
    try:
        os.startfile(path)  # type: ignore[attr-defined]  # Windows-only
    except Exception as e:
        messagebox.showerror("Open failed", f"Could not open:\n{path}\n\n{e}")


def pct(done: int, total: int) -> int:
    if total <= 0:
        return 0
    return int(round((done / total) * 100))


def fmt_progress(done: int, total: int) -> str:
    return f"{done}/{total} items done ({pct(done, total)}%)"

class NoteDialog(tk.Toplevel):
    """Modal dialog for editing a video note or a section note."""

    def __init__(self, parent: tk.Tk, title: str, subtitle: str, initial: str):
        super().__init__(parent)
        self.title(title)
        self.geometry("780x440")
        self.minsize(520, 300)
        self.configure(bg=P["app_bg"])
        self.transient(parent)
        self.grab_set()
        self.result: str | None = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        header = tk.Frame(self, bg=P["app_bg"])
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 0))
        tk.Label(header, text=title, bg=P["app_bg"], fg=P["text"], font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(header, text=subtitle, bg=P["app_bg"], fg=P["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 0))

        card = tk.Frame(self, bg=P["surface"], highlightbackground=P["border"], highlightthickness=1, bd=0)
        card.grid(row=1, column=0, sticky="nsew", padx=18, pady=14)
        card.columnconfigure(0, weight=1)
        card.rowconfigure(0, weight=1)

        self.text = tk.Text(
            card,
            wrap="word",
            font=("Segoe UI", 10),
            undo=True,
            bd=0,
            relief="flat",
            padx=14,
            pady=12,
            bg=P["surface"],
            fg=P["text"],
            insertbackground=P["text"],
            selectbackground=P["accent_soft"],
            selectforeground=P["text"],
        )
        self.text.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(card, orient="vertical", command=self.text.yview, style="Dark.Vertical.TScrollbar")
        scroll.grid(row=0, column=1, sticky="ns")
        self.text.configure(yscrollcommand=scroll.set)
        self.text.insert("1.0", initial or "")

        btns = tk.Frame(self, bg=P["app_bg"])
        btns.grid(row=2, column=0, sticky="e", padx=18, pady=(0, 16))
        ttk.Button(btns, text="Cancel", command=self._cancel, style="Ghost.TButton").pack(side="right", padx=(8, 0))
        ttk.Button(btns, text="Save note", command=self._save, style="Accent.TButton").pack(side="right")

        self.bind("<Escape>", lambda _e: self._cancel())
        self.bind("<Control-Return>", lambda _e: self._save())
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.text.focus_set()

    def _save(self) -> None:
        self.result = self.text.get("1.0", "end-1c")
        self.destroy()

    def _cancel(self) -> None:
        self.result = None
        self.destroy()


class AddCustomItemDialog(tk.Toplevel):
    """Modal dialog for adding a custom trackable item to a section."""

    def __init__(self, parent: tk.Tk, sections: list[str]):
        super().__init__(parent)
        self.title("Add custom item")
        self.geometry("700x320")
        self.resizable(False, False)
        self.configure(bg=P["app_bg"])
        self.transient(parent)
        self.grab_set()
        self.result: dict | None = None

        outer = tk.Frame(self, bg=P["app_bg"], padx=18, pady=16)
        outer.pack(fill="both", expand=True)
        tk.Label(outer, text="Add a custom item", bg=P["app_bg"], fg=P["text"], font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(
            outer,
            text="Track a project, assignment, quiz, or anything else you want to complete.",
            bg=P["app_bg"],
            fg=P["muted"],
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(3, 12))

        card = tk.Frame(outer, bg=P["surface"], highlightbackground=P["border"], highlightthickness=1, bd=0, padx=16, pady=14)
        card.pack(fill="x")
        card.columnconfigure(1, weight=1)

        self._label(card, "Section", 0)
        self.section_var = tk.StringVar(value=sections[0] if sections else "")
        self.section_combo = ttk.Combobox(card, textvariable=self.section_var, values=sections, state="readonly", style="Dark.TCombobox")
        self.section_combo.grid(row=0, column=1, sticky="ew", pady=7)

        self._label(card, "Name", 1)
        self.name_var = tk.StringVar()
        name_entry = ttk.Entry(card, textvariable=self.name_var, style="Dark.TEntry")
        name_entry.grid(row=1, column=1, sticky="ew", pady=7)
        name_entry.focus_set()

        self._label(card, "Path (optional)", 2)
        path_row = tk.Frame(card, bg=P["surface"])
        path_row.grid(row=2, column=1, sticky="ew", pady=7)
        path_row.columnconfigure(0, weight=1)
        self.path_var = tk.StringVar()
        ttk.Entry(path_row, textvariable=self.path_var, style="Dark.TEntry").grid(row=0, column=0, sticky="ew")
        ttk.Button(path_row, text="File...", command=self._browse_file, style="Ghost.TButton").grid(row=0, column=1, padx=(8, 0))
        ttk.Button(path_row, text="Folder...", command=self._browse_folder, style="Ghost.TButton").grid(row=0, column=2, padx=(6, 0))

        btns = tk.Frame(outer, bg=P["app_bg"])
        btns.pack(fill="x", pady=(14, 0))
        tk.Label(btns, text="Custom items count toward progress.", bg=P["app_bg"], fg=P["muted"], font=("Segoe UI", 9)).pack(side="left")
        ttk.Button(btns, text="Cancel", command=self.destroy, style="Ghost.TButton").pack(side="right", padx=(8, 0))
        ttk.Button(btns, text="Add item", command=self._add, style="Accent.TButton").pack(side="right")

        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Return>", lambda _e: self._add())

    def _label(self, parent: tk.Frame, text: str, row: int) -> None:
        tk.Label(parent, text=text, bg=P["surface"], fg=P["text"], font=("Segoe UI", 10)).grid(row=row, column=0, sticky="w", pady=7, padx=(0, 10))

    def _browse_file(self) -> None:
        path = filedialog.askopenfilename(title="Select file")
        if path:
            self.path_var.set(path)

    def _browse_folder(self) -> None:
        path = filedialog.askdirectory(title="Select folder")
        if path:
            self.path_var.set(path)

    def _add(self) -> None:
        name = self.name_var.get().strip()
        if not name:
            messagebox.showerror("Missing name", "Please enter a name for the custom item.", parent=self)
            return
        section = self.section_var.get().strip()
        if not section:
            messagebox.showerror("Missing section", "Please select a section.", parent=self)
            return
        self.result = {"section": section, "name": name, "path": self.path_var.get().strip()}
        self.destroy()

class ScrollableFrame(tk.Frame):
    """A vertical scrollable container.

    Use `self.inner` as the parent for content.
    """

    def __init__(self, parent: tk.Widget, bg: str = P["app_bg"]):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0, bg=bg)
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview, style="Dark.Vertical.TScrollbar")
        self.inner = tk.Frame(self.canvas, bg=bg)

        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.window_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.vsb.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.vsb.pack(side="right", fill="y")

        self.canvas.bind("<Configure>", self._on_canvas_configure)
        # Bind on the canvas; we filter by pointer position so other scrollables don't steal the wheel.
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel, add="+")

    def _on_canvas_configure(self, event: tk.Event) -> None:
        self.canvas.itemconfigure(self.window_id, width=event.width)

    def _on_mousewheel(self, event: tk.Event) -> None:
        try:
            x, y = self.canvas.winfo_pointerxy()
            x1 = self.canvas.winfo_rootx()
            y1 = self.canvas.winfo_rooty()
            x2 = x1 + self.canvas.winfo_width()
            y2 = y1 + self.canvas.winfo_height()
        except Exception:
            return
        if not (x1 <= x <= x2 and y1 <= y <= y2):
            return
        if event.delta == 0:
            return
        steps = -1 * (event.delta // 120)
        if steps:
            self.canvas.yview_scroll(steps, "units")

    def scroll_to_top(self) -> None:
        self.canvas.yview_moveto(0)


class _FakeSection:
    """Minimal section-like object used for sections that exist only in saved custom items."""

    def __init__(self, name: str, course_root: str):
        self.name = name
        self.rel_path = ""
        self.abs_path = course_root
        self.items = []

class CourseTrackerApp(tk.Tk):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1320x820")
        self.minsize(1080, 680)
        self.configure(bg=P["app_bg"])

        self.style = ttk.Style(self)
        try:
            # 'clam' is the most styleable cross-platform ttk theme.
            self.style.theme_use("clam")
        except tk.TclError:
            pass
        self._setup_styles()

        self.config_data = load_config()
        self.current_course: str | None = None
        self.progress: dict = default_progress()
        self.sections = []
        self._item_vars: dict[str, tk.BooleanVar] = {}

        self._build_ui()
        self._refresh_course_list(select_path=self.config_data.get("last_course") or None)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------
    # Styling
    # ------------------------------------------------------------------
    def _setup_styles(self) -> None:
        s = self.style
        s.configure(".", font=("Segoe UI", 10))

        # Frames / labels
        s.configure("App.TFrame", background=P["app_bg"])
        s.configure("Surface.TFrame", background=P["surface"])
        s.configure("TLabel", background=P["app_bg"], foreground=P["text"])
        s.configure("Surface.TLabel", background=P["surface"], foreground=P["text"])
        s.configure("Muted.TLabel", background=P["app_bg"], foreground=P["muted"], font=("Segoe UI", 9))
        s.configure("SurfaceMuted.TLabel", background=P["surface"], foreground=P["muted"], font=("Segoe UI", 9))
        s.configure("Title.TLabel", background=P["app_bg"], foreground=P["text"], font=("Segoe UI", 20, "bold"))
        s.configure("SectionTitle.TLabel", background=P["surface"], foreground=P["text"], font=("Segoe UI", 12, "bold"))

        # Buttons
        s.configure(
            "Accent.TButton",
            font=("Segoe UI", 10, "bold"),
            padding=(14, 8),
            background=P["accent"],
            foreground=P["white"],
            borderwidth=0,
            focusthickness=0,
        )
        s.map(
            "Accent.TButton",
            background=[("active", P["accent_hover"]), ("pressed", P["accent_hover"]), ("disabled", "#3A465C")],
            foreground=[("disabled", "#9AA6B8")],
        )

        s.configure(
            "Ghost.TButton",
            font=("Segoe UI", 10),
            padding=(10, 6),
            background=P["surface_2"],
            foreground=P["text"],
            borderwidth=0,
            focusthickness=0,
        )
        s.map(
            "Ghost.TButton",
            background=[("active", P["surface_3"]), ("pressed", P["surface_3"])],
            foreground=[("disabled", P["muted"])],
        )

        s.configure(
            "Sidebar.TButton",
            font=("Segoe UI", 10),
            padding=(10, 7),
            background="#2A3952",
            foreground=P["text"],
            borderwidth=0,
            focusthickness=0,
        )
        s.map(
            "Sidebar.TButton",
            background=[("active", "#344764"), ("pressed", "#2D405A")],
        )

        s.configure(
            "Danger.TButton",
            font=("Segoe UI", 9),
            padding=(8, 4),
            background=P["danger_soft"],
            foreground=P["danger"],
            borderwidth=0,
            focusthickness=0,
        )
        s.map("Danger.TButton", background=[("active", "#4A2832"), ("pressed", "#4A2832")])

        # Checkbutton (the indicator colors are theme-dependent; this gives a decent dark look on 'clam')
        s.configure(
            "Item.TCheckbutton",
            background=P["surface"],
            foreground=P["text"],
            indicatorcolor=P["input_bg"],
            padding=4,
        )
        s.map(
            "Item.TCheckbutton",
            background=[("active", P["surface"])],
            indicatorcolor=[("selected", P["accent"]), ("active", P["surface_3"])],
        )

        # Progressbar
        s.configure(
            "Accent.Horizontal.TProgressbar",
            troughcolor="#22314A",
            background=P["accent"],
            bordercolor="#22314A",
            lightcolor=P["accent"],
            darkcolor=P["accent"],
            thickness=10,
        )

        # Entry / Combobox
        s.configure(
            "Dark.TEntry",
            fieldbackground=P["input_bg"],
            background=P["input_bg"],
            foreground=P["text"],
            insertcolor=P["text"],
            bordercolor=P["border"],
            lightcolor=P["border"],
            darkcolor=P["border"],
            padding=6,
        )
        s.map("Dark.TEntry", fieldbackground=[("readonly", P["input_bg"])], foreground=[("readonly", P["text"])])

        s.configure(
            "Dark.TCombobox",
            fieldbackground=P["input_bg"],
            background=P["surface_2"],
            foreground=P["text"],
            arrowcolor=P["text"],
            bordercolor=P["border"],
            lightcolor=P["border"],
            darkcolor=P["border"],
            padding=6,
        )
        s.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", P["input_bg"])],
            foreground=[("readonly", P["text"])],
            selectbackground=[("readonly", P["input_bg"])],
            selectforeground=[("readonly", P["text"])],
        )
        # Combobox dropdown list colors (tkinter classic listbox)
        self.option_add("*TCombobox*Listbox.background", P["input_bg"])
        self.option_add("*TCombobox*Listbox.foreground", P["text"])
        self.option_add("*TCombobox*Listbox.selectBackground", P["sidebar_sel"])
        self.option_add("*TCombobox*Listbox.selectForeground", P["text"])

        # Scrollbar
        s.configure(
            "Dark.Vertical.TScrollbar",
            background="#3A4E68",
            troughcolor=P["app_bg"],
            bordercolor=P["app_bg"],
            arrowcolor=P["muted"],
            relief="flat",
        )
        s.map("Dark.Vertical.TScrollbar", background=[("active", "#4C6484"), ("pressed", "#5A7598")])

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=0)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()
        self._build_status_bar()

    def _build_sidebar(self) -> None:
        sidebar = tk.Frame(self, bg=P["sidebar"], width=330)
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_propagate(False)
        sidebar.columnconfigure(0, weight=1)
        sidebar.rowconfigure(5, weight=1)

        # Brand
        brand = tk.Frame(sidebar, bg=P["sidebar"])
        brand.grid(row=0, column=0, sticky="ew", padx=20, pady=(22, 6))
        tk.Label(
            brand, text="Course Tracker", bg=P["sidebar"], fg=P["sidebar_text"],
            font=("Segoe UI", 20, "bold")
        ).pack(anchor="w")
        tk.Label(
            brand, text="Your local learning progress, organized.",
            bg=P["sidebar"], fg=P["sidebar_muted"], font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(4, 0))

        # Divider
        tk.Frame(sidebar, bg=P["border"], height=1).grid(row=1, column=0, sticky="ew", padx=20, pady=(10, 14))

        tk.Label(
            sidebar, text="COURSES", bg=P["sidebar"], fg=P["sidebar_muted"],
            font=("Segoe UI", 9, "bold")
        ).grid(row=2, column=0, sticky="w", padx=20, pady=(0, 8))

        # Course list
        list_wrap = tk.Frame(sidebar, bg=P["sidebar"])
        list_wrap.grid(row=5, column=0, sticky="nsew", padx=14)
        list_wrap.rowconfigure(0, weight=1)
        list_wrap.columnconfigure(0, weight=1)

        self.course_list = tk.Listbox(
            list_wrap,
            exportselection=False,
            activestyle="none",
            font=("Segoe UI", 10),
            bg=P["sidebar_2"],
            fg=P["sidebar_text"],
            selectbackground=P["sidebar_sel"],
            selectforeground=P["white"],
            highlightthickness=1,
            highlightbackground=P["border"],
            highlightcolor=P["border"],
            bd=0,
            relief="flat",
            cursor="hand2",
        )
        self.course_list.grid(row=0, column=0, sticky="nsew")
        self.course_list.bind("<<ListboxSelect>>", self._on_course_select)

        lb_scroll = ttk.Scrollbar(list_wrap, orient="vertical", command=self.course_list.yview, style="Dark.Vertical.TScrollbar")
        lb_scroll.grid(row=0, column=1, sticky="ns")
        self.course_list.configure(yscrollcommand=lb_scroll.set)

        tk.Label(
            sidebar, text="Tip: single-click a course to open it.",
            bg=P["sidebar"], fg=P["sidebar_muted"], font=("Segoe UI", 9)
        ).grid(row=6, column=0, sticky="w", padx=20, pady=(8, 6))

        # Buttons
        btns = tk.Frame(sidebar, bg=P["sidebar"])
        btns.grid(row=7, column=0, sticky="ew", padx=14, pady=(0, 10))
        btns.columnconfigure(0, weight=1)
        ttk.Button(btns, text="+ Add course", command=self.add_course, style="Accent.TButton").grid(row=0, column=0, sticky="ew", pady=4)
        ttk.Button(btns, text="Remove selected", command=self.remove_course, style="Sidebar.TButton").grid(row=1, column=0, sticky="ew", pady=4)
        ttk.Button(btns, text="Open course folder", command=self.open_current_course_folder, style="Sidebar.TButton").grid(row=2, column=0, sticky="ew", pady=4)
        ttk.Button(btns, text="Refresh", command=self.refresh, style="Sidebar.TButton").grid(row=3, column=0, sticky="ew", pady=4)

        # Footer
        tk.Frame(sidebar, bg=P["border"], height=1).grid(row=8, column=0, sticky="ew", padx=20, pady=(6, 8))
        tk.Label(
            sidebar,
            text=f"v{APP_VERSION}  •  Data saved per course",
            bg=P["sidebar"], fg=P["muted_2"], font=("Segoe UI", 8)
        ).grid(row=9, column=0, sticky="w", padx=20, pady=(0, 16))

    def _build_main_area(self) -> None:
        main = tk.Frame(self, bg=P["app_bg"])
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(2, weight=1)

        # Header
        header = tk.Frame(main, bg=P["app_bg"])
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 10))
        header.columnconfigure(0, weight=1)

        self.course_title_var = tk.StringVar(value="No course selected")
        self.course_path_var = tk.StringVar(value="Add a course folder to start tracking your progress.")
        self.overall_var = tk.StringVar(value="")
        self.overall_pct_var = tk.StringVar(value="")

        tk.Label(header, textvariable=self.course_title_var, bg=P["app_bg"], fg=P["text"], font=("Segoe UI", 22, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        tk.Label(header, textvariable=self.course_path_var, bg=P["app_bg"], fg=P["muted"], font=("Segoe UI", 9)).grid(
            row=1, column=0, sticky="w", pady=(3, 0)
        )

        # Progress block
        progress_card = tk.Frame(main, bg=P["surface"], highlightbackground=P["border"], highlightthickness=1, bd=0)
        progress_card.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 12))
        progress_card.columnconfigure(1, weight=1)

        tk.Label(progress_card, text="Overall progress", bg=P["surface"], fg=P["muted"], font=("Segoe UI", 9, "bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(12, 0)
        )
        tk.Label(progress_card, textvariable=self.overall_pct_var, bg=P["surface"], fg=P["accent"], font=("Segoe UI", 16, "bold")).grid(
            row=0, column=2, sticky="e", padx=14, pady=(10, 0)
        )
        self.overall_bar = ttk.Progressbar(
            progress_card, style="Accent.Horizontal.TProgressbar", orient="horizontal", mode="determinate", maximum=100
        )
        self.overall_bar.grid(row=1, column=0, columnspan=3, sticky="ew", padx=14, pady=(8, 4))
        tk.Label(progress_card, textvariable=self.overall_var, bg=P["surface"], fg=P["muted"], font=("Segoe UI", 9)).grid(
            row=2, column=0, columnspan=2, sticky="w", padx=14, pady=(0, 12)
        )

        actions = tk.Frame(progress_card, bg=P["surface"])
        actions.grid(row=2, column=2, sticky="e", padx=14, pady=(0, 12))
        ttk.Button(actions, text="Add custom item", command=self.add_custom_item, style="Ghost.TButton").pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Open progress file", command=self.open_progress_file, style="Ghost.TButton").pack(side="left")

        # Scrollable content
        content_wrap = tk.Frame(main, bg=P["app_bg"])
        content_wrap.grid(row=2, column=0, sticky="nsew", padx=24, pady=(0, 14))
        content_wrap.columnconfigure(0, weight=1)
        content_wrap.rowconfigure(0, weight=1)

        self.scroll = ScrollableFrame(content_wrap, bg=P["app_bg"])
        self.scroll.grid(row=0, column=0, sticky="nsew")

    def _build_status_bar(self) -> None:
        bar = tk.Frame(self, bg=P["sidebar"], height=30)
        bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        bar.grid_propagate(False)
        self.status_var = tk.StringVar(value=f"Config: {config_path()}")
        tk.Label(
            bar, textvariable=self.status_var, bg=P["sidebar"], fg=P["sidebar_muted"],
            font=("Segoe UI", 9), anchor="w", padx=12
        ).pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    # Course management
    # ------------------------------------------------------------------
    def _refresh_course_list(self, select_path: str | None = None) -> None:
        self.course_list.delete(0, tk.END)
        for p in self.config_data.get("courses", []):
            name = os.path.basename(p.rstrip("\\/")) or p
            self.course_list.insert(tk.END, f"  {name}")

        target = select_path or self.current_course
        if target:
            target_norm = os.path.normpath(target).lower()
            for i, p in enumerate(self.config_data.get("courses", [])):
                if os.path.normpath(p).lower() == target_norm:
                    self.course_list.selection_clear(0, tk.END)
                    self.course_list.selection_set(i)
                    self.course_list.activate(i)
                    self.course_list.see(i)
                    self.load_course(p)
                    return

        if self.config_data.get("courses"):
            self.course_list.selection_set(0)
            self.load_course(self.config_data["courses"][0])
        else:
            self.current_course = None
            self.sections = []
            self.progress = default_progress()
            self._render_course()

    def add_course(self) -> None:
        folder = filedialog.askdirectory(title="Select course folder")
        if not folder:
            return
        folder = os.path.normpath(folder)
        existing = [os.path.normpath(p).lower() for p in self.config_data.get("courses", [])]
        if folder.lower() not in existing:
            self.config_data.setdefault("courses", []).append(folder)
        self.config_data["last_course"] = folder
        save_config(self.config_data)
        self._refresh_course_list(select_path=folder)
        self.status_var.set(f"Added course: {folder}")

    def remove_course(self) -> None:
        sel = self.course_list.curselection()
        if not sel:
            messagebox.showinfo("Remove course", "Select a course to remove from the list.")
            return
        idx = int(sel[0])
        path = self.config_data["courses"][idx]
        name = os.path.basename(path.rstrip("\\/")) or path
        if not messagebox.askyesno(
            "Remove course",
            f"Remove '{name}' from the app list?\n\nThis does NOT delete the course folder or its {PROGRESS_FILE} file.",
        ):
            return
        del self.config_data["courses"][idx]
        if os.path.normpath(self.config_data.get("last_course", "")).lower() == os.path.normpath(path).lower():
            self.config_data["last_course"] = self.config_data["courses"][0] if self.config_data["courses"] else ""
        save_config(self.config_data)
        self._refresh_course_list(select_path=self.config_data.get("last_course") or None)
        self.status_var.set(f"Removed course from list: {name}")

    def _on_course_select(self, _event=None) -> None:
        sel = self.course_list.curselection()
        if not sel:
            return
        idx = int(sel[0])
        if idx < 0 or idx >= len(self.config_data.get("courses", [])):
            return
        path = self.config_data["courses"][idx]
        if self.current_course and os.path.normpath(self.current_course).lower() == os.path.normpath(path).lower():
            return
        self.load_course(path)

    def load_course(self, course_root: str) -> None:
        self.current_course = os.path.normpath(course_root)
        self.config_data["last_course"] = self.current_course
        save_config(self.config_data)

        if not os.path.isdir(self.current_course):
            self.sections = []
            self.progress = default_progress()
            name = os.path.basename(self.current_course.rstrip("\\/")) or self.current_course
            self.course_title_var.set(name)
            self.course_path_var.set(f"Folder not found: {self.current_course}")
            self.overall_var.set("")
            self.overall_pct_var.set("0%")
            self.overall_bar["value"] = 0
            self._render_course(missing=True)
            return

        self.progress = load_progress(self.current_course)
        self.sections = scan_course(self.current_course)
        self._render_course()
        self.status_var.set(f"Loaded: {self.current_course}  •  Progress file: {os.path.join(self.current_course, PROGRESS_FILE)}")

    def refresh(self) -> None:
        if not self.current_course:
            self._refresh_course_list()
            return
        self.load_course(self.current_course)
        self.status_var.set("Refreshed.")

    def open_current_course_folder(self) -> None:
        if not self.current_course:
            messagebox.showinfo("No course", "Select a course first.")
            return
        open_path(self.current_course)

    def open_progress_file(self) -> None:
        if not self.current_course:
            messagebox.showinfo("No course", "Select a course first.")
            return
        path = os.path.join(self.current_course, PROGRESS_FILE)
        if not os.path.exists(path):
            save_progress(self.current_course, self.progress)
        open_path(path)

    # ------------------------------------------------------------------
    # Progress helpers
    # ------------------------------------------------------------------
    def _item_state(self, item_id: str) -> dict:
        items = self.progress.setdefault("items", {})
        st = items.get(item_id)
        if not isinstance(st, dict):
            st = {}
            items[item_id] = st
        st.setdefault("done", False)
        st.setdefault("note", "")
        return st

    def _section_state(self, section_name: str) -> dict:
        sections = self.progress.setdefault("sections", {})
        st = sections.get(section_name)
        if not isinstance(st, dict):
            st = {}
            sections[section_name] = st
        st.setdefault("note", "")
        return st

    def _save_progress(self) -> None:
        if not self.current_course:
            return
        save_progress(self.current_course, self.progress)

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def _clear_scroll(self) -> None:
        for child in self.scroll.inner.winfo_children():
            child.destroy()
        self._item_vars.clear()

    def _render_course(self, missing: bool = False) -> None:
        self._clear_scroll()

        if not self.current_course:
            self.course_title_var.set("No course selected")
            self.course_path_var.set("Add a course folder to start tracking your progress.")
            self.overall_var.set("Add a course to see progress.")
            self.overall_pct_var.set("0%")
            self.overall_bar["value"] = 0
            self._empty_state(
                "No courses yet",
                "Click '+ Add course' in the sidebar and choose a course folder.\n"
                "Example: G:\\Courses\\Udemy - The Complete SQL Bootcamp...",
            )
            return

        name = os.path.basename(self.current_course.rstrip("\\/")) or self.current_course
        self.course_title_var.set(name)
        self.course_path_var.set(self.current_course)

        if missing:
            self.overall_var.set("")
            self.overall_pct_var.set("0%")
            self.overall_bar["value"] = 0
            self._empty_state(
                "Course folder not found",
                "This folder may have been moved or renamed.\n"
                "You can remove it from the list and add it again.",
                error=True,
            )
            return

        # Group custom items by section name.
        custom_by_section: dict[str, list[dict]] = {}
        for ci in self.progress.get("custom_items", []):
            sec = str(ci.get("section", "")).strip() or "(Custom items)"
            custom_by_section.setdefault(sec, []).append(ci)

        # Build render list: scanned sections first, then custom-only sections.
        rendered_sections = list(self.sections)
        scanned_names = {s.name for s in self.sections}
        for sec_name in custom_by_section:
            if sec_name not in scanned_names:
                rendered_sections.append(_FakeSection(sec_name, self.current_course))

        # Overall totals.
        total = 0
        done = 0
        for sec in rendered_sections:
            sec_items = list(getattr(sec, "items", []))
            sec_custom = custom_by_section.get(sec.name, [])
            for item in sec_items:
                total += 1
                if self._item_state(item.id).get("done"):
                    done += 1
            for ci in sec_custom:
                total += 1
                if bool(ci.get("done")):
                    done += 1

        self.overall_var.set(fmt_progress(done, total))
        self.overall_pct_var.set(f"{pct(done, total)}%")
        self.overall_bar["value"] = pct(done, total)

        if not rendered_sections:
            self._empty_state(
                "No tracked files found",
                "This folder has no .mp4, .pdf, .docx, or .html files in its section folders.\n"
                "You can still add custom items to track your work.",
            )
            return

        for sec in rendered_sections:
            self._render_section(sec, custom_by_section.get(sec.name, []))

        # Bottom spacer
        tk.Frame(self.scroll.inner, bg=P["app_bg"], height=16).pack(fill="x")
        self.scroll.scroll_to_top()

    def _empty_state(self, title: str, message: str, error: bool = False) -> None:
        card = tk.Frame(self.scroll.inner, bg=P["surface"], highlightbackground=P["border"], highlightthickness=1, bd=0)
        card.pack(fill="x", padx=2, pady=24)
        tk.Label(
            card,
            text=title,
            bg=P["surface"],
            fg=(P["danger"] if error else P["text"]),
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=22, pady=(20, 6))
        tk.Label(
            card,
            text=message,
            bg=P["surface"],
            fg=P["muted"],
            font=("Segoe UI", 10),
            justify="left",
        ).pack(anchor="w", padx=22, pady=(0, 20))

    def _render_section(self, section, custom_items: list[dict]) -> None:
        sec_items = list(getattr(section, "items", []))
        total = len(sec_items) + len(custom_items)
        done = 0
        for item in sec_items:
            if self._item_state(item.id).get("done"):
                done += 1
        for ci in custom_items:
            if bool(ci.get("done")):
                done += 1

        card = tk.Frame(self.scroll.inner, bg=P["surface"], highlightbackground=P["border"], highlightthickness=1, bd=0)
        card.pack(fill="x", padx=2, pady=8)
        card.columnconfigure(0, weight=1)

        # Header row
        header = tk.Frame(card, bg=P["surface"])
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))
        header.columnconfigure(1, weight=1)

        tk.Label(header, text=section.name, bg=P["surface"], fg=P["text"], font=("Segoe UI", 12, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        tk.Label(header, text=fmt_progress(done, total), bg=P["surface"], fg=P["muted"], font=("Segoe UI", 9)).grid(
            row=0, column=1, sticky="w", padx=(14, 0)
        )

        sec_pct = pct(done, total)
        pb = ttk.Progressbar(
            header, style="Accent.Horizontal.TProgressbar", orient="horizontal",
            mode="determinate", maximum=100, length=180
        )
        pb["value"] = sec_pct
        pb.grid(row=0, column=2, sticky="e", padx=(10, 10))
        tk.Label(header, text=f"{sec_pct}%", bg=P["surface"], fg=P["muted"], font=("Segoe UI", 9), width=5, anchor="e").grid(
            row=0, column=3, sticky="e"
        )
        ttk.Button(
            header, text="Section note", command=lambda s=section.name: self.edit_section_note(s), style="Ghost.TButton"
        ).grid(row=0, column=4, sticky="e", padx=(10, 0))

        row_index = 1

        # Section note preview
        note = str(self._section_state(section.name).get("note", "") or "").strip()
        if note:
            preview = note.replace("\n", " ").strip()
            if len(preview) > 170:
                preview = preview[:167] + "..."
            note_row = tk.Frame(card, bg=P["accent_soft"], highlightbackground="#314B78", highlightthickness=1, bd=0)
            note_row.grid(row=row_index, column=0, sticky="ew", padx=16, pady=(0, 8))
            tk.Label(
                note_row, text=f"Section note: {preview}", bg=P["accent_soft"], fg="#C9D8F5",
                font=("Segoe UI", 9), anchor="w", justify="left", wraplength=900
            ).pack(fill="x", padx=10, pady=7)
            row_index += 1

        # Divider
        tk.Frame(card, bg=P["border_soft"], height=1).grid(row=row_index, column=0, sticky="ew", padx=16, pady=(0, 6))
        row_index += 1

        if not sec_items and not custom_items:
            tk.Label(
                card, text="No tracked items in this section.", bg=P["surface"], fg=P["muted"], font=("Segoe UI", 9)
            ).grid(row=row_index, column=0, sticky="w", padx=18, pady=12)
            row_index += 1
        else:
            for item in sec_items:
                row_index = self._render_file_item(card, row_index, item)
            for ci in custom_items:
                row_index = self._render_custom_item(card, row_index, ci)

        tk.Frame(card, bg=P["surface"], height=8).grid(row=row_index, column=0)

    def _badge(self, parent: tk.Widget, text: str, bg: str, fg: str) -> tk.Label:
        return tk.Label(parent, text=text, bg=bg, fg=fg, font=("Segoe UI", 8, "bold"), padx=7, pady=2)

    def _render_file_item(self, parent: tk.Frame, row_index: int, item) -> int:
        row = tk.Frame(parent, bg=P["surface"])
        row.grid(row=row_index, column=0, sticky="ew", padx=10, pady=1)
        row.columnconfigure(3, weight=1)

        var = tk.BooleanVar(value=bool(self._item_state(item.id).get("done")))
        self._item_vars[item.id] = var
        cb = ttk.Checkbutton(row, variable=var, command=lambda i=item.id: self._toggle_item(i), style="Item.TCheckbutton")
        cb.grid(row=0, column=0, sticky="w", padx=(8, 6), pady=7)

        ext = os.path.splitext(item.name)[1].lower().lstrip(".")
        kind = ext.upper() if ext else "FILE"
        badge_colors = {
            "MP4":  ("#1E3358", "#8AB4FF"),
            "PDF":  ("#4A2328", "#F7A0A0"),
            "DOCX": ("#173A30", "#7DD9B4"),
            "HTML": ("#3D3118", "#F2CC7A"),
        }
        bbg, bfg = badge_colors.get(kind, ("#2A3445", P["muted"]))
        self._badge(row, kind, bbg, bfg).grid(row=0, column=1, sticky="w", padx=(0, 10))

        # alignment spacer
        tk.Frame(row, bg=P["surface"], width=0).grid(row=0, column=2)

        name_lbl = tk.Label(
            row, text=item.name, bg=P["surface"], fg=P["text"],
            font=("Segoe UI", 10), cursor="hand2", anchor="w"
        )
        name_lbl.grid(row=0, column=3, sticky="ew")
        name_lbl.bind("<Button-1>", lambda _e, p=item.abs_path: open_path(p))
        name_lbl.bind("<Double-Button-1>", lambda _e, p=item.abs_path: open_path(p))

        btn_frame = tk.Frame(row, bg=P["surface"])
        btn_frame.grid(row=0, column=4, sticky="e", padx=(8, 8))
        ttk.Button(btn_frame, text="Open", width=6, command=lambda p=item.abs_path: open_path(p), style="Ghost.TButton").pack(side="left", padx=2)

        if item.is_video:
            has_note = bool(str(self._item_state(item.id).get("note", "") or "").strip())
            ttk.Button(
                btn_frame,
                text=("Note *" if has_note else "Note"),
                width=7,
                command=lambda i=item: self.edit_video_note(i),
                style="Ghost.TButton",
            ).pack(side="left", padx=2)

        # Hover effect
        self._bind_row_hover(row, [name_lbl, btn_frame])

        # Separator
        tk.Frame(parent, bg=P["border_soft"], height=1).grid(row=row_index + 1, column=0, sticky="ew", padx=18)
        return row_index + 2

    def _render_custom_item(self, parent: tk.Frame, row_index: int, ci: dict) -> int:
        row = tk.Frame(parent, bg=P["surface"])
        row.grid(row=row_index, column=0, sticky="ew", padx=10, pady=1)
        row.columnconfigure(3, weight=1)

        cid = str(ci.get("id", ""))
        var = tk.BooleanVar(value=bool(ci.get("done")))
        self._item_vars[cid] = var
        cb = ttk.Checkbutton(row, variable=var, command=lambda i=cid: self._toggle_custom_item(i), style="Item.TCheckbutton")
        cb.grid(row=0, column=0, sticky="w", padx=(8, 6), pady=7)

        self._badge(row, "CUSTOM", "#342A52", "#C9B6FF").grid(row=0, column=1, sticky="w", padx=(0, 10))
        tk.Frame(row, bg=P["surface"], width=0).grid(row=0, column=2)

        name = str(ci.get("name", "(custom item)"))
        path = str(ci.get("path", "") or "")
        name_lbl = tk.Label(
            row, text=name, bg=P["surface"], fg=P["text"],
            font=("Segoe UI", 10), cursor=("hand2" if path else ""), anchor="w"
        )
        name_lbl.grid(row=0, column=3, sticky="ew")
        if path:
            name_lbl.bind("<Button-1>", lambda _e, p=path: open_path(p))
            name_lbl.bind("<Double-Button-1>", lambda _e, p=path: open_path(p))

        btn_frame = tk.Frame(row, bg=P["surface"])
        btn_frame.grid(row=0, column=4, sticky="e", padx=(8, 8))
        if path:
            ttk.Button(btn_frame, text="Open", width=6, command=lambda p=path: open_path(p), style="Ghost.TButton").pack(side="left", padx=2)
        ttk.Button(btn_frame, text="Delete", width=7, command=lambda i=cid: self.delete_custom_item(i), style="Danger.TButton").pack(side="left", padx=2)

        extra_row = 0
        if path:
            extra_row = 1
            hint = path
            if len(hint) > 110:
                hint = "..." + hint[-107:]
            tk.Label(row, text=hint, bg=P["surface"], fg=P["muted_2"], font=("Segoe UI", 8), anchor="w").grid(
                row=1, column=3, columnspan=2, sticky="w", pady=(0, 6)
            )

        self._bind_row_hover(row, [name_lbl, btn_frame])
        tk.Frame(parent, bg=P["border_soft"], height=1).grid(row=row_index + 1 + extra_row, column=0, sticky="ew", padx=18)
        return row_index + 2 + extra_row

    def _bind_row_hover(self, row: tk.Frame, extra_widgets: list[tk.Widget]) -> None:
        """Change row background on hover (simple visual feedback)."""
        def enter(_e=None):
            row.configure(bg=P["surface_2"])
            for w in extra_widgets:
                try:
                    w.configure(bg=P["surface_2"])
                except Exception:
                    pass
                # also update children of frames (button containers)
                if isinstance(w, tk.Frame):
                    for child in w.winfo_children():
                        try:
                            child.configure(bg=P["surface_2"])
                        except Exception:
                            pass

        def leave(_e=None):
            row.configure(bg=P["surface"])
            for w in extra_widgets:
                try:
                    w.configure(bg=P["surface"])
                except Exception:
                    pass
                if isinstance(w, tk.Frame):
                    for child in w.winfo_children():
                        try:
                            child.configure(bg=P["surface"])
                        except Exception:
                            pass

        row.bind("<Enter>", enter)
        row.bind("<Leave>", leave)
        for w in extra_widgets:
            w.bind("<Enter>", enter)
            w.bind("<Leave>", leave)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def _toggle_item(self, item_id: str) -> None:
        var = self._item_vars.get(item_id)
        if var is None:
            return
        st = self._item_state(item_id)
        st["done"] = bool(var.get())
        self._save_progress()
        self._render_course()

    def _toggle_custom_item(self, custom_id: str) -> None:
        var = self._item_vars.get(custom_id)
        if var is None:
            return
        for ci in self.progress.get("custom_items", []):
            if str(ci.get("id")) == custom_id:
                ci["done"] = bool(var.get())
                break
        self._save_progress()
        self._render_course()

    def edit_video_note(self, item) -> None:
        if not self.current_course:
            return
        st = self._item_state(item.id)
        initial = str(st.get("note", "") or "")
        dlg = NoteDialog(
            self,
            title=f"Video note",
            subtitle=f"{item.name}  •  Saved in this course's {PROGRESS_FILE}",
            initial=initial,
        )
        self.wait_window(dlg)
        if dlg.result is None:
            return
        st["note"] = dlg.result
        self._save_progress()
        self._render_course()
        self.status_var.set(f"Saved note for: {item.name}")

    def edit_section_note(self, section_name: str) -> None:
        if not self.current_course:
            return
        st = self._section_state(section_name)
        initial = str(st.get("note", "") or "")
        dlg = NoteDialog(
            self,
            title="Section note",
            subtitle=f"{section_name}  •  Applies to the whole section",
            initial=initial,
        )
        self.wait_window(dlg)
        if dlg.result is None:
            return
        st["note"] = dlg.result
        self._save_progress()
        self._render_course()
        self.status_var.set(f"Saved section note: {section_name}")

    def add_custom_item(self) -> None:
        if not self.current_course:
            messagebox.showinfo("No course", "Select a course first.")
            return
        section_names = [s.name for s in self.sections]
        for ci in self.progress.get("custom_items", []):
            sec = str(ci.get("section", "")).strip()
            if sec and sec not in section_names:
                section_names.append(sec)
        if not section_names:
            section_names = ["(Custom items)"]

        dlg = AddCustomItemDialog(self, section_names)
        self.wait_window(dlg)
        if not dlg.result:
            return
        res = dlg.result
        item = {
            "id": f"custom:{uuid.uuid4().hex}",
            "section": res["section"],
            "name": res["name"],
            "path": res.get("path", ""),
            "done": False,
        }
        self.progress.setdefault("custom_items", []).append(item)
        self._save_progress()
        self._render_course()
        self.status_var.set(f"Added custom item: {res['name']}")

    def delete_custom_item(self, custom_id: str) -> None:
        if not self.current_course:
            return
        items = self.progress.get("custom_items", [])
        target = None
        for ci in items:
            if str(ci.get("id")) == custom_id:
                target = ci
                break
        if not target:
            return
        name = str(target.get("name", "custom item"))
        if not messagebox.askyesno("Delete custom item", f"Delete custom item '{name}'?"):
            return
        self.progress["custom_items"] = [ci for ci in items if str(ci.get("id")) != custom_id]
        self._save_progress()
        self._render_course()
        self.status_var.set(f"Deleted custom item: {name}")

    def _on_close(self) -> None:
        # Config/progress are saved on every change; just close cleanly.
        self.destroy()


def main() -> None:
    app = CourseTrackerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
