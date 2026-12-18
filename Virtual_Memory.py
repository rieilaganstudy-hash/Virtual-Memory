"""
Virtual Memory Simulator (Python version)
-----------------------------------------
Paging and page replacement: FIFO, LRU and Optimal.

Run the GUI :  python virtual_memory_simulator.py
Run the CLI :  python virtual_memory_simulator.py --cli "1,2,3,1,4,5" 3 FIFO
Help        :  python virtual_memory_simulator.py --help
Self-test   :  python virtual_memory_simulator.py --test    (algorithms only)
GUI check   :  python virtual_memory_simulator.py --smoke   (opens the GUI, clicks through it, closes)

Only the standard library is used (Tkinter ships with Python).
"""

import re
import sys
from dataclasses import dataclass
from typing import List, Optional

ALGORITHMS = {"FIFO": "FIFO", "LRU": "LRU", "OPT": "Optimal"}

HOW_TO_USE = [
    "Enter the page reference string. The example uses 1, 2, 3, 1, 4, 5.",
    "Choose the number of frames. The example uses three frames.",
    "Select FIFO, LRU, or Optimal from the replacement algorithm menu.",
    "Click Start / Restart, then click Next Step to process each page request.",
    "Use Previous Step to review an earlier request or Show All Steps to "
    "display the complete result.",
    "Check the RAM frames, current step, page replacement table, and final "
    "performance totals.",
]


# ---------------------------------------------------------------------------
# 1. Simulation logic
# ---------------------------------------------------------------------------
@dataclass
class Step:
    step: int
    page: str
    frames: List[Optional[str]]
    result: str                 # "HIT" or "FAULT"
    evicted: Optional[str]
    loaded_at: int              # frame index that holds the page after this step
    hits: int
    faults: int
    message: str


def parse_reference(text: str):
    """Return (pages, error). Pages are upper-cased tokens of 1-3 letters/digits."""
    parts = [p for p in re.split(r"[\s,]+", text.strip()) if p]
    if not parts:
        return None, "Enter at least one page. Example: 1, 2, 3, 1, 4, 5"
    if len(parts) > 40:
        return None, "Use 40 requests or fewer so the table stays readable."
    if any(not re.fullmatch(r"[A-Za-z0-9]{1,3}", p) for p in parts):
        return None, ("Use letters or numbers (up to 3 characters) "
                      "separated by commas or spaces.")
    return [p.upper() for p in parts], None


def choose_victim(algo, frames, pages, i, last_used, fifo_pointer) -> int:
    """Return the index of the frame to replace."""
    if algo == "FIFO":                       # oldest loaded page
        return fifo_pointer
    victim = 0
    if algo == "LRU":                        # smallest last-used time
        for k, p in enumerate(frames):
            if last_used[p] < last_used[frames[victim]]:
                victim = k
    else:                                    # OPT: farthest next use
        farthest = -1
        for k, p in enumerate(frames):
            try:
                distance = pages.index(p, i + 1)
            except ValueError:
                distance = float("inf")      # never used again
            if distance >= farthest:         # ties -> highest-numbered frame
                farthest, victim = distance, k
    return victim


def simulate(pages: List[str], frame_count: int, algo: str) -> List[Step]:
    frames: List[Optional[str]] = [None] * frame_count
    last_used = {}
    fifo_pointer = hits = faults = 0
    steps: List[Step] = []

    for i, page in enumerate(pages):
        evicted = None
        if page in frames:
            result = "HIT"
            hits += 1
            loaded_at = frames.index(page)
            message = f"Page {page} is already in RAM. This is a PAGE HIT."
        else:
            result = "FAULT"
            faults += 1
            if None in frames:
                loaded_at = frames.index(None)
                frames[loaded_at] = page
                message = (f"Page {page} is not in RAM. This is a PAGE FAULT. "
                           f"It is loaded into empty Frame {loaded_at + 1}.")
            else:
                loaded_at = choose_victim(algo, frames, pages, i,
                                          last_used, fifo_pointer)
                if algo == "FIFO":
                    fifo_pointer = (fifo_pointer + 1) % frame_count
                evicted = frames[loaded_at]
                frames[loaded_at] = page
                message = (f"Page {page} is not in RAM. This is a PAGE FAULT. "
                           f"{ALGORITHMS[algo]} replaces page {evicted} "
                           f"with page {page} in Frame {loaded_at + 1}.")
        last_used[page] = i
        steps.append(Step(i + 1, page, list(frames), result, evicted,
                          loaded_at, hits, faults, message))
    return steps


# ---------------------------------------------------------------------------
# 2. Command-line mode
# ---------------------------------------------------------------------------
def print_table(steps: List[Step], frame_count: int) -> None:
    head = ["Step", "Page"] + [f"F{k + 1}" for k in range(frame_count)] \
           + ["Result", "Evicted"]
    print("  ".join(f"{h:>6}" for h in head))
    print("-" * (8 * len(head)))
    for s in steps:
        row = [s.step, s.page] + [f or "-" for f in s.frames] \
              + [s.result, s.evicted or "-"]
        print("  ".join(f"{str(c):>6}" for c in row))
    if steps:
        n, last = len(steps), steps[-1]
        print(f"\nHits: {last.hits}  Faults: {last.faults}  "
              f"Hit rate: {last.hits / n * 100:.1f}%  "
              f"Fault rate: {last.faults / n * 100:.1f}%")


def run_cli(ref: str, frames: int, algo: str) -> None:
    pages, err = parse_reference(ref)
    if err:
        sys.exit(err)
    algo = algo.upper()
    algo = "OPT" if algo == "OPTIMAL" else algo
    if algo not in ALGORITHMS or not 1 <= frames <= 8:
        sys.exit("Algorithm must be FIFO, LRU or OPT and frames must be 1-8.")
    print(f"Reference: {' '.join(pages)} | Frames: {frames} | {ALGORITHMS[algo]}\n")
    print_table(simulate(pages, frames, algo), frames)


