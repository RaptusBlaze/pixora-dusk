# Pixora Dusk AppImage

Pixora artwork, code notices and licenses are in `usr/share/pixora-dusk`.
The files next to this notice include the runtime input URLs and SHA-256
digests, Python license texts and metadata, the AppImage runtime notice
and Qt license texts.

- [CPython 3.13.18](https://www.python.org/downloads/release/python-31318/)
  from [python-build-standalone](https://github.com/astral-sh/python-build-standalone/tree/20261215).
  See `python/PYTHON.json` and `python/LICENSE.*` for component notices.
- This package uses the Qt Toolkit, PySide6 Essentials and Shiboken6 6.12.1
  from The Qt Company and contributors. Qt and the Python bindings are
  dynamically linked under the GNU LGPL version 3. See `LGPL-3.0-only.txt`,
  `GPL-3.0-only.txt` and the wheel metadata and software bills of materials
  in `usr/lib/python3.13/site-packages/*.dist-info`.
  [Qt and Qt for Python source archives](https://download.qt.io/official_releases/qt/6.12/6.12.1/submodules/)
  include qtbase, qtdeclarative, qtsvg, qtwayland, qttranslations and pyside-setup.
  See [Qt third-party notices](https://doc.qt.io/qt-6/licenses-used-in-qt.html)
  and [Qt for Python notices](https://doc.qt.io/qtforpython-6/licenses.html).
- [ICU 73.2](https://github.com/unicode-org/icu/tree/release-73-2).
  See `ICU-LICENSE` for the data, software and third-party notices.
- [AppImage type 2 runtime](https://github.com/AppImage/type2-runtime/tree/20251108).
  See `runtime-LICENSE` for the runtime and linked components.

To inspect, replace or debug the dynamically linked libraries, extract the
image with `--appimage-extract`, replace the relevant files in
`squashfs-root/usr/lib/python3.13/site-packages` and run `squashfs-root/AppRun`.
The build script and input list are in the Pixora repository under
`packaging/appimage`.
