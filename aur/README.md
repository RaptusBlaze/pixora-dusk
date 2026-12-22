# Pixora Dusk on Arch Linux

Choose **one** package. Both provide `pixora-icons` and install the same
three icon themes. They conflict with each other and with `pixora-icons`
and `pixora-icons-git`. Review pacman's transaction before proceeding.

## Icons only

The [pixora-dusk-icons recipe](pixora-dusk-icons/PKGBUILD) installs the
three themes under `/usr/share/icons` and their licenses. Plasma is optional.
Install `breeze-icons` for fallback icons. With Git and base-devel installed,
run these commands as a regular user from the checkout root.

```sh
cd aur/pixora-dusk-icons
makepkg -si
```

Select Pixora, Pixora Dark or Pixora Accent in your desktop's icon settings.
To uninstall, switch to another icon theme and run `sudo pacman -R pixora-dusk-icons`.
For a prebuilt package, download `pixora-dusk-icons-0.4.1-1-any.pkg.tar.zst`
and `SHA256SUMS` from [v0.4.1](https://github.com/RaptusBlaze/pixora-dusk/releases/tag/v0.4.1).
Run these commands from the download directory.

```sh
sha256sum -c --ignore-missing SHA256SUMS
sudo pacman -U ./pixora-dusk-icons-0.4.1-1-any.pkg.tar.zst
```

## Full desktop

[Pixora Dusk v0.4.1](https://github.com/RaptusBlaze/pixora-dusk/releases/tag/v0.4.1)
includes a standalone Arch package and a SHA-256 checksum. Download both files
to the same directory and follow the [installation instructions](../README.md#arch-linux).
The package is distributed through GitHub Releases. It is unsigned. The checksum
detects a damaged download. Check the release source before installing.

The package installs desktop resources, icon themes, cursors, Konsole and
Kvantum files under `/usr/share`. It does not activate the theme or change
your login screen. Use the [AppImage](../docs/appimage.md) for the Theme Manager or run it
from a checkout. The optional login installer runs from the source tree. User-local copies can take precedence over packaged files.

The package includes the Kitty palette in
`/usr/share/kitty/themes/Pixora Dusk.conf`. For Kitty’s theme picker,
copy it to your [Kitty themes directory](../extras/README.md#kitty).
The [Neovim scheme](../extras/README.md#neovim) is installed in
`/usr/share/nvim/site/colors/pixora-dusk.lua`. Select it with
`:colorscheme pixora-dusk`. The original First Light package predates
both themes.

For updates install a newer release with `pacman -U`. To remove the theme,
switch to another theme first and run `sudo pacman -R pixora-dusk`.

## Build from the release tag

With Git and base-devel installed, inspect the [PKGBUILD](pixora-dusk/PKGBUILD)
and run as a regular user from the checkout root.

```sh
cd aur/pixora-dusk
makepkg -s
```

Both Dusk recipes build the tagged source. To prepare a new version, update
`pkgver` and `pkgrel` in both directories and regenerate each recipe's metadata
with `makepkg --printsrcinfo > .SRCINFO`. CI uploads `pixora-dusk-arch` and
`pixora-dusk-icons-arch` separately, each with its own `SHA256SUMS`.
When the recipe still points to a previous release, CI builds the checked-out
commit as a snapshot such as `0.1.0.r22.gd4a0409c17b8-1`. The suffix records
the number of commits since the tag and the abbreviated commit ID. A new
release recipe keeps its version so its package can be tested before tagging.

The original [icon-only recipe](pixora-icons-git/PKGBUILD) belongs to upstream.
This fork does not publish to the AUR.
