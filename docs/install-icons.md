# Pixora Dusk icons

This standalone set includes the original Pixora icons, the additions from
[Pixora Dusk](https://github.com/RaptusBlaze/pixora-dusk) and three variants.
Keep the directories together. **Pixora Dark** shares its drawings with
**Pixora** and **Pixora Accent** inherits Pixora's icons.

Dolphin's nine folder colors stay fixed
when the KDE accent changes. Choose the default folder icon to follow
the theme again.

## Install for your account

Extract `pixora-dusk-icons.tar.gz` with your archive manager or run
`tar -xzf pixora-dusk-icons.tar.gz`. Open the extracted `pixora-dusk-icons/`
folder. If you have the desktop archive or source checkout, open its root.
You can [install manually](#manual-installation) or use a launcher below.

For a graphical installation, run **Pixora-Icons.sh** from the extracted
directory. It uses KDialog or Zenity, confirms the destination and starts
the same copy operation as the terminal installer. You can then remove
the extracted folder. On Plasma you can open the icon settings directly.

Run `./scripts/install.sh` with Bash and GNU coreutils. Choose **2** to copy
all three themes. You can then remove the extracted directory. Choose **1**
to link the themes if you intend to keep the source directory in place.

The installer writes only to `${XDG_DATA_HOME:-$HOME/.local/share}/icons/`.

## Manual installation

You only need a file manager. No scripts, administrator access, Plasma
installation or Theme Manager are required.

1. In Dolphin, press **Ctrl+L**, enter `~/.local/share/icons/` and press
   **Enter**. Create missing folders if needed. **Ctrl+H** shows hidden
   folders such as `.local`. If you set `XDG_DATA_HOME`, use its `icons/`
   folder instead.
2. If `pixora`, `pixora-dark` or `pixora-accent` already exists there,
   move the existing folders or links to a separate backup folder first.
   Keep any custom overrides. Avoid merging two versions.
3. Copy **pixora**, **pixora-dark** and **pixora-accent** together from
   the extracted folder into `icons/`. Preserve symbolic links. The three
   names must sit directly inside `icons/`, with no enclosing archive folder.
4. Open `pixora/index.theme` and check that `pixora-dark/scalable/` shows
   the same drawings as `pixora/scalable/`. If it is broken, extract again
   with a tool that preserves Linux links and copy all three folders together.
5. Reopen your desktop settings and [choose a variant](#choose-a-variant).
   You can now delete the extracted download.

For a manual update, repeat these steps with the new archive. To undo,
switch to a different icon theme, move the three copies out of `icons/`
and put your backup back in place. Manual copies have no automatic backup.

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

For installer updates, rerun the installer from a fresh download or update your linked
checkout. To uninstall, select a different icon theme, then remove only the
`pixora`, `pixora-dark` and `pixora-accent` directories or links you installed.

## Credits

Based on [Pixora Icons by tsora1603 and contributors](https://github.com/tsora1603/pixora-icons).
Pixora Dusk adds and revises artwork and aliases. The icons are licensed
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Some artwork derives from [Tux on Pixels by maxtron95](https://github.com/maxtron95/tuxonpixels-icon-theme)
under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
