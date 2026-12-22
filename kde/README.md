# Pixora Dusk for Plasma 6

[Screenshot gallery](GALLERY.md) · [Installation](#installation) · [Icon gallery](../ICONS.md)

![Pixora Dusk desktop with the launcher, floating panel and a Dolphin transfer](desktop.png)

The [setup assistant](#guided-setup) includes Pixora Dark. For manual
activation, install [Pixora Dark](../README.md#icons-only) first.
This package uses Plasma 6 and KWin's Aurorae
SVG decoration engine. The optional Qt Widgets style requires Kvantum. The ivory and gold cursor
theme includes 36 designs, with animated wait and progress indicators.
Breeze supplies a fallback for unknown cursor names. Run
`node scripts/generate-cursors.mjs` from the repository root to rebuild
the scalable SVG frames and Xcursor files at 16, 24, 32, 48, 64 and 96 px.
The wallpaper is a 3840 × 2160 pixel landscape. Existing per-screen
wallpapers can override this default.

## Theme Manager

**Experimental.** The manager applies changes to your
current Plasma session. Its undo history covers changes it made itself.
Keep the AppImage or the extracted folder in place while using the menu entry.

The language selector at the bottom of the sidebar follows your system’s
preferred languages, with English as the fallback. Choose **Deutsch** or
**English** to switch immediately and remember your choice. This only
changes the manager.

![Pixora Theme Manager with live wallpaper controls](manager.png)

### First launch

On Linux x86-64, download the [AppImage](../docs/appimage.md), allow
execution and open it. This is the Theme Manager with its
own Python and Qt. First launch opens the setup assistant. Later launches
open the manager directly. Adding the menu entry moves the AppImage to
`~/Applications/` on confirmation. You can choose a different folder or
keep the file in place. The menu points to this same file.

#### From the desktop archive or a checkout

On Plasma 6 with Python 3.10+, run `python3 -B scripts/theme-manager.py` or
open [Pixora-Setup.sh](../Pixora-Setup.sh) to go straight to the built-in
assistant. Leave **Add Theme Manager to the application menu** checked in
setup, or run `scripts/install-manager.sh` later from a permanent checkout.

These source launchers use the same Python environment selection. The
manager first checks the active Python for PySide6 with Qt Quick Widgets,
Qt Network and Qt SVG. If available, startup works offline and creates no virtual
environment. Otherwise the manager looks for its cached environment.

If needed, the manager asks before downloading PySide6 Essentials and
Shiboken from PyPI (about 85 MB). It uses Python's `venv` module and runs
pip inside the new environment. The system Python and the checkout stay
unchanged. You can cancel before downloading. If your distribution provides
`venv` separately, install its `python3-venv` package or the distribution's
PySide6 packages. To use Pixora offline from the start, install PySide6
with Qt Quick Widgets and Qt SVG in advance.

The private environment lives in `$XDG_CACHE_HOME/pixora/manager-<python-tag>`,
usually under `~/.cache/pixora/`. Later launches reuse it offline. Clearing
that cache or changing Python minor versions may trigger a new download
prompt. You can delete the corresponding `manager-<python-tag>` directory
after closing the manager. Your installed themes, choices and backups remain.

Plasma tools and optional programs such as Kvantum are system components.
With Qt from PyPI, the manager can run without the native KDE QML plugins.
In that case it shows a rendered splash preview and simplified interactive
Plasma style and Alt+Tab previews. Use your distribution's PySide6 packages
for integration with the installed Qt plugins.

### Guided setup

![Pixora Dusk setup assistant with the desktop components selected](setup.png)

Open the AppImage for the first time, or run [Pixora-Setup.sh](../Pixora-Setup.sh)
from the extracted source tree. You can reopen the assistant from
**Packages → Choose components**. Select **Deutsch** or **English** at the top.

- **KDE desktop** is the default for a fresh installation. It includes the
  three icon themes, Plasma style, colors, splash screen, window frames,
  cursors and wallpapers.
- **Icons only** copies Pixora, Pixora Dark and Pixora Accent into your user
  icon directory.
- **Customize** opens the component list. Pick individual items or add
  widgets, Kvantum and application integrations.

For an existing installation, the assistant opens the component list directly.
Pixora plans an installation or update for the selected components.
Unchecking a component keeps its files. **Deactivate or uninstall** opens
**Packages** without saving pending choices. Select a component to review
restoring its previous settings or removing its files. To **Repair** or **Reinstall**
a component, select it under **Packages → Details**.
Existing icon links to this checkout are kept. If you have local icon
overrides, **Continue without Icons** lets you review the other components.
Confirming saves the reduced selection for future updates. To replace the
whole icon folder and back up your overrides, use the
[standalone installer](../docs/install-icons.md).

Choose **Review selection** to check destinations and estimated space for
new files and backups. Missing tools for later activation are listed separately.
Go **Back** to change the selection. **Install** adds new files.
**Apply changes** also backs up and replaces files. If the files already
match, **Save selection** records your choices.
The installer checks the preview again before changing any packages.
The completion page offers activation review for supported components,
System Settings when available, and **Later**. You can also open
**Packages → More actions → Activate selection** at any time.

Selecting **LazyVim** also selects Neovim and enables Pixora on the next
start of a compatible LazyVim configuration. **Register file types** updates
the user MIME database. The Kitty and Powerlevel10k options copy palettes
and a profile. Use the Kitty and Extras pages to enable them.

### Review and apply

**Packages** compares each installed component with the source above the list.
Select a row to install or update that component. Double-click to inspect files
and missing tools. Batch updates [keep your local changes](../docs/maintenance.md#keep-your-changes)
and show which components they skip. **Online updates** offers
[stable and development builds](../docs/maintenance.md). After checking, you
can switch between local and online files under **Source**.
Open **More actions** to update the saved selection locally, manage backups,
run [Diagnostics and repair](../docs/diagnostics.md) or
[uninstall local packages](#uninstall-local-packages).

Choose **More actions → Activate selection** to review desktop changes for the selected
components. The panel layout and login screen stay unchanged.
Some settings take effect at the next login.

Without a saved selection, **Activate Pixora Dusk** installs the default
packages and selects the global theme, icons, colors, Plasma style, cursor,
window decoration, splash, switcher and day cycle. It links missing icon
themes from the checkout when needed and preserves local icon overrides.

The wallpaper page controls which screens participate. The default
activation uses the checked displays, or all connected screens on a
fresh installation with no selection. Konsole and Kitty are optional in
the review dialog when selected. Unchecking a component in **Choose components**
stops future updates for it and keeps its files in place.

Each appearance page can be applied independently. The day cycle uses
the wallpaper's own QML. Select a color scheme, try a font
size, click the example tabs or switch windows in the preview. The
terminal samples use the project palettes. The thumbnail grid uses
sample images so your open windows stay private.

![Theme Manager comparing Pixora Dusk and Pixora Mint in the same file list](manager-colors.png)

In **Colors → Color scheme**, try Pixora Dusk, Pixora Mint or Pixora Ember.
Drag the slider to compare the colors before and after the change. Your
wallpaper and Alt+Tab switcher stay as they are. Under **KDE accent**,
choose **Use scheme** to follow the scheme or pick a custom color.
**Schedule** lets you
[switch between light and dark colors](../docs/personalization.md).

On **Icons**, choose **Browse icons** to
[search the catalog and change individual application icons](../docs/icon-browser.md).

**Extras** lets you set up [Neovim with LazyVim](#neovim), the [Kitty
watcher, appearance profile and tab bar](../extras/README.md#kitty-extras) and the
[Powerlevel10k prompt](#powerlevel10k) independently.
Your editor settings stay in place when you activate the desktop or load
a configuration.

Review the proposed changes before confirming. Cancel leaves the
desktop untouched. If a reviewed setting or package changes, reopen the
preview. **Restore previous** restores the saved selection for that
page or the checked monitors with a backup. On **Colors**, you can choose
**Restore color scheme** and **Restore accent** independently. If both are
available, open **Restore previous** to choose one. A failure during desktop
activation can leave earlier settings applied. Review the state before retrying.

### Restore package backups

Before replacing packages, the installer stages the new files and checks
the backup copies. **Packages → More actions → Restore backup** shows the last
group of replacements. Confirm to restore those files. Files added for the first
time, desktop settings and component choices remain in place. If an installed
file or its backup has changed since the update, automatic recovery stops.
The originals are under `$XDG_DATA_HOME/pixora-backup-*`, normally
`~/.local/share/pixora-backup-*`. **Backup history** in the same menu shows
dates, sizes and earlier managed versions. It protects copies still needed
for recovery and can move unused snapshots to the trash.
The [standalone icon installer](../docs/install-icons.md#restore-previous-icons)
prints its own undo command.

### Folders and drives

On **Icons**, choose **Pixora** or **Pixora Dusk** independently for folders
and drives. **Use folder colors** applies the folder palette to the selected
drives. Status lights and the unmounted badge keep their own colors.
**Original colors** uses the selected artwork unchanged.

Choose **Violet · Sky blue**, **Violet · Turquoise** or combine any two
Resurrect 32 colors. Either field can follow the KDE accent. The preview
uses the current palette highlight for that option. **Save …** stores a
named combination in `$XDG_STATE_HOME/pixora/folders.ini`.

**Apply** creates a local theme under `$XDG_DATA_HOME/icons` that inherits
the original icon theme. The Pixora shape uses the same fixed-color
exceptions as Pixora Accent. **Restore previous** restores the original
icon theme. Generated combinations remain available for reuse. Reopen
applications if they still show cached icons.

For a single folder, right-click it in Dolphin and choose one of the
colored icons if available. The [optional Pixora menu](../docs/personalization.md#give-one-folder-a-color-in-dolphin)
also offers its own palette and can restore the previous icon.

Original files retain their names. Dusk folders use the prefix
`pixora-dusk-folder` in the places directories. The seven Dusk drive
icons use `pixora-dusk-drive-*` in devices. The Dusk unmounted badge
is a separate status icon.

<a id="presets"></a>

### Configuration

Open **Configuration** at the bottom of the sidebar. Turn on **Include Konsole**
or **Include Kitty** to add either terminal to your desktop selection.
**Apply selection** lets you review your choices together with the Pixora
desktop defaults.

- **Export design only** saves these choices and monitor numbers in a JSON file.
- **Export configuration** also saves your KDE accent, schedule, folder colors,
  launcher icon assignments, component selection, language and update preferences.
- **Load configuration** opens either file. A design fills in the controls
  without changing Plasma. For a full configuration, review the changes
  before confirming. The manager keeps the design and package choices ready
  for you to apply. Other changes take effect on confirmation.

Check the monitor numbers when
[moving settings between machines](../docs/personalization.md).
The files omit commands, backups and the contents of terminal configurations.

### Uninstall local packages

Open **Packages → More actions → Uninstall local packages**. The preview
lists settings to restore, package backups to put back, files to remove and items to
keep. The manager checks its records in `$XDG_STATE_HOME/pixora/`
(normally `~/.local/state/pixora/`). It stores settings in
`settings.json`, component choices in `components.json` and file paths
and fingerprints in `packages.json`. Cleanup keeps your component choices.
Locally edited files, external changes and recognized active dependencies
are kept. Switch away from remaining Pixora components and remove any
widgets that still use them before running cleanup again.

Older installations have no receipt. Select the additional cleanup
option to include exact matches to this checkout and matching links.
Review the list carefully, especially the application launcher and icon
themes. Unmatched files, separate system packages, custom icon overrides,
exported configurations and backup directories remain. The optional login,
logout and standalone Kvantum integrations have their own setup instructions.

## Day cycle

![Pixora lake at dawn, midday, dusk and night](daycycle.png)

Choose the Pixora day cycle wallpaper in Plasma. Automatic mode uses
local time with dawn at 05:00, daylight at 09:00, dusk at 17:00 and
night at 21:00. Each phase can also be selected manually. Toggle
moving clouds and twinkling stars separately from the clock schedule.
Enable **Panorama across displays** on each participating desktop and choose
the same time of day. The preview uses all connected outputs in Plasma’s
arrangement, including screens with other wallpapers. Day Cycle estimates
relative physical sizes from Qt’s pixel densities, falling back to logical
coordinates if measurements are unavailable. A shared, uniformly scaled
landscape supports wide, stacked, offset and rotated displays.

Drag display tiles in the preview to align the scenery, then choose **Save
layout for all displays**. This saves only the crop offsets for the current
output names and geometry in `$XDG_CONFIG_HOME/pixora-daycycle.ini`
(default `~/.config/pixora-daycycle.ini`). Changes reach the wallpapers
within two seconds. To remove corrections, reset and save the layout again.
Plasma’s own display positions are unaffected. Apply wallpaper options in
Plasma as usual. The original centered 2560 × 1440 + 1080 × 1920 pair
also retains its landscape alignment controls.

Regenerate the artwork with `python3 scripts/generate-daycycle.py`
using Pillow and rsvg-convert.

## Portrait and panoramic wallpapers

Choose **Pixora Dusk Portrait** for a standalone 1080 × 1920 sunset.
For a continuous lake view, select **Pixora Dusk Panorama Left** on the
2560 × 1440 display and **Pixora Dusk Panorama Right** on the 1080 × 1920
display. The two crops share a 3640 × 1920 canvas. At 100% scaling the left
screen starts at (0, 247) and the right screen at (2560, 0).

![Panorama across the two displays](panorama.png)

The [panorama](artwork/panorama.svg) uses a 455 × 240 grid and the
[portrait](artwork/portrait.svg) a 216 × 384 grid. Each SVG groups the
pixel paths by scene layer. Run `bash scripts/render-wallpapers.sh` from
the repository root to export the PNGs with librsvg and ImageMagick.
Running `node scripts/generate-wallpapers.mjs` rebuilds both SVGs from
the drawing code and overwrites any direct SVG edits.

## Session startup

![Pixora Dawn during the fourth Plasma startup stage](splash.png)

The sunrise brightens as Plasma reports progress. The six segments
track actual startup stages. The animation follows KDE's motion setting.
Both orientations use the Pixora Dawn wallpaper package.

## Lock screen

![Pixora lock screen with the pixel clock above the moonlit lake](lock.png)

Install **Wallpapers** and choose **Pixora Lock Screen** (German **Pixora
Sperrbildschirm**) as the wallpaper type in System Settings → Screen Locking.
Existing **Pixora Twilight** installations keep the same plugin ID, pixel
clock and animation settings after updating.

**Automatic (local time)** follows the [day cycle](#day-cycle) by default,
including while the screen stays locked. Choose **Dusk** to keep the previous
sunset, or pick another fixed scene. The lock screen and desktop each have
their own selection. Turning off **Animate clouds and stars** keeps the
scheduled changes. **Panorama** uses the saved display arrangement and crop
adjustments from Day Cycle. Keep the Day Cycle package installed.

For the **Pixel clock**, enable that option in the lock wallpaper settings
and set Plasma's own **Show clock** to **Never** to avoid a second clock.
The pixel clock uses KDE's fixed-width font and local date and time formats.
The preview uses DepartureMono Nerd Font. The clock is part of the
wallpaper, so it fades into the background when Plasma blurs the scene
for the unlock prompt. Plasma provides the unlock form and media controls.

To switch back, turn off **Pixel clock** and set **Show clock** to **Always**.
The wallpaper clock defaults to off and has separate settings on the
desktop. The login and logout screens do not use this clock.

## Login screen

![Pixora Login at dawn with Plasma Login controls and a sample account](login.png)

**Pixora Login** follows the same local time as the desktop, lock screen and
logout prompt. The lake changes at 05:00 (dawn), 09:00 (day), 17:00 (dusk)
and 21:00 (night), including while the screen is waiting for sign-in.
Portrait displays use a separate composition.

This optional installation targets **KDE Plasma Login 6.8**, with the
`plasmalogin` account under `/var/lib/plasmalogin` and an existing
`/etc/plasmalogin.conf`. It applies to all users at the next login screen.
Run the following from the repository root.

```sh
sudo /usr/bin/python3 -I scripts/install-login.py --install --pixel-font
```

The preview uses **DepartureMono Nerd Font** at 9 pt, with larger sizes
for the clock and date. Plasma Login shares the greeter font across the
clock, user names, prompts and buttons. Install the font system-wide so
the greeter can find it. Your desktop font stays unchanged.

The same command upgrades an existing Pixora installation and keeps its
original backup. Omit `--pixel-font` to use the original greeter font
while keeping Pixora's colors, icons and wallpaper.

For a fixed sunrise, add `--static` to the install command. This uses KDE's
image plugin with the original Pixora Dawn [landscape](wallpapers/PixoraDawn/contents/images/3840x2160.png)
and [portrait](wallpapers/PixoraDawn/contents/images/1080x1920.png) images.
Run the command again without `--static` to switch back to local time.

The installer copies the [wallpaper plugin](plasma/wallpapers/org.pixora.login/)
and its images into the greeter account so the day cycle works before anyone
signs in. It also sets the palette, clock, icons and Plasma style.
Plasma owns the form, authentication, sessions and power actions. This
command leaves the display manager running. It does not configure SDDM.

To restore the previous appearance, use the same checkout and run
`sudo /usr/bin/python3 -I scripts/install-login.py --restore`. The installer
keeps a `.pixora-before` copy beside each changed configuration file and
refuses to overwrite later edits. Restoration leaves the installed artwork
and plugin in the greeter account for reuse.

The preview renders KDE's controls with a fixed clock, a sample account
and a read-only password field. The real layout, background blur, available
actions and avatar depend on Plasma and the machine. To inspect a staged
installation without privileges, use `python3 scripts/install-login.py --stage DIR --pixel-font`
with an empty directory.

## Logout screen

![Pixora session menu with sleep, restart, shutdown, logout and cancel actions](logout.png)

The logout prompt follows the [automatic day cycle](#day-cycle) even if
the desktop or lock screen uses a fixed scene. It changes at 05:00, 09:00,
17:00 and 21:00 local time. Update the **Wallpapers** component to get the
new background if you already enabled Pixora's logout prompt.

The large action tiles have a gold focus marker. Plasma decides which
options are available. It still handles keyboard
navigation, Escape, countdowns, update choices and warnings about other users.
On a pair of landscape and portrait displays the background uses the
Day Cycle panorama. The controls follow the pointer between screens.

On Plasma 6.8 with the standard desktop shell under `/usr/share`, run
`scripts/enable-logout.sh` after installing the theme. It adds a user-level
`org.kde.LogoutPrompt.service` that starts KDE's normal logout greeter with
`PLASMA_DEFAULT_SHELL=org.pixora.dusk` for that process only. The desktop,
lock screen and login manager keep their existing shell settings.

This override persists across global theme changes. Run
`scripts/enable-logout.sh --disable` before removing Pixora to restore the
distribution's prompt. The script refuses to overwrite unrelated service
files. The styling depends on the structure of Plasma's installed QML.
Recheck the preview after Plasma upgrades.

## Panels and controls

![Plasma controls and example task states](controls.png)

![Volume indicator with a segmented pixel bar](volume.png)

Running tasks have a gold line on the panel's outer edge. The active window
also has a blue background. A dashed line marks minimized windows. Coral
signals attention and mint indicates progress. These markers follow the panel
to any screen edge. The preview shows example app icons and states.

The style supplies SVGs for panels, task buttons, separators, tooltips, buttons,
checkboxes, radio buttons, switches, sliders, progress bars, scrollbars, busy
indicators, text fields and list items. It applies to Plasma components such
as the volume popup and the segmented volume and brightness indicators.
Launcher icons and panel layouts remain user settings.

## Application style

![Inactive and active title bars with Pixora controls in a Qt Widgets demo](windows.png)

Active and inactive title bars match the toolbar background. Inactive
windows use lavender-gray buttons, titles and a quieter border. Hovering
over a window button restores its action color.

In the Theme Manager, open **Appearance → Application style**.
Try the editable filename, format selector, slider,
checkbox and reset button. These are working Qt controls. The sample
does not save any files or change the desktop.

Choose **Keep current style** (the default), **Pixora Dusk (Kvantum)**
or **Breeze**. The Pixora option requires the Qt 6 Kvantum plugin.
**Match Colors** takes the accent from the selected KDE scheme when
you apply the style, with Dusk as the fallback. You can also pick Dusk,
Ember or Mint independently. The manager builds the selected variant
from the shared artwork under `$XDG_CONFIG_HOME/Kvantum/`.

**Apply** on this page changes only the application style and its
Kvantum theme. **Restore previous** restores both saved settings.
Full desktop activation and exported designs use the same style choice.
Older designs keep the current style. If Kvantum is unavailable,
full activation falls back to Breeze for an unset or unavailable
Kvantum style. An explicit Kvantum request requires the plugin.

The manager records changes for uninstall and preserves custom Kvantum
files. Applying the global theme directly through Plasma uses Breeze.
For Pixora controls in Qt Widgets applications such as Dolphin, install
Kvantum for Qt 6 and run this after direct Plasma activation.

```sh
scripts/enable-kvantum.sh
```

This installs the style under `$XDG_CONFIG_HOME/Kvantum` (normally
`~/.config/Kvantum`), selects PixoraDusk in Kvantum and sets the KDE
application style. Reopen applications to pick up the change. Select
Breeze in System Settings → Application Style to switch back. Applications
drawing their own controls or using GTK may look different.
Regenerate the SVG with `node scripts/generate-kvantum.mjs`.

### Optional inactive window effect

**Pixora Focus** is installed but disabled by default. To try it, search for
Pixora Focus in System Settings → Desktop Effects. Its settings control
inactive window saturation (45%), brightness (92%) and transition time
(150 ms before KDE animation scaling). It leaves opacity unchanged and
excludes the desktop, panels and Plasma widgets. Disable the effect to
keep the standard Pixora frame and title colors with full-color content.

## Application launcher and system tray

![Example Kickoff menu and volume popup rendered with Plasma components](popups.png)

Kickoff and system tray popups share stepped corners, a plum frame and
thin dividers below the header and above the footer. Blue tabs with a gold line
mark the active page along any screen edge. The same artwork also applies
to other Plasma widgets that use these components. The preview uses sample
favorites and audio devices.

Edit the drawing code in `scripts/generate-plasma.mjs` and run
`node scripts/generate-plasma.mjs` from the repository root to regenerate
the desktop style. Node.js is only needed for artwork changes.

## KRunner

![KRunner search example using Plasma and Milou controls](runner.png)

KRunner uses the shared Plasma dialog and result highlight. A gold
edge marks hovered results, including in other Plasma lists. The
preview uses sample rows and never launches search providers.

## Konsole

![DepartureMono with the Pixora Dusk terminal palette](konsole.png)

Open `konsole --profile PixoraDusk` to try the profile, or choose it in
Konsole settings. It includes normal, intense and faint ANSI colors and
uses DepartureMono Nerd Font at 10 pt. The manager can set the profile
as the default for new windows.

## Kitty

See the [Kitty palettes](../extras/README.md#kitty) and
[tab bar, appearance and Neovim watcher](../extras/README.md#kitty-extras).

## Powerlevel10k

See the [optional Zsh prompt](../extras/README.md#powerlevel10k).

## Neovim

![Lua in Neovim with Tree-sitter, a gold cursor and a sky-blue status line](neovim.png)

See the [color scheme and status line](../extras/README.md#neovim),
[LazyVim setup](../extras/README.md#lazyvim) and
[standalone installation](../extras/README.md#standalone-neovim).

## Notifications

![Dolphin notification with actions](notification.png)
![File transfer in progress](transfer.png)

Plasma 6.8 notification windows use the same dialog frame and header as
other Plasma popups. A gold stripe marks the header, and the frame leaves
space around the text and actions. Transfer notifications use the segmented
Plasma progress bar. The examples use synthetic data rendered with Plasma's
notification applet. Plasma handles urgency, timeouts and the action buttons.

## Alt+Tab window switcher

![Pixora Dusk window grid with example windows](switcher.png)

The global theme selects **Pixora Dusk** as KWin's main task switcher.
To choose it separately, open System Settings → Window Management → Task
Switcher and select it on the Main tab. The alternative shortcut keeps its
own layout. Existing sorting and filters are preserved.

Hold Alt and press Tab or use the arrow keys to move between windows.
The gold line indicates the current selection. Three short dashes mark
minimized windows. The footer shows the selected title and position.
The grid adapts to the screen and scrolls when there are too many rows.
The example uses the installed QML grid with sample titles and icons.

## Desktop widgets

![System dashboard with network, CPU, memory and GPU modules alongside its settings](dashboard.png)

![Custom layout with VRAM, upload history and the memory ring](modules.png)

These examples show two configurations of the same widget. The left side shows
the desktop widget and the right side shows its settings. Sensor readings
are snapshots from a test run.

Two ready-to-use widgets appear in Plasma's **Add Widgets** picker.

- **Pixora GPU and VRAM** shows GPU utilization in lavender and dedicated
  memory usage in mint. The meters stack on narrow widgets. The preset uses
  `gpu/gpu0/usage`. To change adapters, replace this sensor with the usage
  sensor of another GPU. Both meters follow that adapter. A dash indicates
  an unavailable reading.
- **Pixora System Dashboard** combines network history, system load,
  CPU tiles, the memory grid and GPU meters in one frame. The default content size is
  520 × 440. In **Pixora System Dashboard Details**, use the arrows to swap
  modules and the split button to join a module to the preceding row or
  separate it. Matching row numbers indicate a pair. Remove modules with
  the minus button and restore them with **Add module**.
  Choose one or both network directions, RAM and/or swap, a memory pixel
  ring, or individual GPU and VRAM meters. Spacing, dividers, E-core IDs
  and CPU percentages are configurable. **Default layout** restores the
  original arrangement and meters while keeping the CPU preferences.
  Each widget keeps its own configuration when another is added.

The **System load** row shows total CPU usage as a percentage and a
pixel bar. The three load averages show Linux system load over 1, 5 and
15 minutes. They count runnable and uninterruptible tasks and can exceed
the number of logical CPUs. Choose **Total CPU** or **Load averages** to
show only one of these readings. To keep an existing custom layout, use
**Add module** to add the row wherever you want it.

Standard desktop widgets share a stepped frame with a matching blur mask.
For per-core load, select **Pixora Core Grid** in the System Monitor widget's
appearance settings. Each tile shows the sensor value and a ten-segment
meter. The meter turns gold at 70% and coral at 90%.

**Pixora CPU Pixels** uses the same thresholds. Each core's grid adapts
to the tile shape, with more columns in wide tiles and more rows in tall
ones. At least 100 cells fill from the bottom to show the current load.
The dashboard CPU row and standalone face default to **Balanced (1 s)**,
averaging two half-second readings per core. **Calm (2 s)** averages four
readings. **Live** shows each sensor
update, including short peaks. The grid, load colors and percentages
follow the same value. Other modules keep their own update rates.

Enable **Show percentages** to display numeric readings on larger tiles.
This option defaults to off. Tiles too small for the
grid use a single color whose intensity follows the load.

Tiles follow logical CPU numbers. On Intel hybrid systems, enter the CPU
list from `/sys/bus/event_source/devices/cpu_atom/cpus` in **E-core IDs**
in the face settings. Ranges and comma-separated IDs are supported.
E-cores use the same grid as other cores. Their mint border and tinted
background stay visible even when the load turns gold or coral. Leave this
field empty for uniform styling. The list is saved per widget.

Select **Pixora Pixel Ring** to draw the chart in whole square pixels.
The colored arcs show each sensor's share of the sum of the displayed
values. The center displays the first configured total sensor, such as
physical memory usage in percent. Use the same unit for all arc sensors.

**Pixora Memory Grid** uses the physical memory and swap usage sensors
(`memory/physical/used` and `memory/swap/used`). It reads the corresponding
total capacities automatically. Each square represents the same approximate
amount of memory. Bright squares are used, dim squares are free. The legend
shows used and total capacity for each pool. The grid adapts to widget size.

**Pixora Network History** samples download and upload rates twice per
second. In the dashboard or standalone face, choose 30 seconds, 1, 2 or
5 minutes and a fine, medium or coarse grid. The default fine grid shows
one minute in up to 120 columns. Brighter columns mark quarters of the
selected range. The newest sample is on the right. Each direction scales
logarithmically to its peak in the visible range. Narrow or coarse grids
keep the highest reading in each column. The running graph keeps up to
five minutes of history when switching ranges. For the standalone face,
add `network/all/download` and `network/all/upload` as sensors.

KDE saves chart colors and labels per widget. The matching network colors
are mint (`#70dacf`) for downloads and gold (`#fbb954`) for uploads.
For memory, use sky blue (`#8fd3ff`) for RAM and gold for swap. The installer
adds the faces to the selector and leaves existing sensor settings intact.

## Installation

To install with Dolphin, follow the [manual desktop guide](../docs/manual-desktop.md).
It covers the icons, Plasma theme, window borders, cursors and wallpapers
without running a script.

Run from the repository root as your regular user with Python 3.10+.
For the same desktop components as guided setup, run the following commands
and activate the global theme only if you want to change your appearance.

```sh
scripts/install-global-theme.sh --components icons,plasma,frames,cursors,wallpapers
plasma-apply-lookandfeel -a org.pixora.dusk
```

Use `--list-components` to list the available names. Pass a comma-separated
list to `--components` to select any combination of `icons`, `plasma`,
`frames`, `cursors`, `wallpapers`, `widgets`, `konsole`, `kvantum`,
`kitty`, `nvim`, `lazyvim`, `p10k` and `mime`. The Plasma style includes
the images used by its splash and default wallpaper. The cursor package
also adds the Xcursor link `~/.icons/PixoraDusk`.

`--kde-only` selects the KDE resources including widgets and Konsole.
Install Pixora Dark separately for that option. With no saved selection
and no flags, the installer also includes Neovim and detected Kitty palettes.

```sh
scripts/install-global-theme.sh --components icons,kitty --dry-run
scripts/install-global-theme.sh --components icons,kitty
scripts/install-global-theme.sh --update --dry-run
scripts/install-global-theme.sh --update
```

`--dry-run` leaves the disk and the saved selection untouched. A successful
install with `--components` or `--kde-only` saves the selection for the
manager and future commands. Use `--update` to allow replacements after
reviewing the destinations. Identical packages are skipped. The installer
prints the backup location. Preview recovery with
`scripts/install-global-theme.sh --restore-backup --dry-run` and omit
`--dry-run` to [restore the replaced files](#restore-package-backups).

The system login screen has its own [optional installer](#login-screen).
To switch back, select the previous global theme in System Settings and
reselect any individual overrides you had set.

The directory structure mirrors the XDG data directory. Keep the relative
link from the desktop style to the color scheme when packaging the files.
The artwork includes Pixora Icons by tsora1603 and contributors, repurposed
for the window buttons and splash. See [attribution](../ATTRIBUTION.md)
and the [artwork license](../LICENSE.md). Some KDE code carries separate GPL notices.

## Refreshing the previews

Add a local PNG on its own line in this guide using `![Description](name.png)`.
The first image is also featured in the repository README. Each level-two
heading groups the images below it. From the repository root, run

```sh
python3 scripts/update-readme.py --kde-only
python3 scripts/update-readme.py --kde-only --check
```

To render the desktop, controls, launcher and tray, notification, transfer,
Alt+Tab grid, login and lock screens, logout prompt, volume indicator,
day cycle, splash, KRunner, Konsole and manager, run
`scripts/render-previews.sh`. The manager preview requires PySide6.
It renders [sample scenes](../scripts/previews) with the checkout's theme
in a private D-Bus session and updates the gallery. It does not capture
open windows, send desktop notifications or apply the theme. The logout
preview uses a sample profile and has no session actions connected.

The renderer was tested on Plasma 6.8 with Qt 6, the Plasma notifications
applet, the standard Plasma desktop shell, KI18n QML development headers,
a C++17 compiler, pkg-config and dbus-run-session. It uses the applet's bundled QML, which can vary by
Plasma version. Fonts, translations and scaling can also affect the output.
The Qt Widgets demo, dashboard examples, Neovim and panorama are separate PNG
inputs. Replace those files when the corresponding designs change.
