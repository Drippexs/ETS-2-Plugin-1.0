import ctypes
import json
import os
import threading
import time
import tkinter as tk
from pynput import keyboard

# Windows API Konstanten (kein Fokus-Klau = kein Raustappen!)
GWL_EXSTYLE = -20
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOOLWINDOW = 0x00000080

SendInput = ctypes.windll.user32.SendInput
PUL = ctypes.POINTER(ctypes.c_ulong)


class KeyBdInput(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", PUL),
    ]


class HardwareInput(ctypes.Structure):
    _fields_ = [("uMsg", ctypes.c_ulong), ("wParamL", ctypes.c_short), ("wParamH", ctypes.c_ushort)]


class MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", PUL),
    ]


class Input_I(ctypes.Union):
    _fields_ = [("ki", KeyBdInput), ("mi", MouseInput), ("hi", HardwareInput)]


class Input(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("ii", Input_I)]


KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008

SCANCODES = {
    "E": (0x12, False),       # Zündung / Motor
    "F": (0x21, False),       # Warnblinker
    "L": (0x26, False),       # Licht
    "K": (0x25, False),       # Fernlicht
    "H": (0x23, False),       # Hupe
    "INSERT": (0x52, True),   # Fenster links hoch
    "DELETE": (0x53, True),   # Fenster links runter
    "HOME": (0x47, True),     # Fenster rechts hoch
    "END": (0x4F, True),      # Fenster rechts runter
    "UP": (0x48, True),       # Luftfederung vorne hoch
    "DOWN": (0x50, True),     # Luftfederung vorne runter
    "LEFT": (0x4B, True),     # Luftfederung hinten hoch
    "RIGHT": (0x4D, True),    # Luftfederung hinten runter
}

# Alle wählbaren Funktionen für das Mini-Menü (wie bei AllinBro)
ACTIONS = {
    "smart_start": {"label": "🔑 Smart Start", "color": "#8e44ad", "type": "smart_start"},
    "warn":        {"label": "⚠ Warnblinker",  "color": "#c0392b", "key": "F",      "hold": 0.10},
    "licht":       {"label": "💡 Licht",        "color": "#2980b9", "key": "L",      "hold": 0.10},
    "fern":        {"label": "🔦 Fernlicht",    "color": "#2471a3", "key": "K",      "hold": 0.10},
    "hupe":        {"label": "📯 Hupe",         "color": "#16a085", "key": "H",      "hold": 0.45},
    "fl_up":       {"label": "🪟 L ▲",          "color": "#27ae60", "key": "INSERT", "hold": 1.40},
    "fl_dn":       {"label": "🪟 L ▼",          "color": "#1e8449", "key": "DELETE", "hold": 1.40},
    "fr_up":       {"label": "🪟 R ▲",          "color": "#27ae60", "key": "HOME",   "hold": 1.40},
    "fr_dn":       {"label": "🪟 R ▼",          "color": "#1e8449", "key": "END",    "hold": 1.40},
    "fv_up":       {"label": "🚛 Vorne ▲",      "color": "#d68910", "key": "UP",     "hold": 1.00},
    "fv_dn":       {"label": "🚛 Vorne ▼",      "color": "#b9770e", "key": "DOWN",   "hold": 1.00},
    "fh_up":       {"label": "🚛 Hinten ▲",     "color": "#d68910", "key": "LEFT",   "hold": 1.00},
    "fh_dn":       {"label": "🚛 Hinten ▼",     "color": "#b9770e", "key": "RIGHT",  "hold": 1.00},
}


def send_key(name, hold_seconds=0.10):
    code, extended = SCANCODES[name]
    flags_down = KEYEVENTF_SCANCODE | (KEYEVENTF_EXTENDEDKEY if extended else 0)
    flags_up = KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP | (KEYEVENTF_EXTENDEDKEY if extended else 0)

    extra = ctypes.c_ulong(0)
    ii_ = Input_I()
    ii_.ki = KeyBdInput(0, code, flags_down, 0, ctypes.pointer(extra))
    x = Input(ctypes.c_ulong(1), ii_)
    SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))

    time.sleep(hold_seconds)

    ii_.ki = KeyBdInput(0, code, flags_up, 0, ctypes.pointer(extra))
    x = Input(ctypes.c_ulong(1), ii_)
    SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))


def trigger_action(action_id):
    act = ACTIONS.get(action_id)
    if not act:
        return

    def _run():
        if act.get("type") == "smart_start":
            # 1. Zündung & Vorglühen -> 2. Motor anlassen
            send_key("E", 0.12)
            time.sleep(1.35)
            send_key("E", 1.15)
        else:
            send_key(act["key"], act.get("hold", 0.10))

    threading.Thread(target=_run, daemon=True).start()


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "ets2_cockpit_hotspots.json")

# Start-Schalter (können jederzeit per Rechtsklick ergänzt oder per Mittelklick gelöscht werden)
DEFAULT_SWITCHES = [
    {"action": "smart_start", "rx": 0.43, "ry": 0.63},
    {"action": "warn",        "rx": 0.56, "ry": 0.56},
]


