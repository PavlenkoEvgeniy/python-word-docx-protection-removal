# Glossary

- **DOCX archive** — the ZIP container behind an `.docx` file. It holds XML parts
  (`word/document.xml`, `word/settings.xml`, styles, numbering) and binary parts
  (media, fonts, themes).
- **XML part** — an entry inside the DOCX archive whose name ends with `.xml`
  (case-insensitive). The protection element lives in an XML part.
- **Protection element** — one of the removable XML elements: `documentProtection`
  (Word's "Restrict Editing": readOnly, comments, tracked changes, forms; usually
  `<w:documentProtection .../>` inside `word/settings.xml`) and the editing-range
  markers `permStart` / `permEnd` (the allowed editing zones in
  `word/document.xml`). A protection element includes its attributes. Any
  `documentProtection` is removed whether `enforcement` is `1`, `0`, or absent.
- **Selected tags** — the protection elements currently ticked in the two
  checkboxes: `documentProtection` (default on) and `permStart`/`permEnd`
  (default off). A run with no selected tags is refused.
- **Other protection markers** — elements that are deliberately left untouched:
  `writeProtection` (password to modify / read-only recommended).
- **Encrypted document** — a `.docx` saved with a password to open. It is an OLE
  compound container, not a ZIP archive, and is reported as an error rather than
  decrypted.
- **Output folder** — the directory that receives unprotected copies. Its default is
  `processed_docx` on the user's Desktop (falling back to the home directory when no
  Desktop folder exists); the user can pick another folder, remembered in settings.
- **Unprotected copy** — the result file written to the output folder as
  `<stem>_unprotected.docx`. The original file is never modified; an existing
  unprotected copy is replaced atomically.
- **Clean file** — an input file in which no selected tag exists.
  No unprotected copy is created for it; its status is "No protection found".
- **Batch run** — one full pass over every file in the list, started by the
  "Remove Protection" button. Each file gets its own status, and the run ends
  with a summary (processed, tags removed, clean files, errors).
- **Update check** — an optional query of the project's public release metadata
  to learn whether a newer version exists. It sends no user data.
- **Release asset** — a downloadable installer attached to a release. The
  direct download link in an update check points at the installer for the
  running operating system, falling back to the release page when that asset is
  absent.
- **Interface language** — the language of text the user sees (menus, labels,
  buttons, statuses, dialogs). Chosen from the OS locale on first launch and
  switchable under File → Language; it applies after restart.
- **Bundled icon** — the 256 px PNG shown in the window and the About dialog.
  Distinct from the **platform build icon**, the OS-specific file used by the
  installer or executable shell.
- **Process button icon** — the 24 px transparent open-padlock PNG
  (`src/docx_unlocker/unlock.png`) shown to the left of the **Remove Protection**
  button text. If it cannot be loaded, the button falls back to text only.
