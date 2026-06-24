import tkinter as tk
from tkinter import font as tkfont
import threading, subprocess, platform, time, csv, os, math
import arabic_reshaper
from bidi.algorithm import get_display

# ── Config ────────────────────────────────────────────────────────────────────
CSV_FILE      = "servers.csv"
POLL_INTERVAL = 10          # seconds between polls

# ── Palette ───────────────────────────────────────────────────────────────────
BG        = "#0a0e17"       # near-black navy
SURFACE   = "#111827"       # card background
SURFACE2  = "#0f1520"       # alternating row
BORDER    = "#1e2d3d"       # subtle border
TEXT      = "#e2e8f0"       # primary text
DIM       = "#4a6070"       # muted / secondary
CYAN      = "#00d4ff"       # accent / online
RED       = "#ff4d6a"       # offline
AMBER     = "#f5a623"       # checking / indeterminate
GLOW_ON   = "#003d4d"       # online glow bg
GLOW_OFF  = "#3d0011"       # offline glow bg

WIN_W, WIN_H = 620, 480

# ── RTL helper ────────────────────────────────────────────────────────────────
def fa(text):
    return get_display(arabic_reshaper.reshape(text))

# ── Ping ──────────────────────────────────────────────────────────────────────
def ping(host):
    cmd = (["ping", "-n", "1", "-w", "1000", host]
           if platform.system() == "Windows"
           else ["ping", "-c", "1", "-W", "1", host])
    try:
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=3)
        return r.returncode == 0
    except Exception:
        return False

# ── CSV loader ────────────────────────────────────────────────────────────────
def load_csv():
    if not os.path.exists(CSV_FILE):
        return [{"ip": "8.8.8.8",  "title": "Google DNS"},
                {"ip": "1.1.1.1",  "title": "Cloudflare DNS"}]
    with open(CSV_FILE, newline="", encoding="utf-8-sig") as f:
        return [{"ip": r[0].strip(), "title": r[1].strip()}
                for r in csv.reader(f) if len(r) >= 2 and r[0].strip()]

# ── Animated pulse dot ────────────────────────────────────────────────────────
class PulseDot(tk.Canvas):
    """A canvas that renders an animated pulsing dot for online status."""

    RADIUS     = 6
    PULSE_MAX  = 14
    SIZE       = 34          # canvas size

    def __init__(self, parent, bg_color, **kw):
        super().__init__(parent, width=self.SIZE, height=self.SIZE,
                         bg=bg_color, highlightthickness=0, **kw)
        self._color   = CYAN
        self._state   = "idle"   # idle | online | offline
        self._phase   = 0.0
        self._animating = False
        self._cx = self._cy = self.SIZE // 2

        self._ring  = self.create_oval(0, 0, 0, 0, outline=CYAN, width=1)
        self._dot   = self.create_oval(0, 0, 0, 0, fill=DIM, outline="")

    def set_state(self, state):
        """state: 'online' | 'offline' | 'checking'"""
        self._state = state
        self._color = {
            "online":   CYAN,
            "offline":  RED,
            "checking": AMBER,
        }.get(state, DIM)
        if state == "online":
            if not self._animating:
                self._animating = True
                self._animate()
        else:
            self._animating = False
            self._phase = 0.0
            self._draw_static()

    def _draw_static(self):
        cx, cy, r = self._cx, self._cy, self.RADIUS
        self.coords(self._ring, 0, 0, 0, 0)
        self.itemconfig(self._dot, fill=self._color)
        self.coords(self._dot, cx-r, cy-r, cx+r, cy+r)

    def _animate(self):
        if not self._animating:
            self._draw_static()
            return
        cx, cy, r = self._cx, self._cy, self.RADIUS
        # pulse ring expands and fades
        t = (math.sin(self._phase * math.pi) + 1) / 2   # 0→1→0
        pr = r + t * (self.PULSE_MAX - r)
        alpha = int((1 - t) * 200)
        hex_alpha = f"#{alpha:02x}"
        # Approximate alpha by interpolating between CYAN and BG
        ring_color = self._lerp_color(CYAN, self.cget("bg"), t)
        self.itemconfig(self._ring, outline=ring_color)
        self.coords(self._ring, cx-pr, cy-pr, cx+pr, cy+pr)
        self.itemconfig(self._dot, fill=CYAN)
        self.coords(self._dot, cx-r, cy-r, cx+r, cy+r)
        self._phase = (self._phase + 0.04) % 2.0
        self.after(33, self._animate)   # ~30 fps

    @staticmethod
    def _lerp_color(hex_a, hex_b, t):
        """Linearly interpolate between two hex colors."""
        def parse(h):
            h = h.lstrip("#")
            return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
        a, b = parse(hex_a), parse(hex_b)
        r = tuple(int(a[i] + (b[i]-a[i]) * t) for i in range(3))
        return "#{:02x}{:02x}{:02x}".format(*r)


