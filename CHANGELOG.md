# Pixora Dusk changelog

## Unreleased

- The optional Plasma Login installer now follows the local day cycle.
  Add `--static` to keep the original Pixora Dawn sunrise.
- The lock screen and optional logout prompt now follow the desktop's
  local day cycle. The lock screen can also stay on a fixed scene.
- Added a graphical entry point to the existing standalone icon installer.
  Setup now detects prior installations, shows progress, offers a menu entry
  and finishes with a choice of activation, System Settings or later.
- Review updates from stable or development builds for individual components.
  Packages → More actions groups backups, diagnostics, repairs and uninstallation.
- Compare color schemes and accents in Colors, schedule light and dark colors
  or add the Dolphin folder menu from Icons. Use Configuration to save a
  desktop design or transfer your settings.
- Added an offline icon browser with SVG and PNG export, launcher matching
  and reversible per-application icon assignments.
- Added German and English downloads with sizes, checksums, distribution
  guides and interactive previews of Pixora Dusk, Pixora Mint and Pixora Ember.
- Added a standalone icon download with a SHA-256 checksum and a separate
  `pixora-dusk-icons` Arch recipe. Both include Pixora, Dark and Accent.
- Moved Kitty, Neovim, LazyVim and Zsh files from `kde/` to `extras/` and
  MIME rules from `mime/` to `extras/mime/`. Installed paths stay the same.
- Added `Pixora-Setup.sh` and a German and English setup assistant. Start with
  Icons only or KDE desktop. Customize lets you pick from 13 components.
  Review storage estimates and conflicts before installing. Activate separately.
- Added `--components` and `--kde-only` to the desktop installer. The Theme
  Manager and command line now share the selection for future updates.
- Added automatic backups and an undo command to the standalone icon installer.
  The Theme Manager can restore the most recent package replacements.
- The Theme Manager now offers to install missing PySide6 dependencies in a
  private virtual environment and reuses it on subsequent launches. Desktop
  previews also work when the Python environment lacks KDE QML modules.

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
