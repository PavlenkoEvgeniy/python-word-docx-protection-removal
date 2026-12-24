import importlib
import sys

from docx_unlocker import dnd


def test_dnd_module_handles_missing_and_present_tkinterdnd2(monkeypatch):
    monkeypatch.setitem(sys.modules, "tkinterdnd2", None)
    importlib.reload(dnd)
    assert dnd.HAS_DND is False
    assert dnd.DND_FILES is None

    monkeypatch.undo()
    importlib.reload(dnd)
    assert dnd.HAS_DND is True
    assert dnd.DND_FILES == "DND_Files"
