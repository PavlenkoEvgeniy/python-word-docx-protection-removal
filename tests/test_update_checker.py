import json

import pytest

from docx_unlocker import update_checker

ASSETS = [
    {
        "name": "DocxUnlocker-9.0.0-linux-amd64.deb",
        "browser_download_url": "https://example.com/linux.deb",
    },
    {
        "name": "DocxUnlocker-9.0.0-linux-x86_64.rpm",
        "browser_download_url": "https://example.com/linux.rpm",
    },
    {
        "name": "DocxUnlocker-9.0.0-linux-x86_64.AppImage",
        "browser_download_url": "https://example.com/linux.appimage",
    },
    {
        "name": "DocxUnlocker-9.0.0-windows-setup.exe",
        "browser_download_url": "https://example.com/windows-setup.exe",
    },
    {
        "name": "DocxUnlocker-9.0.0-macos.dmg",
        "browser_download_url": "https://example.com/macos.dmg",
    },
]


def _payload(tag="v9.0.0", html_url="https://github.com/release", assets=ASSETS):
    return {"tag_name": tag, "html_url": html_url, "assets": assets}


class TestVersionComparison:
    def test_parses_prefixed_versions(self):
        assert update_checker.parse_version("v1.4.0") == (1, 4, 0)
        assert update_checker.parse_version("release-2.0") == (2, 0)

    def test_unparsable_versions(self):
        assert update_checker.parse_version("") is None
        assert update_checker.parse_version("latest") is None
        assert update_checker.parse_version(None) is None

    def test_detects_newer_versions(self):
        assert update_checker.is_newer("1.4.0", "1.3.0")
        assert update_checker.is_newer("v1.10.0", "1.9.9")
        assert update_checker.is_newer("1.4", "1.3.9")
        assert not update_checker.is_newer("1.4.0", "1.4")
        assert update_checker.is_newer("1.4.1", "1.4")

    def test_equal_and_older_are_not_newer(self):
        assert not update_checker.is_newer("1.3.0", "1.3.0")
        assert not update_checker.is_newer("1.4", "1.4.0")
        assert not update_checker.is_newer("1.2.9", "1.3.0")
        assert not update_checker.is_newer("latest", "1.3.0")
        assert not update_checker.is_newer("1.3.0", "latest")


