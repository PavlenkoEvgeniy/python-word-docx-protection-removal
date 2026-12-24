# ADR 0001: Remove protection tags with the standard library and a raw XML pattern

## Status

Accepted — 2026-12-24

## Context

A `.docx` file is a ZIP archive. Restrict-editing protection is an optional
`<w:documentProtection>` element in `word/settings.xml`, and the allowed editing
zones are marked by `<w:permStart>`/`<w:permEnd>` elements in `word/document.xml`. The manual workflow — unzip,
delete the tag, rezip — suggests rewriting only the XML part that actually contains
the element. The available alternatives were:

1. `python-docx`: load the document, clear the protection flags, save the whole
   document.
2. `xml.etree.ElementTree`: parse the settings XML, remove the element, serialize it
   back.
3. `zipfile` + a byte pattern that removes the element from the raw XML text.

## Decision

Use option 3: `zipfile` copies every archive entry, replacing only the XML parts where
a selected element matched. Entries without changes keep their original `ZipInfo`
(name, order, timestamp, compression method) and are copied byte-for-byte. The pattern
accepts an optional namespace prefix (with a matching closing prefix), attributes with
quoted values, self-closing and paired forms, and arbitrary content inside paired
elements. Every `.xml` part is scanned, not just `word/settings.xml`. Output is written
to a temporary file in the destination folder and moved into place with `os.replace`.
Password-to-open documents are OLE compound containers, not ZIP archives; they are
detected by their magic signature and reported as a per-file error.

## Consequences

- No runtime dependencies; works on Python 3.9+ with the standard library only.
- The rest of the document is preserved exactly as the producer wrote it — no prefix
  rewrites, no lost extensions, no re-serialization differences.
- The pattern operates on bytes and assumes UTF-8 XML parts (the WordprocessingML
  requirement). Non-UTF-8 exotic archives are not supported.
- A paired element without a closing tag is not removed (the file is invalid XML
  anyway); malformed archives surface as a per-file error, not a crash.
- `documentProtection` is removed by default; `permStart`/`permEnd` are removed
  only when the optional checkbox is ticked; `writeProtection` is always left in
  place.
- Original files are never touched: results are separate `_unprotected.docx` copies
  in the output folder (default `processed_docx` on the Desktop), which makes re-runs
  idempotent and safe.
