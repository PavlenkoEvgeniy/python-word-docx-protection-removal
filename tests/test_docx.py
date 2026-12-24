import os
import zipfile
from pathlib import Path

import pytest

from docx_unlocker import docx
from docx_unlocker.docx import (
    FileResult,
    ProtectionTags,
    DocxError,
    output_path_for,
    remove_tags,
    unprotect_file,
)

SETTINGS_XML = (
    b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    b'<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    b'<w:zoom w:percent="100"/>'
    b'<w:documentProtection w:edit="readOnly" w:enforcement="1" '
    b'w:cryptProviderType="rsaAES" w:cryptAlgorithmClass="hash" '
    b'w:cryptAlgorithmType="typeAny" w:cryptAlgorithmSid="14" '
    b'w:cryptSpinCount="100000" w:hash="abc=" w:salt="def=="/>'
    b'<w:defaultTabStop w:val="720"/>'
    b"</w:settings>"
)


def make_docx(path: Path, entries: dict, comment: bytes = b"") -> Path:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
        archive.comment = comment
    return path


def read_entries(path: Path):
    with zipfile.ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


class TestProtectionTags:
    def test_defaults_select_document_protection(self):
        tags = ProtectionTags()
        assert tags.selected_names() == (docx.DOCUMENT_PROTECTION,)
        assert tags.any_selected

    def test_permission_ranges_select_both_markers(self):
        tags = ProtectionTags(False, True)
        assert tags.selected_names() == (docx.PERMISSION_START, docx.PERMISSION_END)
        assert tags.any_selected

    def test_all_selected_names(self):
        tags = ProtectionTags(True, True)
        assert tags.selected_names() == (
            docx.DOCUMENT_PROTECTION,
            docx.PERMISSION_START,
            docx.PERMISSION_END,
        )

    def test_nothing_selected(self):
        tags = ProtectionTags(False)
        assert tags.selected_names() == ()
        assert not tags.any_selected

    def test_tag_names_tuple(self):
        assert docx.TAG_NAMES == (
            docx.DOCUMENT_PROTECTION,
            docx.PERMISSION_START,
            docx.PERMISSION_END,
        )


class TestRemoveTags:
    def test_removes_self_closing_tag_with_attributes(self):
        cleaned, counts = remove_tags(SETTINGS_XML, [docx.DOCUMENT_PROTECTION])
        assert counts == {docx.DOCUMENT_PROTECTION: 1}
        assert b"documentProtection" not in cleaned
        assert b'<w:zoom w:percent="100"/>' in cleaned
        assert b'<w:defaultTabStop w:val="720"/>' in cleaned

    def test_removes_paired_element_with_children(self):
        data = (
            b"<w:settings><w:documentProtection w:edit='forms'>"
            b'<w:child a="1"/>'
            b"</w:documentProtection><w:zoom/></w:settings>"
        )
        cleaned, counts = remove_tags(data, [docx.DOCUMENT_PROTECTION])
        assert counts == {docx.DOCUMENT_PROTECTION: 1}
        assert cleaned == b"<w:settings><w:zoom/></w:settings>"

    def test_removes_empty_paired_element(self):
        data = b"<root><w:documentProtection></w:documentProtection><x/></root>"
        cleaned, counts = remove_tags(data, [docx.DOCUMENT_PROTECTION])
        assert counts == {docx.DOCUMENT_PROTECTION: 1}
        assert cleaned == b"<root><x/></root>"

    def test_removes_unprefixed_tag(self):
        data = b'<settings><documentProtection w:enforcement="1"/><x/></settings>'
        cleaned, counts = remove_tags(data, [docx.DOCUMENT_PROTECTION])
        assert counts == {docx.DOCUMENT_PROTECTION: 1}
        assert cleaned == b"<settings><x/></settings>"

    def test_handles_quoted_attributes_containing_angle_and_slash(self):
        data = b'<root><documentProtection name="a>b/c" other=\'x/>y\'/><tail/></root>'
        cleaned, counts = remove_tags(data, [docx.DOCUMENT_PROTECTION])
        assert counts == {docx.DOCUMENT_PROTECTION: 1}
        assert cleaned == b"<root><tail/></root>"

    def test_handles_space_before_self_closing_and_multiple_tags(self):
        data = (
            b"<root><documentProtection />"
            b"<w:documentProtection w:enforcement='0'></w:documentProtection>"
            b"<documentProtectionFoo/></root>"
        )
        cleaned, counts = remove_tags(data, [docx.DOCUMENT_PROTECTION])
        assert counts == {docx.DOCUMENT_PROTECTION: 2}
        assert cleaned == b"<root><documentProtectionFoo/></root>"

    def test_leaves_other_protection_elements_untouched(self):
        data = (
            b"<w:settings><w:documentProtection w:enforcement='1'/>"
            b"<w:writeProtection w:recommended='1'/></w:settings>"
        )
        cleaned, counts = remove_tags(data, docx.TAG_NAMES)
        assert counts == {docx.DOCUMENT_PROTECTION: 1}
        assert cleaned == b"<w:settings><w:writeProtection w:recommended='1'/></w:settings>"

    def test_does_not_touch_perm_start_and_perm_end_by_default(self):
        data = (
            b"<w:document><w:permStart w:id='1' w:edGrp='everyone'/>"
            b"<w:body/><w:permEnd w:id='1'/></w:document>"
        )
        cleaned, counts = remove_tags(data, [docx.DOCUMENT_PROTECTION])
        assert counts == {}
        assert cleaned == data

    def test_removes_perm_start_and_perm_end_and_counts_each(self):
        data = (
            b"<w:document><w:permStart w:id='1' w:edGrp='everyone'/>"
            b"<w:body/>"
            b"<w:permStart w:id='2' w:colFirst='1' w:colLast='1'/>"
            b"<w:permEnd w:id='1'/><w:permEnd w:id='2'/></w:document>"
        )
        cleaned, counts = remove_tags(
            data, [docx.PERMISSION_START, docx.PERMISSION_END]
        )
        assert counts == {docx.PERMISSION_START: 2, docx.PERMISSION_END: 2}
        assert cleaned == b"<w:document><w:body/></w:document>"

    def test_perm_markers_do_not_match_longer_names(self):
        data = (
            b"<w:document><w:permStartFoo/><w:permEndFoo/>"
            b"<w:permStart w:id='1'/><w:permEnd w:id='1'/></w:document>"
        )
        cleaned, counts = remove_tags(data, [docx.PERMISSION_START, docx.PERMISSION_END])
        assert counts == {docx.PERMISSION_START: 1, docx.PERMISSION_END: 1}
        assert cleaned == b"<w:document><w:permStartFoo/><w:permEndFoo/></w:document>"

    def test_no_matches_returns_unchanged_data_and_empty_counts(self):
        data = b"<w:settings><w:zoom/></w:settings>"
        cleaned, counts = remove_tags(data, [docx.DOCUMENT_PROTECTION])
        assert cleaned == data
        assert counts == {}

    def test_empty_selection_returns_unchanged_data(self):
        cleaned, counts = remove_tags(SETTINGS_XML, [])
        assert cleaned == SETTINGS_XML
        assert counts == {}


