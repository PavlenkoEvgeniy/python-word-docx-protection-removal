import threading
import time
import zipfile
import tkinter as tk
from pathlib import Path

from docx_unlocker import __version__
from docx_unlocker.config import config
from docx_unlocker.dialogs import UpdateDialog
from docx_unlocker.i18n import tr
from docx_unlocker.settings_store import Settings
from docx_unlocker import ui as mw
from docx_unlocker.ui import MainWindow
from docx_unlocker.update_checker import UpdateInfo
from docx_unlocker.docx import FileResult, ProtectionTags, unprotect_file

SETTINGS_XML = (
    b'<w:settings><w:documentProtection w:edit="readOnly" w:enforcement="1"/>'
    b'<w:zoom w:percent="100"/></w:settings>'
)


def make_docx(path: Path, entries=None) -> Path:
    entries = entries or {"word/settings.xml": SETTINGS_XML}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return path


class MemorySettingsStore:
    def __init__(self, settings=None, save_error=None):
        self.settings = (
            Settings(language="en", check_updates=True) if settings is None else settings
        )
        self.save_error = save_error
        self.saved = []

    def load(self):
        return self.settings

    def save(self, settings):
        self.saved.append(settings)
        if self.save_error is not None:
            raise self.save_error
        self.settings = settings


class FakeProcessor:
    def __init__(self, result=None, error=None, gate=None):
        self.result = result
        self.error = error
        self.gate = gate
        self.calls = []

    def __call__(self, source, tags, dest):
        self.calls.append((source, tags, dest))
        if self.gate is not None:
            self.gate.wait(2)
        if self.error is not None:
            raise self.error
        return self.result or FileResult(source=source)


class FakeChecker:
    def __init__(self, info=None, error=None, gate=None):
        self.info = info
        self.error = error
        self.gate = gate
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.gate is not None:
            self.gate.wait(2)
        if self.error is not None:
            raise self.error
        return self.info


def make_window(
    root,
    *,
    settings=None,
    store=None,
    processor=None,
    checker=None,
    schedule_startup_check=False,
):
    return MainWindow(
        root,
        store or MemorySettingsStore(settings),
        processor=processor or FakeProcessor(),
        update_checker=checker or FakeChecker(),
        schedule_startup_check=schedule_startup_check,
    )


def rows(window):
    return [
        tuple(window.tree.item(iid, "values")) for iid in window.tree.get_children()
    ]


