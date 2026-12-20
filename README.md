[![A forest lookout, a lakeside cabin and a pine island at sunset](kde/artwork/pixora-dusk-banner.png)](kde/README.md#day-cycle)

# Pixora Dusk

[![KDE Plasma 6](https://img.shields.io/badge/KDE-Plasma_6-8fd3ff)](kde/README.md)
[![Pixora Dusk 0.2.0](https://img.shields.io/badge/release-v0.2.0-fbb954)](https://github.com/RaptusBlaze/pixora-dusk/releases/tag/v0.2.0)
[![Checks](https://github.com/RaptusBlaze/pixora-dusk/actions/workflows/icon-gallery.yml/badge.svg?branch=main)](https://github.com/RaptusBlaze/pixora-dusk/actions/workflows/icon-gallery.yml)
[![Artwork license](https://img.shields.io/badge/artwork-CC_BY_4.0-70dacf)](ATTRIBUTION.md)

A pixel art desktop for KDE Plasma 6. A mountain lake changes with local time,
from the first light on the water to the glow of a cabin after dark.
Stepped window frames, animated cursors, icons and widgets share the same palette.

[Try the panorama](https://raptusblaze.github.io/pixora-dusk/) · [Install](#install) · [Icons](ICONS.md) · [Changelog](CHANGELOG.md)

<!-- dusk:start -->

[![Pixora Dusk desktop with the launcher, floating panel and a Dolphin transfer](kde/desktop.png)](kde/GALLERY.md)

[Explore all 20 previews](kde/GALLERY.md) · [Theme guide](kde/README.md) · [Install Pixora Dusk](kde/README.md#installation)

<!-- dusk:end -->

| [Day cycle](kde/README.md#day-cycle) | [Desktop widgets](kde/README.md#desktop-widgets) | [Window switcher](kde/README.md#alttab-window-switcher) |
| --- | --- | --- |
| [![Lake in four phases](kde/daycycle.png)](kde/daycycle.png) | [![System dashboard](kde/dashboard.png)](kde/dashboard.png) | [![Window grid](kde/switcher.png)](kde/switcher.png) |
| Align one panorama across displays. | Track load, memory and traffic. | Switch windows with Alt+Tab. |

## Install

Tested on **Plasma 6.8**. Choose one installation method. Back up any local
Pixora icon overrides before replacing them.

### Arch Linux

Download the package and checksum from [Pixora Dusk v0.2.0](https://github.com/RaptusBlaze/pixora-dusk/releases/tag/v0.2.0).
Run these commands in the download directory.

```sh
sha256sum -c SHA256SUMS
sudo pacman -U ./pixora-dusk-0.2.0-1-any.pkg.tar.zst
plasma-apply-lookandfeel -a org.pixora.dusk
```

See the [Arch package guide](aur/README.md) for conflicts and local builds.

### From source

Install Git, Bash, GNU coreutils, diffutils, Plasma 6, Breeze and Aurorae.
Run as your regular user.

```sh
git clone https://github.com/RaptusBlaze/pixora-dusk.git
cd pixora-dusk
./scripts/install.sh
./scripts/install-global-theme.sh
plasma-apply-lookandfeel -a org.pixora.dusk
```

The first script installs icons. Choose **1** to link your checkout or **2** to
copy the files. For icons alone, stop after that script and choose a Pixora
variant in System Settings. See [local overrides and file types](ICONS.md#keep-a-system-wide-installation).

Activation changes your appearance and keeps your panel layout.
For a guided installation with Plasma 6 and PySide6, run
`python3 -B scripts/theme-manager.py` from the checkout and choose
**Packages → Activate Pixora Dusk**. The experimental
[Theme Manager](kde/README.md#theme-manager) previews changes, exports
presets and can [uninstall local packages](kde/README.md#uninstall-local-packages).
[Kitty](kde/README.md#kitty), [Neovim](kde/README.md#neovim),
[login](kde/README.md#login-screen), [logout](kde/README.md#logout-screen) and
[Kvantum](kde/README.md#application-style) are optional.

For source updates run `git pull --ff-only` and `./scripts/install-global-theme.sh --update`.
The updater prints the backup location for replaced packages.
To switch back, choose your previous global theme and restore any
[individual overrides](kde/README.md#installation).

## Feedback

[Report a bug or request an icon](https://github.com/RaptusBlaze/pixora-dusk/issues/new/choose) · [Contribute](CONTRIBUTING.md)

## Credits and license

Based on [Pixora by tsora1603](https://github.com/tsora1603/pixora-icons), inspired by [DeltaPixel](https://github.com/MrDeltaMan/DeltaPixel-Theme) and [Tux on Pixels](https://github.com/maxtron95/tuxonpixels-icon-theme). The custom artwork and tooling were developed with AI assistance.

[Artwork · CC BY 4.0](LICENSE.md) · [Code licenses and attribution](ATTRIBUTION.md) · [Design guidelines](CONTRIBUTING.md)
