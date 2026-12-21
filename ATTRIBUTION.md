# Pixora Dusk credits and licenses

This fork builds on [Pixora Icons by tsora1603 and contributors](https://github.com/tsora1603/pixora-icons).
Pixora Dusk adds and revises icons, aliases, Plasma components, wallpapers,
desktop styles, installation tools and documentation. Development included AI assistance.

## Artwork and default license

[Creative Commons Attribution 4.0 International](LICENSE.md) covers Pixora artwork,
including the icons reused for window buttons and the splash mark. It is also
the default for files without a more specific notice. See the [original project](https://github.com/tsora1603/pixora-icons)
for upstream history. [DeltaPixel](https://github.com/MrDeltaMan/DeltaPixel-Theme)
was a design inspiration.

Some foundational artwork derives from [Tux on Pixels by maxtron95](https://github.com/maxtron95/tuxonpixels-icon-theme),
published under [CC0 1.0](LICENSES/CC0-1.0.txt).

## Code with separate notices

File-level SPDX identifiers take precedence over the default. Mixed packages
contain separately licensed files. Their metadata lists both licenses.

* The [Dusk Zsh profile](extras/zsh/p10k-dusk.zsh) is based on the
  [Powerlevel10k lean configuration](https://github.com/romkatv/powerlevel10k/blob/master/config/p10k-lean.zsh).
  It includes the upstream copyright notices and MIT license.
* [GNU GPL version 2 or later](LICENSES/GPL-2.0-or-later.txt) covers the
  [Pixora Focus effect](kde/kwin/effects/pixorafocus/), the
  [logout shell](kde/plasma/shells/org.pixora.dusk/), and QML files in mixed
  packages including [Splash.qml](kde/plasma/look-and-feel/org.pixora.dusk/contents/splash/Splash.qml),
  [PixelClock.qml](kde/plasma/wallpapers/org.pixora.twilight/contents/ui/PixelClock.qml),
  the [login wallpaper QML](kde/plasma/wallpapers/org.pixora.login/contents/ui/)
  and [Daycycle.qml](kde/plasma/wallpapers/org.pixora.daycycle/contents/ui/Daycycle.qml).
* The [desktop package recipe](aur/pixora-dusk/PKGBUILD),
  [standalone icon recipe](aur/pixora-dusk-icons/PKGBUILD) and
  [upstream AUR recipe](aur/pixora-icons-git/PKGBUILD) carry a
  [GNU GPL version 3 or later](LICENSES/GPL-3.0-or-later.txt) notice.
  The upstream recipe packages the icons separately.

KDE and Qt components are loaded from the system. The example typeface,
DepartureMono Nerd Font, is also a system dependency. Font files are not bundled.