class TestOutputPath:
    def test_output_path_appends_suffix(self, tmp_path):
        source = tmp_path / "document.docx"
        assert output_path_for(source) == tmp_path / "document_unprotected.docx"


class TestUnprotectFile:
    def test_removes_document_protection_and_preserves_other_parts(self, tmp_path):
        source = make_docx(
            tmp_path / "document.docx",
            {
                "[Content_Types].xml": b"<Types/>",
                "word/document.xml": b"<w:document><w:body/></w:document>",
                "word/settings.xml": SETTINGS_XML,
                "word/styles.xml": b"<w:styles/>",
                "word/media/image1.png": b"\x89PNG\r\n\x1a\nbinary",
                "word/theme/theme1.bin": b"BIN\x00DATA",
            },
            comment=b"archive comment",
        )
        original_bytes = source.read_bytes()

        result = unprotect_file(source, ProtectionTags())

        assert result.ok
        assert result.changed
        assert result.total_removed == 1
        assert result.removed == {docx.DOCUMENT_PROTECTION: 1}
        assert result.modified_entries == ("word/settings.xml",)
        assert result.output == tmp_path / "document_unprotected.docx"
        assert source.read_bytes() == original_bytes

        entries = read_entries(result.output)
        assert b"documentProtection" not in entries["word/settings.xml"]
        assert b"<w:document>" in entries["word/document.xml"]
        assert entries["[Content_Types].xml"] == b"<Types/>"
        assert entries["word/styles.xml"] == b"<w:styles/>"
        assert entries["word/media/image1.png"] == b"\x89PNG\r\n\x1a\nbinary"
        assert entries["word/theme/theme1.bin"] == b"BIN\x00DATA"
        with zipfile.ZipFile(result.output) as archive:
            assert archive.comment == b"archive comment"
            assert archive.namelist()[0] == "[Content_Types].xml"
            info = archive.getinfo("word/settings.xml")
            assert info.compress_type == zipfile.ZIP_DEFLATED

    def test_removes_occurrences_across_xml_parts_case_insensitively(self, tmp_path):
        source = make_docx(
            tmp_path / "document.docx",
            {
                "word/settings.xml": SETTINGS_XML,
                "WORD/SETTINGS2.XML": b"<w:settings><w:documentProtection/></w:settings>",
                "word/document.xml": b"<w:document/>",
            },
        )

        result = unprotect_file(source, ProtectionTags())

        assert result.removed == {docx.DOCUMENT_PROTECTION: 2}
        assert result.total_removed == 2
        assert result.modified_entries == (
            "word/settings.xml",
            "WORD/SETTINGS2.XML",
        )
        entries = read_entries(result.output)
        assert b"documentProtection" not in entries["word/settings.xml"]
        assert b"documentProtection" not in entries["WORD/SETTINGS2.XML"]

    def test_removes_permission_ranges_from_document_part(self, tmp_path):
        source = make_docx(
            tmp_path / "document.docx",
            {
                "word/settings.xml": SETTINGS_XML,
                "word/document.xml": (
                    b"<w:document><w:body>"
                    b"<w:permStart w:id='1' w:edGrp='everyone'/>"
                    b"<w:permStart w:id='2' w:edGrp='everyone'/>"
                    b"<w:permEnd w:id='1'/><w:permEnd w:id='2'/>"
                    b"</w:body></w:document>"
                ),
            },
        )
        result = unprotect_file(source, ProtectionTags(True, True))
        assert result.removed == {
            docx.DOCUMENT_PROTECTION: 1,
            docx.PERMISSION_START: 2,
            docx.PERMISSION_END: 2,
        }
        assert result.total_removed == 5
        assert result.modified_entries == ("word/settings.xml", "word/document.xml")
        entries = read_entries(result.output)
        assert b"documentProtection" not in entries["word/settings.xml"]
        assert b"permStart" not in entries["word/document.xml"]
        assert b"permEnd" not in entries["word/document.xml"]

    def test_permission_ranges_only_leaves_document_protection(self, tmp_path):
        source = make_docx(
            tmp_path / "document.docx",
            {
                "word/settings.xml": SETTINGS_XML,
                "word/document.xml": (
                    b"<w:document><w:permStart w:id='1'/><w:permEnd w:id='1'/></w:document>"
                ),
            },
        )
        result = unprotect_file(source, ProtectionTags(False, True))
        assert result.removed == {docx.PERMISSION_START: 1, docx.PERMISSION_END: 1}
        assert result.modified_entries == ("word/document.xml",)
        entries = read_entries(result.output)
        assert b"documentProtection" in entries["word/settings.xml"]
        assert b"permStart" not in entries["word/document.xml"]

    def test_removes_tag_even_when_enforcement_is_off(self, tmp_path):
        source = make_docx(
            tmp_path / "document.docx",
            {
                "word/settings.xml": (
                    b'<w:settings><w:documentProtection w:edit="readOnly" '
                    b'w:enforcement="0"/></w:settings>'
                ),
            },
        )
        result = unprotect_file(source, ProtectionTags())
        assert result.changed
        assert b"documentProtection" not in read_entries(result.output)["word/settings.xml"]

    def test_selected_tags_not_found_write_nothing(self, tmp_path):
        source = make_docx(
            tmp_path / "document.docx",
            {"word/settings.xml": SETTINGS_XML},
        )
        result = unprotect_file(source, ProtectionTags(False, True))
        assert result.ok
        assert not result.changed
        assert result.output is None
        assert not (tmp_path / "document_unprotected.docx").exists()

    def test_no_protection_writes_nothing(self, tmp_path):
        source = make_docx(
            tmp_path / "clean.docx",
            {"word/settings.xml": b"<w:settings><w:zoom/></w:settings>"},
        )
        result = unprotect_file(source, ProtectionTags(True))
        assert result.ok
        assert not result.changed
        assert result.output is None
        assert result.removed == {}
        assert result.modified_entries == ()
        assert not (tmp_path / "clean_unprotected.docx").exists()

    def test_no_protection_does_not_overwrite_existing_output(self, tmp_path):
        source = make_docx(
            tmp_path / "clean.docx",
            {"word/settings.xml": b"<w:settings/>"},
        )
        existing = tmp_path / "clean_unprotected.docx"
        existing.write_bytes(b"keep me")
        result = unprotect_file(source, ProtectionTags())
        assert not result.changed
        assert existing.read_bytes() == b"keep me"

    def test_existing_output_is_overwritten(self, tmp_path):
        source = make_docx(
            tmp_path / "document.docx",
            {"word/settings.xml": SETTINGS_XML},
        )
        destination = tmp_path / "document_unprotected.docx"
        destination.write_bytes(b"old")
        result = unprotect_file(source, ProtectionTags())
        assert result.output == destination
        assert destination.read_bytes() != b"old"
        assert b"documentProtection" not in read_entries(destination)["word/settings.xml"]
        assert sorted(p.name for p in tmp_path.iterdir()) == [
            "document.docx",
            "document_unprotected.docx",
        ]

    def test_custom_destination(self, tmp_path):
        source = make_docx(
            tmp_path / "document.docx",
            {"word/settings.xml": SETTINGS_XML},
        )
        destination = tmp_path / "out" / "custom.docx"
        destination.parent.mkdir()
        result = unprotect_file(source, ProtectionTags(), dest=destination)
        assert result.output == destination
        assert destination.exists()

    def test_value_error_when_no_tags_selected(self, tmp_path):
        source = tmp_path / "document.docx"
        with pytest.raises(ValueError, match="no protection tags selected"):
            unprotect_file(source, ProtectionTags(False))

    def test_invalid_zip_raises_docx_error(self, tmp_path):
        source = tmp_path / "broken.docx"
        source.write_bytes(b"not a zip archive")
        with pytest.raises(DocxError):
            unprotect_file(source, ProtectionTags())

    def test_missing_file_raises_docx_error(self, tmp_path):
        with pytest.raises(DocxError):
            unprotect_file(tmp_path / "missing.docx", ProtectionTags())

    def test_ole_container_raises_encrypted_error(self, tmp_path):
        source = tmp_path / "encrypted.docx"
        source.write_bytes(docx.OLE_SIGNATURE + b"\x00" * 64)
        with pytest.raises(DocxError, match="encrypted or legacy document"):
            unprotect_file(source, ProtectionTags())

    def test_encrypted_entry_raises_docx_error(self, tmp_path, monkeypatch):
        source = make_docx(
            tmp_path / "encrypted.docx",
            {"word/settings.xml": SETTINGS_XML},
        )
        original_read = zipfile.ZipFile.read

        def encrypted_read(self, name, pwd=None):
            raise RuntimeError("File is encrypted, password required")

        monkeypatch.setattr(zipfile.ZipFile, "read", encrypted_read)
        with pytest.raises(DocxError, match="encrypted"):
            unprotect_file(source, ProtectionTags())
        assert zipfile.ZipFile.read is encrypted_read
        monkeypatch.setattr(zipfile.ZipFile, "read", original_read)

    def test_error_without_message_uses_class_name(self, tmp_path, monkeypatch):
        source = make_docx(
            tmp_path / "document.docx",
            {"word/settings.xml": SETTINGS_XML},
        )

        def broken_read(self, name, pwd=None):
            raise RuntimeError()

        monkeypatch.setattr(zipfile.ZipFile, "read", broken_read)
        with pytest.raises(DocxError, match="RuntimeError"):
            unprotect_file(source, ProtectionTags())

    def test_write_failure_cleans_temp_file(self, tmp_path, monkeypatch):
        source = make_docx(
            tmp_path / "document.docx",
            {"word/settings.xml": SETTINGS_XML},
        )

        def fail_replace(src, dst):
            raise OSError("replace failed")

        monkeypatch.setattr(docx.os, "replace", fail_replace)
        with pytest.raises(OSError, match="replace failed"):
            unprotect_file(source, ProtectionTags())
        assert sorted(p.name for p in tmp_path.iterdir()) == ["document.docx"]

    def test_write_failure_ignores_unlink_failure(self, tmp_path, monkeypatch):
        source = make_docx(
            tmp_path / "document.docx",
            {"word/settings.xml": SETTINGS_XML},
        )

        def fail_replace(src, dst):
            raise OSError("replace failed")

        def fail_unlink(path):
            raise OSError("unlink failed")

        monkeypatch.setattr(docx.os, "replace", fail_replace)
        monkeypatch.setattr(docx.os, "unlink", fail_unlink)
        with pytest.raises(OSError, match="replace failed"):
            unprotect_file(source, ProtectionTags())

    def test_unwritable_destination_raises_os_error(self, tmp_path):
        source = make_docx(
            tmp_path / "document.docx",
            {"word/settings.xml": SETTINGS_XML},
        )
        destination = tmp_path / "missing-dir" / "out.docx"
        with pytest.raises(OSError):
            unprotect_file(source, ProtectionTags(), dest=destination)


class TestFileResult:
    def test_properties(self, tmp_path):
        source = tmp_path / "a.docx"
        assert FileResult(source=source).ok
        assert not FileResult(source=source).changed
        assert FileResult(source=source).total_removed == 0
        result = FileResult(source=source, removed={"documentProtection": 2})
        assert result.ok
        assert result.changed
        assert result.total_removed == 2
        error = FileResult(source=source, error="boom")
        assert not error.ok
        assert not error.changed

    def test_real_files_are_not_modified_by_read(self, tmp_path):
        source = make_docx(
            tmp_path / "document.docx",
            {"word/settings.xml": SETTINGS_XML},
        )
        before = os.stat(source).st_mtime_ns
        unprotect_file(source, ProtectionTags())
        assert os.stat(source).st_mtime_ns == before
