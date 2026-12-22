# Pixora Dusk changelog

## Unreleased

## 0.4.2 · 2026-12-22

- Added Pixora icons for Duplicate Here, Move to Trash and Compress in
  Dolphin. A blue trash can distinguishes Move to Trash from permanent
  deletion, which keeps the coral Delete key.
- A brighter yellow-green plus makes it easier to spot actions that add
  or create something, including opening a new tab or window, adding a
  folder to Places, composing a message and inserting text.
- Lowered the Delete key by one pixel and softened its shadow so it lines
  up with the menu text on dark backgrounds.
- Fixed inconsistent Helium Browser icons in KDE. Launchers using
  `helium-browser` now display the same Pixora icon as `helium`.

## 0.4.1 · 2026-12-22

- The Theme Manager now uses the selected package and displayed source
  for updates. Batch updates have a separate action. The review shows
  when only a version record changes.
- Fixed a crash when opening the review after an online download.
- Batch updates skip protected components and personal edits. Expand a
  component in the review to see the individual files. Setup can continue
  without a blocked component.
- The manager recognizes custom icons over a system installation and
  matching file type rules. Different file type rules can be backed up
  and replaced separately.
- Centered the coral Delete key and its white cross in Dolphin’s Delete
  and Empty Trash actions.

## 0.4.0 · 2026-12-22

- Choose any of Dolphin's nine folder colors in Pixora or Pixora Dusk.
  The colors stay fixed when the KDE accent changes. Compressed and
  temporary folders now have a zipper and an hourglass.
- If you use a custom folder theme from an earlier version, update the
  Theme Manager and reapply your folder settings in Icons.
- Added 56 file type icons for build tools, package manifests, lockfiles,
  configuration and project documentation. Install or update the optional
  [MIME rules](extras/README.md#file-type-icons) for filename matching.
- Symbolic links now carry an ice-blue chain emblem.
- A coral Delete key marks actions such as Delete and Empty Trash.
  The empty and full trash icons keep their original designs.
- Refined the pixel cursors and added 36 cursor names for KWin and Xcursor,
  including diagonal resizing and drag-and-drop actions.
- Added a [Pear Desktop stylesheet](extras/README.md#pear-desktop) to the
  extras download with a gold playback bar and mint volume controls.
- Added manual installation guides for the [icon themes](docs/install-icons.md)
  and [Plasma desktop](docs/manual-desktop.md).
- Fixed the stable download refresh after a release tag is pushed.

## 0.3.0 · 2026-12-21

- Run the Pixora Theme Manager offline as one Linux x86-64 AppImage.
  When adding a menu entry, move it to `~/Applications`, choose a folder
  or leave it in place. The menu, color schedule and Dolphin folder
  actions reuse the same file.
- Choose the Theme Manager or just the icons on the German and English
  download page. The desktop archive and individual extras remain available.
- Install the icons with `Pixora-Icons.sh` or the `pixora-dusk-icons` Arch
  recipe. The standalone installer backs up previous themes and offers undo.
- Start `Pixora-Setup.sh` in German or English. Choose icons, the KDE desktop
  or a custom selection of 13 components. Review disk usage and conflicts,
  add a menu entry and choose when to activate your changes.
- The source version can install PySide6 in a private virtual environment
  with your consent. Desktop previews also work without KDE QML modules.
- Review updates from stable or development builds for individual components.
  Use Packages to restore previous settings, uninstall individual components,
  manage backups, run diagnostics and review repairs.
- Compare color schemes and accents in Colors, schedule light and dark colors
  or add the Dolphin folder menu from Icons. Use Configuration to save a
  desktop design or transfer your settings.
- Added an offline icon browser with SVG and PNG export, launcher matching
  and reversible per-application icon assignments.
- Added ten application icons and 22 launcher aliases, including VSCodium,
  LocalSend, DBeaver, CLion and PyCharm.
- The lock screen, optional logout prompt and Plasma Login now follow the
  desktop's local day cycle. The lock screen also supports fixed scenes.
  Add `--static` to the login installer to keep the Pixora Dawn sunrise.
- Fixed Kvantum title bar colors and refined window controls and widget states.
- Moved Kitty, Neovim, LazyVim and Zsh files from `kde/` to `extras/` and
  MIME rules from `mime/` to `extras/mime/`. Installed paths stay the same.
  Added `--components` and `--kde-only` to the desktop installer. The Theme
  Manager and command line now share the selection for future updates.

## 0.2.0 · 2026-12-20

- Added Schauschwein and Hoardenschwein icons, Plasma System Monitor page
  icons and Kate actions for projects, editing, search and split views.
- Expanded application, folder and drive icons, including KDE Connect,
  KeePassXC, LibreOffice and SteamVR.
- Added dashboard system load, adjustable CPU smoothing and network history.
- Added German and English Theme Manager controls, previews and presets.
  The manager can restore Kitty settings and skips linked configuration
  files during removal.
- Added matching Kitty and Neovim themes and an optional Powerlevel10k profile.
- Fixed stepped corners and tooltip shadows in Plasma and Kvantum.
- Distinguished Arch development builds from the last published package.

## 0.1.0 · First Light

First public preview of [Pixora Dusk](https://github.com/RaptusBlaze/pixora-dusk).
The upstream icon package has its own version history.

### Desktop

- Added a Plasma 6 global theme, Aurorae frames, animated cursors, controls,
  notifications, search highlights, an Alt+Tab grid and an optional Kvantum style.
- Added a sunrise splash, an optional Plasma Login theme, a lock wallpaper
  with a pixel clock and a separate logout screen.
- Added four wallpaper phases with local-time scheduling, portrait artwork
  and a continuous landscape across stacked, rotated and ultrawide displays.
  Drag monitors in the preview to fine-tune alignment.
- Added modular CPU, memory, swap, network, GPU and VRAM widgets.
- Added the Konsole palette and profile, plus Dusk, Ember and Mint KDE colors.
- Introduced the **experimental Pixora Theme Manager** for per-monitor
  configuration, component selection, package updates and undo.

### Icons and packaging

- Added a standalone Arch Linux package for the desktop and icon themes.
- Published a searchable icon catalog and a four-phase wallpaper preview.

- Expanded application, device, file type and action coverage, including
  NAS shares, Gwenview, Dolphin and Python development files.
- Restored Accent aliases for Home, KNetAttach and the Plasma folder widget.
- Added generated [desktop previews](kde/GALLERY.md), documented the
  [license split](ATTRIBUTION.md) and automated gallery, alias, Python
  and headless QML checks.

### Compatibility

- Tested on Plasma 6.8. Login and logout customization depend on KDE's
  installed layout and are optional. The login installer targets Plasma Login.
- The 2560 × 1440 and 1080 × 1920 pair was tested on hardware. Other
  layouts were simulated. Missing screen measurements trigger a fallback
  to logical coordinates.
- See the [installation guide](README.md#install) before updating an existing checkout.
