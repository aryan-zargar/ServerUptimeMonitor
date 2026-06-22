import tkinter as tk
import threading, subprocess, platform, time, csv, os
import arabic_reshaper
from bidi.algorithm import get_display

CSV_FILE      = "servers.csv"
POLL_INTERVAL = 10

BG      = "#0d1117"
SURFACE = "#161b22"
BORDER  = "#30363d"
TEXT    = "#e6edf3"
DIM     = "#8b949e"
GREEN   = "#3fb950"
RED     = "#f85149"

def fa(text):
    return get_display(arabic_reshaper.reshape(text))

def ping(host):
    cmd = ["ping", "-n","1","-w","1000", host] if platform.system()=="Windows" \
          else ["ping","-c","1","-W","1", host]
    try:
        return subprocess.run(cmd, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=3).returncode == 0
    except:
        return False

def load_csv():
    if not os.path.exists(CSV_FILE):
        return [{"ip":"8.8.8.8","title":"Google DNS"},
                {"ip":"1.1.1.1","title":"Cloudflare DNS"}]
    with open(CSV_FILE, newline="", encoding="utf-8-sig") as f:
        return [{"ip": r[0].strip(), "title": r[1].strip()}
                for r in csv.reader(f) if len(r) >= 2 and r[0].strip()]

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Server Monitor")
        self.configure(bg=BG)
        self.resizable(True, True)

        self.servers = load_csv()
        self.rows    = {}
        self._stop   = threading.Event()

        self._build()
        self._poll()

    def _build(self):
        hdr = tk.Frame(self, bg=SURFACE)
        hdr.pack(fill="x")
        for txt, w in [("Title", 22), ("IP", 16), ("Status", 14)]:
            tk.Label(hdr, text=txt, font=("Consolas", 9, "bold"),
                     bg=SURFACE, fg=DIM, anchor="w",
                     padx=12, pady=7, width=w).pack(side="left")

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill="both", expand=True)

        for i, srv in enumerate(self.servers):
            bg = BG if i % 2 == 0 else SURFACE
            row = tk.Frame(self.body, bg=bg)
            row.pack(fill="x")
            tk.Frame(row, bg=BORDER, height=1).pack(fill="x", side="bottom")

            tk.Label(row, text=srv["title"], font=("Consolas", 10),
                     bg=bg, fg=TEXT, anchor="w", padx=12, pady=9,
                     width=22).pack(side="left")
            tk.Label(row, text=srv["ip"], font=("Consolas", 10),
                     bg=bg, fg=DIM, anchor="w", padx=12, pady=9,
                     width=16).pack(side="left")

            sv  = tk.StringVar(value="...")
            lbl = tk.Label(row, textvariable=sv, font=("Consolas", 10),
                           bg=bg, fg=DIM, anchor="w", padx=12, pady=9, width=14)
            lbl.pack(side="left")

            self.rows[srv["ip"]] = (sv, lbl)

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        self.footer = tk.StringVar(value="")
        tk.Label(self, textvariable=self.footer, font=("Consolas", 8),
                 bg=BG, fg=DIM, anchor="w", padx=12, pady=4).pack(fill="x")

    def _poll(self):
        if self._stop.is_set():
            return
        threading.Thread(target=self._check, daemon=True).start()

    def _check(self):
        results = {s["ip"]: ping(s["ip"]) for s in self.servers}
        self.after(0, lambda: self._apply(results))
        time.sleep(POLL_INTERVAL)
        self._poll()

    def _apply(self, results):
        up = sum(results.values())
        for ip, ok in results.items():
            if ip not in self.rows: continue
            sv, lbl = self.rows[ip]
            sv.set(fa("آنلاین ✅") if ok else fa("آفلاین ❌"))
            lbl.config(fg=GREEN if ok else RED)
        self.footer.set(f"  up: {up}  down: {len(results)-up}  — next check in {POLL_INTERVAL}s")

    def destroy(self):
        self._stop.set()
        super().destroy()

if __name__ == "__main__":
    App().mainloop()