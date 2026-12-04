# Samsung ADB Tuner

A lightweight, zero-dependency Python Tkinter GUI for safely disabling/enabling Samsung bloatware and tuning One UI speed settings over ADB—**no root required** and **100% reversible**.

## Features

- **Recommended Cleanup:** Curated list of Samsung & preinstalled packages grouped by category (`Safe Bloat`, `Telemetry`, `AI & Suggestions`, `Bixby`, `Continuity`, `Wallet & Pass`, `Gaming`, `Health & Watch`) with live `Enabled` / `Disabled` / `Not Installed` status.
  - One-click **Select Safe Bloat & Telemetry** preset.
  - **Disable Selected** (`pm disable-user --user 0`) and **Enable Selected** (`pm enable`) buttons.
- **All Packages (User 0):** Searchable list of all installed packages for user `0` with `All` / `Enabled` / `Disabled` filters and a safety confirmation prompt before disabling core system UI/launcher packages.
- **Speed & RAM:**
  - Instant UI animation scale controls (`1.0x Default`, `0.5x Snappy`, `0.0x Instant`) for Window, Transition, and Animator scales.
  - **Trim App Caches (128G)** (`pm trim-caches 128G`) to safely purge temporary app caches without touching app data or logins.
  - **Top Memory Consumers** viewer (`dumpsys meminfo`) to inspect background RAM usage.
- **ADB Log:** Displays every `adb` command executed and its result.

## Requirements

- **Python 3.10+** with **Tkinter** (included with standard Python on Windows)
- **Android Platform Tools (`adb`)** available in `PATH` or at `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe`
- **USB Debugging** enabled on your Android/Samsung device

## Quick Start

1. On your Samsung phone:
   - Go to **Settings → About phone → Software information** and tap **Build number** 7 times.
   - Go to **Settings → Developer options** and enable **USB debugging**.
   - Connect your phone via USB and tap **Allow** on the USB debugging prompt.
2. Run the app:
   ```powershell
   python adb_tuner.py
   ```
   *(Or use `pythonw adb_tuner.py` on Windows to launch without a console window.)*

## Reversibility

Disabling a package uses `adb shell pm disable-user --user 0 <package>`, which keeps the app intact on the system partition and simply prevents it from running for your user profile. You can re-enable any disabled package at any time from the GUI (**Enable Selected**) or via:

```powershell
adb shell pm enable <package>
```
