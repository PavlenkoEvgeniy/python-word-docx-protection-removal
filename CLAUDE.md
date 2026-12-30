# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in
this repository.

## Commands

Development install (runtime has no third-party dependencies; `Pillow` is dev-only
for the icon generator):

```bash
pip install -e ".[dev]"
```

If the repository has a local `.venv`, use `.venv/bin/python` / `.venv/bin/pytest`.

Run from source:

```bash
python main.py
python -m docx_unlocker
docx-unlocker            # after installation
```

Tests:

```bash
make test
python -m pytest -q
python -m pytest tests/test_docx.py -v
```

Tests create a real Tk root and skip only when Tk cannot start. On headless Linux run
them under `xvfb-run -a`.

Build:

```bash
make icon            # regenerate assets/icon.{png,ico,icns}, bundled icon, packaging icon
make pyinstaller     # one-file local build
```

CI (`.github/workflows/build.yml`) runs tests on Ubuntu, Windows, and macOS with Python
3.14 (Linux under `xvfb-run`; macOS with `--no-cov`), plus a legacy Windows job with
Python 3.8.10 (32-bit, `--no-cov`), builds PyInstaller binaries and the platform
installers, and publishes a release when a `v*` tag is pushed. Source code must remain
Python 3.8 compatible (`requires-python = ">=3.8"`; the legacy Windows build uses
Python 3.8.10 x86 and PyInstaller 5.13.1; Pillow is dev-only and pinned `<11` on
Python 3.8).

## Architecture

One package, `src/docx_unlocker`. The processing core and update checker are deliberately
independent of Tkinter so they are testable headless and reusable:

- `docx.py` — pure processing core. `ProtectionTags` holds two choices:
  `document_protection` (default on) and `permission_ranges` (default off: removes
  `permStart` and `permEnd`). `remove_tags()` removes the selected elements from raw
  XML bytes with a byte pattern; `unprotect_file()` opens the ZIP, rewrites only XML
  parts that contained a selected element, copies every other entry byte-for-byte with
  its original `ZipInfo`, and
  atomically writes `<stem>_unprotected.docx` (temporary file in the target folder +
  `os.replace`). It returns `FileResult` and raises `DocxError` for unreadable archives,
  encrypted/legacy OLE containers (`OLE_SIGNATURE`), and `OSError` when the result cannot
  be written. If nothing matched, no file is written.
- `update_checker.py` — optional check of the latest GitHub release, numeric version
  comparison, and per-OS release-asset selection. On Windows it detects the running
  generation (`sys.getwindowsversion()` major < 10 means Windows 7/8/8.1) and picks
  the legacy `windows7-setup.exe` or the modern `windows-setup.exe`, falling back to
  the release page when the matching asset is missing. Tk-free; touches the network
  only when `check_for_update()` is called.
- `settings_store.py` — versioned JSON settings (`language`, `check_updates`,
  `remove_document_protection`, `remove_permission_ranges`, and `output_dir`) with
  per-field validation/fallback and atomic writes.
- `i18n.py` — JSON catalogs in `locales/` (`en`, `ru`), symbolic keys, English
  fallback, OS-locale detection.
- `ui.py` — Tkinter main window: toolbar (the process button shows the bundled
  open-padlock `unlock.png` with `compound="left"`, falling back to text only), two
  removal checkboxes, file list `Treeview` with per-file statuses and details, native
  window menu (`tk.Menu` attached to the root like `python-image-manipulator`),
  background batch worker and background update worker. `_setup_dnd()` registers every
  widget (except menus) as a drop target; dropped files and folders go through
  `add_paths()` (folders are scanned non-recursively). Worker threads never touch Tk;
  events go through `queue.Queue` polled on the main thread.
- `dnd.py` — optional `tkinterdnd2` import exposing `HAS_DND` and `DND_FILES`.
- `dialogs.py` / `positioning.py` / `icon.py` / `browser.py` / `logging_config.py` /
  `app.py` — About, update and message dialogs (About and message dialogs use
  `ttk.Label` throughout so their background matches the `clam` frame on Windows 11),
  monitor-aware centering, Tk-native PNG icon loading (`package_asset_path()` resolves
  `icon.png` and `unlock.png` in source and frozen builds), HTTPS-only browser opener,
  rotating file log, and bootstrap.

### Invariants

- **Runtime is stdlib + Tkinter only.** No Pillow, no python-docx; the only optional
  third-party runtime dependency is `tkinterdnd2` (extra `dnd`), imported lazily via
  `dnd.py` / `app.create_root()` and guarded everywhere. `Pillow` lives only in the
  `dev` extra for `tools/generate_icon.py`.