def print_help() -> None:
    print("HOW TO USE THE SIMULATOR")
    for n, text in enumerate(HOW_TO_USE, 1):
        print(f"{n}. {text}")
    print("\nCommand-line mode:\n"
          '  python virtual_memory_simulator.py --cli "1,2,3,1,4,5" 3 FIFO')


# ---------------------------------------------------------------------------
# 3. Tkinter GUI  (dark "blueprint" dashboard, same layout as the web UI)
# ---------------------------------------------------------------------------
BG, PANEL, PANEL2, LINE = "#0a1524", "#0f2036", "#132a46", "#24425f"
FIELD, TEXT, MUTE = "#091729", "#dce9f6", "#85a0bb"
CYAN, HIT, FAULT, DARK = "#4fd8ff", "#3ee6b0", "#ff6b6b", "#06222e"

EXAMPLES = [("Textbook", "1,2,3,1,4,5", 3),
            ("Lecture (A–D)", "A B C A B D A D B C B", 3),
            ("Belady’s anomaly", "1 2 3 4 1 2 5 1 2 3 4 5", 3)]


def mix(base: str, over: str, alpha: float) -> str:
    """Blend colour `over` on top of `base` (like CSS rgba)."""
    b = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    o = [int(over[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(b[k] + (o[k] - b[k]) * alpha)
                                   for k in range(3))


def run_gui(smoke: bool = False) -> int:
    try:
        import tkinter as tk
        import tkinter.font as tkfont
        from tkinter import ttk
    except ImportError:
        print("Tkinter is not installed. On Linux run: sudo apt install python3-tk\n"
              "On Windows/macOS reinstall Python from python.org (Tcl/Tk included).")
        return 1
    import os
    import traceback

    if sys.platform == "win32":          # crisp rendering on high-DPI screens
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    root = tk.Tk()
    root.title("Virtual Memory Simulator")
    root.configure(bg=BG)

    # CSS pixels -> screen pixels (VMSIM_SCALE=0.85 shrinks the whole UI)
    S = max(1.0, root.winfo_fpixels("1i") / 96.0)
    try:
        S = float(os.environ["VMSIM_SCALE"])
    except (KeyError, ValueError):
        avail = root.winfo_screenheight() - 90      # shrink to fit short screens
        if avail < 900 * S:
            S = max(0.6, avail / 900.0)

    def px(n):
        return int(round(n * S))

    families = set(tkfont.families(root))

    def pick(options):
        return next((o for o in options if o in families), options[-1])

    # Space Grotesk / IBM Plex Mono are used when installed, otherwise fallbacks
    UI = pick(["Space Grotesk", "Segoe UI", "SF Pro Text", "Helvetica Neue",
               "DejaVu Sans", "Arial"])
    MONO = pick(["IBM Plex Mono", "Consolas", "Menlo", "DejaVu Sans Mono",
                 "Courier New"])

    def F(size, bold=False, mono=False):
        return (MONO if mono else UI, -px(size), "bold" if bold else "normal")

    GRID = mix(BG, CYAN, 0.05)
    HIT_FIELD = mix(FIELD, HIT, 0.08)
    FAULT_FIELD = mix(FIELD, FAULT, 0.08)
    ROW_NOW = mix(PANEL, CYAN, 0.09)
    PILL_HIT = mix(PANEL, HIT, 0.15)
    PILL_FAULT = mix(PANEL, FAULT, 0.15)
    ROW_NOW_PILL_HIT = mix(ROW_NOW, HIT, 0.15)
    ROW_NOW_PILL_FAULT = mix(ROW_NOW, FAULT, 0.15)

    # ----- ttk styling (selects and scrollbars) ---------------------------
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("VM.TCombobox", fieldbackground=FIELD, background=FIELD,
                    foreground=TEXT, bordercolor=LINE, lightcolor=LINE,
                    darkcolor=LINE, arrowcolor=TEXT, arrowsize=px(16),
                    padding=(px(10), px(8)), selectbackground=FIELD,
                    selectforeground=TEXT)
    style.map("VM.TCombobox",
              fieldbackground=[("readonly", FIELD)],
              background=[("active", FIELD), ("readonly", FIELD)],
              foreground=[("readonly", TEXT)],
              selectbackground=[("readonly", FIELD)],
              selectforeground=[("readonly", TEXT)],
              bordercolor=[("focus", CYAN)], lightcolor=[("focus", CYAN)],
              darkcolor=[("focus", CYAN)])
    for orient in ("Vertical", "Horizontal"):
        style.configure(f"VM.{orient}.TScrollbar", background=LINE,
                        troughcolor=PANEL, bordercolor=PANEL, lightcolor=LINE,
                        darkcolor=LINE, arrowcolor=MUTE, relief="flat",
                        arrowsize=px(12))
        style.map(f"VM.{orient}.TScrollbar", background=[("active", MUTE)])
    list_font = tkfont.Font(root=root, family=UI, size=-px(14))
    root.option_add("*TCombobox*Listbox.background", FIELD)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", CYAN)
    root.option_add("*TCombobox*Listbox.selectForeground", DARK)
    root.option_add("*TCombobox*Listbox.font", list_font)

    # ----- small reusable widgets -----------------------------------------
    class GridCanvas(tk.Canvas):
        """Canvas that paints the faint 32px blueprint grid behind its children.
        Lines are aligned to the window, so nested canvases line up seamlessly."""

        def __init__(self, master, origin=None):
            super().__init__(master, bg=BG, highlightthickness=0)
            self._origin = origin
            self._pending = None
            self.bind("<Configure>", self._schedule)

        def _schedule(self, event=None):
            if self._pending is None:
                self._pending = self.after_idle(self.redraw)

        def redraw(self):
            self._pending = None
            self.delete("grid")
            w, h = self.winfo_width(), self.winfo_height()
            org = self._origin or self
            ox = self.winfo_rootx() - org.winfo_rootx()
            oy = self.winfo_rooty() - org.winfo_rooty()
            step = max(8, px(32))
            for x in range((-ox) % step, w, step):
                self.create_line(x, 0, x, h, fill=GRID, tags="grid")
            for y in range((-oy) % step, h, step):
                self.create_line(0, y, w, y, fill=GRID, tags="grid")
            self.tag_lower("grid")

    class Btn(tk.Label):
        """Flat button built from a Label (looks identical on every OS)."""

        def __init__(self, master, text, command, kind="normal", font=None,
                     pady=10):
            super().__init__(master, text=text, font=font or F(13, True),
                             cursor="hand2", pady=px(pady), padx=px(10),
                             highlightthickness=1, takefocus=1)
            self.cmd, self.kind = command, kind
            self.is_enabled, self.is_active, self.is_hover = True, False, False
            self.bind("<Button-1>", self._click)
            self.bind("<Return>", self._click)
            self.bind("<space>", self._click)
            self.bind("<Enter>", lambda e: self._hover(True))
            self.bind("<Leave>", lambda e: self._hover(False))
            self._paint()

        def _click(self, event=None):
            if self.is_enabled and self.cmd:
                self.cmd()

        def _hover(self, on):
            self.is_hover = on
            self._paint()

        def _paint(self):
            if self.kind == "primary" or (self.kind == "seg" and self.is_active):
                bg, fg, bd = CYAN, DARK, CYAN
            elif self.kind == "seg":
                bg, fg, bd = FIELD, MUTE, LINE
            else:
                bg, fg, bd = PANEL2, TEXT, LINE
            if not self.is_enabled:                       # opacity .35
                bg, fg, bd = (mix(PANEL, c, 0.35) for c in (bg, fg, bd))
            elif self.is_hover and self.kind == "normal":
                bd = CYAN
            self.configure(bg=bg, fg=fg, highlightbackground=bd,
                           highlightcolor=CYAN,
                           cursor="hand2" if self.is_enabled else "arrow")

        def set_enabled(self, flag):
            if flag != self.is_enabled:
                self.is_enabled = flag
                self._paint()

        def set_active(self, flag):
            self.is_active = flag
            self._paint()

        def set_text(self, text):
            if self.cget("text") != text:
                self.configure(text=text)

    class Chip(tk.Canvas):
        """Pill with a dashed outline (example buttons)."""

        def __init__(self, master, text, command):
            font = F(12)
            f = tkfont.Font(root=root, font=font)
            w = f.measure(text) + px(18) + 4
            h = f.metrics("linespace") + px(8) + 4
            super().__init__(master, width=w, height=h, bg=PANEL,
                             highlightthickness=0, cursor="hand2")
            x1, y1, x2, y2, r = 1, 1, w - 2, h - 2, (h - 2) // 2
            pts = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1,
                   x2, y1 + r, x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2,
                   x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2, x1, y2,
                   x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1]
            self.outline = self.create_polygon(pts, smooth=True, fill="",
                                               outline=LINE, dash=(3, 3))
            self.label = self.create_text(w // 2, h // 2, text=text,
                                          fill=MUTE, font=font)
            self.bind("<Button-1>", lambda e: command())
            self.bind("<Enter>", lambda e: self._paint(CYAN))
            self.bind("<Leave>", lambda e: self._paint(None))

        def _paint(self, color):
            self.itemconfigure(self.outline, outline=color or LINE)
            self.itemconfigure(self.label, fill=color or MUTE)

    def flow(container, widgets, gap):
        """Wrap `widgets` inside `container` like flex-wrap."""
        def layout(event=None):
            width = container.winfo_width()
            if width <= 1:
                return
            x = y = rowh = 0
            for w in widgets:
                ww, wh = w.winfo_reqwidth(), w.winfo_reqheight()
                if x and x + ww > width:
                    x, y, rowh = 0, y + rowh + gap, 0
                w.place(x=x, y=y)
                x += ww + gap
                rowh = max(rowh, wh)
            container.configure(height=y + rowh)
        container.bind("<Configure>", layout)

    def make_box(parent, title):
        outer = tk.Frame(parent, bg=PANEL, highlightthickness=1,
                         highlightbackground=LINE, highlightcolor=LINE)
        inner = tk.Frame(outer, bg=PANEL)
        inner.pack(fill="both", expand=True, padx=px(18), pady=px(18))
        head = tk.Frame(inner, bg=PANEL)
        head.pack(fill="x", pady=(0, px(12)))
        tk.Label(head, text=title, font=F(15, True), fg=TEXT,
                 bg=PANEL).pack(side="left")
        note = tk.Label(head, text="", font=F(12), fg=MUTE, bg=PANEL)
        note.pack(side="right")
        return outer, inner, note

    def field_label(parent, text, first=False):
        tk.Label(parent, text=text, font=F(13), fg=MUTE, bg=PANEL,
                 anchor="w").pack(fill="x", pady=(0 if first else px(12), px(5)))

    # ----- window + page --------------------------------------------------
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    ww, wh = min(px(1240), sw - 40), min(px(900), sh - 90)
    root.geometry(f"{ww}x{wh}+{max(0, (sw - ww) // 2)}+{max(0, (sh - wh) // 3)}")
    root.minsize(min(px(980), ww), min(px(640), wh))

    scroll_canvas = tk.Canvas(root, bg=BG, highlightthickness=0, width=1,
                              height=1, yscrollincrement=px(20))
    page_vbar = ttk.Scrollbar(root, orient="vertical",
                              style="VM.Vertical.TScrollbar",
                              command=scroll_canvas.yview)
    scroll_canvas.configure(yscrollcommand=page_vbar.set)
    scroll_canvas.pack(side="left", fill="both", expand=True)
    page = GridCanvas(scroll_canvas)
    pwin = scroll_canvas.create_window(0, 0, window=page, anchor="nw")
    page_state = {"vbar": False}
    page.create_text(px(28), px(47), text="Virtual Memory Simulator", anchor="w",
                     fill=TEXT, font=F(28, True))
    page.create_text(px(28), px(88),
                     text="Step through paging and see every page hit, "
                          "page fault, and replacement.",
                     anchor="w", fill=MUTE, font=F(15))
    page.grid_rowconfigure(0, minsize=px(118))
    page.grid_rowconfigure(1, weight=1)
    page.grid_columnconfigure(1, weight=1)

    side = GridCanvas(page, page)
    side.grid(row=1, column=0, sticky="nw", padx=(px(28), px(10)))
    side.grid_columnconfigure(0, minsize=px(320), weight=1)
    main = GridCanvas(page, page)
    main.grid(row=1, column=1, sticky="nsew", padx=(px(10), px(28)),
              pady=(0, px(28)))
    main.grid_columnconfigure(0, weight=1)
    main.grid_rowconfigure(3, weight=1)

    # ----- application state ----------------------------------------------
    st = {"steps": [], "pages": [], "shown": 0, "frames": 3, "algo": "FIFO",
          "timer": None, "gen": 0, "built_gen": None}
    frames_var = tk.StringVar(value="3")
    ref_var = tk.StringVar(value="1, 2, 3, 1, 4, 5")
    speed_var = tk.StringVar(value="Normal")
    SPEEDS = {"Slow": 1200, "Normal": 700, "Fast": 300}

    # ===== LEFT: Simulation setup ===========================================
    setup_o, setup_i, _ = make_box(side, "Simulation setup")
    setup_o.grid(row=0, column=0, sticky="ew", pady=(0, px(16)))

    field_label(setup_i, "Page reference string", first=True)
    ref_wrap = tk.Frame(setup_i, bg=FIELD, highlightthickness=1,
                        highlightbackground=LINE, highlightcolor=CYAN)
    ref_wrap.pack(fill="x")
    ref_entry = tk.Entry(ref_wrap, textvariable=ref_var, bg=FIELD, fg=TEXT,
                         insertbackground=TEXT, relief="flat", bd=0,
                         highlightthickness=0, font=F(15, mono=True),
                         selectbackground="#1c4a66", selectforeground=TEXT)
    ref_entry.pack(fill="x", padx=px(12), pady=px(10))
    ref_entry.bind("<FocusIn>", lambda e: ref_wrap.configure(highlightbackground=CYAN))
    ref_entry.bind("<FocusOut>", lambda e: ref_wrap.configure(highlightbackground=LINE))

    chip_box = tk.Frame(setup_i, bg=PANEL, height=px(60))
    chip_box.pack(fill="x", pady=(px(8), 0))
    chips = []
    for text, ref, fr in EXAMPLES:
        chips.append(Chip(chip_box, text,
                          lambda r=ref, f=fr: load_example(r, f)))
    flow(chip_box, chips, px(6))

    field_label(setup_i, "Number of frames")
    frames_combo = ttk.Combobox(setup_i, textvariable=frames_var,
                                values=[str(n) for n in range(1, 9)],
                                state="readonly", font=F(15),
                                style="VM.TCombobox")
    frames_combo.pack(fill="x")
    frames_combo.bind("<<ComboboxSelected>>", lambda e: frames_combo.selection_clear())

    field_label(setup_i, "Replacement algorithm")
    seg = tk.Frame(setup_i, bg=PANEL)
    seg.pack(fill="x")
    seg_btns = {}
    for c, (key, name) in enumerate(ALGORITHMS.items()):
        seg.grid_columnconfigure(c, weight=1, uniform="seg")
        b = Btn(seg, name, lambda k=key: set_algo(k), kind="seg", pady=9)
        b.grid(row=0, column=c, sticky="ew",
               padx=(0 if c == 0 else px(3), 0 if c == 2 else px(3)))
        seg_btns[key] = b

    error_lbl = tk.Label(setup_i, text="", font=F(13), fg=FAULT, bg=PANEL,
                         anchor="w", justify="left", wraplength=px(280))
    error_lbl.pack(fill="x", pady=(px(10), 0))
    tk.Frame(setup_i, bg=PANEL, height=px(4)).pack()
    start_btn = Btn(setup_i, "Start / Restart", lambda: start(),
                    kind="primary", font=F(15, True), pady=12)
    start_btn.pack(fill="x")

    # ===== LEFT: Controls ===================================================
    ctrl_o, ctrl_i, _ = make_box(side, "Controls")
    ctrl_o.grid(row=1, column=0, sticky="ew")
    ctrls = tk.Frame(ctrl_i, bg=PANEL)
    ctrls.pack(fill="x")
    ctrls.grid_columnconfigure((0, 1), weight=1, uniform="ct")
    prev_btn = Btn(ctrls, "Previous step", lambda: go(-1))
    next_btn = Btn(ctrls, "Next step", lambda: go(1))
    play_btn = Btn(ctrls, "Auto-play", lambda: toggle_play())
    all_btn = Btn(ctrls, "Show all steps", lambda: show_all())
    clear_btn = Btn(ctrls, "Clear", lambda: clear_all())
    prev_btn.grid(row=0, column=0, sticky="ew", padx=(0, px(4)), pady=(0, px(8)))
    next_btn.grid(row=0, column=1, sticky="ew", padx=(px(4), 0), pady=(0, px(8)))
    play_btn.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, px(8)))
    all_btn.grid(row=2, column=0, sticky="ew", padx=(0, px(4)))
    clear_btn.grid(row=2, column=1, sticky="ew", padx=(px(4), 0))
    field_label(ctrl_i, "Auto-play speed")
    speed_combo = ttk.Combobox(ctrl_i, textvariable=speed_var, state="readonly",
                               values=list(SPEEDS), font=F(15),
                               style="VM.TCombobox")
    speed_combo.pack(fill="x")
    speed_combo.bind("<<ComboboxSelected>>", lambda e: speed_combo.selection_clear())

    # ===== LEFT: How to use =================================================
    how_o, how_i, _ = make_box(side, "How to use the simulator")
    how_o.grid(row=2, column=0, sticky="ew", pady=(px(16), 0))
    for n, text in enumerate(HOW_TO_USE, 1):
        row = tk.Frame(how_i, bg=PANEL)
        row.pack(fill="x", pady=(0, px(8)))
        tk.Label(row, text=f"{n}.", font=F(13, True, True), fg=CYAN,
                 bg=PANEL, width=2, anchor="ne").pack(side="left", anchor="n")
        tk.Label(row, text=text, font=F(13), fg=MUTE, bg=PANEL,
                 justify="left", anchor="w",
                 wraplength=px(255)).pack(side="left", fill="x", expand=True)

    # ===== RIGHT: Request stream ============================================
    stream_o, stream_i, stream_note = make_box(main, "Request stream")
    stream_note.configure(text="Pages the CPU asks for, in order")
    stream_o.grid(row=0, column=0, sticky="nsew", pady=(0, px(16)))
    strip_wrap = tk.Frame(stream_i, bg=PANEL)
    strip_wrap.pack(fill="x")
    strip_canvas = tk.Canvas(strip_wrap, bg=PANEL, highlightthickness=0,
                             height=px(48), width=1)
    strip_inner = tk.Frame(strip_canvas, bg=PANEL)
    strip_canvas.create_window(0, 0, window=strip_inner, anchor="nw")
    hbar = ttk.Scrollbar(strip_wrap, orient="horizontal",
                         style="VM.Horizontal.TScrollbar",
                         command=strip_canvas.xview)
    strip_canvas.configure(xscrollcommand=hbar.set)
    empty_stream = tk.Label(strip_wrap, text="No requests yet.", font=F(15),
                            fg=MUTE, bg=PANEL, pady=px(18))
    strip_state = {"hbar": False}
    stream_items = []

    # ===== RIGHT: Physical memory ===========================================
    ram_o, ram_i, ram_note = make_box(main, "Physical memory (RAM frames)")
    ram_note.configure(text="One page per frame")
    ram_o.grid(row=1, column=0, sticky="nsew", pady=(0, px(16)))
    slots_frame = tk.Frame(ram_i, bg=PANEL, height=px(100))
    slots_frame.pack(fill="x")
    slot_items = []

    # ===== RIGHT: Current step ==============================================
    step_o, step_i, step_note = make_box(main, "Current step")
    step_note.configure(text="Step 0 of 0")
    step_o.grid(row=2, column=0, sticky="nsew", pady=(0, px(16)))
    body = tk.Frame(step_i, bg=PANEL)
    body.pack(fill="x")
    body.grid_columnconfigure(0, weight=1)

    msg_wrap = tk.Frame(body, bg=PANEL)
    msg_wrap.grid(row=0, column=0, sticky="nsew")
    msg_wrap.grid_columnconfigure(1, weight=1)
    msg_wrap.grid_rowconfigure(0, weight=1)
    msg_bar = tk.Frame(msg_wrap, bg=LINE, width=px(3))
    msg_bar.grid(row=0, column=0, sticky="ns")
    msg_text = tk.Text(msg_wrap, height=2, width=10, wrap="word", bg=PANEL,
                       fg=TEXT, font=F(16), relief="flat", bd=0,
                       highlightthickness=0, padx=px(14), pady=px(6),
                       cursor="arrow", takefocus=0, state="disabled")
    msg_text.grid(row=0, column=1, sticky="nsew")

    stats_wrap = tk.Frame(body, bg=PANEL)
    stats_wrap.grid(row=1, column=0, sticky="ew", pady=(px(14), 0))
    stats_wrap.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="st")
    stat_labels = {}

    def make_stat(key, label, row, col):
        f = tk.Frame(stats_wrap, bg=FIELD, highlightthickness=1,
                     highlightbackground=LINE)
        f.grid(row=row, column=col, sticky="nsew",
               padx=(0 if col == 0 else px(5), 0 if col == 3 else px(5)))
        num = tk.Label(f, text="0", font=F(22, True, True), fg=TEXT, bg=FIELD,
                       anchor="w")
        num.pack(fill="x", padx=px(12), pady=(px(6), 0))
        tk.Label(f, text=label, font=F(12), fg=MUTE, bg=FIELD,
                 anchor="w").pack(fill="x", padx=px(12), pady=(0, px(6)))
        stat_labels[key] = num

    make_stat("hits", "Page hits", 0, 0)
    make_stat("faults", "Page faults", 0, 1)
    make_stat("hit_rate", "Hit rate", 0, 2)
    make_stat("fault_rate", "Fault rate", 0, 3)
    meter = tk.Canvas(stats_wrap, height=px(8), bg=mix(PANEL, FAULT, 0.45),
                      highlightthickness=0)
    meter.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(px(10), 0))

    # ===== RIGHT: Page replacement table ====================================
    table_o, table_i, table_note = make_box(main, "Page replacement table")
    table_note.configure(text="Newest step is highlighted")
    table_o.grid(row=3, column=0, sticky="nsew")
    tbl_head = tk.Frame(table_i, bg=PANEL2)
    tbl_head.pack(fill="x")
    head_cells = tk.Frame(tbl_head, bg=PANEL2)
    head_cells.pack(fill="x", expand=True)
    tinner = tk.Frame(table_i, bg=PANEL)
    tinner.pack(fill="x")
    tbl = {"gen": None, "cols": 0, "rows": [], "empty": None}

    # ===== behaviour ========================================================
    auto = {"h": wh}

    def sync_page(event=None):
        """Page = natural height of its content; scrollbar only if it overflows."""
        cw, ch = max(scroll_canvas.winfo_width(), 1), scroll_canvas.winfo_height()
        need = page.winfo_reqheight()
        height = max(need, ch)
        scroll_canvas.itemconfigure(pwin, width=cw, height=height)
        scroll_canvas.configure(scrollregion=(0, 0, cw, height))
        overflow = need > ch + 1
        if overflow and not page_state["vbar"]:
            page_vbar.pack(side="right", fill="y")
            page_state["vbar"] = True
        elif not overflow and page_state["vbar"]:
            page_vbar.pack_forget()
            page_state["vbar"] = False

    scroll_canvas.bind("<Configure>", sync_page)

    def fit_window():
        """Grow (or shrink back) the window so the whole table is visible."""
        need = page.winfo_reqheight()
        cur = root.winfo_height()
        avail = root.winfo_screenheight() - 90
        target = max(wh, min(need, avail))
        if target > cur or (cur == auto["h"] and target != cur):
            root.geometry(f"{root.winfo_width()}x{target}")
            auto["h"] = target
        sync_page()

    def set_algo(key):
        st["algo"] = key
        for k, b in seg_btns.items():
            b.set_active(k == key)

    def set_message(text, kind=None):
        color = {"hit": HIT, "fault": FAULT}.get(kind, LINE)
        msg_bar.configure(bg=color)
        msg_text.configure(state="normal")
        msg_text.delete("1.0", "end")
        key = next((k for k in ("PAGE HIT", "PAGE FAULT") if k in text), None)
        if key and kind:
            before, after = text.split(key, 1)
            msg_text.tag_configure("em", foreground=color, font=F(16, True))
            msg_text.insert("end", before)
            msg_text.insert("end", key, "em")
            msg_text.insert("end", after)
        else:
            msg_text.insert("end", text)
        msg_text.configure(state="disabled")

    # ---- request stream
    def build_stream():
        for w in strip_inner.winfo_children():
            w.destroy()
        stream_items.clear()
        if not st["pages"]:
            strip_canvas.pack_forget()
            hbar.pack_forget()
            strip_state["hbar"] = False
            empty_stream.pack(fill="x")
            return
        empty_stream.pack_forget()
        hbar.pack_forget()
        strip_state["hbar"] = False
        strip_canvas.pack(fill="x")
        for i, p in enumerate(st["pages"]):
            outer = tk.Frame(strip_inner, bg=PANEL, padx=px(2), pady=px(2))
            outer.pack(side="left", padx=px(1))
            box = tk.Frame(outer, width=px(40), height=px(44), bg=FIELD,
                           highlightthickness=1, highlightbackground=LINE)
            box.pack()
            box.pack_propagate(False)
            lbl = tk.Label(box, text=p, font=F(15, True, True), bg=FIELD, fg=MUTE)
            lbl.place(relx=0.5, rely=0.5, anchor="center")
            idx = tk.Label(box, text=str(i + 1), font=F(10, mono=True),
                           bg=FIELD, fg=MUTE)
            idx.place(relx=1.0, rely=1.0, x=-px(3), y=-px(1), anchor="se")
            stream_items.append((outer, box, lbl, idx))

    def sync_strip(event=None):
        if not st["pages"]:
            return
        total = strip_inner.winfo_reqwidth()
        strip_canvas.configure(scrollregion=(0, 0, total, px(48)))
        need = total > strip_canvas.winfo_width() + 1
        if need and not strip_state["hbar"]:
            hbar.pack(fill="x")
            strip_state["hbar"] = True
        elif not need and strip_state["hbar"]:
            hbar.pack_forget()
            strip_state["hbar"] = False

    strip_inner.bind("<Configure>", sync_strip)
    strip_canvas.bind("<Configure>", sync_strip)

    def update_stream():
        shown = st["shown"]
        for i, (outer, box, lbl, idx) in enumerate(stream_items):
            res = st["steps"][i].result if i < shown else None
            color = HIT if res == "HIT" else FAULT if res == "FAULT" else MUTE
            bg = HIT_FIELD if res == "HIT" else FAULT_FIELD if res == "FAULT" else FIELD
            now = i == shown - 1
            outer.configure(bg=CYAN if now else PANEL)
            box.configure(bg=bg, highlightbackground=color if res else LINE)
            lbl.configure(bg=bg, fg=TEXT if now else color)
            idx.configure(bg=bg)
        if shown and stream_items:
            total = strip_inner.winfo_reqwidth()
            cw = strip_canvas.winfo_width()
            if total > cw > 1:
                x = stream_items[shown - 1][0].winfo_x()
                strip_canvas.xview_moveto(max(0.0, (x - cw / 2) / total))
        elif stream_items:
            strip_canvas.xview_moveto(0.0)

    # ---- RAM slots
    def build_slots():
        for w in slots_frame.winfo_children():
            w.destroy()
        slot_items.clear()
        for k in range(st["frames"]):
            frame = tk.Frame(slots_frame, bg=FIELD, highlightthickness=1,
                             highlightbackground=LINE)
            ticks = tk.Canvas(frame, height=px(4), bg=FIELD, highlightthickness=0)
            ticks.pack(fill="x")

            def draw_ticks(e, c=ticks):
                c.delete("all")
                for x in range(0, e.width, px(10)):
                    c.create_rectangle(x, 0, x + px(2), px(4), fill=LINE, outline="")
            ticks.bind("<Configure>", draw_ticks)
            row = tk.Frame(frame, bg=FIELD)
            row.pack(fill="x", padx=px(12), pady=(px(12), 0))
            tk.Label(row, text=f"Frame {k + 1}", font=F(12, mono=True), fg=MUTE,
                     bg=FIELD).pack(side="left")
            tk.Label(row, text=f"0x{k * 4096:04x}", font=F(12, mono=True),
                     fg=MUTE, bg=FIELD).pack(side="right")
            big = tk.Label(frame, text="–", font=F(40, True, True), fg=LINE,
                           bg=FIELD)
            big.pack(pady=(px(4), px(14)))
            slot_items.append((frame, big))
        layout_slots()

    def layout_slots(event=None):
        n = len(slot_items)
        if not n:
            return
        gap, minw = px(12), px(120)
        cols = max(1, min(n, (max(slots_frame.winfo_width(), 1) + gap) // (minw + gap)))
        nrows = (n + cols - 1) // cols
        for c in range(8):
            slots_frame.grid_columnconfigure(c, weight=0, uniform="")
        for c in range(cols):
            slots_frame.grid_columnconfigure(c, weight=1, uniform="slot")
        for i, (frame, _) in enumerate(slot_items):
            r, c = divmod(i, cols)
            frame.grid(row=r, column=c, sticky="nsew",
                       padx=(0 if c == 0 else gap // 2, 0 if c == cols - 1 else gap // 2),
                       pady=(0, 0 if r == nrows - 1 else gap))
        root.after_idle(sync_page)

    slots_frame.bind("<Configure>", layout_slots)

    def update_slots():
        shown = st["shown"]
        now = st["steps"][shown - 1] if shown else None
        for k, (frame, big) in enumerate(slot_items):
            val = now.frames[k] if now else None
            fresh = bool(now and now.loaded_at == k and now.result == "FAULT")
            frame.configure(highlightbackground=CYAN if fresh else LINE)
            big.configure(text="–" if val is None else val,
                          fg=LINE if val is None else TEXT)

    # ---- meter
    def draw_meter(event=None):
        meter.delete("all")
        shown = st["shown"]
        if not shown:
            return
        hits = st["steps"][shown - 1].hits
        w = meter.winfo_width()
        if hits:
            meter.create_rectangle(0, 0, int(w * hits / shown), px(8),
                                   fill=HIT, outline="")

    meter.bind("<Configure>", draw_meter)

    # ---- replacement table
    def build_table_header():
        n = st["frames"]
        ncols = n + 4
        for w in head_cells.winfo_children():
            w.destroy()
        for c in range(14):
            head_cells.grid_columnconfigure(c, weight=0, uniform="")
            tinner.grid_columnconfigure(c, weight=0, uniform="")
        names = ["Step", "Page"] + [f"Frame {k + 1}" for k in range(n)] \
                + ["Result", "Evicted"]
        for c, name in enumerate(names):
            head_cells.grid_columnconfigure(c, weight=1, uniform="col")
            tinner.grid_columnconfigure(c, weight=1, uniform="col")
            tk.Label(head_cells, text=name, font=F(13, True), fg=MUTE,
                     bg=PANEL2, pady=px(12)).grid(row=0, column=c, sticky="nsew")
        return ncols

    def paint_row(row, on):
        bg = ROW_NOW if on else PANEL
        for w in row["cells"]:
            w.configure(bg=bg)
        pill = row["pill"]
        pill.configure(bg=(ROW_NOW_PILL_HIT if on else PILL_HIT) if row["result"] == "HIT"
                       else (ROW_NOW_PILL_FAULT if on else PILL_FAULT))

    def add_row(i):
        s = st["steps"][i]
        ncols = tbl["cols"]
        sep = tk.Frame(tinner, bg=LINE, height=1)
        sep.grid(row=2 * i, column=0, columnspan=ncols, sticky="ew")
        cells, widgets = [], [sep]
        values = [str(s.step), s.page] + [f or "–" for f in s.frames]
        for c, v in enumerate(values):
            lab = tk.Label(tinner, text=v, font=F(16, mono=True), fg=TEXT,
                           bg=PANEL, pady=px(11))
            lab.grid(row=2 * i + 1, column=c, sticky="nsew")
            cells.append(lab)
            widgets.append(lab)
        holder = tk.Frame(tinner, bg=PANEL)
        holder.grid(row=2 * i + 1, column=len(values), sticky="nsew")
        pill = tk.Label(holder, text=s.result, font=F(12, True),
                        fg=HIT if s.result == "HIT" else FAULT, bg=PANEL,
                        padx=px(10), pady=px(2))
        pill.pack(pady=px(8))
        ev = tk.Label(tinner, text=s.evicted or "–", font=F(16, mono=True),
                      fg=TEXT, bg=PANEL, pady=px(11))
        ev.grid(row=2 * i + 1, column=len(values) + 1, sticky="nsew")
        cells += [holder, ev]
        widgets += [holder, ev]
        return {"cells": cells, "widgets": widgets, "pill": pill,
                "result": s.result}

    def drop_rows(keep):
        rows = tbl["rows"]
        while len(rows) > keep:
            for w in rows.pop()["widgets"]:
                w.destroy()

    def update_table():
        n, shown = st["frames"], st["shown"]
        if tbl["gen"] != st["gen"] or tbl["cols"] != n + 4:
            drop_rows(0)
            if tbl["empty"] is not None:
                for w in tbl["empty"]:
                    w.destroy()
                tbl["empty"] = None
            tbl["cols"] = build_table_header()
            tbl["gen"] = st["gen"]
        rows = tbl["rows"]
        if shown == 0:
            drop_rows(0)
            if tbl["empty"] is None:
                sep = tk.Frame(tinner, bg=LINE, height=1)
                sep.grid(row=0, column=0, columnspan=tbl["cols"], sticky="ew")
                note = tk.Label(tinner, font=F(15, mono=True), fg=MUTE, bg=PANEL,
                                text="Click Start / Restart, then Next step "
                                     "to fill this table.", pady=px(26))
                note.grid(row=1, column=0, columnspan=tbl["cols"], sticky="ew")
                tbl["empty"] = [sep, note]
        else:
            if tbl["empty"] is not None:
                for w in tbl["empty"]:
                    w.destroy()
                tbl["empty"] = None
            drop_rows(shown)
            while len(rows) < shown:
                rows.append(add_row(len(rows)))
            paint_row(rows[-1], True)
            if len(rows) > 1:
                paint_row(rows[-2], False)

    def on_wheel(e):
        try:
            w = root.winfo_containing(e.x_root, e.y_root)
        except Exception:
            return
        direction = -1 if (getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0) else 1
        while w is not None:
            if w is stream_o and strip_state["hbar"]:
                strip_canvas.xview_scroll(direction * 3, "units")
                return
            w = getattr(w, "master", None)
        if page_state["vbar"]:
            scroll_canvas.yview_scroll(direction * 3, "units")

    for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
        root.bind_all(seq, on_wheel)

    # ---- main render
    def render():
        steps, shown = st["steps"], st["shown"]
        total = len(steps)
        now = steps[shown - 1] if shown else None
        if st["built_gen"] != st["gen"]:
            build_stream()
            build_slots()
            st["built_gen"] = st["gen"]
        update_stream()
        update_slots()
        step_note.configure(text=f"Step {shown} of {total}")
        if now:
            set_message(now.message, now.result.lower())
        elif total:
            set_message("Ready. Click Next step or Auto-play to process the "
                        "first request.")
        h = now.hits if now else 0
        f = now.faults if now else 0
        stat_labels["hits"].configure(text=str(h))
        stat_labels["faults"].configure(text=str(f))
        stat_labels["hit_rate"].configure(
            text=f"{h / shown * 100:.1f}%" if shown else "0%")
        stat_labels["fault_rate"].configure(
            text=f"{f / shown * 100:.1f}%" if shown else "0%")
        draw_meter()
        update_table()
        prev_btn.set_enabled(shown > 0)
        next_btn.set_enabled(shown < total)
        all_btn.set_enabled(shown < total)
        clear_btn.set_enabled(total > 0)
        play_btn.set_enabled(total > 0)
        play_btn.set_text("Pause" if st["timer"] else "Auto-play")
        root.after_idle(fit_window)

    # ---- actions
    def stop():
        if st["timer"] is not None:
            root.after_cancel(st["timer"])
            st["timer"] = None

    def start():
        stop()
        pages, err = parse_reference(ref_var.get())
        if err:
            error_lbl.configure(text=err)
            return
        error_lbl.configure(text="")
        st["pages"] = pages
        st["frames"] = int(frames_var.get())
        st["steps"] = simulate(pages, st["frames"], st["algo"])
        st["shown"] = 0
        st["gen"] += 1
        render()

    def go(delta):
        stop()
        st["shown"] = max(0, min(len(st["steps"]), st["shown"] + delta))
        render()

    def show_all():
        stop()
        st["shown"] = len(st["steps"])
        render()

    def clear_all():
        stop()
        st.update(steps=[], pages=[], shown=0)
        st["gen"] += 1
        error_lbl.configure(text="")
        set_message("Choose your settings, then click Start / Restart.")
        render()

    def tick():
        st["timer"] = None
        if st["shown"] < len(st["steps"]):
            st["shown"] += 1
            if st["shown"] < len(st["steps"]):
                st["timer"] = root.after(SPEEDS[speed_var.get()], tick)
        render()

    def toggle_play():
        if st["timer"] is not None:
            stop()
            render()
            return
        if not st["steps"]:
            return
        if st["shown"] >= len(st["steps"]):
            st["shown"] = 0
        st["timer"] = root.after(SPEEDS[speed_var.get()], tick)
        render()

    def load_example(ref, frames):
        ref_var.set(ref)
        frames_var.set(str(frames))
        start()

    ref_entry.bind("<Return>", lambda e: start())
    set_algo("FIFO")
    set_message("Choose your settings, then click Start / Restart.")
    render()

    # ---- optional built-in smoke test:  python virtual_memory_simulator.py --smoke
    result = {"code": 0}

    def run_smoke():
        try:
            ref_var.set("1, 2, 3, 1, 4, 5")
            frames_var.set("3")
            set_algo("FIFO")
            start()
            assert len(st["steps"]) == 6 and st["shown"] == 0
            for _ in range(6):
                go(1)
            assert stat_labels["hits"].cget("text") == "1"
            assert stat_labels["faults"].cget("text") == "5"
            assert stat_labels["fault_rate"].cget("text") == "83.3%"
            go(-1)
            show_all()
            for key in ALGORITHMS:                       # every algorithm
                set_algo(key)
                load_example("7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1", 3)
                show_all()
            assert st["steps"][-1].faults == 9           # Optimal
            frames_var.set("8")
            ref_var.set("A b C 12 a")
            start()
            show_all()
            ref_var.set("bad!input")
            start()
            assert error_lbl.cget("text")
            ref_var.set("1 2 3 1 4 5")
            frames_var.set("3")
            start()
            toggle_play()
            toggle_play()
            clear_all()
            assert not st["steps"] and st["shown"] == 0
            print("GUI smoke test passed.")
        except Exception:
            traceback.print_exc()
            result["code"] = 1
        finally:
            root.destroy()

    if smoke:
        root.after(400, run_smoke)
    root.mainloop()
    return result["code"]


# ---------------------------------------------------------------------------
# 4. Self-test against the results documented in the project report
# ---------------------------------------------------------------------------
def self_test() -> None:
    def totals(ref, n, algo):
        s = simulate(ref.split(), n, algo)[-1]
        return s.hits, s.faults

    textbook = "1 2 3 1 4 5"
    for a in ALGORITHMS:
        assert totals(textbook, 3, a) == (1, 5), a

    longer = "7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1"
    assert totals(longer, 3, "FIFO") == (5, 15)
    assert totals(longer, 3, "LRU") == (8, 12)
    assert totals(longer, 3, "OPT") == (11, 9)

    # evicted pages from the report's FIFO / LRU / Optimal tables
    ev = lambda a: [s.evicted for s in simulate(textbook.split(), 3, a)][4:]
    assert ev("FIFO") == ["1", "2"]
    assert ev("LRU") == ["2", "3"]
    assert ev("OPT") == ["3", "4"]

    # Belady's anomaly: FIFO gets worse with 4 frames than with 3
    b = "1 2 3 4 1 2 5 1 2 3 4 5"
    assert totals(b, 3, "FIFO")[1] == 9 and totals(b, 4, "FIFO")[1] == 10
    print("All self-tests passed.")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] in (["--help"], ["-h"]):
        print_help()
    elif args[:1] == ["--test"]:
        self_test()
    elif args[:1] == ["--cli"]:
        ref = args[1] if len(args) > 1 else "1,2,3,1,4,5"
        run_cli(ref, int(args[2]) if len(args) > 2 else 3,
                args[3] if len(args) > 3 else "FIFO")
    else:
        sys.exit(run_gui(smoke=args[:1] == ["--smoke"]))