class AllinBroStyleCockpit:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("ETS2 Clickable Cockpit")
        self.root.overrideredirect(True)  # Kein Fensterrahmen -> kein Fokus-Klau!
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.85)

        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()
        self.root.geometry(f"{self.screen_w}x{self.screen_h}+0+0")

        # Fast unsichtbarer Klick-Hintergrund (alpha=1/255 fängt Rechtsklicks überall im Cockpit ab)
        self.canvas = tk.Canvas(
            self.root,
            width=self.screen_w,
            height=self.screen_h,
            bg="#010101",
            highlightthickness=0,
            cursor="crosshair",
        )
        self.canvas.pack(fill="both", expand=True)
        self.root.wm_attributes("-transparentcolor", "#010101")

        self.switches = self._load_switches()
        self.widgets = []
        self.menu = None
        self.active = False

        self._make_no_activate()
        self._build_hud()
        self._redraw_switches()
        self._start_hotkey_listener()

        self.root.withdraw()

    def _make_no_activate(self):
        # Verhindert, dass Windows beim Klick auf das Overlay aus ETS2 raustappt
        self.root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
        if hwnd == 0:
            hwnd = self.root.winfo_id()
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW)

    def _load_switches(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    return data
            except Exception:
                pass
        return [dict(s) for s in DEFAULT_SWITCHES]

    def _save_switches(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.switches, f, indent=2)
        except Exception:
            pass

    def _build_hud(self):
        # Dezente Info-Leiste oben
        hud = tk.Label(
            self.root,
            text="COCKPIT-MODUS  |  Linksklick = Schalter drücken  |  Rechtsklick ins Cockpit = Neuen Schalter setzen  |  Mittelklick = Löschen  |  [ALT] / [F9] = Aus",
            bg="#141414",
            fg="#f1c40f",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=5,
        )
        hud.place(relx=0.5, y=16, anchor="center")

        # Unsichtbare Klickfläche über das gesamte Cockpit für "Rechtsklick -> Schalter hinzufügen"
        click_catcher = tk.Frame(self.root, bg="#020202")
        click_catcher.place(x=0, y=34, width=self.screen_w, height=self.screen_h - 34)
        # Sehr geringe Transparenz auf der Fläche, damit Klicks überall im 3D-Cockpit erkannt werden
        self.root.wm_attributes("-transparentcolor", "#010101")
        click_catcher.bind("<Button-3>", self._open_add_menu)
        click_catcher.bind("<Button-1>", lambda _e: self._close_menu())
        self.catcher = click_catcher

    def _open_add_menu(self, event):
        self._close_menu()
        rx = event.x_root / max(1, self.screen_w)
        ry = event.y_root / max(1, self.screen_h)

        menu_frame = tk.Frame(self.root, bg="#1c1c1c", bd=2, relief="ridge")
        tk.Label(
            menu_frame,
            text="Schalter hier setzen:",
            bg="#1c1c1c",
            fg="#f1c40f",
            font=("Segoe UI", 8, "bold"),
            padx=8,
            pady=4,
        ).pack(fill="x")

        for act_id, info in ACTIONS.items():
            btn = tk.Label(
                menu_frame,
                text=info["label"],
                bg="#2a2a2a",
                fg="white",
                font=("Segoe UI", 8, "bold"),
                anchor="w",
                padx=10,
                pady=3,
                cursor="hand2",
            )
            btn.pack(fill="x", pady=1)
            btn.bind("<Enter>", lambda _e, b=btn, c=info["color"]: b.configure(bg=c))
            btn.bind("<Leave>", lambda _e, b=btn: b.configure(bg="#2a2a2a"))
            btn.bind("<Button-1>", lambda _e, a=act_id, x=rx, y=ry: self._add_switch(a, x, y))

        menu_frame.place(x=event.x_root, y=event.y_root)
        self.menu = menu_frame

    def _close_menu(self):
        if self.menu:
            self.menu.destroy()
            self.menu = None

    def _add_switch(self, action_id, rx, ry):
        self._close_menu()
        self.switches.append({"action": action_id, "rx": rx, "ry": ry})
        self._save_switches()
        self._redraw_switches()

    def _remove_switch(self, index):
        self._close_menu()
        if 0 <= index < len(self.switches):
            self.switches.pop(index)
            self._save_switches()
            self._redraw_switches()

    def _redraw_switches(self):
        for w in self.widgets:
            w.destroy()
        self.widgets.clear()

        for idx, sw in enumerate(self.switches):
            act = ACTIONS.get(sw["action"])
            if not act:
                continue
            px = int(sw["rx"] * self.screen_w)
            py = int(sw["ry"] * self.screen_h)

            lbl = tk.Label(
                self.root,
                text=act["label"],
                bg=act["color"],
                fg="white",
                font=("Segoe UI", 9, "bold"),
                padx=8,
                pady=4,
                relief="raised",
                bd=2,
                cursor="hand2",
            )
            lbl.place(x=px, y=py, anchor="center")
            lbl.lift()

            # Linksklick: Funktion auslösen und Overlay sofort schließen (ohne Raustappen!)
            lbl.bind("<Button-1>", lambda _e, a=sw["action"]: self._click_switch(a))
            # Mittelklick (Mausrad): Schalter wieder löschen
            lbl.bind("<Button-2>", lambda _e, i=idx: self._remove_switch(i))
            # Rechtsklick auf Schalter: ebenfalls Menü öffnen, um neuen Schalter daneben zu setzen
            lbl.bind("<Button-3>", self._open_add_menu)

            self.widgets.append(lbl)

    def _click_switch(self, action_id):
        self._close_menu()
        self._hide_overlay()
        threading.Timer(0.05, lambda: trigger_action(action_id)).start()

    def _show_overlay(self):
        self.root.deiconify()
        self._make_no_activate()
        self.root.attributes("-topmost", True)
        self.active = True

    def _hide_overlay(self):
        self._close_menu()
        self.root.withdraw()
        self.active = False

    def toggle(self):
        self.root.after(0, self._hide_overlay if self.active else self._show_overlay)

    def _start_hotkey_listener(self):
        def on_press(key):
            if key in (keyboard.Key.alt_l, keyboard.Key.alt_r, keyboard.Key.f9):
                self.toggle()

        listener = keyboard.Listener(on_press=on_press)
        listener.daemon = True
        listener.start()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    AllinBroStyleCockpit().run()