class TestDownloadSelection:
    def test_platform_keys(self):
        assert update_checker.platform_asset_key("win32") == "windows"
        assert update_checker.platform_asset_key("darwin") == "macos"
        assert update_checker.platform_asset_key("linux") == "linux"
        assert update_checker.platform_asset_key() in {"windows", "macos", "linux"}

    def test_picks_each_platform_installer(self):
        assert (
            update_checker.pick_download_url(ASSETS, "win32")
            == "https://example.com/windows-setup.exe"
        )
        assert (
            update_checker.pick_download_url(ASSETS, "darwin")
            == "https://example.com/macos.dmg"
        )
        assert (
            update_checker.pick_download_url(ASSETS, "linux", package_kind="deb")
            == "https://example.com/linux.deb"
        )
        assert (
            update_checker.pick_download_url(ASSETS, "linux", package_kind="rpm")
            == "https://example.com/linux.rpm"
        )

    def test_linux_default_package_kind_uses_running_distro(self, monkeypatch):
        monkeypatch.setattr(update_checker, "linux_package_kind", lambda: "rpm")
        assert (
            update_checker.pick_download_url(ASSETS, "linux")
            == "https://example.com/linux.rpm"
        )

    def test_falls_back_to_other_linux_package_type_and_appimage(self):
        only_rpm = [ASSETS[1]]
        assert (
            update_checker.pick_download_url(only_rpm, "linux", package_kind="deb")
            == "https://example.com/linux.rpm"
        )
        only_appimage = [ASSETS[2]]
        assert (
            update_checker.pick_download_url(
                only_appimage, "linux", package_kind="deb"
            )
            == "https://example.com/linux.appimage"
        )
        unknown_linux = [
            {
                "name": "DocxUnlocker-linux.zip",
                "browser_download_url": "https://example.com/linux.zip",
            }
        ]
        assert (
            update_checker.pick_download_url(
                unknown_linux, "linux", package_kind="deb"
            )
            == "https://example.com/linux.zip"
        )

    def test_falls_back_to_first_matching_asset_for_other_names(self):
        windows_portable = [
            {
                "name": "DocxUnlocker-linux.deb",
                "browser_download_url": "https://example.com/linux.deb",
            }
        ]
        # No windows asset at all -> release page
        assert (
            update_checker.pick_download_url(windows_portable, "win32")
            == update_checker.RELEASES_PAGE
        )
        # Windows asset without "setup" or .msi -> first match
        windows_zip = [
            {
                "name": "DocxUnlocker-windows.zip",
                "browser_download_url": "https://example.com/windows.zip",
            }
        ]
        assert (
            update_checker.pick_download_url(windows_zip, "win32")
            == "https://example.com/windows.zip"
        )
        # macOS asset that is neither dmg nor pkg -> first match
        macos_zip = [
            {
                "name": "DocxUnlocker-macos.zip",
                "browser_download_url": "https://example.com/macos.zip",
            }
        ]
        assert (
            update_checker.pick_download_url(macos_zip, "darwin")
            == "https://example.com/macos.zip"
        )

    def test_falls_back_to_the_release_page(self):
        assert (
            update_checker.pick_download_url([], "linux", package_kind="deb")
            == update_checker.RELEASES_PAGE
        )
        assert (
            update_checker.pick_download_url(None, "linux", package_kind="deb")
            == update_checker.RELEASES_PAGE
        )
        insecure = [
            {
                "name": "DocxUnlocker-linux.deb",
                "browser_download_url": "http://insecure/linux.deb",
            },
            "not a dict",
            {"name": "DocxUnlocker-linux.deb"},
        ]
        assert (
            update_checker.pick_download_url(insecure, "linux", package_kind="deb")
            == update_checker.RELEASES_PAGE
        )


class TestWindowsInstallerSelection:
    """Windows 7/8 get the legacy installer; Windows 10/11 get the modern one."""

    ASSETS = [
        {
            "name": "DocxUnlocker-9.0.0-windows-setup.exe",
            "browser_download_url": "https://example.com/windows-setup.exe",
        },
        {
            "name": "DocxUnlocker-9.0.0-windows7-setup.exe",
            "browser_download_url": "https://example.com/windows7-setup.exe",
        },
    ]

    def test_legacy_windows_versions_pick_windows7_installer(self):
        for version in ((6, 1), (6, 2), (6, 3)):
            assert (
                update_checker.pick_download_url(
                    self.ASSETS, "win32", windows_version=version
                )
                == "https://example.com/windows7-setup.exe"
            )

    def test_modern_windows_versions_pick_windows_installer(self):
        assert (
            update_checker.pick_download_url(
                self.ASSETS, "win32", windows_version=(10, 0)
            )
            == "https://example.com/windows-setup.exe"
        )

    def test_missing_legacy_asset_falls_back_to_release_page(self):
        modern_only = [self.ASSETS[0]]

        assert (
            update_checker.pick_download_url(
                modern_only, "win32", windows_version=(6, 1)
            )
            == update_checker.RELEASES_PAGE
        )

    def test_missing_modern_asset_falls_back_to_release_page(self):
        legacy_only = [self.ASSETS[1]]

        assert (
            update_checker.pick_download_url(
                legacy_only, "win32", windows_version=(10, 0)
            )
            == update_checker.RELEASES_PAGE
        )

    def test_legacy_non_setup_asset_falls_back_to_release_page(self):
        assets = [
            {
                "name": "DocxUnlocker-9.0.0-windows7.zip",
                "browser_download_url": "https://example.com/windows7.zip",
            }
        ]

        assert (
            update_checker.pick_download_url(
                assets, "win32", windows_version=(6, 1)
            )
            == update_checker.RELEASES_PAGE
        )

    def test_parse_latest_release_accepts_windows_version(self):
        info = update_checker.parse_latest_release(
            _payload(assets=self.ASSETS),
            platform="win32",
            current_version="1.4.0",
            windows_version=(6, 1),
        )

        assert info is not None
        assert info.download_url == "https://example.com/windows7-setup.exe"


