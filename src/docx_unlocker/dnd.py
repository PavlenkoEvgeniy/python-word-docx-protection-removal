"""Optional drag & drop support backed by tkinterdnd2."""

from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

try:
    from tkinterdnd2 import DND_FILES

    HAS_DND = True
except ImportError:
    DND_FILES: Optional[str] = None
    HAS_DND = False
    logger.warning(
        "tkinterdnd2 not installed. Drag & drop disabled. "
        "Install with: pip install tkinterdnd2"
    )
