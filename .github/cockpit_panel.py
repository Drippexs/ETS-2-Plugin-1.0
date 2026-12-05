import time
import threading
import tkinter as tk
from pynput import keyboard

kb = keyboard.Controller()

# Deine Tastenbelegung aus ETS2
KEY_WARNBLINKER = "f"
KEY_LICHT = "l"
KEY_FERNLICHT = "k"

KEY_FENSTER_L_HOCH = keyboard.Key.insert
KEY_FENSTER_L_RUNTER = keyboard.Key.delete
KEY_FENSTER_R_HOCH = keyboard.Key.home
KEY_FENSTER_R_RUNTER = keyboard.Key.end

KEY_FEDER_V_HOCH = keyboard.Key.up
KEY_FEDER_V_RUNTER = keyboard.Key.down
KEY_FEDER_H_HOCH = keyboard.Key.left
KEY_FEDER_H_RUNTER = keyboard.Key.right


def tap_key(key_obj, hold_seconds=0.08):
    def _run():
        kb.press(key_obj)
        time.sleep(hold_seconds)
        kb.release(key_obj)
    threading.Thread(target=_run, daemon=True).start()


class CockpitOverlay:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("ETS2 Cockpit")
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.90)
        self.root.configure(bg="#181a1f")

        self.root.geometry("+1150+60")

        self.visible = True
        self._build_ui()
        self._start_hotkey_listener()

    def _build_ui(self):
        header = tk.Label(
            self.root,
            text="ETS2 COCKPIT  [F9 = Ein/Aus]",
            bg="#181a1f",
            fg="#f5b041",
            font=("Segoe UI", 10, "bold"),
            pady=6,
        )
        header.pack(fill="x")

        tk.Label(
            self.root, text="LICHT & BLINKER", bg="#181a1f", fg="#9aa0a6", font=("Segoe UI", 8, "bold")
        ).pack(pady=(4, 2))

        row1 = tk.Frame(self.root, bg="#181a1f")
        row1.pack(padx=8, pady=2)
        tk.Button(row1, text="Warnblinker (F)", width=14, command=lambda: tap_key(KEY_WARNBLINKER)).grid(row=0, column=0, padx=2, pady=2)
        tk.Button(row1, text="Licht (L)", width=10, command=lambda: tap_key(KEY_LICHT)).grid(row=0, column=1, padx=2, pady=2)
        tk.Button(row1, text="Fernlicht (K)", width=11, command=lambda: tap_key(KEY_FERNLICHT)).grid(row=0, column=2, padx=2, pady=2)

        tk.Label(
            self.root, text="SCHEIBEN", bg="#181a1f", fg="#9aa0a6", font=("Segoe UI", 8, "bold")
        ).pack(pady=(8, 2))

        row2 = tk.Frame(self.root, bg="#181a1f")
        row2.pack(padx=8, pady=2)
        tk.Button(row2, text="Links Hoch", width=12, command=lambda: tap_key(KEY_FENSTER_L_HOCH, 1.3)).grid(row=0, column=0, padx=2, pady=2)
        tk.Button(row2, text="Links Runter", width=12, command=lambda: tap_key(KEY_FENSTER_L_RUNTER, 1.3)).grid(row=0, column=1, padx=2, pady=2)

        row3 = tk.Frame(self.root, bg="#181a1f")
        row3.pack(padx=8, pady=2)
        tk.Button(row3, text="Rechts Hoch", width=12, command=lambda: tap_key(KEY_FENSTER_R_HOCH, 1.3)).grid(row=0, column=0, padx=2, pady=2)
        tk.Button(row3, text="Rechts Runter", width=12, command=lambda: tap_key(KEY_FENSTER_R_RUNTER, 1.3)).grid(row=0, column=1, padx=2, pady=2)

        tk.Label(
            self.root, text="LUFTFEDERUNG (LKW HÖHE)", bg="#181a1f", fg="#9aa0a6", font=("Segoe UI", 8, "bold")
        ).pack(pady=(8, 2))

        row4 = tk.Frame(self.root, bg="#181a1f")
        row4.pack(padx=8, pady=2)
        tk.Button(row4, text="Vorne Hoch ↑", width=12, command=lambda: tap_key(KEY_FEDER_V_HOCH, 0.9)).grid(row=0, column=0, padx=2, pady=2)
        tk.Button(row4, text="Vorne Runter ↓", width=12, command=lambda: tap_key(KEY_FEDER_V_RUNTER, 0.9)).grid(row=0, column=1, padx=2, pady=2)

        row5 = tk.Frame(self.root, bg="#181a1f")
        row5.pack(padx=8, pady=(2, 8))
        tk.Button(row5, text="Hinten Hoch ←", width=12, command=lambda: tap_key(KEY_FEDER_H_HOCH, 0.9)).grid(row=0, column=0, padx=2, pady=2)
        tk.Button(row5, text="Hinten Runter →", width=12, command=lambda: tap_key(KEY_FEDER_H_RUNTER, 0.9)).grid(row=0, column=1, padx=2, pady=2)

    def _toggle_visibility(self):
        def _ui_toggle():
            if self.visible:
                self.root.withdraw()
                self.visible = False
            else:
                self.root.deiconify()
                self.root.attributes("-topmost", True)
                self.visible = True
        self.root.after(0, _ui_toggle)

    def _start_hotkey_listener(self):
        def on_press(key):
            if key == keyboard.Key.f9:
                self._toggle_visibility()

        listener = keyboard.Listener(on_press=on_press)
        listener.daemon = True
        listener.start()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    CockpitOverlay().run()
