<p align="center">
  <img src="assets/icon.png" alt="DOCX Unlocker icon" width="128">
</p>

# 🔓 DOCX Unlocker

A desktop utility that removes document protection from `.docx` files in bulk.
It replaces the manual routine — rename to `.zip`, open the archive, delete the
`documentProtection` tag from `word/settings.xml`, rename back — with one window.
Built with Python and Tkinter.

Version **0.3.1**

## ✨ Features

- 🔓 **Protection removal** — delete the `<w:documentProtection .../>` element
  (restrict editing: readOnly, comments, tracked changes, forms) from DOCX XML parts
- ✂️ **Editing ranges** — optionally delete the `w:permStart` / `w:permEnd` markers
  (the allowed editing zones left behind by Restrict Editing)
- ☑️ **Checkboxes** — confirm what will be removed on every run; the selection is
  saved between launches
- 📦 **Batch processing** — add files or a whole folder, process everything in a
  background thread with per-file statuses and a summary
- 🖱️ **Drag & drop** — drop files or a folder straight onto the window (folders
  contribute their `.docx` files; requires optional `tkinterdnd2`, included in installers)
- 📁 **Output folder** — results go to `processed_docx` on the Desktop by default;
  choose any folder in the window (the choice is saved). Originals are never modified
- 🛡️ **Originals untouched** — results are saved as `<name>_unprotected.docx`; every
  untouched archive entry is copied byte-for-byte
- 🧩 **No runtime dependencies** — standard library only (`zipfile`); no `python-docx`
  and no Pillow at runtime
- 🌍 **Interface languages** — English and Russian, chosen from the OS locale and
  switchable under File → Language
- ℹ️ **About dialog** and **update check** matching the sibling
  `python-image-manipulator` project; About and message dialogs use theme-consistent
  `ttk` widgets so their background matches the window under the `clam` theme
- 🎨 **Custom icon** — one icon for the window, the About dialog, and installers,
  plus an open-padlock icon on the **Remove Protection** button
- 📦 **Installers** for Linux (`.deb`, `.rpm`), Windows 10/11 (`setup.exe`),
  Windows 7 SP1 / 8 / 8.1 (`windows7-setup.exe`), and macOS (`.dmg`)

## 🖼️ Screenshot

<p align="center">
  <img src="assets/screenshot.png" alt="DOCX Unlocker main window" width="1000">
</p>

## 🖼️ How It Works

A `.docx` file is a ZIP archive of XML parts. DOCX Unlocker opens the archive,
scans every `.xml` entry, and removes the protection element:

| Checkbox | XML elements | Where they live |
|----------|--------------|-----------------|
| `Remove document protection` | `<w:documentProtection .../>` | `word/settings.xml` |
| `Remove editing ranges` | `<w:permStart .../>`, `<w:permEnd .../>` | `word/document.xml` |

By default only `documentProtection` is checked. Self-closing tags, paired elements,
namespace-prefixed tags, and attributes with quoted values are handled. Any
`documentProtection` element is removed, even when `w:enforcement="0"`. XML parts
without a matching element and all non-XML entries (images, fonts, themes, …) are
copied unchanged. `w:writeProtection` (password to modify) is left as it is.

The result is written atomically as `<name>_unprotected.docx` into the output folder.
By default that is `processed_docx` on the Desktop (`~/Desktop/processed_docx` on
Linux/macOS, `%USERPROFILE%\Desktop\processed_docx` on Windows); when there is no
Desktop folder, the home directory is used. Use **Save to** / **Change…** in the window
to pick another folder; the chosen path is remembered in the settings. The output
folder is created automatically when processing starts.

The original file is never modified. Files where nothing was found are reported as
**No protection found** and no copy is created. An existing result file with the same
name is replaced. This does not decrypt password-to-open documents (encrypted or
legacy OLE containers) — such files are reported as errors.

## 📦 Download

Installers are published with every release:

| Platform | Installer | Install |
|----------|-----------|---------|
| Debian / Ubuntu | `DocxUnlocker-<version>-linux-amd64.deb` | `sudo apt install ./<file>.deb` |
| Fedora / RHEL / openSUSE | `DocxUnlocker-<version>-linux-<arch>.rpm` | `sudo dnf install ./<file>.rpm` or `sudo zypper install ./<file>.rpm` |
| Windows 10/11 (64-bit) | `DocxUnlocker-<version>-windows-setup.exe` | Run the wizard |
| Windows 7 SP1 / 8 / 8.1 | `DocxUnlocker-<version>-windows7-setup.exe` | Run the wizard (32-bit build; works on 32-bit and 64-bit Windows) |
| macOS | `DocxUnlocker-<version>-macos.dmg` | Open and drag to Applications |

