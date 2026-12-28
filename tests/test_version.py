import re
from pathlib import Path

import docx_unlocker
from docx_unlocker.config import config

ROOT = Path(__file__).resolve().parent.parent


def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_version_is_consistent_across_project_files():
    pyproject_match = re.search(
        r'^version\s*=\s*"([^"]+)"', _read("pyproject.toml"), re.MULTILINE
    )
    assert pyproject_match is not None
    readme = _read("README.md")
    readme_match = re.search(r"Version\s+\*\*([0-9.]+)\*\*", readme)
    assert readme_match is not None
    assert docx_unlocker.__version__ == config.version
    assert docx_unlocker.__version__ == pyproject_match.group(1)
    assert docx_unlocker.__version__ == readme_match.group(1)


def test_author_and_email_are_exposed():
    assert docx_unlocker.__author__
    assert "@" in docx_unlocker.__email__
