# Pixora Theme Manager for Linux x86-64

The [AppImage](https://raptusblaze.github.io/pixora-dusk/Pixora-Dusk-x86_64.AppImage)
is the Theme Manager. Its first launch opens [guided setup](../README.md#guided-setup).
Later launches open the same application with your saved choices.
The manager includes Python, Qt, all selectable theme files and the icon
gallery. Setup works offline. Optional online checks are off by default.

## Start the manager

1. Download the file.
   Check its [SHA-256](https://raptusblaze.github.io/pixora-dusk/Pixora-Dusk-x86_64.AppImage.sha256)
   using the [download guide](downloads.md).
2. In Dolphin, open **Properties → Permissions**, allow execution and
   double-click the file. Run it as your regular user.
3. Choose your components. **Add Theme Manager to the application menu**
   moves the file to `~/Applications/` and links to it when you confirm.
   Select **Choose folder** for another destination or **Keep in place**
   to link to the current file. Setup never overwrites an existing file at
   the destination. Clearing the checkbox leaves the file and menu alone.
   Review the destinations and confirm. Choose **Later** to keep your
   current desktop settings.

You can also run the file from its directory in a terminal.

```sh
chmod +x Pixora-Dusk-x86_64.AppImage
./Pixora-Dusk-x86_64.AppImage
```

Use `--version` for the base version and source revision, or `--setup` to
reopen the assistant. **Packages → Choose components** does the same.

## Desktop requirements

Use a Linux x86-64 desktop with glibc 2.34 or newer, a compatible C++
runtime, normal graphics and font libraries, and Wayland or X11. The
AppImage uses FUSE to mount its contents. KDE desktop activation needs a
running Plasma 6 session and its command-line tools. Optional dependencies
such as Aurorae and Kvantum come from your distribution. The manager
shows simplified previews when its bundled Qt cannot use native plugins.
The [standalone icon archive](install-icons.md) also works on other Linux desktops.

### Without FUSE

In an empty directory on a filesystem that allows execution, extract the
image once and keep the resulting directory. Start `AppRun` from there.
The menu and desktop actions will use that permanent path.

```sh
./Pixora-Dusk-x86_64.AppImage --appimage-extract
./squashfs-root/AppRun
```

For a quick test, `--appimage-extract-and-run` extracts temporary files
on each launch. Use the permanent extraction above for everyday use with
the background color schedule. See the [AppImage runtime guide](https://docs.appimage.org/user-guide/run-appimages.html).

## Updates and moving the file

[Package updates](maintenance.md) change individual themes. To update the
manager itself, download and verify the replacement, make it executable,
close the manager, then move the new file over the old one at the same
path. Do not edit the running file in place. A running schedule picks up
the new version at the next login. User settings, themes and backups live
outside the image.

To move the current AppImage again, open **Packages → Choose components**
and select **Change AppImage location**. Choose a folder and review the
move. Pixora updates its own menu entry and any unchanged schedule and
Dolphin shortcuts pointing to this AppImage. Moving the file manually
can break these shortcuts.

When switching from a checkout, first turn off the optional color schedule
and Dolphin folder menu in the old manager. In the AppImage, open
**Packages → Choose components** and select **Update the Theme Manager menu
entry**. Review the changes and re-enable the optional actions you use.
Pixora preserves custom launchers. If you only delete the
AppImage, your themes remain installed. Use [local package removal](../kde/README.md#uninstall-local-packages)
first to undo managed changes.

## Build and test

Use a full Git checkout on x86-64 Linux. The build needs Python 3.11+
with `tarfile.data_filter`, Git, curl, GNU tar, zstd, binutils,
desktop-file-utils and squashfs-tools with Zstandard support. The
[CI action](https://github.com/RaptusBlaze/pixora-dusk/blob/main/.github/actions/build-appimage/action.yml)
lists the Ubuntu packages for the build and X11 test.

```sh
python3 -B scripts/build-site.py
python3 -B packaging/appimage/build.py
(cd dist && sha256sum --check Pixora-Dusk-x86_64.AppImage.sha256)
python3 -B tests/check_appimage.py
python3 -B scripts/build-site.py --appimage dist/Pixora-Dusk-x86_64.AppImage
```

The first step builds the committed desktop archive. The builder verifies
the matching revision and archive digest, downloads the pinned inputs in
[sources.json](https://github.com/RaptusBlaze/pixora-dusk/blob/main/packaging/appimage/sources.json)
and checks every digest before use. Reuse a populated `dist/appimage-cache`
with `--offline`, or select a cache with `--cache PATH`. The image combines
the [type 2 runtime](https://github.com/AppImage/type2-runtime) with a
[relocatable AppDir](https://docs.appimage.org/packaging-guide/manual.html)
in a SquashFS filesystem using Zstandard level 19 and 1 MiB blocks.
Component notices and build inputs are under `usr/share/licenses/pixora-dusk`
in the image.

The pinned interpreter embeds CPython. The build checks that no bundled
binary requires a separate shared Python library. It omits type stubs,
CPython test extensions and the unused SQLite, DBM and shelve modules.
When changing the runtime or adding Python dependencies, check these
exclusions and rerun the smoke test.

The smoke test uses an isolated home and disconnects from the real session
bus. It checks startup, installation, previews, TLS support, loaded Qt
libraries, menu paths, folder actions and a second launch from a different
temporary directory. The default uses extraction and the offscreen Qt
platform. Also run these checks where the corresponding displays are available.

```sh
xvfb-run -a python3 -B tests/check_appimage.py --platform xcb
python3 -B tests/check_appimage.py --mounted --platform wayland
```

Before tagging, check activation and undo in a disposable Plasma session.
The build produces the executable, its SHA-256 file and `appimage.json`
in `dist/`. The final site build verifies the file against the metadata
and the current commit. Without `--appimage` the local site links to the
desktop archive instead. The updater continues to use the theme archive.