| Platform | Uninstall |
|----------|-----------|
| Debian / Ubuntu | `sudo apt remove docx-unlocker` |
| Fedora / RHEL / openSUSE | `sudo dnf remove docx-unlocker` or `sudo zypper remove docx-unlocker` |
| Windows | Settings → Apps → DOCX Unlocker → Uninstall |
| macOS | Move DOCX Unlocker from Applications to the Trash |

Windows 7 SP1 also needs update **KB2533623** and the **Universal C Runtime**
(**KB2999226**), which is present on up-to-date Windows installations. The
Windows 10/11 installer refuses to run on Windows 7/8; use the `windows7`
installer there. The update check offers the installer that matches the running
Windows version.

The installers are **unsigned**. Windows SmartScreen and macOS Gatekeeper may warn;
on macOS, right-click the app and choose **Open** the first time.

## 📥 Installation from Source

```bash
git clone https://github.com/PavlenkoEvgeniy/python-word-docx-protection-removal.git
cd python-word-docx-protection-removal
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows
pip install -e ".[dev]"
```

Requires Python 3.8 or newer.

Runtime dependencies: only the Python standard library and Tkinter. Drag & drop uses
the optional `tkinterdnd2` package (`pip install -e ".[dnd]"`); without it the
application still works through the Add Files and Add Folder buttons. `Pillow` is a
development-only dependency used to generate the icon (Pillow 10.x is selected
automatically on Python 3.8; newer Python gets the latest Pillow).

## 🚀 Running

```bash
python main.py
python -m docx_unlocker
docx-unlocker            # after installation
```

## 🔄 Update Check

When enabled (the default), the application asks the GitHub Releases API at every
startup whether a newer version exists. Only public release metadata is read — no
personal data or usage information is sent. If a newer version is found, a dialog
shows the direct download link for the running OS (Linux, Windows 7/8, Windows
10/11, or macOS); on Windows the legacy `windows7` installer is selected on Windows
7/8/8.1 and the modern installer on Windows 10/11. The button opens it in the
default browser. When the matching platform asset is missing, the release page is
used instead.

Turn the automatic check off under **Help → Check for Updates Automatically**.
**Help → Check for Updates…** runs a check on demand. Automatic failures are
silent; manual failures are reported.

## 🌍 Interface Languages

The interface is available in English and Russian. Choose a language under
**File → Language**; it applies after the application is restarted. On the first
launch the language is taken from the OS locale and falls back to English.

## 📝 Settings

Preferences are stored in the platform config directory:

- Linux: `~/.config/docx-unlocker/settings.json`
- Windows: `%APPDATA%\docx-unlocker\settings.json`
- macOS: `~/Library/Application Support/docx-unlocker/settings.json`

They include the interface language, the automatic update-check switch, the
document-protection checkbox, and the chosen output folder. A corrupt file is ignored
and invalid fields fall back to defaults. The log file is `app.log` next to
`settings.json`.

## 🧪 Development

```bash
make test          # pytest with 100% branch-coverage gate
make run           # run from source
make icon          # regenerate assets/icon.{png,ico,icns}, bundled icon, and button icon
make pyinstaller   # one-file local build
```

Tests create a real Tk root and skip only if Tk cannot start; on headless Linux
run them under `xvfb-run -a make test`.

Installers are built by CI (`.github/workflows/build.yml`):

| Platform | Packaging |
|----------|-----------|
| Linux | `packaging/linux/build_packages.sh` builds `.deb` and `.rpm` |
| Windows 10/11 (64-bit) | Python 3.14 + `packaging/windows/docx-unlocker.iss` builds `windows-setup.exe` |
| Windows 7 SP1 / 8 / 8.1 | Python 3.8.10 (32-bit) + PyInstaller 5.13.1 + `packaging/windows/docx-unlocker-legacy.iss` builds `windows7-setup.exe` |
| macOS | `hdiutil` wraps `DOCX Unlocker.app` into a `.dmg` |

CI (`.github/workflows/build.yml`) runs the test suite on Ubuntu, Windows, and
macOS with Python 3.14, plus a legacy Windows job with Python 3.8.10 (32-bit),
builds PyInstaller binaries and the platform installers, and publishes a release
when a `v*` tag is pushed. Releases contain `.deb`, `.rpm`, `windows-setup.exe`,
`windows7-setup.exe`, and `.dmg` installers (source code must remain Python 3.8
compatible).

See `CLAUDE.md`, `GLOSSARY.md`, `docs/adr/`, and `openspec/` for architecture,
domain vocabulary, decisions, and specifications.

## ℹ️ About

- **Version:** 0.3.1
- **License:** MIT
- **Author:** Pavlenko Evgeniy
- **Email:** [pavlenkoevgeniy85@gmail.com](mailto:pavlenkoevgeniy85@gmail.com)

Copyright © 2026
