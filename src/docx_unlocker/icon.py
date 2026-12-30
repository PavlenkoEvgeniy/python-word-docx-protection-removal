"""Load the bundled application icon with Tk's native PNG support."""

from __future__ import annotations

import logging
import os
import sys
import tkinter as tk
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

ICON_PIXELS = 256
ICON_FILENAME = "icon.png"
PROCESS_ICON_FILENAME = "unlock.png"


def package_asset_path(filename: str) -> Path:
    """Return the path to a bundled package asset in source and frozen builds."""
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
        return Path(base) / "docx_unlocker" / filename
    return Path(__file__).resolve().parent / filename


def package_icon_path() -> Path:
    """Return the path to the bundled 256 px PNG icon."""
    return package_asset_path(ICON_FILENAME)


def process_icon_path() -> Path:
    """Return the path to the small open-padlock icon for the process button."""
    return package_asset_path(PROCESS_ICON_FILENAME)


def load_window_icon(root: tk.Misc) -> Optional[tk.PhotoImage]:
    """Set the root window icon, keeping the image alive on the root."""
    try:
        photo = tk.PhotoImage(master=root, file=str(package_icon_path()))
    except tk.TclError as exc:
        logger.warning("Could not load the window icon: %s", exc)
        return None
    root.iconphoto(True, photo)
    setattr(root, "_docx_unlocker_icon", photo)
    return photo


def load_about_icon(master: tk.Misc, size: int = 128) -> Optional[tk.PhotoImage]:
    """Load the bundled icon scaled down with integer subsampling."""
    try:
        photo = tk.PhotoImage(master=master, file=str(package_icon_path()))
    except tk.TclError as exc:
        logger.warning("Could not load the About dialog icon: %s", exc)
        return None
    factor = max(1, ICON_PIXELS // max(1, size))
    if factor > 1:
        photo = photo.subsample(factor, factor)
    return photo


def load_process_icon(master: tk.Misc) -> Optional[tk.PhotoImage]:
    """Load the open-padlock icon shown on the process button."""
    try:
        return tk.PhotoImage(master=master, file=str(process_icon_path()))
    except tk.TclError as exc:
        logger.warning("Could not load the process button icon: %s", exc)
        return None
