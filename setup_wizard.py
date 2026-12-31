import os
import pathlib
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

APP_NAME = "New Year Parkour"
APP_VERSION = "1.0.0"
APP_EXE_NAME = "NewYearParkour.exe"
INSTALL_DIR_NAME = "NewYearParkour"

GAME_FILES = [
    "main.py",
    "config.py",
    "storage.py",
    "yandex_music.py",
    "audio.py",
    "levels.py",
    "entities.py",
    "renderer.py",
    "game.py",
]

# Color palette matching the game
BG = "#060d20"
PANEL = "#0d1b36"
CARD = "#102140"
ACCENT = "#ffd166"
GREEN = "#22c55e"
GREEN_DARK = "#15803d"
TEXT = "#f8fafc"
MUTED = "#94a3b8"
BORDER = "#334155"


def resource_base_dir():
    """Folder with source files or PyInstaller extracted data (_MEIPASS)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def default_install_dir():
    if sys.platform == "win32":
        local_app = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(local_app, "Programs", INSTALL_DIR_NAME)
    return os.path.join(os.path.expanduser("~"), INSTALL_DIR_NAME)


def create_windows_shortcut(lnk_path, target_path, work_dir, arguments="", logger=None):
    """Create a Windows .lnk shortcut using a visible PowerShell console window."""
    if sys.platform != "win32":
        return False
    ps_escape = lambda s: s.replace("'", "''")
    script = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$s = $ws.CreateShortcut('{ps_escape(lnk_path)}'); "
        f"$s.TargetPath = '{ps_escape(target_path)}'; "
        f"$s.WorkingDirectory = '{ps_escape(work_dir)}'; "
        f"$s.Arguments = '{ps_escape(arguments)}'; "
        "$s.Save(); "
        f"Write-Host 'Shortcut created: {ps_escape(lnk_path)}'"
    )
    print(f"[CMD] powershell -NoProfile -ExecutionPolicy Bypass -Command {script}")
    if logger:
        logger(f"> Creating shortcut: {lnk_path}")
    try:
        # Keep console windows visible (no CREATE_NO_WINDOW)
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            text=True,
            timeout=20,
        )
        return res.returncode == 0
    except Exception as exc:
        print(f"[ERROR] Shortcut creation failed: {exc}")
        return False


def get_desktop_dir():
    home = pathlib.Path.home()
    for candidate in (home / "Desktop", home / "Рабочий стол"):
        if candidate.exists():
            return str(candidate)
    return str(home / "Desktop")


def get_start_menu_dir():
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        if appdata:
            return os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", APP_NAME)
    return None


def find_game_payload():
    """Find either bundled NewYearParkour.exe or Python source modules."""
    base = resource_base_dir()
    exe_candidates = [
        os.path.join(base, APP_EXE_NAME),
        os.path.join(base, "dist", APP_EXE_NAME),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "dist", APP_EXE_NAME),
    ]
    for path in exe_candidates:
        if os.path.isfile(path):
            return ("exe", path)

    py_dir = base if all(os.path.isfile(os.path.join(base, f)) for f in GAME_FILES) else os.path.dirname(os.path.abspath(__file__))
    found_py = [os.path.join(py_dir, f) for f in GAME_FILES if os.path.isfile(os.path.join(py_dir, f))]
    if found_py:
        return ("py", found_py)
    return (None, None)


class SetupWizard(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"Setup — {APP_NAME} v{APP_VERSION}")
        self.geometry("620x440")
        self.resizable(False, False)
        self.configure(bg=BG)

        self.step = 0
        self.installing = False
        self.installed_target = None
        self.installed_mode = None
        self.installed_dir = None

        self.install_dir = tk.StringVar(value=default_install_dir())
        self.opt_desktop = tk.BooleanVar(value=True)
        self.opt_startmenu = tk.BooleanVar(value=True)
        self.opt_launch = tk.BooleanVar(value=True)

        self.payload_mode, self.payload_data = find_game_payload()

        print(f"=== {APP_NAME} Setup Wizard v{APP_VERSION} ===")
        print(f"Payload mode: {self.payload_mode}")

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._configure_styles()
        self._build_chrome()
        self._show_step(0)

    def _configure_styles(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "NY.Horizontal.TProgressbar",
            troughcolor="#091326",
            background=GREEN,
            bordercolor=BORDER,
            lightcolor=GREEN,
            darkcolor=GREEN_DARK,
        )

    def _build_chrome(self):
        header = tk.Frame(self, bg=PANEL, height=74)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        tk.Label(
            header,
            text=f"★  {APP_NAME}  —  Setup Wizard",
            bg=PANEL,
            fg=ACCENT,
            font=("Arial", 16, "bold"),
        ).pack(anchor="w", padx=22, pady=(14, 2))

        self.subtitle_lbl = tk.Label(
            header,
            text="",
            bg=PANEL,
            fg=MUTED,
            font=("Arial", 10),
        )
        self.subtitle_lbl.pack(anchor="w", padx=22)

        tk.Frame(self, bg=ACCENT, height=2).pack(fill=tk.X)

        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill=tk.BOTH, expand=True, padx=24, pady=18)

        tk.Frame(self, bg=BORDER, height=1).pack(fill=tk.X)
        footer = tk.Frame(self, bg=PANEL, height=56)
        footer.pack(fill=tk.X)
        footer.pack_propagate(False)

        self.cancel_btn = tk.Button(
            footer,
            text="Cancel",
            command=self.on_cancel,
            bg="#1e293b",
            fg=TEXT,
            activebackground="#334155",
            activeforeground=TEXT,
            relief=tk.FLAT,
            font=("Arial", 10, "bold"),
            padx=18,
            pady=6,
            cursor="hand2",
        )
        self.cancel_btn.pack(side=tk.LEFT, padx=18, pady=10)

        self.next_btn = tk.Button(
            footer,
            text="Next →",
            command=self.on_next,
            bg=GREEN_DARK,
            fg=TEXT,
            activebackground=GREEN,
            activeforeground=TEXT,
            relief=tk.FLAT,
            font=("Arial", 10, "bold"),
            padx=20,
            pady=6,
            cursor="hand2",
        )
        self.next_btn.pack(side=tk.RIGHT, padx=(6, 18), pady=10)

        self.back_btn = tk.Button(
            footer,
            text="← Back",
            command=self.on_back,
            bg="#1e293b",
            fg=TEXT,
            activebackground="#334155",
            activeforeground=TEXT,
            relief=tk.FLAT,
            font=("Arial", 10, "bold"),
            padx=16,
            pady=6,
            cursor="hand2",
        )
        self.back_btn.pack(side=tk.RIGHT, pady=10)

    def _clear_body(self):
        for w in self.body.winfo_children():
            w.destroy()

    def _show_step(self, step):
        self.step = step
        self._clear_body()

        if step == 0:
            self.subtitle_lbl.config(text="Step 1 of 3 — Welcome")
            self.back_btn.config(state=tk.DISABLED)
            self.next_btn.config(text="Next →", state=tk.NORMAL)
            self.cancel_btn.config(state=tk.NORMAL)

            tk.Label(
                self.body,
                text=f"Welcome to the\n{APP_NAME} v{APP_VERSION} Setup Wizard",
                bg=BG,
                fg=TEXT,
                font=("Arial", 15, "bold"),
                justify="left",
            ).pack(anchor="w", pady=(6, 12))

            card = tk.Frame(self.body, bg=CARD, highlightbackground="#38bdf8", highlightthickness=1)
            card.pack(fill=tk.X, pady=(0, 14))

            features = (
                "•  23 levels with lava, bounce pads, spikes & moving platforms\n"
                "•  2-player snowballs (Santa & Elf) + lava freezing\n"
                "•  Green frost crystal ❄ — permanent freeze upgrade for the match\n"
                "•  JSON score saving, 2 built-in Phonk tracks & SFX\n"
                "•  Yandex Music iframe player support"
            )
            tk.Label(
                card,
                text=features,
                bg=CARD,
                fg="#e0f2fe",
                font=("Arial", 10),
                justify="left",
                anchor="w",
            ).pack(fill=tk.X, padx=16, pady=14)

            if self.payload_mode == "exe":
                src_text = f"Install mode: executable ({APP_EXE_NAME})"
                src_col = GREEN
            elif self.payload_mode == "py":
                src_text = f"Install mode: Python source ({len(self.payload_data)} modules)"
                src_col = ACCENT
            else:
                src_text = "Game files were not found next to setup_wizard.py!"
                src_col = "#f87171"

            tk.Label(self.body, text=src_text, bg=BG, fg=src_col, font=("Arial", 10, "bold")).pack(anchor="w")

        elif step == 1:
            self.subtitle_lbl.config(text="Step 2 of 3 — Install Folder & Shortcuts")
            self.back_btn.config(state=tk.NORMAL)
            self.next_btn.config(text="Install", state=tk.NORMAL)
            self.cancel_btn.config(state=tk.NORMAL)

            tk.Label(
                self.body,
                text="Choose the installation folder:",
                bg=BG,
                fg=TEXT,
                font=("Arial", 11, "bold"),
            ).pack(anchor="w", pady=(6, 6))

            dir_row = tk.Frame(self.body, bg=BG)
            dir_row.pack(fill=tk.X, pady=(0, 16))

            entry = tk.Entry(
                dir_row,
                textvariable=self.install_dir,
                bg="#091326",
                fg=TEXT,
                insertbackground=TEXT,
                relief=tk.FLAT,
                highlightbackground=BORDER,
                highlightthickness=1,
                font=("Arial", 10),
            )
            entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 8))

            tk.Button(
                dir_row,
                text="Browse…",
                command=self.browse_dir,
                bg="#1e3a5f",
                fg=ACCENT,
                activebackground="#274c77",
                activeforeground=ACCENT,
                relief=tk.FLAT,
                font=("Arial", 10, "bold"),
                padx=14,
                pady=5,
                cursor="hand2",
            ).pack(side=tk.RIGHT)

            opts = tk.Frame(self.body, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
            opts.pack(fill=tk.X, pady=(0, 12))

            tk.Label(opts, text="Additional options:", bg=CARD, fg=ACCENT, font=("Arial", 10, "bold")).pack(
                anchor="w", padx=14, pady=(10, 4)
            )
            for var, label in (
                (self.opt_desktop, "Create Desktop shortcut"),
                (self.opt_startmenu, "Create Start Menu shortcut"),
                (self.opt_launch, "Launch game right after installation"),
            ):
                tk.Checkbutton(
                    opts,
                    text=label,
                    variable=var,
                    bg=CARD,
                    fg=TEXT,
                    selectcolor="#091326",
                    activebackground=CARD,
                    activeforeground=TEXT,
                    font=("Arial", 10),
                ).pack(anchor="w", padx=18, pady=3)
            tk.Frame(opts, bg=CARD, height=8).pack()

            tk.Label(
                self.body,
                text="No administrator rights required — game & JSON scores are saved inside the chosen folder.",
                bg=BG,
                fg=MUTED,
                font=("Arial", 9),
                wraplength=560,
                justify="left",
            ).pack(anchor="w", pady=(6, 0))

        elif step == 2:
            self.subtitle_lbl.config(text="Step 3 of 3 — Installing Files")
            self.back_btn.config(state=tk.DISABLED)
            self.next_btn.config(text="Installing…", state=tk.DISABLED)
            self.cancel_btn.config(state=tk.DISABLED)

            self.status_lbl = tk.Label(self.body, text="Preparing…", bg=BG, fg=TEXT, font=("Arial", 11, "bold"))
            self.status_lbl.pack(anchor="w", pady=(6, 8))

            self.progress = ttk.Progressbar(
                self.body,
                style="NY.Horizontal.TProgressbar",
                mode="determinate",
                maximum=100,
                value=0,
            )
            self.progress.pack(fill=tk.X, pady=(0, 12))

            self.log_box = tk.Text(
                self.body,
                bg="#091326",
                fg="#cbd5e1",
                height=10,
                relief=tk.FLAT,
                highlightbackground=BORDER,
                highlightthickness=1,
                font=("Consolas", 9),
                state=tk.DISABLED,
            )
            self.log_box.pack(fill=tk.BOTH, expand=True)

            self.installing = True
            threading.Thread(target=self._run_install, daemon=True).start()

        elif step == 3:
            self.subtitle_lbl.config(text="Installation Complete")
            self.back_btn.config(state=tk.DISABLED)
            self.cancel_btn.config(state=tk.DISABLED)
            self.next_btn.config(text="Finish", state=tk.NORMAL)

            tk.Label(
                self.body,
                text="✔  Game installed successfully!",
                bg=BG,
                fg=GREEN,
                font=("Arial", 16, "bold"),
            ).pack(anchor="w", pady=(10, 10))

            tk.Label(
                self.body,
                text=f"Install folder:\n{self.installed_dir}",
                bg=BG,
                fg=TEXT,
                font=("Arial", 10),
                justify="left",
            ).pack(anchor="w", pady=(0, 14))

            tk.Checkbutton(
                self.body,
                text=f"Launch {APP_NAME} when clicking Finish",
                variable=self.opt_launch,
                bg=BG,
                fg=ACCENT,
                selectcolor="#091326",
                activebackground=BG,
                activeforeground=ACCENT,
                font=("Arial", 10, "bold"),
            ).pack(anchor="w", pady=(0, 10))

            tk.Label(
                self.body,
                text="To uninstall the game, run Uninstall.bat inside the installation folder.",
                bg=BG,
                fg=MUTED,
                font=("Arial", 9),
            ).pack(anchor="w")

    def browse_dir(self):
        chosen = filedialog.askdirectory(initialdir=self.install_dir.get(), parent=self)
        if chosen:
            self.install_dir.set(os.path.normpath(chosen))

    def on_back(self):
        if not self.installing and self.step > 0:
            self._show_step(self.step - 1)

    def _on_close(self):
        self.destroy()

    def on_cancel(self):
        if not self.installing:
            self._on_close()

    def on_next(self):
        if self.step == 0:
            if not self.payload_mode:
                messagebox.showerror(
                    "Files Not Found",
                    "Place setup_wizard.py inside the game folder (or next to dist\\NewYearParkour.exe).",
                    parent=self,
                )
                return
            self._show_step(1)
        elif self.step == 1:
            target = self.install_dir.get().strip()
            if not target:
                messagebox.showwarning("No Folder Selected", "Please choose an installation folder.", parent=self)
                return
            self._show_step(2)
        elif self.step == 3:
            if self.opt_launch.get() and self.installed_target:
                self._launch_game()
            self.destroy()

    def _log(self, msg, pct=None, status=None):
        print(msg)

        def apply():
            if status is not None:
                self.status_lbl.config(text=status)
            if pct is not None:
                self.progress["value"] = pct
            self.log_box.config(state=tk.NORMAL)
            self.log_box.insert(tk.END, msg + "\n")
            self.log_box.see(tk.END)
            self.log_box.config(state=tk.DISABLED)

        self.after(0, apply)

    def _write_uninstaller(self, dest_dir):
        uninst_path = os.path.join(dest_dir, "Uninstall.bat")
        desk_lnk = os.path.join(get_desktop_dir(), f"{APP_NAME}.lnk")
        sm_dir = get_start_menu_dir() or ""
        bat = (
            "@echo off\n"
            f'echo Uninstalling "{APP_NAME}"...\n'
            f'if exist "{desk_lnk}" del /q "{desk_lnk}"\n'
            f'if not "{sm_dir}"=="" if exist "{sm_dir}" rmdir /s /q "{sm_dir}"\n'
            'set "TARGET=%~dp0"\n'
            'echo Done! Removing folder...\n'
            'start "Uninstall" cmd /k "timeout /t 1 /nobreak >nul & rmdir /s /q ""%TARGET%"" & echo Uninstall complete. & pause"\n'
        )
        with open(uninst_path, "w", encoding="utf-8", newline="\r\n") as f:
            f.write(bat)
        return uninst_path

    def _run_install(self):
        dest_dir = os.path.abspath(self.install_dir.get().strip())
        try:
            self._log(f"Creating folder: {dest_dir}", 10, "Creating folder…")
            os.makedirs(dest_dir, exist_ok=True)

            if self.payload_mode == "exe":
                dst_exe = os.path.join(dest_dir, APP_EXE_NAME)
                self._log(f"Copying {APP_EXE_NAME}…", 35, "Copying game…")
                shutil.copy2(self.payload_data, dst_exe)
                target = dst_exe
                args = ""
                self.installed_mode = "exe"
            else:
                total = max(1, len(self.payload_data))
                for idx, src in enumerate(self.payload_data, 1):
                    name = os.path.basename(src)
                    dst = os.path.join(dest_dir, name)
                    shutil.copy2(src, dst)
                    pct = 15 + int(50 * idx / total)
                    self._log(f"Copied module: {name}", pct, "Copying game files…")
                run_bat = os.path.join(dest_dir, "Launch Game.bat")
                with open(run_bat, "w", encoding="utf-8", newline="\r\n") as f:
                    f.write('@echo off\ncd /d "%~dp0"\npython main.py\npause\n')
                target = sys.executable
                args = f'"{os.path.join(dest_dir, "main.py")}"'
                self.installed_mode = "py"

            self.installed_target = target
            self.installed_args = args
            self.installed_dir = dest_dir

            self._log("Creating Uninstall.bat…", 72, "Creating uninstaller…")
            uninst_path = self._write_uninstaller(dest_dir)

            if self.opt_desktop.get():
                desk_lnk = os.path.join(get_desktop_dir(), f"{APP_NAME}.lnk")
                ok = create_windows_shortcut(desk_lnk, target, dest_dir, args, logger=self._log)
                self._log(
                    "Desktop shortcut created." if ok else "Desktop shortcut skipped (non-Windows or error).",
                    82,
                    "Creating shortcuts…",
                )

            if self.opt_startmenu.get():
                sm_dir = get_start_menu_dir()
                if sm_dir:
                    os.makedirs(sm_dir, exist_ok=True)
                    ok1 = create_windows_shortcut(
                        os.path.join(sm_dir, f"{APP_NAME}.lnk"), target, dest_dir, args, logger=self._log
                    )
                    create_windows_shortcut(
                        os.path.join(sm_dir, f"Uninstall {APP_NAME}.lnk"), uninst_path, dest_dir, logger=self._log
                    )
                    self._log(
                        "Start Menu shortcuts created." if ok1 else "Start Menu shortcuts failed.",
                        92,
                        "Creating shortcuts…",
                    )
                else:
                    self._log("Start Menu is not available on this OS.", 92)

            self._log("Installation completed successfully!", 100, "Done!")
            self.installing = False
            self.after(350, lambda: self._show_step(3))

        except Exception as exc:
            self.installing = False
            print(f"[ERROR] {exc}")

            def fail():
                messagebox.showerror("Installation Error", str(exc), parent=self)
                self._show_step(1)

            self.after(0, fail)

    def _launch_game(self):
        try:
            if self.installed_mode == "exe":
                subprocess.Popen([self.installed_target], cwd=self.installed_dir)
            else:
                py_exe = shutil.which("python") or sys.executable
                subprocess.Popen([py_exe, os.path.join(self.installed_dir, "main.py")], cwd=self.installed_dir)
        except Exception as exc:
            messagebox.showerror("Launch Error", str(exc), parent=self)


if __name__ == "__main__":
    app = SetupWizard()
    app.mainloop()
