# Personalize Pixora Dusk

Open **Personalize …** in the Theme Manager. The slider compares the current
manager selection and the proposed design on the same sample window. The
preview uses Pixora wallpaper artwork and color files. Plasma calculates the
final selection color and contrast when it applies a custom accent.

## Choose a design

| Profile | Color scheme | Wallpaper | Alt + Tab |
| --- | --- | --- | --- |
| Dusk Classic | Pixora Dusk | Animated, follows local time | Pixora Dusk |
| Dusk Minimal | Pixora Mint | Still dusk scene | Thumbnail grid |
| Dusk Colorful | Pixora Ember | Animated dawn scene | Pixora Dusk |

Choose displays on the wallpaper page first. If you have no active Pixora
wallpapers and have left the display selection untouched, the profiles use
all detected displays. Check the list of monitors under **Review changes…**.
Install the Plasma theme and wallpaper components in Setup if they are missing.

Choose a swatch or open **Custom…** to preview a KDE accent. **Use scheme**
returns to the color built into the scheme. Use **Current selection** to
change just the accent or the optional integrations. Applying a design leaves
terminal choices, installed components and panel layouts alone.

**Restore accent…** reviews the original KDE value. The individual color,
wallpaper and Alt + Tab pages also offer restore actions. Pixora stops if a
setting it manages has changed elsewhere.

## Switch between light and dark

Enable automatic switching, select two different local times and choose a
dark scheme. During the light interval the manager uses Breeze Light. An
interval can cross midnight. Both color schemes must be installed. The
wallpaper clock works independently.

Confirming starts a small Python helper and adds a KDE login entry in
`$XDG_CONFIG_HOME/autostart`. The helper checks local time once a minute.
It runs independently of the manager, uses no network and applies a color
scheme on sign-in or a light/dark transition. Turn the option off and
confirm to remove the entry. The helper exits on the next check and leaves
the last scheme in place. Use the color page to restore an earlier scheme.

## Give one folder a color in Dolphin

Enable the Dolphin context menu and review the change. Right-click a single
local folder you own and choose **Pixora folder color**. Reopen Dolphin if
the menu has not appeared yet. The action sets the folder icon in
`.directory`. Choosing **Restore previous icon** on the same path restores
the prior icon and preserves unrelated view settings. Restore before moving
a folder to another path or machine.

The action stores generated SVGs in `$XDG_DATA_HOME/pixora/folder-icons`
and original metadata in `$XDG_STATE_HOME/pixora/folder-icons`. It refuses
ambiguous icon entries, symbolic links and conflicting icon edits. Removing
the menu leaves colored folders and their data intact.

Both integrations reference the extracted Pixora directory. Turn them off
before moving that directory. A full uninstall removes the unchanged menu
and login entries. The default XDG roots are `~/.config`, `~/.local/share`
and `~/.local/state`.

## Share your preferences

**Export…** saves the previewed choices in a local JSON file. It includes
the manager preset, monitor numbers, folder and drive styles, named color
pairs, accent, schedule, integration choices, language, update preferences,
component selection and [launcher icon assignments](icon-browser.md).
Launcher and artwork IDs identify assigned icons. Inspect these IDs and
custom names before sharing. Folder paths, launcher commands, backups and
individual folder overrides stay local.

**Import…** stages the file. Check the preview and review the changes.
Manager controls and the next Setup selection are prefilled. You still
choose when to apply those controls or install anything. Confirmed accents,
integrations, launcher assignments and preferences take effect directly.
Enabling automatic online checks requires a separate confirmation.

The selected displays must exist on this machine. If a target launcher or
drawing is unavailable, uncheck **Import application icons** and review
again. Existing assignments to other applications and color pairs with
the same name are preserved. For a smaller file containing only the basic
design choices, use the separate **Presets** menu.