# ── Main app ──────────────────────────────────────────────────────────────────
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Server Monitor")
        self.configure(bg=BG)
        self.geometry(f"{WIN_W}x{WIN_H}")
        self.resizable(True, True)
        self.minsize(480, 300)

        self.servers  = load_csv()
        self.rows     = {}        # ip → (dot, title_lbl, status_lbl, row_bg)
        self._stop    = threading.Event()
        self._countdown = POLL_INTERVAL
        self._timer_id  = None

        self._build()
        self._start_poll()

    # ── Layout ─────────────────────────────────────────────────────────────────
    def _build(self):
        # ── top bar ──
        top = tk.Frame(self, bg=SURFACE, pady=0)
        top.pack(fill="x")

        tk.Label(top, text="⬡  SERVER MONITOR", font=("Consolas", 11, "bold"),
                 bg=SURFACE, fg=CYAN, padx=16, pady=12).pack(side="left")

        self._stat_var = tk.StringVar(value="")
        tk.Label(top, textvariable=self._stat_var, font=("Consolas", 9),
                 bg=SURFACE, fg=DIM, padx=16).pack(side="right")

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

        # ── column headers ──
        hdr = tk.Frame(self, bg=BG, pady=0)
        hdr.pack(fill="x", padx=16, pady=(10, 4))

        for txt, anchor, expand, minw in [
            ("STATUS", "w", False, 70),
            ("HOST / TITLE", "w", True, 140),
            ("IP ADDRESS", "e", False, 130),
        ]:
            tk.Label(hdr, text=txt, font=("Consolas", 7, "bold"),
                     bg=BG, fg=DIM, anchor=anchor,
                     width=minw//7).pack(side="left", expand=expand, fill="x")

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=16)

        # ── scrollable server list ──
        self._canvas = tk.Canvas(self, bg=BG, highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical",
                                 command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)

        self.body = tk.Frame(self._canvas, bg=BG)
        self._canvas_window = self._canvas.create_window(
            (0, 0), window=self.body, anchor="nw")

        self.body.bind("<Configure>", self._on_body_resize)
        self._canvas.bind("<Configure>", self._on_canvas_resize)
        self._canvas.bind_all("<MouseWheel>",  self._on_mousewheel)
        self._canvas.bind_all("<Button-4>",    self._on_mousewheel)
        self._canvas.bind_all("<Button-5>",    self._on_mousewheel)

        for i, srv in enumerate(self.servers):
            self._add_row(i, srv)

        # ── footer ──
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        self._footer_var = tk.StringVar(value="  Initializing…")
        tk.Label(self, textvariable=self._footer_var,
                 font=("Consolas", 8), bg=BG, fg=DIM,
                 anchor="w", padx=14, pady=5).pack(fill="x")

    def _add_row(self, idx, srv):
        bg = SURFACE if idx % 2 == 0 else SURFACE2

        row = tk.Frame(self.body, bg=bg)
        row.pack(fill="x", pady=1)

        # left accent bar (colored by status later)
        accent = tk.Frame(row, bg=BORDER, width=3)
        accent.pack(side="left", fill="y")

        # pulse dot
        dot = PulseDot(row, bg)
        dot.pack(side="left", padx=(10, 6), pady=10)
        dot.set_state("checking")

        # title
        title_lbl = tk.Label(row, text=srv["title"],
                              font=("Consolas", 10), bg=bg, fg=TEXT,
                              anchor="w")
        title_lbl.pack(side="left", fill="x", expand=True, padx=(0, 8))

        # ip
        ip_lbl = tk.Label(row, text=srv["ip"],
                           font=("Consolas", 10), bg=bg, fg=DIM,
                           anchor="e", padx=14)
        ip_lbl.pack(side="right")

        # status text (below title, compact)
        status_var = tk.StringVar(value="بررسی حال در")
        status_lbl = tk.Label(row, textvariable=status_var,
                               font=("Consolas", 8), bg=bg, fg=AMBER,
                               anchor="w")
        status_lbl.pack(side="left")

        self.rows[srv["ip"]] = {
            "dot":        dot,
            "status_var": status_var,
            "status_lbl": status_lbl,
            "accent":     accent,
            "bg":         bg,
        }

    # ── Canvas resize helpers ──────────────────────────────────────────────────
    def _on_body_resize(self, _event):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _on_canvas_resize(self, event):
        self._canvas.itemconfig(self._canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        if event.num == 4:
            self._canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self._canvas.yview_scroll(1, "units")
        else:
            self._canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    # ── Polling ───────────────────────────────────────────────────────────────
    def _start_poll(self):
        self._countdown = POLL_INTERVAL
        threading.Thread(target=self._check, daemon=True).start()

    def _check(self):
        results = {s["ip"]: ping(s["ip"]) for s in self.servers}
        self.after(0, lambda r=results: self._apply(r))
        # countdown tick on main thread
        self.after(0, self._tick)

    def _tick(self):
        if self._stop.is_set():
            return
        if self._countdown > 0:
            self._footer_var.set(
                f"  Next check in {self._countdown}s  ·  "
                f"polling every {POLL_INTERVAL}s")
            self._countdown -= 1
            self._timer_id = self.after(1000, self._tick)
        else:
            self._footer_var.set("  Polling…")
            self._start_poll()

    def _apply(self, results):
        up   = sum(results.values())
        down = len(results) - up
        self._stat_var.set(
            f"▲ {up} online   ▼ {down} offline   total {len(results)}")

        for ip, ok in results.items():
            if ip not in self.rows:
                continue
            info = self.rows[ip]
            dot        = info["dot"]
            status_var = info["status_var"]
            status_lbl = info["status_lbl"]
            accent     = info["accent"]

            if ok:
                dot.set_state("online")
                status_var.set(fa("آنلاین"))
                status_lbl.config(fg=CYAN)
                accent.config(bg=CYAN)
            else:
                dot.set_state("offline")
                status_var.set(fa("آفلاین"))
                status_lbl.config(fg=RED)
                accent.config(bg=RED)

    def destroy(self):
        self._stop.set()
        if self._timer_id:
            try:
                self.after_cancel(self._timer_id)
            except Exception:
                pass
        super().destroy()


if __name__ == "__main__":
    App().mainloop()