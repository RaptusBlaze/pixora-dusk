# Install Pixora Dusk with Dolphin

Use the [desktop archive](https://raptusblaze.github.io/pixora-dusk/pixora-dusk.tar.gz)
for KDE Plasma 6 with Breeze and Aurorae. It includes the icons. You can
install everything below as your regular user without opening an AppImage,
running a shell script or installing Python.

For icons alone, follow the [shorter icon guide](install-icons.md#manual-installation).

## Prepare your folders

1. [Check the download](downloads.md#check-before-opening) and extract
   `pixora-dusk.tar.gz` with an archive manager that preserves symbolic links.
   Open the extracted `pixora-dusk/` folder or the root of your checkout.
2. Open a second Dolphin window. Press **Ctrl+L**, enter `~/.local/share/`
   and press **Enter**. If you have set `XDG_DATA_HOME`, open that directory
   instead. The paths in the right column below start here.
3. Note your current global theme and any individual settings you want to
   restore. Back up existing Pixora files and links outside the destination
   folders, keeping their relative paths. If the Theme Manager already
   manages a component, use **Packages** to update or uninstall it before
   switching installation methods.

## Copy the files

Create missing destination folders. For each row, copy just the named
items from the left into the folder on the right. Keep symbolic links
intact and leave unrelated themes in place. For example, the global
theme should end up at
`~/.local/share/plasma/look-and-feel/org.pixora.dusk/metadata.json`.

| From the extracted folder | Copy into |
| --- | --- |
| `pixora`, `pixora-dark`, `pixora-accent` | `icons/` |
| `kde/color-schemes/PixoraDusk.colors`, `kde/color-schemes/PixoraEmber.colors`, `kde/color-schemes/PixoraMint.colors` | `color-schemes/` |
| `kde/plasma/desktoptheme/pixora-dusk` | `plasma/desktoptheme/` |
| `kde/plasma/look-and-feel/org.pixora.dusk` | `plasma/look-and-feel/` |
| `kde/kwin/tabbox/org.pixora.dusk` | `kwin/tabbox/` |
| `kde/aurorae/themes/Pixora` | `aurorae/themes/` |
| `kde/kwin/effects/pixorafocus` | `kwin/effects/` |
| `kde/icons/PixoraDusk` | `icons/` |
| `kde/wallpapers/PixoraDawn`, `kde/wallpapers/PixoraDusk`, `kde/wallpapers/PixoraDuskPortrait`, `kde/wallpapers/PixoraDuskPanoramaLeft`, `kde/wallpapers/PixoraDuskPanoramaRight` | `wallpapers/` |
| `kde/plasma/wallpapers/org.pixora.daycycle`, `kde/plasma/wallpapers/org.pixora.twilight` | `plasma/wallpapers/` |
| `kde/plasma/shells/org.pixora.dusk` | `plasma/shells/` |

The `colors` link inside `plasma/desktoptheme/pixora-dusk/` should now
open `color-schemes/PixoraDusk.colors`. The `pixora-dark/scalable` link
inside `icons/` should open `pixora/scalable`.

For applications that look for cursors in `~/.icons/`, create a link
there named `PixoraDusk` pointing to the **installed** `icons/PixoraDusk`
folder. In Dolphin, drag the folder into `~/.icons/` and choose **Link Here**.
Skip this step if both icon directories already point to the same location.

## Activate and check

1. Reopen **System Settings → Colors & Themes → Global Theme** and
   select **Pixora Dusk**. Apply the appearance and leave the desktop
   layout unchecked to keep your panels. For individual changes, select
   the desired icons, cursors or Plasma style on their own settings pages.
2. For the changing lake scene, right-click the desktop, open the wallpaper
   settings and choose **Pixora Day Cycle**. Select the automatic time mode.
3. If an item is missing, check the folder names and links, then sign out
   and back in. You can discard the extracted archive after copying.

The [lock screen](../kde/README.md#lock-screen), [logout prompt](../kde/README.md#logout-screen)
and [system login](../kde/README.md#login-screen) have separate activation
steps. Leave `org.pixora.login` out of the per-user folders.
See the [extras guide](../extras/README.md) for individual applications.

## Update or undo

Manual copies have no Theme Manager installation record or automatic backup.
For updates, move the previous Pixora items into a backup folder and repeat
the copy steps. To uninstall, switch to your previous theme, wallpaper and
cursor first. Undo any optional integrations you enabled. Move only the
items you copied out of the destination folders, remove the cursor link
if you created it, then restore your backup and individual settings.