class TestWindowsVersionDetection:
    """Windows generation detection used for installer selection."""

    def test_outside_windows(self, monkeypatch):
        monkeypatch.setattr(update_checker.sys, "platform", "linux")

        assert update_checker.windows_platform_version() is None
        assert update_checker.is_legacy_windows() is False

    def test_missing_getwindowsversion(self, monkeypatch):
        monkeypatch.setattr(update_checker.sys, "platform", "win32")
        monkeypatch.delattr(
            update_checker.sys, "getwindowsversion", raising=False
        )

        assert update_checker.windows_platform_version() is None

    def test_detects_version_on_windows(self, monkeypatch):
        class VersionInfo:
            major = 6
            minor = 3

        monkeypatch.setattr(update_checker.sys, "platform", "win32")
        monkeypatch.setattr(
            update_checker.sys,
            "getwindowsversion",
            lambda: VersionInfo(),
            raising=False,
        )

        assert update_checker.windows_platform_version() == (6, 3)
        assert update_checker.is_legacy_windows() is True

    def test_explicit_version_comparison(self):
        assert update_checker.is_legacy_windows((6, 1)) is True
        assert update_checker.is_legacy_windows((10, 0)) is False


class TestLinuxPackageKind:
    @staticmethod
    def _os_release(tmp_path, content):
        path = tmp_path / "os-release"
        path.write_text(content, encoding="utf-8")
        return str(path)

    def test_debian_family(self, tmp_path):
        path = self._os_release(tmp_path, "ID=ubuntu\nID_LIKE=debian\n")
        assert (
            update_checker.linux_package_kind(os_release=path, which=lambda _: None)
            == "deb"
        )

    def test_rpm_family(self, tmp_path):
        path = self._os_release(tmp_path, "ID=fedora\n")
        assert (
            update_checker.linux_package_kind(os_release=path, which=lambda _: None)
            == "rpm"
        )

    def test_id_like_is_honoured(self, tmp_path):
        path = self._os_release(tmp_path, 'ID=custom\nID_LIKE="rhel centos"\n')
        assert (
            update_checker.linux_package_kind(os_release=path, which=lambda _: None)
            == "rpm"
        )

    def test_ignores_unrelated_lines_and_missing_equals(self, tmp_path):
        path = self._os_release(tmp_path, "NAME=Test\nPRETTY_NAME='x'\nBROKEN\nID=debian\n")
        assert (
            update_checker.linux_package_kind(os_release=path, which=lambda _: None)
            == "deb"
        )

    def test_missing_os_release_falls_back_to_tools(self, tmp_path):
        missing = str(tmp_path / "no-such-file")
        assert (
            update_checker.linux_package_kind(
                os_release=missing,
                which=lambda name: "/usr/bin/rpm" if name == "rpm" else None,
            )
            == "rpm"
        )

    def test_falls_back_to_available_tools(self, tmp_path):
        path = self._os_release(tmp_path, "")
        assert (
            update_checker.linux_package_kind(
                os_release=path,
                which=lambda name: "/usr/bin/rpm" if name == "rpm" else None,
            )
            == "rpm"
        )
        assert (
            update_checker.linux_package_kind(
                os_release=path,
                which=lambda name: "/usr/bin/dpkg" if name == "dpkg" else None,
            )
            == "deb"
        )

    def test_defaults_to_deb(self, tmp_path):
        path = self._os_release(tmp_path, "")
        assert (
            update_checker.linux_package_kind(os_release=path, which=lambda _: None)
            == "deb"
        )


