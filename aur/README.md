# Pixora Dusk on Arch Linux

[First Light](https://github.com/RaptusBlaze/pixora-dusk/releases/tag/v0.1.0)
includes a standalone Arch package and a SHA-256 checksum. Download both files
to the same directory and follow the [installation instructions](../README.md#arch-linux).
The package is distributed through GitHub Releases. It is unsigned. The checksum
detects a damaged download. Check the release source before installing.

The package installs desktop resources, icon themes, cursors, Konsole and
Kvantum files under `/usr/share`. It does not activate the theme or change
your login screen. The optional Theme Manager and login installer run from
a source checkout. User-local copies can take precedence over packaged files.

Builds from the current checkout also include the Kitty palette in
`/usr/share/kitty/themes/Pixora Dusk.conf`. For Kitty’s theme picker,
copy it to your [Kitty themes directory](../kde/README.md#kitty).
The [Neovim scheme](../kde/README.md#neovim) is installed in
`/usr/share/nvim/site/colors/pixora-dusk.lua`. Select it with
`:colorscheme pixora-dusk`. The original First Light package predates
both themes.

The bundled icons conflict with `pixora-icons` and `pixora-icons-git`. Review
pacman's transaction before proceeding. Choose one provider and avoid
overwriting another package's files. For updates install a newer release
with `pacman -U`. To remove the theme, switch to another theme first and
run `sudo pacman -R pixora-dusk`.

## Build from the release tag

With Git and base-devel installed, inspect the [PKGBUILD](pixora-dusk/PKGBUILD)
and run as a regular user from the checkout root.

```sh
cd aur/pixora-dusk
makepkg -s
```

The recipe builds the tagged source. To prepare a new version, update
`pkgver` and `pkgrel` and regenerate metadata with `makepkg --printsrcinfo > .SRCINFO`.
When the recipe still points to a previous release, CI builds the checked-out
commit as a snapshot such as `0.1.0.r22.gd4a0409c17b8-1`. The suffix records
the number of commits since the tag and the abbreviated commit ID. A new
release recipe keeps its version so its package can be tested before tagging.

The original [icon-only recipe](pixora-icons-git/PKGBUILD) belongs to upstream.
This fork does not publish to the AUR.
