from docx_unlocker import icon


def test_load_window_icon(tk_root):
    photo = icon.load_window_icon(tk_root)
    assert photo is not None
    assert photo.width() == 256
    assert getattr(tk_root, "_docx_unlocker_icon") is photo


def test_load_about_icon_scales_and_handles_large_size(tk_root):
    small = icon.load_about_icon(tk_root, 128)
    assert small is not None
    assert small.width() == 128
    big = icon.load_about_icon(tk_root, 512)
    assert big is not None
    assert big.width() == 256
    tiny = icon.load_about_icon(tk_root, 32)
    assert tiny is not None
    assert tiny.width() == 32


def test_load_process_icon(tk_root):
    photo = icon.load_process_icon(tk_root)
    assert photo is not None
    assert photo.width() == 24
    assert photo.height() == 24


def test_icon_load_failures_return_none(tk_root, tmp_path, monkeypatch):
    missing = tmp_path / "missing.png"
    monkeypatch.setattr(icon, "package_icon_path", lambda: missing)
    monkeypatch.setattr(icon, "process_icon_path", lambda: missing)
    assert icon.load_window_icon(tk_root) is None
    assert icon.load_about_icon(tk_root) is None
    assert icon.load_process_icon(tk_root) is None