class TestReleaseParsing:
    def test_newer_release_returns_download_info(self):
        info = update_checker.parse_latest_release(
            _payload(),
            platform="linux",
            current_version="1.4.0",
            package_kind="deb",
        )
        assert info is not None
        assert info.version == "9.0.0"
        assert info.download_url == "https://example.com/linux.deb"
        assert info.release_url == "https://github.com/release"

    def test_same_or_older_release_is_ignored(self):
        assert (
            update_checker.parse_latest_release(
                _payload(tag="v1.4.0"), platform="linux", current_version="1.4.0"
            )
            is None
        )
        assert (
            update_checker.parse_latest_release(
                _payload(tag="v1.3.0"), platform="linux", current_version="1.4.0"
            )
            is None
        )

    def test_invalid_current_version_is_ignored(self):
        assert (
            update_checker.parse_latest_release(
                _payload(), platform="linux", current_version="latest"
            )
            is None
        )

    def test_malformed_payload_is_ignored(self):
        assert update_checker.parse_latest_release(None) is None
        assert update_checker.parse_latest_release({"tag_name": 5}) is None
        assert update_checker.parse_latest_release({"tag_name": "latest"}) is None
        assert update_checker.parse_latest_release({}) is None

    def test_missing_assets_fall_back_to_the_release_page(self):
        info = update_checker.parse_latest_release(
            _payload(assets=[]), platform="macos", current_version="1.4.0"
        )
        assert info is not None
        assert info.download_url == "https://github.com/release"

    def test_non_https_or_non_string_release_url_falls_back(self):
        info = update_checker.parse_latest_release(
            _payload(html_url="http://insecure"),
            platform="linux",
            current_version="1.4.0",
        )
        assert info is not None
        assert info.release_url == update_checker.RELEASES_PAGE
        info = update_checker.parse_latest_release(
            _payload(html_url=5), platform="linux", current_version="1.4.0"
        )
        assert info is not None
        assert info.release_url == update_checker.RELEASES_PAGE


class FakeResponse:
    def __init__(self, body: bytes):
        self._body = body

    def read(self, limit):
        return self._body[:limit]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestNetworkBoundary:
    def test_check_for_update_uses_the_fetched_payload(self, monkeypatch):
        monkeypatch.setattr(
            update_checker, "fetch_latest_release", lambda timeout=None: _payload()
        )
        info = update_checker.check_for_update(platform="linux")
        assert info is not None
        assert info.version == "9.0.0"

    def test_check_for_update_default_arguments(self, monkeypatch):
        calls = []

        def fake_fetch(timeout=None):
            calls.append(timeout)
            return _payload()

        monkeypatch.setattr(update_checker, "fetch_latest_release", fake_fetch)
        update_checker.check_for_update()
        assert calls == [update_checker.REQUEST_TIMEOUT_SECONDS]

    def test_network_errors_propagate(self, monkeypatch):
        def offline(timeout=None):
            raise OSError("offline")

        monkeypatch.setattr(update_checker, "fetch_latest_release", offline)
        with pytest.raises(OSError):
            update_checker.check_for_update()

    def test_fetch_latest_release_builds_request_and_parses_json(self, monkeypatch):
        requests = []
        response = FakeResponse(json.dumps(_payload()).encode("utf-8"))

        def fake_urlopen(request, timeout=None):
            requests.append((request, timeout))
            return response

        monkeypatch.setattr(update_checker.urllib.request, "urlopen", fake_urlopen)
        payload = update_checker.fetch_latest_release(timeout=3.5)
        assert payload["tag_name"] == "v9.0.0"
        request, timeout = requests[0]
        assert timeout == 3.5
        assert request.full_url == update_checker.LATEST_RELEASE_API
        assert request.get_header("Accept") == "application/vnd.github+json"
        assert request.get_header("User-agent").startswith("DocxUnlocker/")

    def test_fetch_latest_release_rejects_non_object_payload(self, monkeypatch):
        response = FakeResponse(b"[1, 2, 3]")
        monkeypatch.setattr(
            update_checker.urllib.request, "urlopen", lambda request, timeout=None: response
        )
        with pytest.raises(ValueError, match="not an object"):
            update_checker.fetch_latest_release()
