"""Main DOCX Unlocker window and its background workers."""

from __future__ import annotations

import logging
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk
from dataclasses import replace
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import __version__, dnd
from .config import config
from .dialogs import AboutDialog, MessageDialog, UpdateDialog
from .i18n import LANGUAGE_NAMES, detect_system_language, set_language, tr
from .icon import load_process_icon, load_window_icon
from .settings_store import Settings, SettingsStore
from .update_checker import UpdateInfo, check_for_update
from .docx import FileResult, ProtectionTags, output_name_for, unprotect_file

logger = logging.getLogger(__name__)

POLL_INTERVAL_MS = 100


class MainWindow:
    """Application main window."""

    def __init__(
        self,
        root: tk.Tk,
        settings_store: SettingsStore,
        *,
        processor: Callable[[Path, ProtectionTags], FileResult] = unprotect_file,
        update_checker: Callable[[], Optional[UpdateInfo]] = check_for_update,
        schedule_startup_check: bool = True,
    ) -> None:
        self.root = root
        self._settings_store = settings_store
        self._processor = processor
        self._update_checker = update_checker

        self._settings = settings_store.load()
        effective_language = self._settings.language or detect_system_language()
        self.language = set_language(effective_language)

        self._events: "queue.Queue[Tuple[Any, ...]]" = queue.Queue()
        self._processing_running = False
        self._update_check_running = False
        self._closing = False
        self._startup_check_id: Optional[str] = None
        self._poll_id: Optional[str] = None
        self._about_dialog: Optional[AboutDialog] = None
        self._update_dialog: Optional[UpdateDialog] = None
        self._message_dialog: Optional[MessageDialog] = None
        self._batch_processed = 0
        self._batch_removed = 0
        self._batch_clean = 0
        self._batch_errors = 0

        self.root.title(f"{tr('app.title')} {__version__}")
        self.root.geometry(f"{config.window_width}x{config.window_height}")
        self.root.minsize(760, 480)
        self.root.rowconfigure(4, weight=1)
        self.root.columnconfigure(0, weight=1)
        ttk.Style(self.root).theme_use("clam")

        self._icon_photo = load_window_icon(root)
        self.status_var = tk.StringVar(master=root, value=tr("status.ready"))
        self.check_updates_var = tk.BooleanVar(
            master=root, value=self._settings.check_updates
        )
        self.language_var = tk.StringVar(master=root, value=self.language)
        self.document_protection_var = tk.BooleanVar(
            master=root, value=self._settings.remove_document_protection
        )
        self.permission_ranges_var = tk.BooleanVar(
            master=root, value=self._settings.remove_permission_ranges
        )
        self.output_dir_var = tk.StringVar(
            master=root,
            value=self._settings.output_dir or config.default_output_directory(),
        )

        self._build_menu()
        self._build_toolbar()
        self._build_options()
        self._build_output_row()
        self._build_file_list()
        self._build_status()
        self._setup_dnd()

        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind("<Delete>", lambda event: self.remove_selected())
        self._poll_id = self.root.after(POLL_INTERVAL_MS, self._poll_events)

        if schedule_startup_check and self.check_updates_var.get():
            self._startup_check_id = self.root.after(
                config.update_check_startup_delay_ms, self._maybe_check_updates
            )

    # --- Construction ---

    def _build_menu(self) -> None:
        self._menubar = tk.Menu(self.root, tearoff=0)
        self.root.config(menu=self._menubar)

        self._file_menu = tk.Menu(self._menubar, tearoff=0)
        self._menubar.add_cascade(label=tr("menu.file"), menu=self._file_menu)
        self._file_menu.add_command(
            label=tr("menu.file.add_files"), command=self.choose_files
        )
        self._file_menu.add_command(
            label=tr("menu.file.add_folder"), command=self.choose_folder
        )
        language_menu = tk.Menu(self._file_menu, tearoff=0)
        for code, name in LANGUAGE_NAMES:
            language_menu.add_radiobutton(
                label=name,
                value=code,
                variable=self.language_var,
                command=self._on_language_selected,
            )
        self._file_menu.add_cascade(label=tr("menu.file.language"), menu=language_menu)
        self._file_menu.add_separator()
        self._file_menu.add_command(label=tr("menu.file.exit"), command=self.close)

        self._help_menu = tk.Menu(self._menubar, tearoff=0)
        self._menubar.add_cascade(label=tr("menu.help"), menu=self._help_menu)
        self._help_menu.add_command(
            label=tr("menu.help.check_updates"), command=self.check_updates_now
        )
        self._help_menu.add_checkbutton(
            label=tr("menu.help.check_updates_auto"),
            variable=self.check_updates_var,
            command=self._on_toggle_check_updates,
        )
        self._help_menu.add_separator()
        self._help_menu.add_command(label=tr("menu.help.about"), command=self.show_about)

    def _build_toolbar(self) -> None:
        toolbar = ttk.Frame(self.root, padding=(8, 6, 8, 2))
        toolbar.grid(row=1, column=0, sticky="ew")
        self.add_files_button = ttk.Button(
            toolbar, text=tr("toolbar.add_files"), command=self.choose_files
        )
        self.add_files_button.pack(side=tk.LEFT)
        self.add_folder_button = ttk.Button(
            toolbar, text=tr("toolbar.add_folder"), command=self.choose_folder
        )
        self.add_folder_button.pack(side=tk.LEFT, padx=(6, 0))
        self.remove_button = ttk.Button(
            toolbar, text=tr("toolbar.remove"), command=self.remove_selected
        )
        self.remove_button.pack(side=tk.LEFT, padx=(6, 0))
        self.clear_button = ttk.Button(
            toolbar, text=tr("toolbar.clear"), command=self.clear_files
        )
        self.clear_button.pack(side=tk.LEFT, padx=(6, 0))
        self._process_icon = load_process_icon(self.root)
        process_options = {"text": tr("toolbar.process"), "command": self.process_files}
        if self._process_icon is not None:
            process_options["image"] = self._process_icon
            process_options["compound"] = "left"
        self.process_button = ttk.Button(toolbar, **process_options)
        self.process_button.pack(side=tk.RIGHT)

    def _build_options(self) -> None:
        options = ttk.LabelFrame(
            self.root, text=tr("options.frame"), padding=(10, 6)
        )
        options.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 6))
        self.document_protection_check = ttk.Checkbutton(
            options,
            text=tr("options.document_protection"),
            variable=self.document_protection_var,
            command=self._on_options_changed,
        )
        self.document_protection_check.pack(anchor=tk.W, pady=1)
        self.permission_ranges_check = ttk.Checkbutton(
            options,
            text=tr("options.permission_ranges"),
            variable=self.permission_ranges_var,
            command=self._on_options_changed,
        )
        self.permission_ranges_check.pack(anchor=tk.W, pady=1)

    def _build_output_row(self) -> None:
        row = ttk.Frame(self.root, padding=(8, 0, 8, 6))
        row.grid(row=3, column=0, sticky="ew")
        row.columnconfigure(1, weight=1)
        ttk.Label(row, text=tr("output.label")).grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.output_entry = ttk.Entry(row, textvariable=self.output_dir_var)
        self.output_entry.grid(row=0, column=1, sticky="ew")
        self.output_button = ttk.Button(
            row, text=tr("output.change"), command=self.choose_output_dir
        )
        self.output_button.grid(row=0, column=2, padx=(8, 0))

    def _build_file_list(self) -> None:
        frame = ttk.Frame(self.root, padding=(8, 0))
        frame.grid(row=4, column=0, sticky="nsew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            frame,
            columns=("file", "status", "details"),
            show="headings",
            selectmode="extended",
        )
        self.tree.heading("file", text=tr("column.file"))
        self.tree.heading("status", text=tr("column.status"))
        self.tree.heading("details", text=tr("column.details"))
        self.tree.column("file", width=260, anchor=tk.W)
        self.tree.column("status", width=170, anchor=tk.W)
        self.tree.column("details", width=460, anchor=tk.W)
        self.tree.tag_configure("queued", foreground="#475569")
        self.tree.tag_configure("done", foreground="#15803d")
        self.tree.tag_configure("clean", foreground="#b45309")
        self.tree.tag_configure("error", foreground="#b3261e")
        self.tree.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)

    def _build_status(self) -> None:
        statusbar = ttk.Frame(self.root, padding=(8, 4))
        statusbar.grid(row=5, column=0, sticky="ew")
        self.progress_bar = ttk.Progressbar(
            statusbar, orient="horizontal", mode="determinate", length=220
        )
        self.progress_bar.pack(side=tk.RIGHT, padx=(8, 0))
        self.status_label = ttk.Label(
            statusbar, textvariable=self.status_var, anchor="w"
        )
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

    # --- Drag & drop ---

    def _setup_dnd(self) -> None:
        """Enable drag & drop on the window and its widgets when available."""
        if not dnd.HAS_DND:
            return
        failed = 0
        for widget in self._drop_targets():
            if not self._register_drop_target(widget):
                failed += 1
        if failed:
            logger.warning("Drag & drop could not be enabled on %d widgets", failed)

    def _drop_targets(self) -> List[tk.Misc]:
        """Return the root and all its descendant widgets except menus."""
        targets: List[tk.Misc] = []
        stack: List[tk.Misc] = [self.root]
        while stack:
            widget = stack.pop()
            if not isinstance(widget, tk.Menu):
                targets.append(widget)
            stack.extend(widget.winfo_children())
        return targets

    def _register_drop_target(self, widget: tk.Misc) -> bool:
        try:
            widget.drop_target_register(dnd.DND_FILES)
            widget.dnd_bind("<<Drop>>", self._on_drop)
        except Exception as exc:
            logger.debug("Could not enable drag & drop on %s: %s", widget, exc)
            return False
        return True

    def _on_drop(self, event) -> None:
        """Add dropped files and folders (folders are scanned non-recursively)."""
        if self._processing_running or self._closing:
            return
        try:
            raw_paths = self.root.tk.splitlist(event.data)
        except tk.TclError:
            logger.warning("Could not parse dropped paths: %s", getattr(event, "data", ""))
            return
        self.add_paths([Path(path) for path in raw_paths])

    # --- Enable/disable ---

    def _set_controls_enabled(self, enabled: bool) -> None:
        state = ["!disabled"] if enabled else ["disabled"]
        for button in (
            self.add_files_button,
            self.add_folder_button,
            self.remove_button,
            self.clear_button,
            self.process_button,
            self.output_button,
        ):
            button.state(state)
        self.output_entry.state(["!disabled"] if enabled else ["disabled"])

    # --- File list ---

    def _set_row(
        self,
        iid: str,
        status: str,
        details: str = "",
        tag: str = "queued",
    ) -> None:
        self.tree.item(
            iid,
            values=(Path(iid).name, status, details),
            tags=(tag,),
        )

    def add_files(self, paths: List[Path]) -> int:
        """Add unique existing ``.docx`` files to the list; return how many."""
        existing = set(self.tree.get_children())
        added = 0
        for raw_path in paths:
            path = Path(raw_path).resolve()
            if path.suffix.lower() != ".docx" or not path.is_file():
                continue
            iid = str(path)
            if iid in existing:
                continue
            existing.add(iid)
            self.tree.insert(
                "",
                "end",
                iid=iid,
                values=(path.name, tr("state.queued"), ""),
                tags=("queued",),
            )
            added += 1
        if added:
            self.status_var.set(tr("status.files_added", count=added))
        return added

    def choose_files(self) -> None:
        """Open the file dialog and add the chosen DOCX files."""
        if self._processing_running or self._closing:
            return
        chosen = filedialog.askopenfilenames(
            parent=self.root,
            title=tr("dialog.open_files.title"),
            filetypes=[(tr("filetype.docx"), "*.docx")],
        )
        if chosen:
            self.add_files([Path(path) for path in chosen])

    def choose_folder(self) -> None:
        """Add every ``.docx`` file from a chosen folder (non-recursive)."""
        if self._processing_running or self._closing:
            return
        chosen = filedialog.askdirectory(
            parent=self.root,
            title=tr("dialog.open_folder.title"),
        )
        if not chosen:
            return
        folder = Path(chosen)
        try:
            candidates = self._docx_in_folder(folder)
        except OSError as exc:
            logger.info("Could not list folder %s: %s", folder, exc)
            self._message_dialog = MessageDialog.show_error(
                tr("state.error"), str(exc), parent=self.root
            )
            return
        if not candidates:
            self.status_var.set(tr("status.no_docx_in_folder"))
            self._message_dialog = MessageDialog.show_info(
                tr("dialog.information.title"),
                tr("status.no_docx_in_folder"),
                parent=self.root,
            )
            return
        self.add_files(candidates)

    @staticmethod
    def _docx_in_folder(folder: Path) -> List[Path]:
        return sorted(
            path
            for path in folder.iterdir()
            if path.is_file() and path.suffix.lower() == ".docx"
        )

    def add_paths(self, paths: List[Path]) -> int:
        """Add files and folders; folders contribute their ``.docx`` files."""
        files: List[Path] = []
        for path in paths:
            if path.is_dir():
                try:
                    files.extend(self._docx_in_folder(path))
                except OSError as exc:
                    logger.info("Could not list folder %s: %s", path, exc)
            else:
                files.append(path)
        return self.add_files(files)

    def remove_selected(self) -> None:
        """Remove selected rows from the list."""
        if self._processing_running or self._closing:
            return
        for iid in self.tree.selection():
            self.tree.delete(iid)

    def clear_files(self) -> None:
        """Remove every row and reset the progress and summary."""
        if self._processing_running or self._closing:
            return
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self.progress_bar.configure(maximum=1, value=0)
        self.status_var.set(tr("status.ready"))

    # --- Options and settings ---

    def choose_output_dir(self) -> None:
        """Ask for the folder that receives unprotected copies."""
        if self._processing_running or self._closing:
            return
        current = (
            self.output_dir_var.get().strip() or config.default_output_directory()
        )
        chosen = filedialog.askdirectory(
            parent=self.root,
            title=tr("dialog.output_folder.title"),
            initialdir=current,
        )
        if not chosen:
            return
        self.output_dir_var.set(chosen)
        self._save_settings(self._snapshot_settings())

    def _current_tags(self) -> ProtectionTags:
        return ProtectionTags(
            document_protection=bool(self.document_protection_var.get()),
            permission_ranges=bool(self.permission_ranges_var.get()),
        )

    def _save_settings(self, settings: Settings) -> None:
        self._settings = settings
        try:
            self._settings_store.save(settings)
        except OSError as exc:
            logger.warning("Could not save settings: %s", exc)

    def _snapshot_settings(self) -> Settings:
        tags = self._current_tags()
        return Settings(
            language=self._settings.language,
            check_updates=bool(self.check_updates_var.get()),
            remove_document_protection=tags.document_protection,
            remove_permission_ranges=tags.permission_ranges,
            output_dir=self.output_dir_var.get().strip() or None,
        )

    def _on_options_changed(self) -> None:
        self._save_settings(self._snapshot_settings())

    def _on_language_selected(self) -> None:
        self._save_settings(
            replace(self._snapshot_settings(), language=self.language_var.get())
        )
        self._message_dialog = MessageDialog.show_info(
            tr("dialog.language.title"),
            tr("dialog.language.message"),
            parent=self.root,
        )

    def _on_toggle_check_updates(self) -> None:
        self._save_settings(self._snapshot_settings())

    # --- Processing ---

    def process_files(self) -> None:
        """Start processing every file in the list in a background thread."""
        if self._processing_running or self._closing:
            return
        items = list(self.tree.get_children())
        if not items:
            self.status_var.set(tr("status.no_files"))
            return
        tags = self._current_tags()
        if not tags.any_selected:
            self.status_var.set(tr("status.no_tags_selected"))
            self._message_dialog = MessageDialog.show_warning(
                tr("dialog.information.title"),
                tr("status.no_tags_selected"),
                parent=self.root,
            )
            return

        output_dir = Path(
            self.output_dir_var.get().strip() or config.default_output_directory()
        ).expanduser()
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            logger.info("Could not create output folder %s: %s", output_dir, exc)
            message = tr(
                "dialog.error.output_folder", path=str(output_dir), error=str(exc)
            )
            self.status_var.set(message)
            self._message_dialog = MessageDialog.show_error(
                tr("state.error"), message, parent=self.root
            )
            return

        self._processing_running = True
        self._batch_processed = 0
        self._batch_removed = 0
        self._batch_clean = 0
        self._batch_errors = 0
        self._set_controls_enabled(False)
        self.progress_bar.configure(maximum=len(items), value=0)
        for iid in items:
            self._set_row(iid, tr("state.queued"), "", "queued")
        threading.Thread(
            target=self._processing_worker,
            args=(items, tags, output_dir),
            daemon=True,
        ).start()

    def _processing_worker(
        self, items: List[str], tags: ProtectionTags, output_dir: Path
    ) -> None:
        total = len(items)
        for index, iid in enumerate(items, start=1):
            source = Path(iid)
            self._events.put(("progress", index, total, source.name))
            destination = output_dir / output_name_for(source)
            try:
                result = self._processor(source, tags, destination)
            except Exception as exc:
                logger.info("Processing failed for %s: %s", source, exc)
                result = FileResult(
                    source=source, error=str(exc) or exc.__class__.__name__
                )
            self._events.put(("result", result))
        self._events.put(("batch_done",))

    def _poll_events(self) -> None:
        if self._closing:
            return
        while True:
            try:
                event = self._events.get_nowait()
            except queue.Empty:
                break
            self._handle_event(event)
        if not self._closing:
            self._poll_id = self.root.after(POLL_INTERVAL_MS, self._poll_events)

    def _handle_event(self, event: Tuple[Any, ...]) -> None:
        kind = event[0]
        if kind == "progress":
            _, current, total, name = event
            self.status_var.set(
                tr("status.processing", current=current, total=total, name=name)
            )
        elif kind == "result":
            self._on_file_result(event[1])
        elif kind == "batch_done":
            self._on_batch_done()
        elif kind == "update":
            _, manual, info, error = event
            self._on_update_result(manual, info, error)

    def _on_file_result(self, result: FileResult) -> None:
        self._batch_processed += 1
        self.progress_bar.configure(value=self._batch_processed)
        iid = str(result.source)
        if result.error:
            self._batch_errors += 1
            self._set_row(iid, tr("state.error"), result.error, "error")
            return
        if result.changed:
            self._batch_removed += result.total_removed
            counts = ", ".join(
                f"{name}: {count}" for name, count in result.removed.items()
            )
            details = tr(
                "details.output",
                output=str(result.output or ""),
                removed=tr("details.removed", counts=counts),
            )
            self._set_row(iid, tr("state.done"), details, "done")
            return
        self._batch_clean += 1
        self._set_row(iid, tr("state.clean"), tr("details.clean"), "clean")

    def _on_batch_done(self) -> None:
        self._processing_running = False
        self._set_controls_enabled(True)
        self.progress_bar.configure(value=self._batch_processed)
        self.status_var.set(
            tr(
                "status.processing_done",
                processed=self._batch_processed,
                removed=self._batch_removed,
                clean=self._batch_clean,
                errors=self._batch_errors,
            )
        )

    # --- Menus ---

    def show_about(self) -> None:
        """Show the About dialog."""
        self._about_dialog = AboutDialog(self.root)

    # --- Update checks ---

    def _maybe_check_updates(self) -> None:
        if not self.check_updates_var.get():
            return
        self._start_update_check(manual=False)

    def check_updates_now(self) -> None:
        """Run an update check requested from the Help menu."""
        self._start_update_check(manual=True)

    def _start_update_check(self, manual: bool) -> None:
        if self._update_check_running or self._closing:
            return
        if not manual and not self.check_updates_var.get():
            return
        self._update_check_running = True
        if manual:
            self.status_var.set(tr("status.checking_updates"))
        threading.Thread(
            target=self._update_worker, args=(manual,), daemon=True
        ).start()

    def _update_worker(self, manual: bool) -> None:
        try:
            info = self._update_checker()
        except Exception as exc:
            logger.info("Update check failed: %s", exc)
            self._events.put(("update", manual, None, str(exc) or exc.__class__.__name__))
            return
        self._events.put(("update", manual, info, None))

    def _on_update_result(
        self, manual: bool, info: Optional[UpdateInfo], error: Optional[str]
    ) -> None:
        self._update_check_running = False
        checking_text = tr("status.checking_updates")
        if manual and self.status_var.get() == checking_text:
            self.status_var.set(tr("status.ready"))
        if error:
            if manual:
                self._message_dialog = MessageDialog.show_warning(
                    tr("dialog.update_failed.title"),
                    tr("dialog.update_failed.message", error=error),
                    parent=self.root,
                )
            return
        if info is not None:
            self._update_dialog = UpdateDialog(self.root, info)
        elif manual:
            self._message_dialog = MessageDialog.show_info(
                tr("dialog.update_latest.title"),
                tr("dialog.update_latest.message", version=__version__),
                parent=self.root,
            )

    # --- Lifecycle ---

    def close(self) -> None:
        """Cancel scheduled callbacks and destroy the window."""
        if self._closing:
            return
        self._closing = True
        for after_id in (self._startup_check_id, self._poll_id):
            if after_id is not None:
                self.root.after_cancel(after_id)
        self.root.destroy()
