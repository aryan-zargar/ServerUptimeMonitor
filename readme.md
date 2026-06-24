# Server Monitor

A lightweight desktop app that pings a list of servers on a set interval and shows their online / offline status in real time. Supports Persian (RTL) labels and compiles to a single Windows `.exe` via GitHub Actions.

---

## Features

- **Animated pulse dot** — glowing cyan ring when a server is online, solid red when offline
- **Live countdown** — footer shows seconds until the next poll
- **Aggregate stats** — header bar shows total online / offline counts at a glance
- **Scrollable list** — handles any number of servers without clipping
- **RTL / Persian labels** — آنلاین / آفلاین rendered correctly via `arabic-reshaper` + `python-bidi`
- **Cross-platform ping** — works on Windows and Linux/macOS out of the box
- **One-click Windows build** — GitHub Actions workflow produces a standalone `.exe`

---

## Getting Started

### Requirements

- Python 3.9+
- `pip install arabic-reshaper python-bidi`

### Run from source

```bash
python monitor.py
```

### Configure servers

Edit `servers.csv` (placed next to `monitor.py` or the `.exe`):

```
192.168.1.1,Router
192.168.1.10,NAS
8.8.8.8,Google DNS
```

Format: `ip_or_hostname,display_title` — one server per line, UTF-8 encoded.  
If the file is missing, two public DNS servers are used as a fallback.

---

## Build a Windows EXE

### Via GitHub Actions (recommended)

1. Push your code to the `main` branch (or trigger the workflow manually).
2. The `Build Windows EXE` workflow runs on `windows-latest`.
3. Download the artifact **ServerMonitor-windows** from the Actions tab — it contains `ServerMonitor.exe` and a template `servers.csv`.

### Locally (Windows)

```powershell
pip install pyinstaller arabic-reshaper python-bidi
pyinstaller --onefile --windowed --name "ServerMonitor" monitor.py
# Output: dist\ServerMonitor.exe
```

---

## Project structure

```
.
├── monitor.py        # Main application
├── servers.csv       # Server list (edit this)
├── build.yml         # GitHub Actions workflow  (.github/workflows/)
└── README.md
```

---

### License

No License