import logging
import sys
import types

from docx_unlocker import app as app_module
from docx_unlocker.settings_store import SettingsStore


def test_module_entrypoint_exposes_main():
    import docx_unlocker.__main__ as entry

    assert callable(entry.main)
    assert entry.main is app_module.main


def test_module_entrypoint_runs_main(monkeypatch):
    import runpy

    calls = []
    monkeypatch.setattr(app_module, "main", lambda: calls.append(True))
    runpy.run_module("docx_unlocker", run_name="__main__")
    assert calls == [True]


def test_default_log_file(monkeypatch, tmp_path):
    settings_path = tmp_path / "docx-unlocker" / "settings.json"
    monkeypatch.setattr(app_module, "default_settings_path", lambda: settings_path)
    assert app_module.default_log_file() == settings_path.parent / "app.log"


def test_create_root_prefers_tkinterdnd2(monkeypatch):
    class FakeTk:
        kind = "dnd"

    fake_module = types.SimpleNamespace(TkinterDnD=types.SimpleNamespace(Tk=FakeTk))
    monkeypatch.setitem(sys.modules, "tkinterdnd2", fake_module)
    root = app_module.create_root()
    assert isinstance(root, FakeTk)


def test_create_root_falls_back_to_plain_tk(monkeypatch):
    sentinel = object()
    monkeypatch.setitem(sys.modules, "tkinterdnd2", None)
    monkeypatch.setattr(app_module.tk, "Tk", lambda: sentinel)
    assert app_module.create_root() is sentinel


def test_main_composes_application(monkeypatch, tmp_path):
    calls = {}

    class FakeRoot:
        def mainloop(self):
            calls["mainloop"] = True

    class FakeWindow:
        def __init__(self, root, store):
            calls["window"] = (root, store)

    log_path = tmp_path / "app.log"
    settings_path = tmp_path / "settings.json"
    monkeypatch.setattr(app_module, "create_root", lambda: FakeRoot())
    monkeypatch.setattr(app_module, "MainWindow", FakeWindow)
    monkeypatch.setattr(
        app_module,
        "setup_logging",
        lambda level, log_file: calls.setdefault("logging", (level, log_file)),
    )
    monkeypatch.setattr(app_module, "default_log_file", lambda: log_path)
    monkeypatch.setattr(app_module, "default_settings_path", lambda: settings_path)

    app_module.main()

    assert calls["logging"] == (logging.INFO, str(log_path))
    assert calls["mainloop"] is True
    root, store = calls["window"]
    assert isinstance(root, FakeRoot)
    assert isinstance(store, SettingsStore)
    assert store.path == settings_path
