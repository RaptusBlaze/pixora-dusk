[![A forest lookout, a lakeside cabin and a pine island at sunset](kde/artwork/pixora-dusk-banner.png)](kde/README.md#day-cycle)

# Pixora Dusk

[![KDE Plasma 6](https://img.shields.io/badge/KDE-Plasma_6-8fd3ff)](kde/README.md)
[![Pixora Dusk 0.4.2](https://img.shields.io/badge/release-v0.4.2-fbb954)](https://github.com/RaptusBlaze/pixora-dusk/releases/tag/v0.4.2)
[![Checks](https://github.com/RaptusBlaze/pixora-dusk/actions/workflows/icon-gallery.yml/badge.svg?branch=main)](https://github.com/RaptusBlaze/pixora-dusk/actions/workflows/icon-gallery.yml)
[![Artwork license](https://img.shields.io/badge/artwork-CC_BY_4.0-70dacf)](ATTRIBUTION.md)

Pixel art icons for Linux and a matching desktop for KDE Plasma 6.
Use the icons on their own or pair them with stepped window frames,
animated cursors and a mountain lake that changes with local time.

| Choose what to install | Included | Get started |
| --- | --- | --- |
| [Pixora Theme Manager](#guided-setup) | One AppImage for setup and everyday use on KDE Plasma 6. Choose icons, desktop components and extras. | [Download AppImage · Linux x86-64](https://raptusblaze.github.io/pixora-dusk/Pixora-Dusk-x86_64.AppImage) · [SHA-256](https://raptusblaze.github.io/pixora-dusk/Pixora-Dusk-x86_64.AppImage.sha256) |
| [Icons only](#icons-only) | Pixora, Pixora Dark and Pixora Accent | [Download icons · tar.gz](https://raptusblaze.github.io/pixora-dusk/pixora-dusk-icons.tar.gz) · [Gallery](ICONS.md) |

Both links follow the current development build of `main`.
[Stable releases](https://github.com/RaptusBlaze/pixora-dusk/releases) · [Checksums and installation](docs/downloads.md) · [Preview color schemes](https://raptusblaze.github.io/pixora-dusk/#colors)

**Install without scripts** · [Icons only](docs/install-icons.md#manual-installation) · [KDE Plasma desktop](docs/manual-desktop.md)

<details>
<summary>Desktop archive, extras, Arch Linux and source</summary>

- [Desktop archive](https://raptusblaze.github.io/pixora-dusk/pixora-dusk.tar.gz) with the same manager for Bash and Python 3.10+. Extract it to a permanent folder and run [Pixora-Setup.sh](Pixora-Setup.sh).
- [Extras archive](https://raptusblaze.github.io/pixora-dusk/pixora-dusk-extras.tar.gz) for [manual application setup](extras/README.md).
- [Arch packages and command-line installation](#kde-plasma-desktop).
- [Full repository](https://github.com/RaptusBlaze/pixora-dusk) with development tools and tests.

</details>

<!-- dusk:start -->

[![Pixora Dusk desktop with the launcher, floating panel and a Dolphin transfer](kde/desktop.png)](kde/GALLERY.md)

[Explore all 22 previews](kde/GALLERY.md) · [Theme guide](kde/README.md) · [Install Pixora Dusk](kde/README.md#installation)

<!-- dusk:end -->

| [Day cycle](kde/README.md#day-cycle) | [Desktop widgets](kde/README.md#desktop-widgets) | [Window switcher](kde/README.md#alttab-window-switcher) |
| --- | --- | --- |
| [![Lake in four phases](kde/daycycle.png)](kde/daycycle.png) | [![System dashboard](kde/dashboard.png)](kde/dashboard.png) | [![Window grid](kde/switcher.png)](kde/switcher.png) |
| Align one panorama across displays. | Track load, memory and traffic. | Switch windows with Alt+Tab. |

## Install

### Icons only

Download the [icon archive](https://raptusblaze.github.io/pixora-dusk/pixora-dusk-icons.tar.gz)
and [SHA-256 checksum](https://raptusblaze.github.io/pixora-dusk/pixora-dusk-icons.tar.gz.sha256)
from the latest `main` build. Extract it and run **Pixora-Icons.sh** in your
file manager. This uses KDialog or Zenity and the same Bash installer as
the terminal version. It backs up existing themes and shows an undo command.
The standalone download needs no Python, KDE theme or Theme Manager.

To install by hand, copy the three theme folders side by side into
`~/.local/share/icons/`. [Follow the file manager steps](docs/install-icons.md#manual-installation)
to preserve links and back up existing icons.

For terminal installation with tar, gzip, Bash and GNU coreutils, run

```sh
sha256sum -c pixora-dusk-icons.tar.gz.sha256
tar -xzf pixora-dusk-icons.tar.gz
cd pixora-dusk-icons
./scripts/install.sh
```

Choose **2** to copy the themes, then select a Pixora variant in your
desktop's icon settings. You can delete the extracted directory afterwards.
If you already have the repository, just run `./scripts/install.sh` there.
See the [variant, recovery and uninstall guide](docs/install-icons.md), [individual overrides](ICONS.md#keep-a-system-wide-installation)
or the [icons-only Arch package](aur/README.md#icons-only).

### Guided setup

The [AppImage](docs/appimage.md) **is the Theme Manager**. It runs offline
with its own Python and Qt. On first launch it opens the built-in setup
assistant in German or English.

1. Download [Pixora-Dusk-x86_64.AppImage](https://raptusblaze.github.io/pixora-dusk/Pixora-Dusk-x86_64.AppImage).
   In your file manager,
   enable execution under **Properties → Permissions** and open the file.
2. Keep **KDE desktop** (the default), choose **Icons only** or open
   **Customize** to pick individual components and extras.
   Adding a menu entry moves the AppImage to `~/Applications/` when you
   confirm. Choose another folder or **Keep in place** if you prefer.
   **Review selection** shows destinations, disk space, backups and missing tools.
3. Confirm, then review activation, open System Settings or finish with **Later**.

In **Packages**, select a row to update one component. Batch updates reuse
the selection saved under **Choose components**. Unchecking a component
keeps its installed files. To undo settings
or remove files, choose **Deactivate or uninstall** and select a component.
[See the assistant and recovery options](kde/README.md#guided-setup) ·
[First launch and offline use](kde/README.md#first-launch).

### Inside the Theme Manager

- **Colors → Color scheme** lets you compare Pixora Dusk, Pixora Mint and
  Pixora Ember. Try a custom accent or [schedule light and dark colors](docs/personalization.md).
- **Icons → Browse icons** searches the local artwork. Pick a KDE application
  and [give its launcher another icon](docs/icon-browser.md) or restore its original.
- **Packages** shows installed versions and [update options](docs/maintenance.md).
  Open **More actions** for backups and [Diagnostics and repair](docs/diagnostics.md).
- **Configuration** lets you [save your design or transfer your settings](kde/README.md#configuration).

### KDE Plasma desktop

Tested on **Plasma 6.8**. Choose one installation method.

For [manual installation in Dolphin](docs/manual-desktop.md), download
the desktop archive. It includes the icons and all Plasma theme files.

#### Arch Linux

Download `pixora-dusk-0.4.2-1-any.pkg.tar.zst` and `SHA256SUMS` from [Pixora Dusk v0.4.2](https://github.com/RaptusBlaze/pixora-dusk/releases/tag/v0.4.2).
Run these commands in the download directory.

```sh
sha256sum -c --ignore-missing SHA256SUMS
sudo pacman -U ./pixora-dusk-0.4.2-1-any.pkg.tar.zst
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
to link your checkout or **2** to copy the icons. With no saved selection,
the second script also copies the Neovim scheme and Kitty palettes if Kitty
is present. Use `--kde-only` to skip both or
`--components icons,plasma,frames,cursors,wallpapers` for the assistant's
desktop selection in one step. [See the component options](kde/README.md#installation).

Activation changes your appearance and keeps your panel layout.
The experimental [Theme Manager](kde/README.md#theme-manager) previews changes
and can [uninstall local packages](kde/README.md#uninstall-local-packages).
[Login](kde/README.md#login-screen), [logout](kde/README.md#logout-screen) and
[Kvantum](kde/README.md#application-style) are optional.

For source updates run `git pull --ff-only` and `./scripts/install-global-theme.sh --update`.
The updater respects your last selection and prints the backup location for
replaced packages. Use `./scripts/install-global-theme.sh --restore-backup`
to restore the last group of replacements.
To switch back, choose your previous global theme and restore any
[individual overrides](kde/README.md#installation).

## Feedback

[Report a bug or request an icon](https://github.com/RaptusBlaze/pixora-dusk/issues/new/choose) · [Contribute](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## Credits and license

Based on [Pixora by tsora1603](https://github.com/tsora1603/pixora-icons), inspired by [DeltaPixel](https://github.com/MrDeltaMan/DeltaPixel-Theme) and [Tux on Pixels](https://github.com/maxtron95/tuxonpixels-icon-theme). The custom artwork and tooling were developed with AI assistance.

[Artwork · CC BY 4.0](LICENSE.md) · [Code licenses and attribution](ATTRIBUTION.md) · [Design guidelines](CONTRIBUTING.md)
