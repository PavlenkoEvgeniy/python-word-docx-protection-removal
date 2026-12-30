import logging

from docx_unlocker import browser, icon, logging_config, positioning


class TestPositioning:
    def test_centered_geometry(self):
        assert positioning.centered_geometry("1000x800+100+50", 300, 200) == (450, 350)
        assert positioning.centered_geometry("1000x800+0+0", 2000, 1600) == (0, 0)
        assert positioning.centered_geometry("", 100, 100) == (0, 0)
        assert positioning.centered_geometry("bad", 100, 100) == (0, 0)


class TestLoggingConfig:
    def test_setup_logging_with_file(self, tmp_path):
        log_file = tmp_path / "logs" / "app.log"
        logging_config.setup_logging(logging.INFO, str(log_file))
        logging.getLogger("test").info("hello")
        for handler in logging.getLogger().handlers:
            handler.flush()
        assert log_file.exists()
        assert "hello" in log_file.read_text(encoding="utf-8")

    def test_setup_logging_falls_back_to_stderr(self, capsys):
        logging_config.setup_logging(logging.INFO, None)
        root = logging.getLogger()
        assert len(root.handlers) == 1
        assert isinstance(root.handlers[0], logging.StreamHandler)
        assert not isinstance(root.handlers[0], logging.FileHandler)

    def test_setup_logging_falls_back_when_log_path_invalid(self, tmp_path):
        blocker = tmp_path / "blocker"
        blocker.write_text("not a directory", encoding="utf-8")
        logging_config.setup_logging(logging.INFO, str(blocker / "app.log"))
        root = logging.getLogger()
        assert len(root.handlers) == 1
        assert not isinstance(root.handlers[0], logging.FileHandler)


class TestBrowser:
    def test_opens_https_url(self, monkeypatch):
        opened = []
        monkeypatch.setattr(browser.webbrowser, "open", lambda url: opened.append(url) or True)
        assert browser.open_url("https://example.com/file")
        assert opened == ["https://example.com/file"]

    def test_rejects_non_https_and_non_string(self, monkeypatch):
        called = []
        monkeypatch.setattr(browser.webbrowser, "open", lambda url: called.append(url) or True)
        assert not browser.open_url("http://example.com")
        assert not browser.open_url("file:///tmp/x")
        assert not browser.open_url(None)
        assert called == []

    def test_returns_false_when_browser_cannot_open(self, monkeypatch):
        monkeypatch.setattr(browser.webbrowser, "open", lambda url: False)
        assert not browser.open_url("https://example.com")

    def test_returns_false_when_browser_raises(self, monkeypatch):
        def broken(url):
            raise OSError("no browser")

        monkeypatch.setattr(browser.webbrowser, "open", broken)
        assert not browser.open_url("https://example.com")


class TestIconPaths:
    def test_package_icon_exists(self):
        path = icon.package_icon_path()
        assert path.exists()
        assert path.name == "icon.png"

    def test_process_icon_exists(self):
        path = icon.process_icon_path()
        assert path.exists()
        assert path.name == "unlock.png"

    def test_frozen_icon_path(self, tmp_path, monkeypatch):
        monkeypatch.setattr(icon.sys, "frozen", True, raising=False)
        monkeypatch.setattr(icon.sys, "_MEIPASS", str(tmp_path), raising=False)
        assert icon.package_icon_path() == tmp_path / "docx_unlocker" / "icon.png"
        assert icon.process_icon_path() == tmp_path / "docx_unlocker" / "unlock.png"

    def test_frozen_icon_path_without_meipass(self, tmp_path, monkeypatch):
        monkeypatch.setattr(icon.sys, "frozen", True, raising=False)
        monkeypatch.delattr(icon.sys, "_MEIPASS", raising=False)
        monkeypatch.setattr(icon.sys, "executable", str(tmp_path / "app"))
        assert icon.package_icon_path() == tmp_path / "docx_unlocker" / "icon.png"
        assert icon.process_icon_path() == tmp_path / "docx_unlocker" / "unlock.png"


class TestDefaultOutputDirectory:
    def test_uses_desktop_when_it_exists(self, tmp_path):
        from docx_unlocker.config import AppConfig

        desktop = tmp_path / "Desktop"
        desktop.mkdir()
        cfg = AppConfig()
        assert cfg.default_output_directory(str(tmp_path)) == str(
            desktop / "processed_docx"
        )

    def test_falls_back_to_home_without_desktop(self, tmp_path):
        from docx_unlocker.config import AppConfig

        cfg = AppConfig()
        assert cfg.default_output_directory(str(tmp_path)) == str(
            tmp_path / "processed_docx"
        )

    def test_default_home_call(self):
        from docx_unlocker.config import AppConfig

        assert AppConfig().default_output_directory().endswith("processed_docx")
