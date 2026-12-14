# R7.1 desktop architecture and visual comparison

## Decision

Keep the Tk frontend as the production candidate. Split the UI into `desktop_layout.py` for presentation and interaction wiring, `desktop_style.py` for design tokens and original artwork, and `desktop_copy.py` for the localized labels. `gui.py` retains the application controller, event queue, report selection, settings, and worker lifecycle. The engine, matching, parsers, OCR, cache, exports, and CLI retain their existing interfaces. The candidate introduces no runtime dependencies.

| Option | Evaluation |
| --- | --- |
| Tkinter with custom components | Reuses the existing keyboard interactions, optional native file drop, packaging, translations, and GUI tests. Uses canvas for card chrome and original artwork, with native ttk controls for inputs, focus, and navigation. The installed Windows Tk has limited mixed-direction text layout. |
| CustomTkinter | Its 6.0.0 wheel is 302,166 bytes and supports Python 3.7 or later. It retains Tk's text layout limitations and its documented Windows packager path requires bundled data in an onedir layout. A transition would also leave the native results and preview widgets in Tk. |
| PySide6 with Qt Widgets | Qt offers shaped text, native controls and a model/view table. `QTableView` would fit the results model. Embedding the existing interactions would require reworking Tk bindings, file drop, dialogs, and packager tests. The Qt Quick probe verifies the shared Python binding, and the Widgets frontend itself was evaluated on its API and packaging requirements. |
| PySide6 with Qt Quick | A real prototype passed keyboard focus, typing, activation and mirrored Arabic display. Its frozen Windows build launched successfully. PySide6 Essentials and shiboken6 total 83,190,464 wheel bytes for Windows x64. The installed dependencies occupied 223,905,479 bytes and the minimal frozen prototype occupied 181,396,962 bytes unpacked, versus 56,669,192 bytes for the full previous Tk bundle. Qt Widgets and Qt Quick would both require a fresh distribution security and license review. |

PySide6 Essentials 6.12.1 provides a Windows amd64 wheel and supports Python 3.10 through 3.15. Distributing Qt under LGPLv3 would require the corresponding license texts, notices, appropriate source availability and the recipient's ability to replace covered libraries, alongside review of any other component terms. The Qt runs were isolated evaluation probes. Qt and CustomTkinter are absent from the release-candidate dependencies and artifacts. See [Qt for Python licensing](https://doc.qt.io/qtforpython-6/licenses.html), [PySide6 Essentials package metadata](https://pypi.org/project/PySide6-Essentials/), and [CustomTkinter packaging guidance](https://customtkinter.tomschimansky.com/documentation/packaging/).

## Reference comparison

| Element | Running implementation and differences |
| --- | --- |
| Geometry | Compared using window-client coordinates. The reference sidebar is about 14% of the client and its results card occupies about 61% of the combined card widths. The Windows light capture has a sidebar near 13% and a results card near 62% after a sash correction. Both have aligned card tops and bottoms, the results filter in the card header, and a persistent status footer. |
| Composition | Retains the brand and settings header, pale sage sidebar, two-row search form, green action, split results and preview, centered illustrated recovery state and status/actions bar. Narrow windows stack the cards and make search modes and filters available in Advanced. |
| Shape and typography | FileLocator's own icon, quiet shadows, rounded panel chrome, and the system font provide the reference's hierarchy. Native Windows title-bar controls, square-edged ttk form controls, solid surfaces, visible scrollbars and different line wrapping are intentional differences. Custom nine-slice controls introduced repaint problems when the window was resized. |
| Controls | Uses the supported matching modes, actual extension groups and the existing filename pattern filter. The result filter, navigation, warnings, recovery, privacy, OCR and export controls invoke the corresponding application behavior. |
| Text direction | Arabic mirrors the layout and native text is preserved for the search, match offset, highlight, selection and clipboard. A Windows preview with Arabic, a Latin identifier, and parentheses exposes incorrect word and punctuation ordering in the bundled Tk runtime. Toolkit-level bidirectional rendering remains an acceptance gap. Tk documents cross-platform text shaping as a Tk 9.1 addition. [Tk 9.1 overview](https://www.tcl-lang.org/software/tcltk/9.1.html) |

All captures use synthetic files and queries. The raw design reference and its sample content are excluded. The repository contains [highlighted search](images/filelocator-search.png), [completed no-match](images/filelocator-empty.png), and [dark theme](images/filelocator-dark.png) examples. To regenerate the entire state set on an interactive desktop, install the OCR extra to provide Pillow and run `python scripts/capture_desktop.py --all --output dist/desktop-review` from this checkout.

The 16 layout combinations in the dashboard smoke test use Tk scaling values for 100%, 125%, 150% and 200% across the four specified client sizes. These checks exercise geometry on the executing system and do not change display settings. Physical monitor changes, screen-reader interoperability, and rendering at other real display scales require separate verification.
