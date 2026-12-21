[![A forest lookout, a lakeside cabin and a pine island at sunset](kde/artwork/pixora-dusk-banner.png)](kde/README.md#day-cycle)

# Pixora Dusk

[![KDE Plasma 6](https://img.shields.io/badge/KDE-Plasma_6-8fd3ff)](kde/README.md)
[![Pixora Dusk 0.2.0](https://img.shields.io/badge/release-v0.2.0-fbb954)](https://github.com/RaptusBlaze/pixora-dusk/releases/tag/v0.2.0)
[![Checks](https://github.com/RaptusBlaze/pixora-dusk/actions/workflows/icon-gallery.yml/badge.svg?branch=main)](https://github.com/RaptusBlaze/pixora-dusk/actions/workflows/icon-gallery.yml)
[![Artwork license](https://img.shields.io/badge/artwork-CC_BY_4.0-70dacf)](ATTRIBUTION.md)

Pixel art icons for Linux and a matching desktop for KDE Plasma 6.
Use the icons on their own or pair them with stepped window frames,
animated cursors and a mountain lake that changes with local time.

| Choose what to install | Included | Get started |
| --- | --- | --- |
| [Icons only](#icons-only) | Pixora, Pixora Dark and Pixora Accent | [Download icons · tar.gz](https://raptusblaze.github.io/pixora-dusk/pixora-dusk-icons.tar.gz) · [Gallery](ICONS.md) |
| KDE Plasma desktop | Global theme, icons, frames, cursors, wallpapers and widgets | [Install](#kde-plasma-desktop) · [Try the panorama](https://raptusblaze.github.io/pixora-dusk/) |
| Optional extras | Kitty, Neovim, LazyVim, Powerlevel10k and file type rules | [Pick an extra](extras/README.md) |

<!-- dusk:start -->

[![Pixora Dusk desktop with the launcher, floating panel and a Dolphin transfer](kde/desktop.png)](kde/GALLERY.md)

[Explore all 20 previews](kde/GALLERY.md) · [Theme guide](kde/README.md) · [Install Pixora Dusk](kde/README.md#installation)

<!-- dusk:end -->

| [Day cycle](kde/README.md#day-cycle) | [Desktop widgets](kde/README.md#desktop-widgets) | [Window switcher](kde/README.md#alttab-window-switcher) |
| --- | --- | --- |
| [![Lake in four phases](kde/daycycle.png)](kde/daycycle.png) | [![System dashboard](kde/dashboard.png)](kde/dashboard.png) | [![Window grid](kde/switcher.png)](kde/switcher.png) |
| Align one panorama across displays. | Track load, memory and traffic. | Switch windows with Alt+Tab. |

## Install

### Icons only

Download the [icon archive](https://raptusblaze.github.io/pixora-dusk/pixora-dusk-icons.tar.gz)
and [SHA-256 checksum](https://raptusblaze.github.io/pixora-dusk/pixora-dusk-icons.tar.gz.sha256)
from the latest `main` build. You only need tar, gzip, Bash and GNU coreutils.
Back up any local Pixora icon overrides before replacing them.

```sh
sha256sum -c pixora-dusk-icons.tar.gz.sha256
tar -xzf pixora-dusk-icons.tar.gz
cd pixora-dusk-icons
./scripts/install.sh
```

Choose **2** to copy the themes, then select a Pixora variant in your
desktop's icon settings. You can delete the extracted directory afterwards.
If you already have the repository, just run `./scripts/install.sh` there.
See the [variant and uninstall guide](docs/install-icons.md), [individual overrides](ICONS.md#keep-a-system-wide-installation)
or the [icons-only Arch package](aur/README.md#icons-only).

### KDE Plasma desktop

Tested on **Plasma 6.8**. Choose one installation method.

#### Arch Linux

Download the package and checksum from [Pixora Dusk v0.2.0](https://github.com/RaptusBlaze/pixora-dusk/releases/tag/v0.2.0).
Run these commands in the download directory.

```sh
sha256sum -c SHA256SUMS
sudo pacman -U ./pixora-dusk-0.2.0-1-any.pkg.tar.zst
plasma-apply-lookandfeel -a org.pixora.dusk
```

See the [Arch package guide](aur/README.md) for conflicts and local builds.

#### From source

Install Git, Bash, GNU coreutils, Python 3.10+, Plasma 6, Breeze and Aurorae.
Run as your regular user.

```sh
git clone https://github.com/RaptusBlaze/pixora-dusk.git
cd pixora-dusk
./scripts/install.sh
./scripts/install-global-theme.sh
plasma-apply-lookandfeel -a org.pixora.dusk
```

Skip the first script if you already have Pixora Dark. Otherwise choose **1**
to link your checkout or **2** to copy the icons. The second script also
copies the Neovim scheme and, when Kitty is present, its palettes.
Use `./scripts/install-global-theme.sh --kde-only` to skip both. Keep
`--kde-only` on updates if you use this option.

Activation changes your appearance and keeps your panel layout.
For a guided installation with Plasma 6 and PySide6, run
`python3 -B scripts/theme-manager.py` from the checkout and choose
**Packages → Activate Pixora Dusk**. The experimental
[Theme Manager](kde/README.md#theme-manager) previews changes, exports
presets and can [uninstall local packages](kde/README.md#uninstall-local-packages).
[Login](kde/README.md#login-screen), [logout](kde/README.md#logout-screen) and
[Kvantum](kde/README.md#application-style) are optional.

For source updates run `git pull --ff-only` and `./scripts/install-global-theme.sh --update`.
The updater prints the backup location for replaced packages.
To switch back, choose your previous global theme and restore any
[individual overrides](kde/README.md#installation).

## Feedback

[Report a bug or request an icon](https://github.com/RaptusBlaze/pixora-dusk/issues/new/choose) · [Contribute](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## Credits and license

Based on [Pixora by tsora1603](https://github.com/tsora1603/pixora-icons), inspired by [DeltaPixel](https://github.com/MrDeltaMan/DeltaPixel-Theme) and [Tux on Pixels](https://github.com/maxtron95/tuxonpixels-icon-theme). The custom artwork and tooling were developed with AI assistance.

[Artwork · CC BY 4.0](LICENSE.md) · [Code licenses and attribution](ATTRIBUTION.md) · [Design guidelines](CONTRIBUTING.md)
