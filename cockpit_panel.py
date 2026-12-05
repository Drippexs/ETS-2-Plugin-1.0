import ctypes
import json
import os
import threading
import time
import tkinter as tk
from pynput import keyboard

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
    "F": (0x21, False),
    "L": (0x26, False),
    "K": (0x25, False),
    "INSERT": (0x52, True),
    "DELETE": (0x53, True),
    "HOME": (0x47, True),
    "END": (0x4F, True),
    "UP": (0x48, True),
    "DOWN": (0x50, True),
    "LEFT": (0x4B, True),
    "RIGHT": (0x4D, True),
}


def press_scancode(name, hold_seconds=0.10):
    def _run():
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

    threading.Thread(target=_run, daemon=True).start()


# Liegt immer im selben Ordner wie die EXE (z. B. D:\Plugin\ets2_cockpit_hotspots.json)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "ets2_cockpit_hotspots.json")

# Prozentuale Positionen (rx = 0.0 links bis 1.0 rechts, ry = 0.0 oben bis 1.0 unten)
AUTO_COCKPIT_PRESET = [
    {"id": "warn", "label": "⚠ Warnblinker", "key": "F", "hold": 0.10, "rx": 0.56, "ry": 0.56, "color": "#c0392b"},
    {"id": "licht", "label": "💡 Licht", "key": "L", "hold": 0.10, "rx": 0.36, "ry": 0.58, "color": "#2980b9"},
    {"id": "fern", "label": "🔦 Fernlicht", "key": "K", "hold": 0.10, "rx": 0.36, "ry": 0.63, "color": "#2471a3"},
    {"id": "fl_up", "label": "🪟 L ▲", "key": "INSERT", "hold": 1.40, "rx": 0.22, "ry": 0.64, "color": "#27ae60"},
    {"id": "fl_dn", "label": "🪟 L ▼", "key": "DELETE", "hold": 1.40, "rx": 0.22, "ry": 0.69, "color": "#1e8449"},
    {"id": "fr_up", "label": "🪟 R ▲", "key": "HOME", "hold": 1.40, "rx": 0.78, "ry": 0.64, "color": "#27ae60"},
    {"id": "fr_dn", "label": "🪟 R ▼", "key": "END", "hold": 1.40, "rx": 0.78, "ry": 0.69, "color": "#1e8449"},
    {"id": "fv_up", "label": "🚛 Vorne ▲", "key": "UP", "hold": 1.00, "rx": 0.65, "ry": 0.60, "color": "#d68910"},
    {"id": "fv_dn", "label": "🚛 Vorne ▼", "key": "DOWN", "hold": 1.00, "rx": 0.65, "ry": 0.65, "color": "#b9770e"},
    {"id": "fh_up", "label": "🚛 Hinten ▲", "key": "LEFT", "hold": 1.00, "rx": 0.72, "ry": 0.60, "color": "#d68910"},
    {"id": "fh_dn", "label": "🚛 Hinten ▼", "key": "RIGHT", "hold": 1.00, "rx": 0.72, "ry": 0.65, "color": "#b9770e"},
]


class Cockpit3DOverlay:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("ETS2 3D Cockpit Maus-Overlay")
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.80)

        self.trans_color = "#010101"
        self.root.configure(bg=self.trans_color)
        self.root.wm_attributes("-transparentcolor", self.trans_color)

        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()

        self.hotspots = self._load_positions()
        self.active = False
        self.drag_data = {"widget": None, "item": None, "x": 0, "y": 0}

        self._build_ui()
        self._start_hotkey_listener()
        self.root.withdraw()

    def _load_positions(self):
        items = [dict(h) for h in AUTO_COCKPIT_PRESET]
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                by_id = {item["id"]: item for item in saved}
                for h in items:
                    if h["id"] in by_id:
                        h["rx"] = by_id[h["id"]].get("rx", h["rx"])
                        h["ry"] = by_id[h["id"]].get("ry", h["ry"])
            except Exception:
                pass
        return items

    def _save_positions(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.hotspots, f, indent=2)
        except Exception:
            pass

    def _reset_auto_layout(self):
        if os.path.exists(CONFIG_FILE):
            try:
                os.remove(CONFIG_FILE)
            except Exception:
                pass
        for item, widget in zip(self.hotspots, self.widgets):
            preset = next((p for p in AUTO_COCKPIT_PRESET if p["id"] == item["id"]), None)
            if preset:
                item["rx"] = preset["rx"]
                item["ry"] = preset["ry"]
                widget.place(x=int(item["rx"] * self.screen_w), y=int(item["ry"] * self.screen_h), anchor="center")

    def _build_ui(self):
        self.widgets = []

        banner = tk.Label(
            self.root,
            text="COCKPIT-MAUS  |  Linksklick = Drücken  |  Rechtsklick + Ziehen = Position merken  |  [ALT] / [F9] = Schließen",
            bg="#111111",
            fg="#f1c40f",
            font=("Segoe UI", 10, "bold"),
            padx=12,
            pady=6,
        )
        banner.place(relx=0.5, y=18, anchor="center")

        reset_btn = tk.Button(
            self.root,
            text="Auto-Layout Reset",
            bg="#2c3e50",
            fg="white",
            font=("Segoe UI", 8, "bold"),
            padx=8,
            pady=4,
            command=self._reset_auto_layout,
        )
        reset_btn.place(relx=0.92, y=18, anchor="center")

        for item in self.hotspots:
            px = int(item["rx"] * self.screen_w)
            py = int(item["ry"] * self.screen_h)

            btn = tk.Label(
                self.root,
                text=item["label"],
                bg=item["color"],
                fg="white",
                font=("Segoe UI", 9, "bold"),
                padx=8,
                pady=4,
                relief="raised",
                bd=2,
                cursor="hand2",
            )
            btn.place(x=px, y=py, anchor="center")
            self.widgets.append(btn)

            btn.bind("<Button-1>", lambda e, it=item: self._trigger_and_return(it))
            btn.bind("<ButtonPress-3>", lambda e, w=btn, it=item: self._start_drag(e, w, it))
            btn.bind("<B3-Motion>", self._on_drag)
            btn.bind("<ButtonRelease-3>", self._stop_drag)

    def _trigger_and_return(self, item):
        self._hide_overlay()
        threading.Timer(0.08, lambda: press_scancode(item["key"], item["hold"])).start()

    def _start_drag(self, event, widget, item):
        self.drag_data["widget"] = widget
        self.drag_data["item"] = item
        self.drag_data["x"] = event.x
        self.drag_data["y"] = event.y

    def _on_drag(self, event):
        w = self.drag_data["widget"]
        it = self.drag_data["item"]
        if not w:
            return
        new_x = w.winfo_x() + (event.x - self.drag_data["x"]) + (w.winfo_width() // 2)
        new_y = w.winfo_y() + (event.y - self.drag_data["y"]) + (w.winfo_height() // 2)
        w.place(x=new_x, y=new_y, anchor="center")
        it["rx"] = max(0.0, min(1.0, new_x / max(1, self.screen_w)))
        it["ry"] = max(0.0, min(1.0, new_y / max(1, self.screen_h)))

    def _stop_drag(self, _event):
        self.drag_data["widget"] = None
        self._save_positions()

    def _show_overlay(self):
        self.root.deiconify()
        self.root.attributes("-topmost", True)
        self.root.focus_force()
        self.active = True

    def _hide_overlay(self):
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
    Cockpit3DOverlay().run()
