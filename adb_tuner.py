"""Samsung ADB Tuner — Simple GUI for enabling/disabling bloatware and tuning animations."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, scrolledtext, ttk


@dataclass(frozen=True)
class CuratedPackage:
    name: str
    category: str
    package: str
    notes: str


CURATED_PACKAGES: list[CuratedPackage] = [
    # Safe Bloat & Telemetry
    CuratedPackage("Samsung Free / News", "Safe Bloat", "com.samsung.android.app.spage", "Home screen left-swipe news feed"),
    CuratedPackage("Samsung Global Goals", "Safe Bloat", "com.samsung.sree", "Ad/charity promo app"),
    CuratedPackage("Samsung TV Plus", "Safe Bloat", "com.samsung.android.tvplus", "Free ad-supported streaming TV"),
    CuratedPackage("AR Emoji", "Safe Bloat", "com.samsung.android.aremoji", "3D avatar stickers"),
    CuratedPackage("AR Emoji Editor", "Safe Bloat", "com.samsung.android.aremojieditor", "AR Emoji customization"),
    CuratedPackage("Sticker Center", "Safe Bloat", "com.samsung.android.stickercenter", "Camera/keyboard stickers (~80 MB RAM)"),
    CuratedPackage("Face AR Avatar", "Safe Bloat", "com.samsung.android.app.camera.sticker.facearavatar.preload", "Preloaded AR camera stickers"),
    CuratedPackage("Samsung Kids", "Safe Bloat", "com.sec.android.app.kidshome", "Kids mode launcher"),
    CuratedPackage("Kids Installer", "Safe Bloat", "com.samsung.android.kidsinstaller", "Samsung Kids installer stub"),
    CuratedPackage("Diagnostics Agent", "Telemetry", "com.sec.android.diagmonagent", "Samsung diagnostic uploader"),
    CuratedPackage("Device Quality Agent", "Telemetry", "com.samsung.android.dqagent", "Samsung quality telemetry"),
    CuratedPackage("Knox Analytics Uploader", "Telemetry", "com.samsung.android.knox.analytics.uploader", "Knox usage analytics"),
    CuratedPackage("OMC Agent", "Telemetry", "com.samsung.android.app.omcagent", "Carrier/region app installer"),
    CuratedPackage("Google Feedback", "Telemetry", "com.google.android.feedback", "Crash/feedback reporter"),
    CuratedPackage("Customization Service", "Telemetry", "com.samsung.android.rubin.app", "Background behavioral profiling"),
    # AI / Suggestions
    CuratedPackage("Smart Suggestions", "AI & Suggestions", "com.samsung.android.smartsuggestions", "Now Brief, Chat Translation, ~196 MB RAM"),
    # Bixby
    CuratedPackage("Bixby Voice", "Bixby", "com.samsung.android.bixby.agent", "Bixby assistant"),
    CuratedPackage("Bixby Wakeup", "Bixby", "com.samsung.android.bixby.wakeup", "Always-listening wakeup (~58 MB RAM)"),
    CuratedPackage("Bixby Vision", "Bixby", "com.samsung.android.bixbyvision.framework", "Camera visual search"),
    CuratedPackage("Bixby On-Device EN-IN", "Bixby", "com.samsung.android.bixby.ondevice.enin", "Offline Bixby speech pack"),
    # Microsoft & Continuity
    CuratedPackage("Link to Windows", "Continuity", "com.microsoft.appmanager", "PC phone link (~99 MB RAM)"),
    CuratedPackage("OneDrive", "Continuity", "com.microsoft.skydrive", "Microsoft cloud storage"),
    CuratedPackage("Samsung Cloud", "Continuity", "com.samsung.android.scloud", "Cloud backup/sync (~71 MB RAM)"),
    CuratedPackage("Call & Text on Other Devices", "Continuity", "com.samsung.android.mdecservice", "Tablet/PC call sync (~56 MB RAM)"),
    # Wallet & Pass
    CuratedPackage("Samsung Wallet / Pay", "Wallet & Pass", "com.samsung.android.spay", "Payments & cards (~64 MB RAM)"),
    CuratedPackage("Samsung Pay Framework", "Wallet & Pass", "com.samsung.android.spayfw", "Wallet background framework"),
    CuratedPackage("Samsung Pass", "Wallet & Pass", "com.samsung.android.samsungpass", "Biometric password manager"),
    CuratedPackage("Samsung Pass Autofill", "Wallet & Pass", "com.samsung.android.samsungpassautofill", "Autofill service"),
    # Gaming
    CuratedPackage("Gaming Hub", "Gaming", "com.samsung.android.game.gamehome", "Game launcher"),
    CuratedPackage("Game Booster / Tools", "Gaming", "com.samsung.android.game.gametools", "In-game overlay"),
    CuratedPackage("Game Optimizing Service", "Gaming", "com.samsung.android.game.gos", "Throttling/power profile service"),
    # Health & Wearables
    CuratedPackage("Samsung Health", "Health & Watch", "com.sec.android.app.shealth", "Fitness & health (~54 MB RAM)"),
    CuratedPackage("Galaxy Wearable", "Health & Watch", "com.samsung.android.app.watchmanager", "Watch/Buds companion"),
    CuratedPackage("Galaxy Buds Manager", "Health & Watch", "com.samsung.accessory.budsunitemgr", "Buds plugin"),
]

DEFAULT_ADB_PATHS = [
    shutil.which("adb") or "",
    os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"),
]


def find_adb() -> str:
    for path in DEFAULT_ADB_PATHS:
        if path and os.path.isfile(path):
            return path
    return "adb"


def run_adb(adb_path: str, args: list[str], timeout: int = 15) -> tuple[int, str, str]:
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    proc = subprocess.run(
        [adb_path, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        creationflags=creationflags,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


class AdbTunerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Samsung ADB Tuner")
        self.geometry("980x680")
        self.minsize(820, 560)

        self.adb_path = find_adb()
        self.enabled_pkgs: set[str] = set()
        self.disabled_pkgs: set[str] = set()
        self.all_pkgs: list[str] = []

        self._build_ui()
        self.refresh_all()

    def _build_ui(self) -> None:
        # Top status bar
        top = ttk.Frame(self, padding=(10, 8))
        top.pack(fill="x")

        self.device_var = tk.StringVar(value="Checking ADB device...")
        ttk.Label(top, textvariable=self.device_var, font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Button(top, text="Refresh", command=self.refresh_all).pack(side="right")

        # Tabs
        notebook = ttk.Notebook(self, padding=(10, 0))
        notebook.pack(fill="both", expand=True)

        self.curated_tab = ttk.Frame(notebook, padding=8)
        self.all_tab = ttk.Frame(notebook, padding=8)
        self.speed_tab = ttk.Frame(notebook, padding=8)

        notebook.add(self.curated_tab, text="Recommended Cleanup")
        notebook.add(self.all_tab, text="All Packages (User 0)")
        notebook.add(self.speed_tab, text="Speed & RAM")

        self._build_curated_tab()
        self._build_all_tab()
        self._build_speed_tab()

        # Log pane
        log_frame = ttk.LabelFrame(self, text="ADB Log", padding=6)
        log_frame.pack(fill="x", padx=10, pady=(4, 10))
        self.log_box = scrolledtext.ScrolledText(log_frame, height=6, font=("Consolas", 9), state="disabled")
        self.log_box.pack(fill="x")

    def _build_curated_tab(self) -> None:
        toolbar = ttk.Frame(self.curated_tab)
        toolbar.pack(fill="x", pady=(0, 6))

        ttk.Button(toolbar, text="Select Safe Bloat & Telemetry", command=self._select_safe_bloat).pack(side="left", padx=(0, 6))
        ttk.Button(toolbar, text="Disable Selected", command=lambda: self._toggle_curated(enable=False)).pack(side="left", padx=(0, 6))
        ttk.Button(toolbar, text="Enable Selected", command=lambda: self._toggle_curated(enable=True)).pack(side="left")
        ttk.Label(toolbar, text="Tip: Ctrl/Shift+Click to select multiple rows", foreground="#666").pack(side="right")

        cols = ("name", "category", "status", "package", "notes")
        self.curated_tree = ttk.Treeview(self.curated_tab, columns=cols, show="headings", selectmode="extended")
        for col, title, width in [
            ("name", "Feature", 190),
            ("category", "Category", 110),
            ("status", "Status", 95),
            ("package", "Package", 270),
            ("notes", "Notes", 250),
        ]:
            self.curated_tree.heading(col, text=title)
            self.curated_tree.column(col, width=width, anchor="w")

        self.curated_tree.tag_configure("enabled", foreground="#0a6b2b")
        self.curated_tree.tag_configure("disabled", foreground="#b04100")
        self.curated_tree.tag_configure("missing", foreground="#888888")

        scroll = ttk.Scrollbar(self.curated_tab, orient="vertical", command=self.curated_tree.yview)
        self.curated_tree.configure(yscrollcommand=scroll.set)
        self.curated_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def _build_all_tab(self) -> None:
        toolbar = ttk.Frame(self.all_tab)
        toolbar.pack(fill="x", pady=(0, 6))

        ttk.Label(toolbar, text="Search:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._render_all_packages())
        ttk.Entry(toolbar, textvariable=self.search_var, width=32).pack(side="left", padx=(4, 10))

        self.filter_var = tk.StringVar(value="All")
        for label in ("All", "Enabled", "Disabled"):
            ttk.Radiobutton(toolbar, text=label, value=label, variable=self.filter_var, command=self._render_all_packages).pack(side="left", padx=2)

        ttk.Button(toolbar, text="Enable Selected", command=lambda: self._toggle_all(enable=True)).pack(side="right")
        ttk.Button(toolbar, text="Disable Selected", command=lambda: self._toggle_all(enable=False)).pack(side="right", padx=(0, 6))

        self.all_tree = ttk.Treeview(self.all_tab, columns=("package", "status"), show="headings", selectmode="extended")
        self.all_tree.heading("package", text="Package Name")
        self.all_tree.heading("status", text="Status")
        self.all_tree.column("package", width=650, anchor="w")
        self.all_tree.column("status", width=120, anchor="w")
        self.all_tree.tag_configure("enabled", foreground="#0a6b2b")
        self.all_tree.tag_configure("disabled", foreground="#b04100")

        scroll = ttk.Scrollbar(self.all_tab, orient="vertical", command=self.all_tree.yview)
        self.all_tree.configure(yscrollcommand=scroll.set)
        self.all_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def _build_speed_tab(self) -> None:
        anim_frame = ttk.LabelFrame(self.speed_tab, text="Animation Speed (One UI)", padding=10)
        anim_frame.pack(fill="x", pady=(0, 10))

        self.anim_var = tk.StringVar(value="Current: checking...")
        ttk.Label(anim_frame, textvariable=self.anim_var).pack(side="left")
        ttk.Button(anim_frame, text="1.0x (Default)", command=lambda: self._set_animations("1.0")).pack(side="right", padx=4)
        ttk.Button(anim_frame, text="0.5x (Snappy)", command=lambda: self._set_animations("0.5")).pack(side="right", padx=4)
        ttk.Button(anim_frame, text="0.0x (Instant)", command=lambda: self._set_animations("0.0")).pack(side="right", padx=4)

        maint_frame = ttk.LabelFrame(self.speed_tab, text="Maintenance", padding=10)
        maint_frame.pack(fill="x", pady=(0, 10))
        ttk.Button(maint_frame, text="Trim App Caches (128G)", command=self._trim_caches).pack(side="left", padx=(0, 8))
        ttk.Button(maint_frame, text="Refresh Top RAM Processes", command=self._refresh_ram_top).pack(side="left")

        ram_frame = ttk.LabelFrame(self.speed_tab, text="Top Memory Consumers", padding=8)
        ram_frame.pack(fill="both", expand=True)
        self.ram_box = scrolledtext.ScrolledText(ram_frame, font=("Consolas", 9), state="disabled")
        self.ram_box.pack(fill="both", expand=True)

    def log(self, text: str) -> None:
        def _append() -> None:
            self.log_box.configure(state="normal")
            self.log_box.insert("end", text + "\n")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")

        self.after(0, _append)

    def _run_bg(self, fn) -> None:
        threading.Thread(target=fn, daemon=True).start()

    def refresh_all(self) -> None:
        def _task() -> None:
            code, out, err = run_adb(self.adb_path, ["devices"])
            if code != 0 or "\tdevice" not in out:
                self.after(0, lambda: self.device_var.set("No authorized ADB device found"))
                self.log(f"adb devices -> {err or out}")
                return

            _, info, _ = run_adb(
                self.adb_path,
                [
                    "shell",
                    "getprop ro.product.model; getprop ro.build.version.release; "
                    "getprop ro.build.version.oneui; head -n 3 /proc/meminfo; "
                    "settings get global window_animation_scale; "
                    "settings get global transition_animation_scale; "
                    "settings get global animator_duration_scale",
                ],
            )
            lines = [ln.strip() for ln in info.splitlines() if ln.strip()]
            model = lines[0] if len(lines) > 0 else "Unknown"
            android_ver = lines[1] if len(lines) > 1 else "?"
            oneui = lines[2] if len(lines) > 2 else "?"
            mem_tot = self._kb_to_gb(lines[3] if len(lines) > 3 else "")
            mem_avail = self._kb_to_gb(lines[5] if len(lines) > 5 else "")
            scales = "/".join(lines[6:9]) if len(lines) >= 9 else "?"

            _, en_out, _ = run_adb(self.adb_path, ["shell", "pm list packages -e --user 0"])
            _, dis_out, _ = run_adb(self.adb_path, ["shell", "pm list packages -d --user 0"])

            self.enabled_pkgs = {ln.replace("package:", "").strip() for ln in en_out.splitlines() if ln.startswith("package:")}
            self.disabled_pkgs = {ln.replace("package:", "").strip() for ln in dis_out.splitlines() if ln.startswith("package:")}
            self.all_pkgs = sorted(self.enabled_pkgs | self.disabled_pkgs)

            def _update() -> None:
                self.device_var.set(
                    f"Connected: {model}  |  Android {android_ver} (One UI {oneui})  |  RAM: {mem_avail} / {mem_tot} GB free"
                )
                self.anim_var.set(f"Current scales (Window/Transition/Animator): {scales}")
                self._render_curated()
                self._render_all_packages()

            self.after(0, _update)
            self.log(f"Refreshed {model}: {len(self.enabled_pkgs)} enabled, {len(self.disabled_pkgs)} disabled.")

        self._run_bg(_task)

    @staticmethod
    def _kb_to_gb(line: str) -> str:
        m = re.search(r"(\d+)", line)
        if not m:
            return "?"
        return f"{int(m.group(1)) / (1024 * 1024):.2f}"

    def _pkg_status(self, pkg: str) -> tuple[str, str]:
        if pkg in self.enabled_pkgs:
            return "Enabled", "enabled"
        if pkg in self.disabled_pkgs:
            return "Disabled", "disabled"
        return "Not Installed", "missing"

    def _render_curated(self) -> None:
        self.curated_tree.delete(*self.curated_tree.get_children())
        for item in CURATED_PACKAGES:
            status, tag = self._pkg_status(item.package)
            self.curated_tree.insert("", "end", iid=item.package, values=(item.name, item.category, status, item.package, item.notes), tags=(tag,))

    def _render_all_packages(self) -> None:
        self.all_tree.delete(*self.all_tree.get_children())
        q = self.search_var.get().strip().lower()
        mode = self.filter_var.get()
        for pkg in self.all_pkgs:
            if q and q not in pkg.lower():
                continue
            status, tag = self._pkg_status(pkg)
            if mode == "Enabled" and status != "Enabled":
                continue
            if mode == "Disabled" and status != "Disabled":
                continue
            self.all_tree.insert("", "end", iid=pkg, values=(pkg, status), tags=(tag,))

    def _select_safe_bloat(self) -> None:
        targets = [
            item.package
            for item in CURATED_PACKAGES
            if item.category in ("Safe Bloat", "Telemetry") and item.package in self.enabled_pkgs
        ]
        self.curated_tree.selection_set(targets)

    def _toggle_curated(self, enable: bool) -> None:
        pkgs = list(self.curated_tree.selection())
        self._apply_package_state(pkgs, enable)

    def _toggle_all(self, enable: bool) -> None:
        pkgs = list(self.all_tree.selection())
        if not enable and any(p.startswith(("com.android.systemui", "com.sec.android.app.launcher")) for p in pkgs):
            if not messagebox.askyesno("Warning", "You selected a core system UI/launcher package. Continue anyway?"):
                return
        self._apply_package_state(pkgs, enable)

    def _apply_package_state(self, pkgs: list[str], enable: bool) -> None:
        if not pkgs:
            messagebox.showinfo("No selection", "Select one or more packages first.")
            return

        def _task() -> None:
            for pkg in pkgs:
                if enable:
                    cmd = ["shell", "pm", "enable", pkg]
                else:
                    cmd = ["shell", "pm", "disable-user", "--user", "0", pkg]
                code, out, err = run_adb(self.adb_path, cmd)
                self.log(f"{' '.join(cmd)} -> [{code}] {out or err}")
            self.refresh_all()

        self._run_bg(_task)

    def _set_animations(self, scale: str) -> None:
        def _task() -> None:
            cmd = [
                "shell",
                f"settings put global window_animation_scale {scale}; "
                f"settings put global transition_animation_scale {scale}; "
                f"settings put global animator_duration_scale {scale}",
            ]
            code, out, err = run_adb(self.adb_path, cmd)
            self.log(f"Animation scales -> {scale}x [{code}] {err or 'OK'}")
            self.refresh_all()

        self._run_bg(_task)

    def _trim_caches(self) -> None:
        def _task() -> None:
            code, out, err = run_adb(self.adb_path, ["shell", "pm trim-caches 128G"], timeout=30)
            self.log(f"pm trim-caches 128G -> [{code}] {out or err or 'OK'}")
            self.refresh_all()

        self._run_bg(_task)

    def _refresh_ram_top(self) -> None:
        def _task() -> None:
            code, out, err = run_adb(self.adb_path, ["shell", "dumpsys meminfo"], timeout=30)
            lines = out.splitlines()[:32] if code == 0 else [err or "Failed"]
            text = "\n".join(lines)

            def _update() -> None:
                self.ram_box.configure(state="normal")
                self.ram_box.delete("1.0", "end")
                self.ram_box.insert("1.0", text)
                self.ram_box.configure(state="disabled")

            self.after(0, _update)

        self._run_bg(_task)


if __name__ == "__main__":
    app = AdbTunerApp()
    app.mainloop()
