# Personalize Pixora Dusk

Open **Colors** in the Theme Manager to change the KDE color scheme and
accent. **Wallpaper** controls the background and animations. **Alt + Tab**
controls the window switcher. Changing colors leaves both of those choices
alone.

## Compare colors

![Theme Manager comparing Pixora Dusk on the left with Mint on the right](../kde/manager-colors.png)

Choose **Pixora Dusk** for blue selections, **Pixora Mint** for teal or
**Pixora Ember** for warm red. Click a file in the sample list and drag
the slider to see how the selection changes. The left side shows the
current colors when the manager recognizes your scheme. Otherwise the
label reads **Pixora Dusk** and that scheme serves as the reference.
The slider appears when the two previews differ.

Choose a swatch or open **Custom** to preview your own KDE accent.
**Use scheme** returns to the built-in color. Plasma calculates the final
selection color and contrast when it applies a custom accent. Choose
**Apply** to review the changes before confirming.

The restore button at the bottom left offers **Restore accent** or
**Restore color scheme**. When both are available, open **Restore previous**
and choose which one to undo. Pixora checks for external edits before it
restores a value.

## Switch between light and dark

Open **Colors → Schedule**. Enable switching, select two different local times and choose a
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

### Dolphin's built-in colors

If Dolphin shows a row of folder icons when you right-click a folder,
choose a color there or open **Other** for more choices. Pixora supports
all nine colors in both folder shapes. They stay fixed when you change
your KDE accent. Choose the default folder icon to follow the theme again.
If you created a custom folder theme with an older Theme Manager, reapply
your folder settings in **Icons** after updating the manager.

### Optional Pixora menu

Choose **Icons → Add Dolphin menu** and review the change. Right-click a single
local folder you own and choose **Pixora folder color**. Reopen Dolphin if
the menu has not appeared yet. The action sets the folder icon in
`.directory`. Choosing **Restore previous icon** on the same path restores
the prior icon and preserves unrelated view settings. Restore before moving
a folder to another path or machine.

The action stores generated SVGs in `$XDG_DATA_HOME/pixora/folder-icons`
and original metadata in `$XDG_STATE_HOME/pixora/folder-icons`. It refuses
ambiguous icon entries, symbolic links and conflicting icon edits. Removing
the menu with **Icons → Remove Dolphin menu** leaves colored folders and their data intact.

Both integrations reference the extracted Pixora directory. Turn them off
before moving that directory. A full uninstall removes the unchanged menu
and login entries. The default XDG roots are `~/.config`, `~/.local/share`
and `~/.local/state`.

## Share your preferences

**Configuration → Export configuration** saves your choices in a local JSON file. It includes
the manager preset, monitor numbers, folder and drive styles, named color
pairs, accent, schedule, integration choices, language, update preferences,
component selection and [launcher icon assignments](icon-browser.md).
Launcher and artwork IDs identify assigned icons. Inspect these IDs and
custom names before sharing. Folder paths, launcher commands, backups and
individual folder overrides stay local.

Choose **Configuration → Load configuration** to review the file.
Manager controls and the next Setup selection are prefilled. You still
choose when to apply those controls or install anything. Confirmed accents,
integrations, launcher assignments and preferences take effect directly.
Enabling automatic online checks requires a separate confirmation.

The selected displays must exist on this machine. If a target launcher or
drawing is unavailable, uncheck **Import application icons** and review
again. Existing assignments to other applications and color pairs with
the same name are preserved.

**Configuration → Export design only** saves a smaller file with the basic
desktop choices. **Load configuration** also recognizes older design files.
It fills in the controls so you can check each page or use **Apply selection**
to review them together. The saved scheme, wallpaper and switcher remain
independently editable.