def pump(root, predicate, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        root.update()
        if predicate():
            return True
        time.sleep(0.01)
    root.update()
    return predicate()


def test_initial_layout_and_defaults(tk_root):
    window = make_window(tk_root)
    assert tk_root.title() == f"DOCX Unlocker {__version__}"
    assert window._startup_check_id is None
    assert window.status_var.get() == tr("status.ready")
    assert window._poll_id is not None
    assert bool(window.document_protection_var.get())
    assert not bool(window.permission_ranges_var.get())
    assert window.process_button.instate(["!disabled"])
    assert window.tree.heading("file")["text"] == tr("column.file")
    assert window.tree.heading("status")["text"] == tr("column.status")
    assert window.tree.heading("details")["text"] == tr("column.details")
    assert window.document_protection_check.cget("text") == "Remove document protection"
    assert window.document_protection_check.pack_info()["side"] == "top"
    assert window.permission_ranges_check.cget("text") == (
        "Remove editing ranges"
    )
    assert window.permission_ranges_check.pack_info()["side"] == "top"
    assert window.process_button.cget("text") == "Remove Protection"
    assert window._process_icon is not None
    assert window.process_button.cget("image") == (str(window._process_icon),)
    assert str(window.process_button.cget("compound")) == "left"
    tk_root.update_idletasks()
    window.close()


def test_process_button_without_icon_falls_back_to_text(tk_root, monkeypatch):
    monkeypatch.setattr(mw, "load_process_icon", lambda root: None)
    window = make_window(tk_root)
    assert window._process_icon is None
    assert window.process_button.cget("text") == "Remove Protection"
    assert window.process_button.cget("image") == ""
    tk_root.update_idletasks()
    window.close()


def test_language_auto_detection(tk_root, monkeypatch):
    monkeypatch.setattr(mw, "detect_system_language", lambda: "ru")
    store = MemorySettingsStore(Settings(language=None, check_updates=True))
    window = make_window(tk_root, store=store)
    assert window.language == "ru"
    assert window._settings.language is None
    assert window.status_var.get() == "Готово"
    assert window._file_menu.entrycget(0, "label") == "Добавить файлы…"
    assert window.process_button.cget("text") == "Снять защиту"
    window.close()


def test_explicit_language_setting_wins(tk_root, monkeypatch):
    monkeypatch.setattr(mw, "detect_system_language", lambda: "ru")
    store = MemorySettingsStore(Settings(language="en", check_updates=True))
    window = make_window(tk_root, store=store)
    assert window.language == "en"
    assert window.status_var.get() == "Ready"
    window.close()


def test_add_files_filters_and_deduplicates(tk_root, tmp_path):
    window = make_window(tk_root)
    first = make_docx(tmp_path / "first.docx")
    second = make_docx(tmp_path / "SECOND.DOCX")
    text = tmp_path / "notes.txt"
    text.write_text("x", encoding="utf-8")
    directory = tmp_path / "folder.docx"
    directory.mkdir()
    missing = tmp_path / "missing.docx"

    added = window.add_files([first, second, text, directory, missing])
    assert added == 2
    assert window.status_var.get() == tr("status.files_added", count=2)
    assert rows(window) == [
        ("first.docx", tr("state.queued"), ""),
        ("SECOND.DOCX", tr("state.queued"), ""),
    ]

    assert window.add_files([first]) == 0
    assert window.status_var.get() == tr("status.files_added", count=2)
    window.close()


def test_choose_files(tk_root, tmp_path, monkeypatch):
    window = make_window(tk_root)
    calls = []
    monkeypatch.setattr(
        mw.filedialog, "askopenfilenames", lambda **kwargs: calls.append(kwargs) or ()
    )
    window.choose_files()
    assert len(calls) == 1
    assert calls[0]["title"] == tr("dialog.open_files.title")
    assert rows(window) == []

    source = make_docx(tmp_path / "book.docx")
    window._processing_running = True
    window.choose_files()
    window._processing_running = False
    window._closing = True
    window.choose_files()
    window._closing = False
    assert len(calls) == 1

    monkeypatch.setattr(
        mw.filedialog, "askopenfilenames", lambda **kwargs: (str(source),)
    )
    window.choose_files()
    assert rows(window) == [("book.docx", tr("state.queued"), "")]
    window.close()


def test_choose_folder(tk_root, tmp_path, monkeypatch):
    window = make_window(tk_root)
    folder = tmp_path / "forms"
    folder.mkdir()
    make_docx(folder / "b.docx")
    make_docx(folder / "a.docx")
    (folder / "readme.txt").write_text("x", encoding="utf-8")
    nested = folder / "nested"
    nested.mkdir()
    make_docx(nested / "nested.docx")

    monkeypatch.setattr(mw.filedialog, "askdirectory", lambda **kwargs: "")
    window.choose_folder()
    assert rows(window) == []

    monkeypatch.setattr(mw.filedialog, "askdirectory", lambda **kwargs: str(folder))
    window.choose_folder()
    assert [row[0] for row in rows(window)] == ["a.docx", "b.docx"]

    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setattr(mw.filedialog, "askdirectory", lambda **kwargs: str(empty))
    window.choose_folder()
    assert window.status_var.get() == tr("status.no_docx_in_folder")
    assert window._message_dialog is not None
    window._message_dialog.window.destroy()
    window._message_dialog = None

    monkeypatch.setattr(
        mw.filedialog, "askdirectory", lambda **kwargs: str(tmp_path / "missing")
    )
    window.choose_folder()
    assert window._message_dialog is not None
    window._message_dialog.window.destroy()
    window._message_dialog = None

    window._processing_running = True
    window.choose_folder()
    window._processing_running = False
    window.close()


def test_remove_selected_and_clear(tk_root, tmp_path):
    window = make_window(tk_root)
    first = make_docx(tmp_path / "first.docx")
    second = make_docx(tmp_path / "second.docx")
    window.add_files([first, second])
    iids = window.tree.get_children()
    window.tree.selection_set(iids[0])
    window.remove_selected()
    assert [row[0] for row in rows(window)] == ["second.docx"]

    window.progress_bar.configure(maximum=5, value=3)
    window.clear_files()
    assert rows(window) == []
    assert window.progress_bar["value"] == 0
    assert window.status_var.get() == tr("status.ready")

    window._processing_running = True
    window.add_files([first])
    window.tree.selection_set(window.tree.get_children())
    window.remove_selected()
    window.clear_files()
    window._processing_running = False
    assert len(rows(window)) == 1
    window.close()


def test_options_and_settings_persistence(tk_root, tmp_path):
    store = MemorySettingsStore(
        Settings(
            language="en",
            check_updates=True,
            remove_document_protection=True,
            remove_permission_ranges=False,
        )
    )
    window = make_window(tk_root, store=store)
    output_dir = str(tmp_path / "results")
    window.output_dir_var.set(output_dir)

    window.document_protection_var.set(False)
    window.permission_ranges_var.set(True)
    window._on_options_changed()
    assert store.saved[-1] == Settings(
        language="en",
        check_updates=True,
        remove_document_protection=False,
        remove_permission_ranges=True,
        output_dir=output_dir,
    )
    assert window._current_tags() == ProtectionTags(False, True)
    assert window._settings is store.saved[-1]

    window.language_var.set("ru")
    window._on_language_selected()
    assert store.saved[-1].language == "ru"
    assert store.saved[-1].remove_document_protection is False
    assert store.saved[-1].remove_permission_ranges is True
    assert window._message_dialog is not None
    window._message_dialog.window.destroy()
    window._message_dialog = None

    window.check_updates_var.set(False)
    window._on_toggle_check_updates()
    assert store.saved[-1].check_updates is False
    assert store.saved[-1].language == "ru"

    window._settings_store = MemorySettingsStore(save_error=OSError("read-only"))
    window._on_toggle_check_updates()
    window.close()


def test_process_empty_list_and_no_tags(tk_root, tmp_path):
    window = make_window(tk_root)
    window.process_files()
    assert window.status_var.get() == tr("status.no_files")

    window.add_files([make_docx(tmp_path / "a.docx")])
    window.document_protection_var.set(False)
    window.process_files()
    assert not window._processing_running
    assert window.status_var.get() == tr("status.no_tags_selected")
    assert window._message_dialog is not None
    window._message_dialog.window.destroy()
    window._message_dialog = None
    window.close()


def test_process_batch_with_real_processor(tk_root, tmp_path):
    protected = make_docx(
        tmp_path / "protected.docx",
        {
            "word/settings.xml": SETTINGS_XML,
            "word/document.xml": (
                b"<w:document><w:permStart w:id='1'/><w:permEnd w:id='1'/></w:document>"
            ),
        },
    )
    clean = make_docx(
        tmp_path / "clean.docx",
        {"word/settings.xml": b"<w:settings><w:zoom/></w:settings>"},
    )
    broken = tmp_path / "broken.docx"
    broken.write_bytes(b"not a zip")

    window = make_window(tk_root, processor=unprotect_file)
    output_dir = tmp_path / "out"
    window.output_dir_var.set(str(output_dir))
    window.permission_ranges_var.set(True)
    window.add_files([protected, clean, broken])
    window.process_files()
    assert window._processing_running
    assert window.process_button.instate(["disabled"])
    assert window.add_files_button.instate(["disabled"])
    assert window.progress_bar["maximum"] == 3
    window.process_files()

    assert pump(tk_root, lambda: not window._processing_running)

    result_rows = {row[0]: row for row in rows(window)}
    assert result_rows["protected.docx"][1] == tr("state.done")
    assert "protected_unprotected.docx" in result_rows["protected.docx"][2]
    assert "documentProtection: 1" in result_rows["protected.docx"][2]
    assert "permStart: 1" in result_rows["protected.docx"][2]
    assert "permEnd: 1" in result_rows["protected.docx"][2]
    assert result_rows["clean.docx"][1] == tr("state.clean")
    assert result_rows["clean.docx"][2] == tr("details.clean")
    assert result_rows["broken.docx"][1] == tr("state.error")
    assert result_rows["broken.docx"][2]
    assert window.status_var.get() == tr(
        "status.processing_done", processed=3, removed=3, clean=1, errors=1
    )
    assert window.progress_bar["value"] == 3
    assert window.process_button.instate(["!disabled"])
    assert (output_dir / "protected_unprotected.docx").exists()
    assert not (tmp_path / "protected_unprotected.docx").exists()
    assert window._batch_processed == 3
    window.close()


def test_process_progress_and_worker_exception(tk_root, tmp_path):
    gate = threading.Event()
    processor = FakeProcessor(
        result=FileResult(source=tmp_path / "a.docx", error="boom"), gate=gate
    )
    window = make_window(tk_root, processor=processor)
    source = tmp_path / "a.docx"
    window.output_dir_var.set(str(tmp_path / "out"))
    window.tree.insert("", "end", iid=str(source.resolve()), values=(source.name, "", ""))
    window.process_files()
    assert pump(tk_root, lambda: "a.docx" in window.status_var.get())
    gate.set()
    assert pump(tk_root, lambda: not window._processing_running)
    assert rows(window)[0][1] == tr("state.error")
    assert processor.calls[0][2] == tmp_path / "out" / "a_unprotected.docx"

    def worker_exception(source, tags, dest):
        raise RuntimeError()

    window._processor = worker_exception
    window.process_files()
    assert pump(tk_root, lambda: not window._processing_running)
    assert rows(window)[0][1] == tr("state.error")
    assert rows(window)[0][2] == "RuntimeError"
    window.close()


def test_handle_event_unknown_and_progress(tk_root):
    window = make_window(tk_root)
    window._handle_event(("unknown",))
    window._handle_event(("progress", 2, 5, "document.docx"))
    assert window.status_var.get() == tr(
        "status.processing", current=2, total=5, name="document.docx"
    )
    window.close()


def test_poll_events_behaviour(tk_root, tmp_path):
    window = make_window(tk_root)
    window._closing = True
    window._poll_events()
    window._closing = False

    def close_on_event(event):
        window._closing = True

    window._handle_event = close_on_event
    window._events.put(("any",))
    window._poll_events()
    assert window._closing
    window._closing = False
    window.close()
    window.close()


def test_update_result_branches(tk_root):
    info = UpdateInfo(
        "0.2.0", "https://example.test/setup.exe", "https://github.com/release"
    )
    window = make_window(tk_root)

    window._update_check_running = True
    window._on_update_result(False, None, None)
    assert not window._update_check_running
    assert window._message_dialog is None and window._update_dialog is None

    window._on_update_result(False, info, None)
    assert isinstance(window._update_dialog, UpdateDialog)
    window._update_dialog.window.destroy()
    window._update_dialog = None

    window._on_update_result(False, None, "offline")
    assert window._message_dialog is None

    window.status_var.set(tr("status.ready"))
    window._on_update_result(True, None, "offline")
    assert window.status_var.get() == tr("status.ready")
    assert window._message_dialog is not None
    window._message_dialog.window.destroy()
    window._message_dialog = None

    window.status_var.set(tr("status.checking_updates"))
    window._on_update_result(True, None, None)
    assert window.status_var.get() == tr("status.ready")
    assert window._message_dialog is not None
    window._message_dialog.window.destroy()
    window._message_dialog = None

    window.status_var.set(tr("status.checking_updates"))
    window._on_update_result(True, info, None)
    assert window.status_var.get() == tr("status.ready")
    assert isinstance(window._update_dialog, UpdateDialog)
    window._update_dialog.window.destroy()
    window.close()


def test_manual_update_check_thread(tk_root):
    info = UpdateInfo(
        "0.2.0", "https://example.test/setup.exe", "https://github.com/release"
    )
    gate = threading.Event()
    checker = FakeChecker(info=info, gate=gate)
    window = make_window(tk_root, checker=checker)
    window.check_updates_now()
    assert window.status_var.get() == tr("status.checking_updates")
    window.check_updates_now()
    assert checker.calls == 1
    gate.set()
    assert pump(tk_root, lambda: window._update_dialog is not None)
    assert window.status_var.get() == tr("status.ready")
    assert not window._update_check_running
    window._update_dialog.window.destroy()
    window.close()


def test_manual_update_check_errors(tk_root):
    checker = FakeChecker(error=RuntimeError("offline"))
    window = make_window(tk_root, checker=checker)
    window._update_check_running = True
    window.status_var.set(tr("status.checking_updates"))
    window._update_worker(manual=True)
    assert window._events.get_nowait() == ("update", True, None, "offline")
    window._update_check_running = True
    window.status_var.set(tr("status.checking_updates"))
    window._on_update_result(True, None, "offline")
    assert window.status_var.get() == tr("status.ready")
    assert window._message_dialog is not None
    window._message_dialog.window.destroy()
    window._message_dialog = None
    checker.error = RuntimeError()
    window._update_worker(manual=True)
    assert window._events.get_nowait() == ("update", True, None, "RuntimeError")
    window.close()


def test_automatic_update_check_and_disabled(tk_root):
    checker = FakeChecker(error=RuntimeError("offline"))
    window = make_window(tk_root, checker=checker)
    window.check_updates_var.set(False)
    window._maybe_check_updates()
    window._start_update_check(manual=False)
    assert checker.calls == 0
    assert window._message_dialog is None

    window.check_updates_var.set(True)
    window._start_update_check(manual=False)
    assert pump(tk_root, lambda: not window._update_check_running)
    assert checker.calls == 1
    assert window._message_dialog is None and window._update_dialog is None
    window.close()


def test_startup_update_check_scheduling(tk_root, monkeypatch):
    monkeypatch.setattr(mw.config, "update_check_startup_delay_ms", 10)
    info = UpdateInfo(
        "0.2.0", "https://example.test/setup.exe", "https://github.com/release"
    )
    checker = FakeChecker(info=info)
    window = make_window(
        tk_root,
        checker=checker,
        store=MemorySettingsStore(Settings(language="en", check_updates=True)),
        schedule_startup_check=True,
    )
    assert window._startup_check_id is not None
    assert pump(tk_root, lambda: window._update_dialog is not None)
    assert checker.calls == 1
    window._update_dialog.window.destroy()
    window.close()


def test_startup_update_check_disabled(tk_root):
    store = MemorySettingsStore(Settings(language="en", check_updates=False))
    window = make_window(tk_root, store=store, schedule_startup_check=True)
    assert window._startup_check_id is None
    window.close()


def test_show_about(tk_root):
    window = make_window(tk_root)
    window.show_about()
    assert window._about_dialog is not None
    assert window._about_dialog.window.winfo_exists()
    window._about_dialog.window.destroy()
    window.close()


def test_menubar_is_attached_to_root(tk_root):
    window = make_window(tk_root)
    menubar = tk_root.cget("menu")
    assert menubar
    assert window._menubar.entrycget(0, "label") == tr("menu.file")
    assert window._menubar.entrycget(1, "label") == tr("menu.help")
    assert window._file_menu.entrycget(0, "label") == tr("menu.file.add_files")
    assert window._help_menu.entrycget(0, "label") == tr("menu.help.check_updates")
    window.close()


class DropEvent:
    def __init__(self, data):
        self.data = data


def test_setup_dnd_disabled(tk_root, monkeypatch):
    window = make_window(tk_root)
    registered = []
    monkeypatch.setattr(mw.dnd, "HAS_DND", False)
    monkeypatch.setattr(window, "_register_drop_target", registered.append)
    window._setup_dnd()
    assert registered == []
    window.close()


def test_setup_dnd_logs_warning_when_registration_fails(tk_root, monkeypatch, caplog):
    monkeypatch.setattr(mw.dnd, "HAS_DND", True)
    monkeypatch.setattr(MainWindow, "_register_drop_target", lambda self, widget: False)
    with caplog.at_level("WARNING"):
        window = make_window(tk_root)
    assert "Drag & drop could not be enabled" in caplog.text
    window.close()


def test_setup_dnd_registers_all_widgets_except_menus(tk_root, monkeypatch):
    registered = []
    monkeypatch.setattr(mw.dnd, "HAS_DND", True)
    monkeypatch.setattr(
        MainWindow,
        "_register_drop_target",
        lambda self, widget: registered.append(widget) or True,
    )
    window = make_window(tk_root)
    assert window.root in registered
    assert window.tree in registered
    assert not any(isinstance(widget, tk.Menu) for widget in registered)
    window.close()


def test_register_drop_target_success_and_failure(tk_root):
    window = make_window(tk_root)

    class GoodWidget:
        def __init__(self):
            self.calls = []

        def drop_target_register(self, kind):
            self.calls.append(("register", kind))

        def dnd_bind(self, event, callback):
            self.calls.append(("bind", event, callback))

    good = GoodWidget()
    window._register_drop_target(good)
    assert good.calls == [
        ("register", mw.dnd.DND_FILES),
        ("bind", "<<Drop>>", window._on_drop),
    ]

    class BadWidget:
        pass

    window._register_drop_target(BadWidget())
    window.close()


def test_on_drop_adds_files_and_folders(tk_root, tmp_path):
    window = make_window(tk_root)
    spaced = make_docx(tmp_path / "my form.docx")
    other = make_docx(tmp_path / "other.docx")
    text = tmp_path / "notes.txt"
    text.write_text("x", encoding="utf-8")
    folder = tmp_path / "dropped"
    folder.mkdir()
    make_docx(folder / "inside.docx")
    (folder / "readme.txt").write_text("x", encoding="utf-8")
    nested = folder / "nested"
    nested.mkdir()
    make_docx(nested / "nested.docx")

    data = f"{{{spaced}}} {{{folder}}} {{{text}}}"
    window._on_drop(DropEvent(data))
    assert [row[0] for row in rows(window)] == ["my form.docx", "inside.docx"]

    window._on_drop(DropEvent(f"{{{other}}}"))
    assert [row[0] for row in rows(window)] == ["my form.docx", "inside.docx", "other.docx"]
    window.close()


def test_on_drop_guards_and_bad_data(tk_root, tmp_path, monkeypatch):
    window = make_window(tk_root)
    source = make_docx(tmp_path / "book.docx")
    window._processing_running = True
    window._on_drop(DropEvent(f"{{{source}}}"))
    window._processing_running = False
    window._closing = True
    window._on_drop(DropEvent(f"{{{source}}}"))
    window._closing = False
    assert rows(window) == []

    window._on_drop(DropEvent("{"))
    assert rows(window) == []
    window.close()


def test_add_paths_skips_unreadable_folder(tk_root, tmp_path, monkeypatch):
    window = make_window(tk_root)
    folder = tmp_path / "locked"
    folder.mkdir()

    def fail_iterdir(path):
        raise OSError("permission denied")

    monkeypatch.setattr(Path, "iterdir", fail_iterdir)
    assert window.add_paths([folder]) == 0
    assert rows(window) == []
    window.close()


def test_output_folder_default_and_chooser(tk_root, tmp_path, monkeypatch):
    window = make_window(tk_root)
    assert window.output_dir_var.get() == config.default_output_directory()
    assert window.output_entry.cget("state") != "disabled"

    calls = []
    monkeypatch.setattr(
        mw.filedialog,
        "askdirectory",
        lambda **kwargs: calls.append(kwargs) or "",
    )
    window.choose_output_dir()
    assert calls[0]["title"] == tr("dialog.output_folder.title")
    assert calls[0]["initialdir"] == config.default_output_directory()
    assert window.output_dir_var.get() == config.default_output_directory()

    chosen = tmp_path / "chosen"
    monkeypatch.setattr(
        mw.filedialog,
        "askdirectory",
        lambda **kwargs: str(chosen),
    )
    window.choose_output_dir()
    assert window.output_dir_var.get() == str(chosen)
    assert window._settings.output_dir == str(chosen)
    assert window._settings_store.saved[-1].output_dir == str(chosen)

    window._processing_running = True
    window.choose_output_dir()
    window._processing_running = False
    window._closing = True
    window.choose_output_dir()
    window._closing = False
    window.close()


def test_output_folder_creation_failure_aborts_batch(tk_root, tmp_path):
    window = make_window(tk_root)
    blocker = tmp_path / "blocker"
    blocker.write_text("file", encoding="utf-8")
    window.output_dir_var.set(str(blocker))
    window.add_files([make_docx(tmp_path / "book.docx")])
    window.process_files()
    assert not window._processing_running
    assert window._message_dialog is not None
    assert str(blocker) in window.status_var.get()
    window._message_dialog.window.destroy()
    window._message_dialog = None
    assert window.process_button.instate(["!disabled"])
    window.close()
