# AppImage feasibility

An offline AppImage for the Theme Manager and setup looks feasible. Both
windows ran from a read-only test directory with a private Python and Qt
runtime. The remaining work is desktop integration and testing on other
systems. The [full archive](downloads.md) is the current download for
Plasma 6. The small standalone icon package already works without Python.

## Local result

The [AppDir experiment](https://github.com/RaptusBlaze/pixora-dusk/blob/main/tests/check_appdir.py) uses the committed desktop
archive. It stages an executable `AppRun`, one validated desktop file, an icon
and the application under `usr/share/pixora-dusk`, following the
[AppDir specification](https://docs.appimage.org/reference/appdir.html).
Its temporary path contains spaces. The test removes write permissions from
the payload and runs both previews with a temporary home, separate XDG
directories and Qt’s offscreen platform. It discards the directory afterwards.

On x86-64 Linux with CPython 3.14.10 and PySide6 6.12.1, the manager
rendered at 930 × 685 and setup at 820 × 650. A sample of the running
manager's memory map showed 13 bundled Qt libraries and no system Qt or
PySide6 libraries in use.

| Local measurement | Size |
| --- | ---: |
| Desktop archive, compressed | 2.2 MiB |
| Desktop files, unpacked | 8.8 MiB |
| Test AppDir with selected runtime files, unpacked | 138.8 MiB |
| Same AppDir compressed with tar and gzip | 49.5 MiB |

The gzip measurement is a size reference. An actual AppImage would use a
different compression format and would need further runtime files. The
test copied Python, its standard library, selected PySide6 and Shiboken
bindings, Qt libraries, QML, platform, TLS and SVG plugins. The host still
provided libraries such as ICU, OpenSSL and graphics dependencies. The
current setup can reuse an existing PySide6 installation or offer a private
environment with an approximate 85 MB download. That download uses a
different set of packages.

To repeat the experiment on an Arch-style system, use an unprivileged user
with the distribution's Python, PySide6, Qt Quick, Qt SVG, GNU tar,
`readelf` and `desktop-file-validate`. Run from the checkout.

```sh
python3 -B scripts/build-site.py
/usr/bin/python3 -I -B tests/check_appdir.py
```

The test uses local files only. Preview mode skips the normal dependency
bootstrap and leaves desktop settings alone. The test machine lacked
`appimagetool` and SquashFS tools. No AppImage was built, mounted or
published. Interactive Wayland, X11, desktop activation, network updates
and other distributions remain unverified.

## Paths that must outlive the process

The [type 2 runtime](https://docs.appimage.org/packaging-guide/environment-variables.html)
provides the current mount directory in `APPDIR` and the executable image
path in `APPIMAGE`. Use the mount only while the application is running.
The existing archive expects its extracted directory to remain available.
An AppImage needs a stable launch target for the following integrations.

| Integration | Current path | Required change |
| --- | --- | --- |
| [Manager menu entry](../scripts/pixora_packages.py) | `$XDG_DATA_HOME/applications/org.pixora.ThemeManager.desktop` | Replace the checkout-based Python command with a persistent launcher. Copy its icon to a user icon directory. |
| [Day/night watcher](../scripts/pixora_personal_data.py) | `$XDG_CONFIG_HOME/autostart/org.pixora.Schedule.desktop` | Route both autostart and immediate startup through that launcher with `--watch`. Keep the single-instance lock. |
| [Dolphin folder colors](../scripts/pixora_personal_folder.py) | `$XDG_DATA_HOME/kio/servicemenus/pixora-folder.desktop` | Forward `--folder <color-or-reset> %f` to the bundled helper. Preserve the selected local path as one argument. |

One option is a user-owned launcher at `~/.local/bin/pixora-dusk` pointing
to an agreed permanent image location. Write the resolved, correctly
quoted command into desktop entries. Dispatch the two helper modes in
`AppRun` before starting the GUI. Account for image moves and upgrades,
restart the watcher when needed and remove only Pixora-managed entries.
Keep themes as copies and avoid any persistent symlink into the mount.
Keep preferences, receipts, backups and generated icons in their existing
user directories.

## Before distribution

- Build the [relocatable image](https://docs.appimage.org/packaging-guide/manual.html)
  per architecture on the oldest supported system. Check the full shared
  library graph, Qt plugins, QML imports, certificates, fonts and licenses.
  Pin the runtime and arrange updates for Python and Qt.
- Keep the system's Plasma 6 session, D-Bus, `qdbus6`, KConfig and
  `plasma-apply-*` tools available. Restore the host environment before
  invoking them so they can load matching Qt plugins.
- Test first launch offline, activation, reboot, a moved or upgraded image,
  backups, removal, and the watcher and Dolphin commands on clean systems.
  Test normal mounts and [extraction](https://docs.appimage.org/user-guide/run-appimages.html)
  on hosts without working FUSE.
- Publish checksums only for verified artifacts. Keep executable updates
  separate from the manager's data-only theme updates.
