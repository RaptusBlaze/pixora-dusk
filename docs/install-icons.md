# Pixora Dusk icons

This standalone set includes the original Pixora icons, the additions from
[Pixora Dusk](https://github.com/RaptusBlaze/pixora-dusk) and three variants.
Keep the directories together. **Pixora Dark** shares its drawings with
**Pixora** and **Pixora Accent** inherits Pixora's icons.

## Install for your account

Extract the archive with `tar -xzf pixora-dusk-icons.tar.gz` and enter
`pixora-dusk-icons/`. If you already have the source checkout, use its root
instead.

For a graphical installation, run **Pixora-Icons.sh** from the extracted
directory. It uses KDialog or Zenity, confirms the destination and starts
the same copy operation as the terminal installer. You can then remove
the extracted folder. On Plasma you can open the icon settings directly.

Run `./scripts/install.sh` with Bash and GNU coreutils. Choose **2** to copy
all three themes. You can then remove the extracted directory. Choose **1**
to link the themes if you intend to keep the source directory in place.

The installer writes only to `${XDG_DATA_HOME:-$HOME/.local/share}/icons/`.
You can also copy the three directories there manually, preserving symlinks.
No administrator access, Plasma installation or Theme Manager is required.

## Restore previous icons

If a Pixora variant already exists, the installer asks before replacing it.
It prepares all three variants first and saves the previous directories
or links in a hidden `.pixora-backup.*` directory under your user icon
directory. This includes folders with individual overrides. Replacing such
a folder makes its overrides inactive until you restore or reapply them.

Keep the **Undo** command printed at the end. You can also run
`./scripts/install.sh --restore "/absolute/path/to/backup"` from a new
extraction, using the full backup path the installer printed. Confirm with
`y`. This restores the previous set, including any variants that were absent,
and saves the current set in another backup. Restored links still need their
original source directory. The Theme Manager has separate package backups.

## Choose a variant

Open your desktop's icon settings. In Plasma 6, go to **System Settings →
Colors & Themes → Icons**. Selecting an icon theme leaves the rest of the
desktop appearance unchanged.

| Theme | What changes |
| --- | --- |
| Pixora | Uses Breeze and hicolor for missing icons. |
| Pixora Dark | Uses Breeze Dark and hicolor for missing icons. |
| Pixora Accent | Folders follow the accent color in KDE Plasma. |

For updates, rerun the installer from a fresh download or update your linked
checkout. To uninstall, select a different icon theme, then remove only the
`pixora`, `pixora-dark` and `pixora-accent` directories or links you installed.

## Credits

Based on [Pixora Icons by tsora1603 and contributors](https://github.com/tsora1603/pixora-icons).
Pixora Dusk adds and revises artwork and aliases. The icons are licensed
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Some artwork derives from [Tux on Pixels by maxtron95](https://github.com/maxtron95/tuxonpixels-icon-theme)
under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
