# Pixora Dusk for Plasma 6

[Screenshot gallery](GALLERY.md) · [Installation](#installation) · [Icon gallery](../ICONS.md)

![Pixora Dusk desktop with the launcher, floating panel and a Dolphin transfer](desktop.png)

Install Pixora Dark first. This package uses Plasma 6 and KWin's Aurorae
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
Keep the checkout in place while using the application menu entry.

The language selector at the bottom of the sidebar follows your system’s
preferred languages, with English as the fallback. Choose **Deutsch** or
**English** to switch immediately and remember your choice. This only
changes the manager.

![Pixora Theme Manager with live wallpaper controls](manager.png)

Run `python3 -B scripts/theme-manager.py` with PySide6 and KDE Plasma 6.
To add it to the application menu, run `scripts/install-manager.sh` from
a permanent checkout. The launcher points to this checkout.

### Review and apply

**Packages** lists the local files, installed versions that differ from
the checkout, and missing KDE tools. Choose **Activate Pixora Dusk** for
the default desktop settings. This installs the appearance packages
and selects the global theme, icons, colors,
Plasma style, cursor, window decoration, splash, switcher and day cycle.
Missing icon themes are linked from the checkout when needed. Existing
icon overrides are preserved. The panel layout and login screen stay
unchanged. Some settings take effect at the next login.

The wallpaper page controls which screens participate. The default
activation uses the checked displays, or all connected screens on a
fresh installation with no selection. Konsole and Kitty are optional in
the review dialog. **Update packages** only updates files.

Each appearance page can be applied independently. The day cycle and
Pixora splash use their actual QML. Select a color scheme, try a font
size, click the example tabs or switch windows in the preview. The
terminal samples use the project palettes. The thumbnail grid uses
sample images so your open windows stay private.

**Extras** lets you set up [Neovim with LazyVim](#neovim), the [Kitty
watcher, appearance profile and tab bar](#kitty-extras) and the
[Powerlevel10k prompt](#powerlevel10k) independently.
Activating the desktop or loading a preset leaves your editor selection alone.

Review the proposed changes before confirming. Cancel leaves the
desktop untouched. If a reviewed setting or package changes, reopen the
preview. **Restore previous** restores the saved selection for that
page or the checked monitors with a backup. A failed operation may
leave earlier steps applied. Review the current state before retrying.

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

Original files retain their names. Dusk folders use the prefix
`pixora-dusk-folder` in the places directories. The seven Dusk drive
icons use `pixora-dusk-drive-*` in devices. The Dusk unmounted badge
is a separate status icon.

### Presets

Choose **Presets → Export selection** to save the configured choices in
a JSON file. The menu includes switches for the terminal profiles.
**Load preset** populates the controls without changing Plasma.
**Apply selection** reviews the chosen settings together with the
Pixora desktop defaults. Check the monitor numbers when moving between
machines. Presets contain screen numbers and choices, never commands,
backup files or the contents of your terminal configuration.

### Uninstall local packages

Open **Packages → Uninstall local packages**. The preview lists settings
to restore, package backups to put back, files to remove and items to
keep. The manager checks its records in `$XDG_STATE_HOME/pixora/`
(normally `~/.local/state/pixora/`). It stores settings in
`settings.json` and file paths and fingerprints in `packages.json`.
Locally edited files, external changes and recognized active dependencies
are kept. Switch away from remaining Pixora components and remove any
widgets that still use them before running cleanup again.

Older installations have no receipt. Select the additional cleanup
option to include exact matches to this checkout and matching links.
Review the list carefully, especially the application launcher and icon
themes. Unmatched files, separate system packages, custom icon overrides,
presets and backup directories remain. The optional login, logout and
standalone Kvantum integrations have their own setup instructions.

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

![Twilight lock screen with a pixel clock and date over the lake](lock.png)

The installer also adds **Pixora Twilight** (German **Pixora Abendhimmel**)
to Plasma's wallpaper picker. In System Settings → Screen Locking, choose
it as the wallpaper type. It follows the screen orientation and adds a
dim overlay and optional twinkling stars. Enable **Panorama** for the
landscape-left and portrait-right arrangement above. Keep the four Pixora
wallpaper packages installed alongside the plugin.

For the **Pixel clock**, enable that option in the lock wallpaper settings
and set Plasma's own **Show clock** to **Never** to avoid a second clock.
Twilight uses KDE's fixed-width font and local date and time formats.
The preview uses DepartureMono Nerd Font. The clock is part of the
wallpaper, so it fades into the background when Plasma blurs the scene
for the unlock prompt. Plasma provides the unlock form and media controls.

To switch back, turn off **Pixel clock** and set **Show clock** to **Always**.
The wallpaper clock defaults to off and has separate settings on the
desktop. The login and logout screens do not use this clock.

## Login screen

![Pixora Dawn with Plasma Login controls and a sample account](login.png)

**Pixora Dawn** pairs the evening logout scene with sunrise over the lake.
KDE's image plugin selects the [landscape](wallpapers/PixoraDawn/contents/images/3840x2160.png)
or [portrait](wallpapers/PixoraDawn/contents/images/1080x1920.png) composition for each display.
The [landscape SVG](artwork/dawn.svg) and [portrait SVG](artwork/dawn-portrait.svg)
use the panorama generation and export scripts.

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

The installer places static images, a small Pixora icon set and the Plasma
style in the greeter account. It sets the palette, clock and wallpaper.
Plasma owns the form, authentication, sessions and power actions. This
command leaves the display manager running. It does not configure SDDM.

To restore the previous appearance, use the same checkout and run
`sudo /usr/bin/python3 -I scripts/install-login.py --restore`. The installer
keeps a `.pixora-before` copy beside each changed configuration file and
refuses to overwrite later edits. Restoration leaves the static files in
the greeter account for reuse.

The preview renders KDE's controls with a fixed clock, a sample account
and a read-only password field. The real layout, background blur, available
actions and avatar depend on Plasma and the machine. To inspect a staged
installation without privileges, use `python3 scripts/install-login.py --stage DIR --pixel-font`
with an empty directory.

## Logout screen

![Pixora session menu with sleep, restart, shutdown, logout and cancel actions](logout.png)

The logout prompt uses the Pixora sunset, large action tiles and a gold focus
marker. Plasma decides which options are available. It still handles keyboard
navigation, Escape, countdowns, update choices and warnings about other users.
On a pair of landscape and portrait displays the background uses the two
panorama crops. The controls follow the pointer between screens.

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

In the Theme Manager, open **Application style** between **Colors** and
**Plasma style**. Try the editable filename, format selector, slider,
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
Full desktop activation and exported presets use the same style choice.
Older presets keep the current style. If Kvantum is unavailable,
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

The Kitty page previews the terminal and the Neovim status line together.
Choose **A · Plum** for gold and mint, **B · Graphite** for a subtle blue
mode label, or **C · Espresso** for apricot and sage. **Classic** keeps the
original palette shared with Konsole. The selection applies to Pixora Dusk
in Neovim as well. Restart both applications after applying it.

In the Theme Manager, select **Kitty → Apply**. The manager
installs the selected [palette](kitty/themes/) and switches the
theme include in `kitty.conf`. Restart Kitty to see the new colors.
**Restore previous** restores the previous include. The manager
leaves `current-theme.conf` untouched.

If Kitty is installed, `scripts/install-global-theme.sh` registers the
palette without activating it. To install just the palette from the
checkout, copy it into Kitty’s themes directory and use the
[Kitty theme picker](https://sw.kovidgoyal.net/kitty/kittens/themes/).

```sh
dir=${KITTY_CONFIG_DIRECTORY:-${XDG_CONFIG_HOME:-$HOME/.config}/kitty}
install -Dm644 'kde/kitty/themes/Pixora Dusk.conf' "$dir/themes/Pixora Dusk.conf"
kitten themes 'Pixora Dusk'
```

For automatic light and dark themes, use `kitten themes` interactively
and save Pixora Dusk as the dark theme.

### Kitty extras

Select **Extras → Kitty · Neovim opacity → Apply** in the Theme Manager.
Restart Kitty completely. The manager adds `dynamic_background_opacity yes`
and a [watcher](kitty/pixora-nvim.py) to your existing Kitty configuration.
The [dynamic opacity setting](https://sw.kovidgoyal.net/kitty/conf/#opt-kitty.dynamic_background_opacity)
must be enabled at startup. Remote control can stay disabled.

With [shell integration](https://sw.kovidgoyal.net/kitty/shell-integration/)
enabled, starting a local `nvim` makes the whole OS window opaque. The
active tab or split determines opacity. Leaving the editor restores the
previous value, including any manual adjustment. The watcher checks the
foreground process at command launch and on focus changes. Programs inside
SSH or tmux may be invisible to it.

**Extras → Kitty · Appearance** enables Powerline tabs, a cursor trail
and background blur where supported.

**Extras → Kitty · Tab bar** installs [tab_bar.py](kitty/tab_bar.py) and
selects the custom tab bar. Try the sample tabs in the preview. The active
tab has a gold underline. A Nerd Font supplies colored icons for the shell,
Neovim, SSH and Git. A mint book marks pagers including moor, less, more,
bat and delta, even when launched by Git or man in the same foreground
process group. The tab bar only sees local processes.

Orange gears mark Just, Make and Task. For example, `just build` shows
the first recipe name and omits its arguments. A foreground pager or editor
takes priority over the runner. Package managers such as Cargo, npm and pnpm
use a peach package icon. Docker and Podman use a light blue whale.
If multiple tabs show the same runner target, the tab bar adds the directory
name, for example `api · just build` and `web · just build`. Other titles show
the current directory or SSH host. Manual titles take precedence.

A mint dot marks running commands. With Kitty shell integration, a runner
or package manager seen running in a tab leaves a mint ✓ on success or a
coral ✗ on failure if it finishes in an inactive tab. Selecting the tab
clears the result. Commands that finish between redraws may go unseen.
The manager leaves existing unmanaged scripts alone and reports a conflict
if another custom bar is configured.

The tab bar takes precedence over Powerline in either installation order.
Select an extra and choose **Restore previous** to undo just that change.
Restart Kitty or reload its configuration after changing the tab bar.

## Powerlevel10k

Select **Extras → Powerlevel10k · Dusk → Apply** and open a new Zsh shell.
This extra assumes you already load Powerlevel10k and use a Nerd Font.
The [Dusk profile](zsh/p10k-dusk.zsh) uses the terminal palette for the
two-line frame, Git changes, SSH context, background jobs and VPN indicators.
It works independently of Kitty. NetworkManager supplies the Proton VPN
server name when available. Each shell caches the result for five seconds
and refreshes it on the next VPN prompt. Tailscale alone needs no query.

The manager installs `~/.p10k-dusk.zsh` and switches one recognizable
profile line such as `source ~/.p10k.zsh` in `${ZDOTDIR:-$HOME}/.zshrc`.
It leaves your previous profile intact. **Restore previous** restores
that line and removes the unchanged Dusk copy. The manager reports a
conflict for symlinked startup files, ambiguous profile lines and
unmanaged Dusk files. It does not update your dotfile repository.

## Neovim

![Lua in Neovim with Tree-sitter, a gold cursor and a sky-blue status line](neovim.png)

The [Pixora Dusk color scheme](nvim/site/colors/pixora-dusk.lua) uses ivory
text on plum, mint types, green strings and violet keywords. It covers
Tree-sitter, LSP diagnostics, diffs and all 16 terminal colors. The editor
and Kitty share the same background (`#211e29`). The optional
[Kitty watcher](#kitty-extras) keeps Neovim opaque in a translucent terminal.
It needs no plugins. Run this from the checkout root for a read-only preview in a
true-color terminal.

```sh
nvim --clean -n -R --cmd 'set runtimepath^=kde/nvim/site' \
  +'set termguicolors' +'colorscheme pixora-dusk' kde/nvim/site/colors/pixora-dusk.lua
```

### LazyVim

Choose **Extras → Neovim · LazyVim → Apply** in the Theme Manager, review
the paths and restart Neovim. This works with the standard LazyVim
layout where `lua/config/lazy.lua` imports `plugins`. The manager installs
the scheme and adds [a separate plugin file](lazyvim/zz-pixora-dusk.lua)
under `~/.config/nvim/lua/plugins/`. **Restore previous** removes only
that file. Your previous choice takes effect on the next start. The
manager keeps edited files and skips symlinked plugin directories.

Lualine automatically loads the [matching status line](nvim/site/lua/lualine/themes/pixora-dusk.lua).
The manager stores the variant in `$XDG_DATA_HOME/nvim/pixora/terminal-variant`
(default `~/.local/share/nvim/pixora/terminal-variant`). To override it in Neovim,
set `vim.g.pixora_dusk_variant` to `"plum"`, `"graphite"`, `"espresso"` or
`"classic"` before loading the scheme.

### Standalone Neovim

`scripts/install-global-theme.sh` installs the scheme without enabling it.
To install just the editor theme, run

```sh
dir=${XDG_DATA_HOME:-$HOME/.local/share}/nvim/site/colors
install -Dm644 kde/nvim/site/colors/pixora-dusk.lua "$dir/pixora-dusk.lua"
```

Use `:colorscheme pixora-dusk` for one session. To keep it, add these lines
to `init.lua`.

```lua
vim.opt.termguicolors = true
vim.cmd.colorscheme("pixora-dusk")
```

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

Run from the repository root to install for your user and then activate.

```sh
scripts/install-global-theme.sh
plasma-apply-lookandfeel -a org.pixora.dusk
```

Run `scripts/install-global-theme.sh --dry-run` to inspect destinations
without writing files. The installer uses Python 3.10 or later.
It checks all package destinations before copying and skips
identical packages. To update, use `scripts/install-global-theme.sh --update`.
It copies differing Pixora packages to a unique backup
directory named `pixora-backup-*` under the data directory and prints
its location. Keep this directory if you have local customizations.
It preserves Pixora Dark overrides and links the pointer theme into
`~/.icons/PixoraDusk` for Xcursor. Activation changes appearance settings
for your session. The system login screen has its own [optional installer](#login-screen).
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
