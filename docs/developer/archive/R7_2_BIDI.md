# Desktop Unicode rendering

## R7.1 reproduction

The Windows R7.1 executable uses CPython 3.14.11 with Tcl/Tk 9.0.5. Original string values, search offsets and clipboard data passed. Rendering the same fixture in an entry, a table cell and a multiline preview exposed incorrect run ordering and punctuation. Right-aligning a text widget changes its placement. Unicode paragraph direction, shaping, and visual order require the layout engine to process the logical text. [Unicode Standard Annex #9](https://unicode.org/reports/tr9/)

## Options tested

| Option | Result |
| --- | --- |
| Tcl/Tk 9.1 | Official, digest-verified 9.1.0 Tcl and Tk source releases were inspected. The Windows upstream Wish snapshot reported Tk 9.1.0 and Tcl 9.1b1. Its live entry, table and preview sample preserved the logical values but still laid out the initial Arabic paragraph with Latin runs and punctuation in the wrong places. The stable Tk source has later upstream fixes for Windows wrapping and glyph clusters outside its release tag. CPython's official Windows build links its 9.0.5 runtime. This option therefore remains an experiment. [Release](https://www.tcl-lang.org/software/tcltk/9.1.html) · [Wrapping issue](https://core.tcl-lang.org/tk/tktview/d08538) · [Glyph cluster issue](https://core.tcl-lang.org/tk/tktview/d41b4d) |
| Windows RichEdit | A genuine system RichEdit child window rendered connected Arabic and selected the original match using UTF-16 ranges. After applying RTL paragraph flags and the Unicode BiDi option, the tested Windows control still displayed isolate markers and emoji as boxes and placed some punctuation incorrectly. It also only covers Windows. [RichEdit options](https://learn.microsoft.com/en-us/windows/win32/api/richedit/ns-richedit-bidioptions) |
| Qt Widgets | Qt 6.12.1 rendered the synthetic mixed corpus and retained native cursor geometry, accessible controls and selectable, read-only preview text. Qt Widgets is the selected Unicode frontend. The existing Tk frontend remains available via `--tk` or by installing FileLocator without the optional `qt` extra. [Qt text layout](https://doc.qt.io/qt-6/qtextlayout.html) |

## Implementation

- Qt supplies the Unicode text engine for editable fields, result cells, headings, warnings, settings, help and preview. The preview uses plain text and extra selection formatting, so applying a highlight does not split or rewrite the underlying text runs.
- The preview stores the logical source separately from Qt's displayed paragraph separators. Cursor positions use UTF-16 and map back to Python character boundaries for selection and clipboard. CRLF uses one layout position, and supplementary characters use two UTF-16 code units. Search and JSON export continue to use original code-point offsets. Directional controls and combining marks stay in the source and logical output.
- Both frontends use the existing search worker, filter/sort logic, source navigation policy, location formatter and export field policy. The document parsers, resource controls, OCR, SQLite cache, export writers and CLI are shared.
- The Qt shell retains the sage navigation, green primary button, desktop split panes and original icon strokes and illustrations. Widget font metrics, combo boxes, scrollbars and keyboard focus drawing use Qt Widgets. See [Qt distribution and license notices](../../QT_DISTRIBUTION.md).

## Verification entry points

`python -m pytest -q` includes original-offset, export and source-integrity checks for the synthetic Unicode corpus. With the `qt` extra installed, `python tests/qt_desktop_smoke.py --capture dist/unicode-review` exercises native search, result navigation, direction changes, clipboard, export, cache and cancellation. Its layout checks compare actual text cursor x positions for Arabic words and an embedded Latin run, check wrapping, and preserve source offsets. The packaged smoke records its Qt backend and verifies that the frozen engine lays out the Arabic text bidirectionally.