- **`docx.py` and `update_checker.py` must not import Tkinter.**
- **Originals are never modified.** The UI writes results to `<stem>_unprotected.docx`
  in the output folder (default `processed_docx` on the Desktop, falling back to
  `<home>/processed_docx`; the folder is created on demand and the choice is saved
  as `output_dir`). Existing result files are replaced atomically. When no selected
  tag is found, the result file is not created or overwritten. The core's
  `unprotect_file(dest=None)` still defaults to writing next to the source; the UI
  always passes an explicit destination.
- **Unchanged ZIP entries are copied byte-for-byte** with their original `ZipInfo`
  (name, order, timestamp, compression method). Only XML parts containing a removed
  element are re-created. Only the selected elements are removed; `writeProtection`
  always stays untouched.
- **An empty tag selection is refused** both in the core (`ValueError`) and in the UI
  (warning dialog, no run starts).
- **Worker threads never touch Tk.** Batch processing and update checks run in daemon
  threads and deliver events through `queue.Queue`, drained by `_poll_events` via
  `root.after`.
- **Network access lives only in `update_checker.py`** and only while a check runs;
  only `https://` URLs are opened in the browser (`browser.open_url`).
- **No hardcoded user-visible text.** Menus, labels, buttons, statuses, dialogs, and
  file-dialog titles go through `tr()`. Logs and README stay English.
- **The icon PNGs are loaded by Tk directly.** `src/docx_unlocker/icon.png` and
  `src/docx_unlocker/unlock.png` are declared in `[tool.setuptools.package-data]` and
  bundled with `--collect-data=docx_unlocker`. Frozen builds read them from
  `sys._MEIPASS/docx_unlocker/`.
- **A `PhotoImage` needs a surviving owner.** Assign it to its Label (`label.image =
  photo`) in the About dialog; the main window keeps the process-button icon on
  `self._process_icon`.
- **Settings and the pipeline use boolean fields.** `remove_document_protection`
  defaults to `True`; `remove_permission_ranges` defaults to `False`. `language` is
  `None` until chosen explicitly.
- **Version consistency.** `src/docx_unlocker/__init__.py`, `config.AppConfig.version`,
  `pyproject.toml`, and the README version line carry the same version;
  `tests/test_version.py` enforces it.

### Adding a UI string

1. Add the key to `src/docx_unlocker/locales/en.json`.
2. Add the same key with identical `{placeholders}` to `ru.json`;
   `tests/test_i18n.py` enforces identical keys and placeholders.
3. Call `tr("section.key", **kwargs)` with symbolic keys.

### Packaging and icons

- Build-time icons: `assets/icon.png` (Linux), `assets/icon.ico` (Windows), and
  `assets/icon.icns` (macOS). The bundled window/About icon is
  `src/docx_unlocker/icon.png`, the 24 px process-button icon is
  `src/docx_unlocker/unlock.png`; the Linux package icon is
  `packaging/linux/docx-unlocker.png`. `tools/generate_icon.py` regenerates all of them.
  Both bundled PNGs are listed in `[tool.setuptools.package-data]` and collected with
  `--collect-data=docx_unlocker`.
- Linux installers are `.deb` and `.rpm` built by `packaging/linux/build_packages.sh`;
  both install `/usr/bin/docx-unlocker`, a desktop entry, and a 256 px hicolor icon.
  The RPM spec disables `__os_install_post` so the one-file payload is not stripped.
- Windows 10/11 installer is Inno Setup `packaging/windows/docx-unlocker.iss` with
  Python 3.14 x64 (`MinVersion=10.0`), producing
  `DocxUnlocker-<version>-windows-setup.exe`.
- Windows 7 SP1 / 8 / 8.1 installer is a 32-bit PyInstaller build with Python 3.8.10
  x86 and PyInstaller 5.13.1, packaged by
  `packaging/windows/docx-unlocker-legacy.iss` (`MinVersion=6.1sp1`,
  `ArchitecturesAllowed=x86compatible x64compatible`, output
  `DocxUnlocker-<version>-windows7-setup.exe`). It runs on 32-bit and 64-bit legacy
  Windows; Windows 7 needs KB2533623 and the Universal C Runtime KB2999226.
- macOS installer is `DocxUnlocker-<version>-macos.dmg` containing `DOCX Unlocker.app`
  and an `/Applications` symlink.
- Release assets are installers only; do not upload raw PyInstaller binaries or `.app`
  internals (`artifacts/**/*` would leak them).
- Installers are unsigned; README states the SmartScreen/Gatekeeper warnings.
- The update checker picks the installer for the running system: Linux `.deb` or
  `.rpm` via `/etc/os-release` (falling back to available tools), Windows
  `windows7-setup.exe` on Windows 7/8/8.1 (`sys.getwindowsversion()` major < 10) and
  `windows-setup.exe` on Windows 10/11, macOS `.dmg`/`.pkg`, and the release page
  when no matching asset exists.
