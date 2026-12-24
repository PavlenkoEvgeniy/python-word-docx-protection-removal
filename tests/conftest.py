import gc
import tkinter as tk

import pytest

from docx_unlocker.i18n import set_language


@pytest.fixture(autouse=True)
def reset_language():
    set_language("en")
    yield
    set_language("en")


@pytest.fixture
def tk_root():
    gc.collect()
    try:
        root = tk.Tk()
    except tk.TclError as exc:  # pragma: no cover - headless environment without xvfb
        pytest.skip(f"Tk unavailable: {exc}")
    root.withdraw()
    yield root
    try:
        root.destroy()
    except tk.TclError:
        pass
    gc.collect()
