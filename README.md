# Pixora Dusk

A pixel art desktop for KDE Plasma 6, built on [Pixora Icons](https://github.com/tsora1603/pixora-icons).
The `custom` branch combines a dark Plasma style, stepped window frames,
animated cursors, a system dashboard and a lake that changes with the time of day.

[Install](#install) · [Icon gallery](#icon-gallery) · [Changelog](CHANGELOG.md) · [Licenses](ATTRIBUTION.md)

<!-- dusk:start -->

## Pixora Dusk for Plasma 6

[![Pixora Dusk desktop with the launcher, floating panel and a Dolphin transfer](kde/desktop.png)](kde/GALLERY.md)

[Explore all 19 previews](kde/GALLERY.md) · [Theme guide](kde/README.md) · [Install Pixora Dusk](kde/README.md#installation)

<!-- dusk:end -->

## Install

Tested on **KDE Plasma 6.8**. Use the commands below from a regular user account.
The icon installer prompts before replacing existing Pixora directories,
including partial overrides. Back up local edits first.

| Component | Requirements |
| --- | --- |
| Icon themes | Git, Bash and GNU coreutils on Linux |
| Complete desktop | Plasma 6, Breeze, KWin with Aurorae, `diff` and `plasma-apply-lookandfeel` |
| [Theme Manager](kde/README.md#theme-manager) · **experimental** | Python 3, PySide6 with QtQuickWidgets, `qdbus6` and KDE configuration tools |
| [Application style](kde/README.md#application-style) | Optional Kvantum for Qt 6 |
| [Terminal](kde/README.md#konsole) and pixel clocks | Konsole and DepartureMono Nerd Font for the pictured typography |

```sh
git clone --branch custom https://github.com/RaptusBlaze/pixora-icons.git
cd pixora-icons
./scripts/install.sh
```

Choose **1** to link the checkout and receive icon changes with `git pull`.
Choose **2** to copy the icons and rerun the installer after updates.
For icons alone, select **Pixora**, **Pixora Dark** or **Pixora Accent**
in **System Settings → Colors & Themes → Icons**. Accent follows KDE's
accent color for folders. Reopen apps to refresh cached icons.

### Activate the desktop

```sh
./scripts/install-global-theme.sh
plasma-apply-lookandfeel -a org.pixora.dusk
```

This changes appearance settings for your account. Your panel layout stays
in place. The [login](kde/README.md#login-screen) and [logout](kde/README.md#logout-screen)
screens require separate activation. See the [theme guide](kde/README.md)
for the dynamic panorama, widgets and optional components.

To update, run `git pull --ff-only` and `./scripts/install-global-theme.sh --update`.
The updater prints the backup location for replaced packages. Switch back
through **System Settings → Colors & Themes → Global Theme** and restore
any separately enabled components using the guide.

### Keep a system-wide installation

To override just one icon, skip the installer and link its SVG from the checkout into the matching theme and category. For example, to add Kate to Pixora Dark, run these commands from the repository root.

```sh
dest="${XDG_DATA_HOME:-$HOME/.local/share}/icons/pixora-dark/scalable/apps"
mkdir -p "$dest"
ln -s "$PWD/pixora/scalable/apps/kate.svg" "$dest/kate.svg"
kbuildsycoca6 --noincremental
kiconfinder6 kate
```

### File type icons

Dolphin uses the detected MIME type to select an icon. File previews and launchers with custom icons can take precedence. To register additional file types for your account, run either or both commands from the repository root.

```sh
xdg-mime install --mode user --novendor mime/application-x-safetensors.xml
xdg-mime install --mode user mime/pixora-filetypes.xml
```

The second package adds rules for GGUF, CKPT, ONNX, PyTorch (`.pt`), NumPy (`.npy` and `.npz`), JSON Lines, `.env` and `.sqlite`. Pacman packages (`.pacman`, `.pkg.tar.zst` and `.pkg.tar.xz`) get their own icon. Standard TAR archives show their compression format on the icon. It also gives the Opus MIME type priority for `.opus` files. Python GUI scripts (`.pyw`) use the Python source icon. Python wheels (`.whl`) and ZIP applications (`.pyz` and `.pyzw`) have distinct icons and inherit ZIP archive associations. Python path files (`.pth`) keep their existing associations. To remove these rules, repeat the corresponding command with `uninstall` in place of `install`.

## Icon gallery

Select an icon to open its SVG. The gallery shows artwork added or redesigned on this branch. The alias list includes additional names that point to existing Pixora artwork.

<!-- gallery:start -->

**246 new designs** · **162 aliases**

### Applications

<table>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/apps/anydesk.svg"><img src="pixora/scalable/apps/anydesk.svg" alt="anydesk" width="48" height="48"></a><br>AnyDesk</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/comfyui.svg"><img src="pixora/scalable/apps/comfyui.svg" alt="comfyui" width="48" height="48"></a><br>ComfyUI</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/accessories-dictionary.svg"><img src="pixora/scalable/apps/accessories-dictionary.svg" alt="accessories-dictionary" width="48" height="48"></a><br>Dictionary</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/digikam.svg"><img src="pixora/scalable/apps/digikam.svg" alt="digikam" width="48" height="48"></a><br>digiKam</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/apps/filezilla.svg"><img src="pixora/scalable/apps/filezilla.svg" alt="filezilla" width="48" height="48"></a><br>FileZilla</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/internet-web-browser.svg"><img src="pixora/scalable/apps/internet-web-browser.svg" alt="internet-web-browser" width="48" height="48"></a><br>Internet web browser</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/kaccounts-nextcloud.svg"><img src="pixora/scalable/apps/kaccounts-nextcloud.svg" alt="kaccounts-nextcloud" width="48" height="48"></a><br>Kaccounts nextcloud</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/kate.svg"><img src="pixora/scalable/apps/kate.svg" alt="kate" width="48" height="48"></a><br>Kate</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/apps/knotes.svg"><img src="pixora/scalable/apps/knotes.svg" alt="knotes" width="48" height="48"></a><br>KNotes</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/org.kde.kontact.svg"><img src="pixora/scalable/apps/org.kde.kontact.svg" alt="org.kde.kontact" width="48" height="48"></a><br>Kontact</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/kwrite.svg"><img src="pixora/scalable/apps/kwrite.svg" alt="kwrite" width="48" height="48"></a><br>KWrite</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/lichii.svg"><img src="pixora/scalable/apps/lichii.svg" alt="lichii" width="48" height="48"></a><br>Lichii</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/apps/rustdesk.svg"><img src="pixora/scalable/apps/rustdesk.svg" alt="rustdesk" width="48" height="48"></a><br>RustDesk</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/showfoto.svg"><img src="pixora/scalable/apps/showfoto.svg" alt="showfoto" width="48" height="48"></a><br>Showfoto</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/sillytavern.svg"><img src="pixora/scalable/apps/sillytavern.svg" alt="sillytavern" width="48" height="48"></a><br>SillyTavern</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/sillytavern-tavern.svg"><img src="pixora/scalable/apps/sillytavern-tavern.svg" alt="sillytavern-tavern" width="48" height="48"></a><br>SillyTavern · Tavern</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/apps/zone.lykos.stabilitymatrix.svg"><img src="pixora/scalable/apps/zone.lykos.stabilitymatrix.svg" alt="zone.lykos.stabilitymatrix" width="48" height="48"></a><br>Stability Matrix</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/syncthing.svg"><img src="pixora/scalable/apps/syncthing.svg" alt="syncthing" width="48" height="48"></a><br>Syncthing</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/t3code.svg"><img src="pixora/scalable/apps/t3code.svg" alt="t3code" width="48" height="48"></a><br>T3 Code</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/t3code-nightly.svg"><img src="pixora/scalable/apps/t3code-nightly.svg" alt="t3code-nightly" width="48" height="48"></a><br>T3 Code Nightly</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/apps/youtube-music.svg"><img src="pixora/scalable/apps/youtube-music.svg" alt="youtube-music" width="48" height="48"></a><br>YouTube Music · Pear</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/zen-browser-classic.svg"><img src="pixora/scalable/apps/zen-browser-classic.svg" alt="zen-browser-classic" width="48" height="48"></a><br>Zen Browser · Classic</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/zen-browser-graphite.svg"><img src="pixora/scalable/apps/zen-browser-graphite.svg" alt="zen-browser-graphite" width="48" height="48"></a><br>Zen Browser · Graphite</td>
</tr>
</table>

### Actions

<table>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/application-exit.svg"><img src="pixora/scalable/actions/application-exit.svg" alt="application-exit" width="48" height="48"></a><br>Application exit</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/arrow-down-symbolic.svg"><img src="pixora/scalable/actions/arrow-down-symbolic.svg" alt="arrow-down-symbolic" width="48" height="48"></a><br>Arrow down</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/arrow-left-symbolic.svg"><img src="pixora/scalable/actions/arrow-left-symbolic.svg" alt="arrow-left-symbolic" width="48" height="48"></a><br>Arrow left</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/arrow-right-symbolic.svg"><img src="pixora/scalable/actions/arrow-right-symbolic.svg" alt="arrow-right-symbolic" width="48" height="48"></a><br>Arrow right</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/arrow-up-symbolic.svg"><img src="pixora/scalable/actions/arrow-up-symbolic.svg" alt="arrow-up-symbolic" width="48" height="48"></a><br>Arrow up</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/blur.svg"><img src="pixora/scalable/actions/blur.svg" alt="blur" width="48" height="48"></a><br>Blur</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/bookmark-new.svg"><img src="pixora/scalable/actions/bookmark-new.svg" alt="bookmark-new" width="48" height="48"></a><br>Bookmark new</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/chronometer.svg"><img src="pixora/scalable/actions/chronometer.svg" alt="chronometer" width="48" height="48"></a><br>Chronometer</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-clear-history.svg"><img src="pixora/scalable/actions/edit-clear-history.svg" alt="edit-clear-history" width="48" height="48"></a><br>Clear history</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-clear-locationbar-rtl.svg"><img src="pixora/scalable/actions/edit-clear-locationbar-rtl.svg" alt="edit-clear-locationbar-rtl" width="48" height="48"></a><br>Clear text ←</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-clear-locationbar-ltr.svg"><img src="pixora/scalable/actions/edit-clear-locationbar-ltr.svg" alt="edit-clear-locationbar-ltr" width="48" height="48"></a><br>Clear text →</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/clock.svg"><img src="pixora/scalable/actions/clock.svg" alt="clock" width="48" height="48"></a><br>Clock</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/color-picker.svg"><img src="pixora/scalable/actions/color-picker.svg" alt="color-picker" width="48" height="48"></a><br>Color picker</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/contrast.svg"><img src="pixora/scalable/actions/contrast.svg" alt="contrast" width="48" height="48"></a><br>Contrast</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/dialog-ok.svg"><img src="pixora/scalable/actions/dialog-ok.svg" alt="dialog-ok" width="48" height="48"></a><br>Dialog ok</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/distribute-horizontal-x.svg"><img src="pixora/scalable/actions/distribute-horizontal-x.svg" alt="distribute-horizontal-x" width="48" height="48"></a><br>Distribute horizontally</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/document-edit.svg"><img src="pixora/scalable/actions/document-edit.svg" alt="document-edit" width="48" height="48"></a><br>Document edit</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/document-print-preview.svg"><img src="pixora/scalable/actions/document-print-preview.svg" alt="document-print-preview" width="48" height="48"></a><br>Document print preview</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/document-save.svg"><img src="pixora/scalable/actions/document-save.svg" alt="document-save" width="48" height="48"></a><br>Document save</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/document-save-all.svg"><img src="pixora/scalable/actions/document-save-all.svg" alt="document-save-all" width="48" height="48"></a><br>Document save all</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/document-save-as.svg"><img src="pixora/scalable/actions/document-save-as.svg" alt="document-save-as" width="48" height="48"></a><br>Document save as</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/document-scan.svg"><img src="pixora/scalable/actions/document-scan.svg" alt="document-scan" width="48" height="48"></a><br>Document scan</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/document-share.svg"><img src="pixora/scalable/actions/document-share.svg" alt="document-share" width="48" height="48"></a><br>Document share</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/draw-arrow.svg"><img src="pixora/scalable/actions/draw-arrow.svg" alt="draw-arrow" width="48" height="48"></a><br>Draw arrow</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/draw-brush.svg"><img src="pixora/scalable/actions/draw-brush.svg" alt="draw-brush" width="48" height="48"></a><br>Draw brush</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/draw-ellipse.svg"><img src="pixora/scalable/actions/draw-ellipse.svg" alt="draw-ellipse" width="48" height="48"></a><br>Draw ellipse</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/draw-freehand.svg"><img src="pixora/scalable/actions/draw-freehand.svg" alt="draw-freehand" width="48" height="48"></a><br>Draw freehand</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/draw-highlight.svg"><img src="pixora/scalable/actions/draw-highlight.svg" alt="draw-highlight" width="48" height="48"></a><br>Draw highlight</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/draw-line.svg"><img src="pixora/scalable/actions/draw-line.svg" alt="draw-line" width="48" height="48"></a><br>Draw line</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/draw-number.svg"><img src="pixora/scalable/actions/draw-number.svg" alt="draw-number" width="48" height="48"></a><br>Draw number</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/draw-rectangle.svg"><img src="pixora/scalable/actions/draw-rectangle.svg" alt="draw-rectangle" width="48" height="48"></a><br>Draw rectangle</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/draw-text.svg"><img src="pixora/scalable/actions/draw-text.svg" alt="draw-text" width="48" height="48"></a><br>Draw text</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-clear.svg"><img src="pixora/scalable/actions/edit-clear.svg" alt="edit-clear" width="48" height="48"></a><br>Edit clear</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-copy.svg"><img src="pixora/scalable/actions/edit-copy.svg" alt="edit-copy" width="48" height="48"></a><br>Edit copy</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-copy-path.svg"><img src="pixora/scalable/actions/edit-copy-path.svg" alt="edit-copy-path" width="48" height="48"></a><br>Edit copy path</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-cut.svg"><img src="pixora/scalable/actions/edit-cut.svg" alt="edit-cut" width="48" height="48"></a><br>Edit cut</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-delete-all.svg"><img src="pixora/scalable/actions/edit-delete-all.svg" alt="edit-delete-all" width="48" height="48"></a><br>Edit delete all</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-image.svg"><img src="pixora/scalable/actions/edit-image.svg" alt="edit-image" width="48" height="48"></a><br>Edit image</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-move.svg"><img src="pixora/scalable/actions/edit-move.svg" alt="edit-move" width="48" height="48"></a><br>Edit move</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-none.svg"><img src="pixora/scalable/actions/edit-none.svg" alt="edit-none" width="48" height="48"></a><br>Edit none</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-redo.svg"><img src="pixora/scalable/actions/edit-redo.svg" alt="edit-redo" width="48" height="48"></a><br>Edit redo</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-rename.svg"><img src="pixora/scalable/actions/edit-rename.svg" alt="edit-rename" width="48" height="48"></a><br>Edit rename</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-select.svg"><img src="pixora/scalable/actions/edit-select.svg" alt="edit-select" width="48" height="48"></a><br>Edit select</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-select-all.svg"><img src="pixora/scalable/actions/edit-select-all.svg" alt="edit-select-all" width="48" height="48"></a><br>Edit select all</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/edit-undo.svg"><img src="pixora/scalable/actions/edit-undo.svg" alt="edit-undo" width="48" height="48"></a><br>Edit undo</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/emblem-favorite.svg"><img src="pixora/scalable/actions/emblem-favorite.svg" alt="emblem-favorite" width="48" height="48"></a><br>Favorite</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/filename-divider.svg"><img src="pixora/scalable/actions/filename-divider.svg" alt="filename-divider" width="48" height="48"></a><br>Filename divider</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/fill-color.svg"><img src="pixora/scalable/actions/fill-color.svg" alt="fill-color" width="48" height="48"></a><br>Fill color</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/fork.svg"><img src="pixora/scalable/actions/fork.svg" alt="fork" width="48" height="48"></a><br>Fork</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/get-hot-new-stuff.svg"><img src="pixora/scalable/actions/get-hot-new-stuff.svg" alt="get-hot-new-stuff" width="48" height="48"></a><br>Get add-ons</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/go-first-view.svg"><img src="pixora/scalable/actions/go-first-view.svg" alt="go-first-view" width="48" height="48"></a><br>Go first view</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/go-jump.svg"><img src="pixora/scalable/actions/go-jump.svg" alt="go-jump" width="48" height="48"></a><br>Go jump</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/go-last-view.svg"><img src="pixora/scalable/actions/go-last-view.svg" alt="go-last-view" width="48" height="48"></a><br>Go last view</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/go-up.svg"><img src="pixora/scalable/actions/go-up.svg" alt="go-up" width="48" height="48"></a><br>Go up</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/object-group.svg"><img src="pixora/scalable/actions/object-group.svg" alt="object-group" width="48" height="48"></a><br>Group objects</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/help-donate.svg"><img src="pixora/scalable/actions/help-donate.svg" alt="help-donate" width="48" height="48"></a><br>Help donate</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/help-hint.svg"><img src="pixora/scalable/actions/help-hint.svg" alt="help-hint" width="48" height="48"></a><br>Help hint</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/image-navigator-symbolic.svg"><img src="pixora/scalable/actions/image-navigator-symbolic.svg" alt="image-navigator-symbolic" width="48" height="48"></a><br>Image navigator</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/input-mouse-click-left.svg"><img src="pixora/scalable/actions/input-mouse-click-left.svg" alt="input-mouse-click-left" width="48" height="48"></a><br>Left click</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/link-copy.svg"><img src="pixora/scalable/actions/link-copy.svg" alt="link-copy" width="48" height="48"></a><br>Link copy</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/list-add.svg"><img src="pixora/scalable/actions/list-add.svg" alt="list-add" width="48" height="48"></a><br>List add</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/mail-message.svg"><img src="pixora/scalable/actions/mail-message.svg" alt="mail-message" width="48" height="48"></a><br>Mail message</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/tab-new.svg"><img src="pixora/scalable/actions/tab-new.svg" alt="tab-new" width="48" height="48"></a><br>New tab</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/object-flip-horizontal.svg"><img src="pixora/scalable/actions/object-flip-horizontal.svg" alt="object-flip-horizontal" width="48" height="48"></a><br>Object flip horizontal</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/object-flip-vertical.svg"><img src="pixora/scalable/actions/object-flip-vertical.svg" alt="object-flip-vertical" width="48" height="48"></a><br>Object flip vertical</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/object-rotate-left.svg"><img src="pixora/scalable/actions/object-rotate-left.svg" alt="object-rotate-left" width="48" height="48"></a><br>Object rotate left</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/object-rotate-right.svg"><img src="pixora/scalable/actions/object-rotate-right.svg" alt="object-rotate-right" width="48" height="48"></a><br>Object rotate right</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/window-pin.svg"><img src="pixora/scalable/actions/window-pin.svg" alt="window-pin" width="48" height="48"></a><br>Pin window</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/pixelate.svg"><img src="pixora/scalable/actions/pixelate.svg" alt="pixelate" width="48" height="48"></a><br>Pixelate</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/question.svg"><img src="pixora/scalable/actions/question.svg" alt="question" width="48" height="48"></a><br>Question</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/redeyes.svg"><img src="pixora/scalable/actions/redeyes.svg" alt="redeyes" width="48" height="48"></a><br>Redeyes</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/list-remove.svg"><img src="pixora/scalable/actions/list-remove.svg" alt="list-remove" width="48" height="48"></a><br>Remove</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/tools-report-bug.svg"><img src="pixora/scalable/actions/tools-report-bug.svg" alt="tools-report-bug" width="48" height="48"></a><br>Report a bug</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/restoration.svg"><img src="pixora/scalable/actions/restoration.svg" alt="restoration" width="48" height="48"></a><br>Restoration</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/show-menu.svg"><img src="pixora/scalable/actions/show-menu.svg" alt="show-menu" width="48" height="48"></a><br>Show menu</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/sidebar-collapse-left.svg"><img src="pixora/scalable/actions/sidebar-collapse-left.svg" alt="sidebar-collapse-left" width="48" height="48"></a><br>Sidebar collapse left</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/sidebar-collapse-right.svg"><img src="pixora/scalable/actions/sidebar-collapse-right.svg" alt="sidebar-collapse-right" width="48" height="48"></a><br>Sidebar collapse right</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/sidebar-expand-left.svg"><img src="pixora/scalable/actions/sidebar-expand-left.svg" alt="sidebar-expand-left" width="48" height="48"></a><br>Sidebar expand left</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/sidebar-expand-right.svg"><img src="pixora/scalable/actions/sidebar-expand-right.svg" alt="sidebar-expand-right" width="48" height="48"></a><br>Sidebar expand right</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/face-smile-big.svg"><img src="pixora/scalable/actions/face-smile-big.svg" alt="face-smile-big" width="48" height="48"></a><br>Smile</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/tag.svg"><img src="pixora/scalable/actions/tag.svg" alt="tag" width="48" height="48"></a><br>Tag</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/transform-browse.svg"><img src="pixora/scalable/actions/transform-browse.svg" alt="transform-browse" width="48" height="48"></a><br>Transform browse</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/transform-crop.svg"><img src="pixora/scalable/actions/transform-crop.svg" alt="transform-crop" width="48" height="48"></a><br>Transform crop</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/transform-crop-and-resize.svg"><img src="pixora/scalable/actions/transform-crop-and-resize.svg" alt="transform-crop-and-resize" width="48" height="48"></a><br>Transform crop and resize</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/transform-scale.svg"><img src="pixora/scalable/actions/transform-scale.svg" alt="transform-scale" width="48" height="48"></a><br>Transform scale</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-choose.svg"><img src="pixora/scalable/actions/view-choose.svg" alt="view-choose" width="48" height="48"></a><br>View choose</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-file-columns.svg"><img src="pixora/scalable/actions/view-file-columns.svg" alt="view-file-columns" width="48" height="48"></a><br>View file columns</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-fullscreen.svg"><img src="pixora/scalable/actions/view-fullscreen.svg" alt="view-fullscreen" width="48" height="48"></a><br>View fullscreen</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-group.svg"><img src="pixora/scalable/actions/view-group.svg" alt="view-group" width="48" height="48"></a><br>View group</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-hidden.svg"><img src="pixora/scalable/actions/view-hidden.svg" alt="view-hidden" width="48" height="48"></a><br>View hidden</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-left-close.svg"><img src="pixora/scalable/actions/view-left-close.svg" alt="view-left-close" width="48" height="48"></a><br>View left close</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-list-details.svg"><img src="pixora/scalable/actions/view-list-details.svg" alt="view-list-details" width="48" height="48"></a><br>View list details</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-list-icons.svg"><img src="pixora/scalable/actions/view-list-icons.svg" alt="view-list-icons" width="48" height="48"></a><br>View list icons</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-list-tree.svg"><img src="pixora/scalable/actions/view-list-tree.svg" alt="view-list-tree" width="48" height="48"></a><br>View list tree</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-preview.svg"><img src="pixora/scalable/actions/view-preview.svg" alt="view-preview" width="48" height="48"></a><br>View preview</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-restore.svg"><img src="pixora/scalable/actions/view-restore.svg" alt="view-restore" width="48" height="48"></a><br>View restore</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-right-close.svg"><img src="pixora/scalable/actions/view-right-close.svg" alt="view-right-close" width="48" height="48"></a><br>View right close</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-sort.svg"><img src="pixora/scalable/actions/view-sort.svg" alt="view-sort" width="48" height="48"></a><br>View sort</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-split-left-right.svg"><img src="pixora/scalable/actions/view-split-left-right.svg" alt="view-split-left-right" width="48" height="48"></a><br>View split left right</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-visible.svg"><img src="pixora/scalable/actions/view-visible.svg" alt="view-visible" width="48" height="48"></a><br>View visible</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/window-close.svg"><img src="pixora/scalable/actions/window-close.svg" alt="window-close" width="48" height="48"></a><br>Window close</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/window-colorscheme-menu.svg"><img src="pixora/scalable/actions/window-colorscheme-menu.svg" alt="window-colorscheme-menu" width="48" height="48"></a><br>Window colorscheme menu</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/window-new.svg"><img src="pixora/scalable/actions/window-new.svg" alt="window-new" width="48" height="48"></a><br>Window new</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/zoom.svg"><img src="pixora/scalable/actions/zoom.svg" alt="zoom" width="48" height="48"></a><br>Zoom</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/zoom-fit-best.svg"><img src="pixora/scalable/actions/zoom-fit-best.svg" alt="zoom-fit-best" width="48" height="48"></a><br>Zoom fit best</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/zoom-in.svg"><img src="pixora/scalable/actions/zoom-in.svg" alt="zoom-in" width="48" height="48"></a><br>Zoom in</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/zoom-original.svg"><img src="pixora/scalable/actions/zoom-original.svg" alt="zoom-original" width="48" height="48"></a><br>Zoom original</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/zoom-out.svg"><img src="pixora/scalable/actions/zoom-out.svg" alt="zoom-out" width="48" height="48"></a><br>Zoom out</td>
</tr>
</table>

### File types

<table>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-dotenv.svg"><img src="pixora/scalable/mimetypes/application-x-dotenv.svg" alt="application-x-dotenv" width="48" height="48"></a><br>.env</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/model-3mf.svg"><img src="pixora/scalable/mimetypes/model-3mf.svg" alt="model-3mf" width="48" height="48"></a><br>3MF</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-7z-compressed.svg"><img src="pixora/scalable/mimetypes/application-x-7z-compressed.svg" alt="application-x-7z-compressed" width="48" height="48"></a><br>7z</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-vnd.apache.parquet.svg"><img src="pixora/scalable/mimetypes/application-vnd.apache.parquet.svg" alt="application-vnd.apache.parquet" width="48" height="48"></a><br>Apache Parquet</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/image-avif.svg"><img src="pixora/scalable/mimetypes/image-avif.svg" alt="image-avif" width="48" height="48"></a><br>AVIF</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-blender.svg"><img src="pixora/scalable/mimetypes/application-x-blender.svg" alt="application-x-blender" width="48" height="48"></a><br>Blender</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-blender-cube.svg"><img src="pixora/scalable/mimetypes/application-x-blender-cube.svg" alt="application-x-blender-cube" width="48" height="48"></a><br>Blender · Cube (extra)</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-pkix-cert.svg"><img src="pixora/scalable/mimetypes/application-pkix-cert.svg" alt="application-pkix-cert" width="48" height="48"></a><br>Certificate (CER / CRT)</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-ckpt.svg"><img src="pixora/scalable/mimetypes/application-x-ckpt.svg" alt="application-x-ckpt" width="48" height="48"></a><br>Checkpoint (CKPT)</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/text-x-cython.svg"><img src="pixora/scalable/mimetypes/text-x-cython.svg" alt="text-x-cython" width="48" height="48"></a><br>Cython</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-desktop.svg"><img src="pixora/scalable/mimetypes/application-x-desktop.svg" alt="application-x-desktop" width="48" height="48"></a><br>Desktop entry</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/audio-flac.svg"><img src="pixora/scalable/mimetypes/audio-flac.svg" alt="audio-flac" width="48" height="48"></a><br>FLAC</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-vnd.flatpak.svg"><img src="pixora/scalable/mimetypes/application-vnd.flatpak.svg" alt="application-vnd.flatpak" width="48" height="48"></a><br>Flatpak</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-vnd.flatpak.ref.svg"><img src="pixora/scalable/mimetypes/application-vnd.flatpak.ref.svg" alt="application-vnd.flatpak.ref" width="48" height="48"></a><br>Flatpak reference</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-vnd.flatpak.repo.svg"><img src="pixora/scalable/mimetypes/application-vnd.flatpak.repo.svg" alt="application-vnd.flatpak.repo" width="48" height="48"></a><br>Flatpak repository</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-gguf.svg"><img src="pixora/scalable/mimetypes/application-x-gguf.svg" alt="application-x-gguf" width="48" height="48"></a><br>GGUF</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/model-gltf-binary.svg"><img src="pixora/scalable/mimetypes/model-gltf-binary.svg" alt="model-gltf-binary" width="48" height="48"></a><br>glTF / GLB</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/image-jxl.svg"><img src="pixora/scalable/mimetypes/image-jxl.svg" alt="image-jxl" width="48" height="48"></a><br>JPEG XL</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-json.svg"><img src="pixora/scalable/mimetypes/application-json.svg" alt="application-json" width="48" height="48"></a><br>JSON</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-jsonl.svg"><img src="pixora/scalable/mimetypes/application-jsonl.svg" alt="application-jsonl" width="48" height="48"></a><br>JSON Lines</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-ipynb%2Bjson.svg"><img src="pixora/scalable/mimetypes/application-x-ipynb%2Bjson.svg" alt="application-x-ipynb+json" width="48" height="48"></a><br>Jupyter Notebook</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/video-matroska.svg"><img src="pixora/scalable/mimetypes/video-matroska.svg" alt="video-matroska" width="48" height="48"></a><br>Matroska</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/video-mp4.svg"><img src="pixora/scalable/mimetypes/video-mp4.svg" alt="video-mp4" width="48" height="48"></a><br>MP4</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/text-x-nfo.svg"><img src="pixora/scalable/mimetypes/text-x-nfo.svg" alt="text-x-nfo" width="48" height="48"></a><br>NFO</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-npy.svg"><img src="pixora/scalable/mimetypes/application-x-npy.svg" alt="application-x-npy" width="48" height="48"></a><br>NumPy (NPY / NPZ)</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-onnx.svg"><img src="pixora/scalable/mimetypes/application-x-onnx.svg" alt="application-x-onnx" width="48" height="48"></a><br>ONNX</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/image-x-exr.svg"><img src="pixora/scalable/mimetypes/image-x-exr.svg" alt="image-x-exr" width="48" height="48"></a><br>OpenEXR</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/image-openraster.svg"><img src="pixora/scalable/mimetypes/image-openraster.svg" alt="image-openraster" width="48" height="48"></a><br>OpenRaster</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/audio-x-opus%2Bogg.svg"><img src="pixora/scalable/mimetypes/audio-x-opus%2Bogg.svg" alt="audio-x-opus+ogg" width="48" height="48"></a><br>Opus</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-pacman.svg"><img src="pixora/scalable/mimetypes/application-x-pacman.svg" alt="application-x-pacman" width="48" height="48"></a><br>Pacman</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/image-vnd.adobe.photoshop.svg"><img src="pixora/scalable/mimetypes/image-vnd.adobe.photoshop.svg" alt="image-vnd.adobe.photoshop" width="48" height="48"></a><br>Photoshop (PSD)</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/text-plain.svg"><img src="pixora/scalable/mimetypes/text-plain.svg" alt="text-plain" width="48" height="48"></a><br>Plain text</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/text-x-python.svg"><img src="pixora/scalable/mimetypes/text-x-python.svg" alt="text-x-python" width="48" height="48"></a><br>Python</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-python-bytecode.svg"><img src="pixora/scalable/mimetypes/application-x-python-bytecode.svg" alt="application-x-python-bytecode" width="48" height="48"></a><br>Python bytecode</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-python-wheel.svg"><img src="pixora/scalable/mimetypes/application-x-python-wheel.svg" alt="application-x-python-wheel" width="48" height="48"></a><br>Python wheel</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-python-zipapp.svg"><img src="pixora/scalable/mimetypes/application-x-python-zipapp.svg" alt="application-x-python-zipapp" width="48" height="48"></a><br>Python ZIP app</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-pytorch.svg"><img src="pixora/scalable/mimetypes/application-x-pytorch.svg" alt="application-x-pytorch" width="48" height="48"></a><br>PyTorch (PT)</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-vnd.rar.svg"><img src="pixora/scalable/mimetypes/application-vnd.rar.svg" alt="application-vnd.rar" width="48" height="48"></a><br>RAR</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-safetensors.svg"><img src="pixora/scalable/mimetypes/application-x-safetensors.svg" alt="application-x-safetensors" width="48" height="48"></a><br>SafeTensors</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/text-x-shellscript.svg"><img src="pixora/scalable/mimetypes/text-x-shellscript.svg" alt="text-x-shellscript" width="48" height="48"></a><br>Shell script</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-vnd.sqlite3.svg"><img src="pixora/scalable/mimetypes/application-vnd.sqlite3.svg" alt="application-vnd.sqlite3" width="48" height="48"></a><br>SQLite</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/model-stl.svg"><img src="pixora/scalable/mimetypes/model-stl.svg" alt="model-stl" width="48" height="48"></a><br>STL</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-subrip.svg"><img src="pixora/scalable/mimetypes/application-x-subrip.svg" alt="application-x-subrip" width="48" height="48"></a><br>Subtitles (SRT / ASS)</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/text-x-systemd-unit.svg"><img src="pixora/scalable/mimetypes/text-x-systemd-unit.svg" alt="text-x-systemd-unit" width="48" height="48"></a><br>Systemd and D-Bus services</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-tar.svg"><img src="pixora/scalable/mimetypes/application-x-tar.svg" alt="application-x-tar" width="48" height="48"></a><br>TAR</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-bzip2-compressed-tar.svg"><img src="pixora/scalable/mimetypes/application-x-bzip2-compressed-tar.svg" alt="application-x-bzip2-compressed-tar" width="48" height="48"></a><br>TAR.BZ2</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-compressed-tar.svg"><img src="pixora/scalable/mimetypes/application-x-compressed-tar.svg" alt="application-x-compressed-tar" width="48" height="48"></a><br>TAR.GZ</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-lzma-compressed-tar.svg"><img src="pixora/scalable/mimetypes/application-x-lzma-compressed-tar.svg" alt="application-x-lzma-compressed-tar" width="48" height="48"></a><br>TAR.LZMA</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-xz-compressed-tar.svg"><img src="pixora/scalable/mimetypes/application-x-xz-compressed-tar.svg" alt="application-x-xz-compressed-tar" width="48" height="48"></a><br>TAR.XZ</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-x-zstd-compressed-tar.svg"><img src="pixora/scalable/mimetypes/application-x-zstd-compressed-tar.svg" alt="application-x-zstd-compressed-tar" width="48" height="48"></a><br>TAR.ZST</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/model-obj.svg"><img src="pixora/scalable/mimetypes/model-obj.svg" alt="model-obj" width="48" height="48"></a><br>Wavefront OBJ</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/image-webp.svg"><img src="pixora/scalable/mimetypes/image-webp.svg" alt="image-webp" width="48" height="48"></a><br>WebP</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-zip.svg"><img src="pixora/scalable/mimetypes/application-zip.svg" alt="application-zip" width="48" height="48"></a><br>ZIP</td>
  <td align="center" width="160"><a href="pixora/scalable/mimetypes/application-zstd.svg"><img src="pixora/scalable/mimetypes/application-zstd.svg" alt="application-zstd" width="48" height="48"></a><br>Zstandard</td>
</tr>
</table>

### Media controls

<table>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/media-record.svg"><img src="pixora/scalable/actions/media-record.svg" alt="media-record" width="48" height="48"></a><br>Media record</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/emblem-music-symbolic.svg"><img src="pixora/scalable/actions/emblem-music-symbolic.svg" alt="emblem-music-symbolic" width="48" height="48"></a><br>Music</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/media-skip-forward.svg"><img src="pixora/scalable/actions/media-skip-forward.svg" alt="media-skip-forward" width="48" height="48"></a><br>Next track</td>
  <td align="center" width="160"><a href="pixora/scalable/status/media-playback-paused.svg"><img src="pixora/scalable/status/media-playback-paused.svg" alt="media-playback-paused" width="48" height="48"></a><br>Paused</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/status/media-playback-playing.svg"><img src="pixora/scalable/status/media-playback-playing.svg" alt="media-playback-playing" width="48" height="48"></a><br>Playing</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/media-skip-backward.svg"><img src="pixora/scalable/actions/media-skip-backward.svg" alt="media-skip-backward" width="48" height="48"></a><br>Previous track</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/media-playlist-repeat.svg"><img src="pixora/scalable/actions/media-playlist-repeat.svg" alt="media-playlist-repeat" width="48" height="48"></a><br>Repeat</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/media-playlist-repeat-song.svg"><img src="pixora/scalable/actions/media-playlist-repeat-song.svg" alt="media-playlist-repeat-song" width="48" height="48"></a><br>Repeat one</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/actions/media-playlist-shuffle.svg"><img src="pixora/scalable/actions/media-playlist-shuffle.svg" alt="media-playlist-shuffle" width="48" height="48"></a><br>Shuffle</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/media-playback-stop.svg"><img src="pixora/scalable/actions/media-playback-stop.svg" alt="media-playback-stop" width="48" height="48"></a><br>Stop</td>
  <td align="center" width="160"><a href="pixora/scalable/status/media-playback-stopped.svg"><img src="pixora/scalable/status/media-playback-stopped.svg" alt="media-playback-stopped" width="48" height="48"></a><br>Stopped</td>
</tr>
</table>

### Network

<table>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/status/network-flightmode-off.svg"><img src="pixora/scalable/status/network-flightmode-off.svg" alt="network-flightmode-off" width="48" height="48"></a><br>Airplane mode off</td>
  <td align="center" width="160"><a href="pixora/scalable/status/network-flightmode-on.svg"><img src="pixora/scalable/status/network-flightmode-on.svg" alt="network-flightmode-on" width="48" height="48"></a><br>Airplane mode on</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/network-disconnect.svg"><img src="pixora/scalable/actions/network-disconnect.svg" alt="network-disconnect" width="48" height="48"></a><br>Disconnect</td>
  <td align="center" width="160"><a href="pixora/scalable/status/network-wireless-disconnected.svg"><img src="pixora/scalable/status/network-wireless-disconnected.svg" alt="network-wireless-disconnected" width="48" height="48"></a><br>Disconnected</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/places/network-server-nas.svg"><img src="pixora/scalable/places/network-server-nas.svg" alt="network-server-nas" width="48" height="48"></a><br>NAS</td>
  <td align="center" width="160"><a href="pixora/scalable/actions/view-barcode-qr.svg"><img src="pixora/scalable/actions/view-barcode-qr.svg" alt="view-barcode-qr" width="48" height="48"></a><br>QR code</td>
  <td align="center" width="160"><a href="pixora/scalable/places/network-server.svg"><img src="pixora/scalable/places/network-server.svg" alt="network-server" width="48" height="48"></a><br>Server</td>
  <td align="center" width="160"><a href="pixora/scalable/devices/network-wireless.svg"><img src="pixora/scalable/devices/network-wireless.svg" alt="network-wireless" width="48" height="48"></a><br>Wi-Fi</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/devices/network-wireless-hotspot.svg"><img src="pixora/scalable/devices/network-wireless-hotspot.svg" alt="network-wireless-hotspot" width="48" height="48"></a><br>Wi-Fi hotspot</td>
  <td align="center" width="160"><a href="pixora/scalable/status/network-wireless-off.svg"><img src="pixora/scalable/status/network-wireless-off.svg" alt="network-wireless-off" width="48" height="48"></a><br>Wi-Fi off</td>
</tr>
</table>

### Plasma and settings

<table>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/apps/org.kde.plasma.pager.svg"><img src="pixora/scalable/apps/org.kde.plasma.pager.svg" alt="org.kde.plasma.pager" width="48" height="48"></a><br>Desktop pager</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/device-notifier.svg"><img src="pixora/scalable/apps/device-notifier.svg" alt="device-notifier" width="48" height="48"></a><br>Device notifier</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/preferences-desktop-filetype-association.svg"><img src="pixora/scalable/apps/preferences-desktop-filetype-association.svg" alt="preferences-desktop-filetype-association" width="48" height="48"></a><br>File associations</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/kde-frameworks.svg"><img src="pixora/scalable/apps/kde-frameworks.svg" alt="kde-frameworks" width="48" height="48"></a><br>KDE Frameworks</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/places/start-here-kde.svg"><img src="pixora/scalable/places/start-here-kde.svg" alt="start-here-kde" width="48" height="48"></a><br>KDE launcher</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/kwin.svg"><img src="pixora/scalable/apps/kwin.svg" alt="kwin" width="48" height="48"></a><br>KWin</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/preferences-online-accounts.svg"><img src="pixora/scalable/apps/preferences-online-accounts.svg" alt="preferences-online-accounts" width="48" height="48"></a><br>Online accounts</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/plasma.svg"><img src="pixora/scalable/apps/plasma.svg" alt="plasma" width="48" height="48"></a><br>Plasma</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/apps/plasma-browser-integration.svg"><img src="pixora/scalable/apps/plasma-browser-integration.svg" alt="plasma-browser-integration" width="48" height="48"></a><br>Plasma browser integration</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/fifteenpuzzle.svg"><img src="pixora/scalable/apps/fifteenpuzzle.svg" alt="fifteenpuzzle" width="48" height="48"></a><br>Sliding puzzle</td>
  <td align="center" width="160"><a href="pixora/scalable/apps/preferences-web-browser-shortcuts.svg"><img src="pixora/scalable/apps/preferences-web-browser-shortcuts.svg" alt="preferences-web-browser-shortcuts" width="48" height="48"></a><br>Web shortcuts</td>
</tr>
</table>

### Status

<table>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/status/camera-on-symbolic.svg"><img src="pixora/scalable/status/camera-on-symbolic.svg" alt="camera-on-symbolic" width="48" height="48"></a><br>Camera active</td>
  <td align="center" width="160"><a href="pixora/scalable/status/input-caps-on.svg"><img src="pixora/scalable/status/input-caps-on.svg" alt="input-caps-on" width="48" height="48"></a><br>Caps Lock</td>
  <td align="center" width="160"><a href="pixora/scalable/status/dialog-warning.svg"><img src="pixora/scalable/status/dialog-warning.svg" alt="dialog-warning" width="48" height="48"></a><br>Dialog warning</td>
  <td align="center" width="160"><a href="pixora/scalable/status/disk-quota.svg"><img src="pixora/scalable/status/disk-quota.svg" alt="disk-quota" width="48" height="48"></a><br>Disk quota</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/status/image-missing.svg"><img src="pixora/scalable/status/image-missing.svg" alt="image-missing" width="48" height="48"></a><br>Image missing</td>
  <td align="center" width="160"><a href="pixora/scalable/status/dialog-information.svg"><img src="pixora/scalable/status/dialog-information.svg" alt="dialog-information" width="48" height="48"></a><br>Information</td>
  <td align="center" width="160"><a href="pixora/scalable/status/mail-tagged.svg"><img src="pixora/scalable/status/mail-tagged.svg" alt="mail-tagged" width="48" height="48"></a><br>Mail tagged</td>
  <td align="center" width="160"><a href="pixora/scalable/status/dialog-password.svg"><img src="pixora/scalable/status/dialog-password.svg" alt="dialog-password" width="48" height="48"></a><br>Password</td>
</tr>
<tr>
  <td align="center" width="160"><a href="pixora/scalable/status/process-working.svg"><img src="pixora/scalable/status/process-working.svg" alt="process-working" width="48" height="48"></a><br>Process working</td>
  <td align="center" width="160"><a href="pixora/scalable/status/rating-unrated.svg"><img src="pixora/scalable/status/rating-unrated.svg" alt="rating-unrated" width="48" height="48"></a><br>Rating unrated</td>
  <td align="center" width="160"><a href="pixora/scalable/status/temperature-normal.svg"><img src="pixora/scalable/status/temperature-normal.svg" alt="temperature-normal" width="48" height="48"></a><br>Temperature</td>
</tr>
</table>

### Wi-Fi signal strength

| Signal | Open | Secured | Limited access |
| ---: | :---: | :---: | :---: |
| 0% | <a href="pixora/scalable/status/network-wireless-0.svg"><img src="pixora/scalable/status/network-wireless-0.svg" alt="network-wireless-0" width="48" height="48"></a> | <a href="pixora/scalable/status/network-wireless-0-locked.svg"><img src="pixora/scalable/status/network-wireless-0-locked.svg" alt="network-wireless-0-locked" width="48" height="48"></a> | <a href="pixora/scalable/status/network-wireless-0-limited.svg"><img src="pixora/scalable/status/network-wireless-0-limited.svg" alt="network-wireless-0-limited" width="48" height="48"></a> |
| 20% | <a href="pixora/scalable/status/network-wireless-20.svg"><img src="pixora/scalable/status/network-wireless-20.svg" alt="network-wireless-20" width="48" height="48"></a> | <a href="pixora/scalable/status/network-wireless-20-locked.svg"><img src="pixora/scalable/status/network-wireless-20-locked.svg" alt="network-wireless-20-locked" width="48" height="48"></a> | <a href="pixora/scalable/status/network-wireless-20-limited.svg"><img src="pixora/scalable/status/network-wireless-20-limited.svg" alt="network-wireless-20-limited" width="48" height="48"></a> |
| 40% | <a href="pixora/scalable/status/network-wireless-40.svg"><img src="pixora/scalable/status/network-wireless-40.svg" alt="network-wireless-40" width="48" height="48"></a> | <a href="pixora/scalable/status/network-wireless-40-locked.svg"><img src="pixora/scalable/status/network-wireless-40-locked.svg" alt="network-wireless-40-locked" width="48" height="48"></a> | <a href="pixora/scalable/status/network-wireless-40-limited.svg"><img src="pixora/scalable/status/network-wireless-40-limited.svg" alt="network-wireless-40-limited" width="48" height="48"></a> |
| 60% | <a href="pixora/scalable/status/network-wireless-60.svg"><img src="pixora/scalable/status/network-wireless-60.svg" alt="network-wireless-60" width="48" height="48"></a> | <a href="pixora/scalable/status/network-wireless-60-locked.svg"><img src="pixora/scalable/status/network-wireless-60-locked.svg" alt="network-wireless-60-locked" width="48" height="48"></a> | <a href="pixora/scalable/status/network-wireless-60-limited.svg"><img src="pixora/scalable/status/network-wireless-60-limited.svg" alt="network-wireless-60-limited" width="48" height="48"></a> |
| 80% | <a href="pixora/scalable/status/network-wireless-80.svg"><img src="pixora/scalable/status/network-wireless-80.svg" alt="network-wireless-80" width="48" height="48"></a> | <a href="pixora/scalable/status/network-wireless-80-locked.svg"><img src="pixora/scalable/status/network-wireless-80-locked.svg" alt="network-wireless-80-locked" width="48" height="48"></a> | <a href="pixora/scalable/status/network-wireless-80-limited.svg"><img src="pixora/scalable/status/network-wireless-80-limited.svg" alt="network-wireless-80-limited" width="48" height="48"></a> |
| 100% | <a href="pixora/scalable/status/network-wireless-100.svg"><img src="pixora/scalable/status/network-wireless-100.svg" alt="network-wireless-100" width="48" height="48"></a> | <a href="pixora/scalable/status/network-wireless-100-locked.svg"><img src="pixora/scalable/status/network-wireless-100-locked.svg" alt="network-wireless-100-locked" width="48" height="48"></a> | <a href="pixora/scalable/status/network-wireless-100-limited.svg"><img src="pixora/scalable/status/network-wireless-100-limited.svg" alt="network-wireless-100-limited" width="48" height="48"></a> |

<details>
<summary>162 aliases by target</summary>

| Artwork | Additional icon names |
| --- | --- |
| [`arrow-down-symbolic`](pixora/scalable/actions/arrow-down-symbolic.svg) | `expand-symbolic`, `expand`, `showmore-symbolic`, `showmore` |
| [`arrow-left-symbolic`](pixora/scalable/actions/arrow-left-symbolic.svg) | `go-next-symbolic-rtl`, `go-previous-symbolic`, `go-previous` |
| [`arrow-right-symbolic`](pixora/scalable/actions/arrow-right-symbolic.svg) | `go-next-symbolic`, `go-next`, `go-previous-symbolic-rtl` |
| [`arrow-up-symbolic`](pixora/scalable/actions/arrow-up-symbolic.svg) | `collapse-symbolic`, `collapse`, `showfewer-symbolic`, `showfewer` |
| [`blur`](pixora/scalable/actions/blur.svg) | `blur-symbolic` |
| [`dialog-ok`](pixora/scalable/actions/dialog-ok.svg) | `dialog-ok-symbolic`, `emblem-mounted` |
| [`document-save-as`](pixora/scalable/actions/document-save-as.svg) | `document-save-as-symbolic` |
| [`document-save`](pixora/scalable/actions/document-save.svg) | `document-save-symbolic` |
| [`document-scan`](pixora/scalable/actions/document-scan.svg) | `document-scan-symbolic` |
| [`document-share`](pixora/scalable/actions/document-share.svg) | `document-share-symbolic` |
| [`draw-arrow`](pixora/scalable/actions/draw-arrow.svg) | `draw-arrow-symbolic` |
| [`draw-ellipse`](pixora/scalable/actions/draw-ellipse.svg) | `draw-ellipse-symbolic` |
| [`draw-freehand`](pixora/scalable/actions/draw-freehand.svg) | `draw-freehand-symbolic` |
| [`draw-highlight`](pixora/scalable/actions/draw-highlight.svg) | `draw-highlight-symbolic` |
| [`draw-line`](pixora/scalable/actions/draw-line.svg) | `draw-line-symbolic` |
| [`draw-number`](pixora/scalable/actions/draw-number.svg) | `draw-number-symbolic` |
| [`draw-rectangle`](pixora/scalable/actions/draw-rectangle.svg) | `draw-rectangle-symbolic` |
| [`draw-text`](pixora/scalable/actions/draw-text.svg) | `draw-text-symbolic` |
| [`edit-clear-history`](pixora/scalable/actions/edit-clear-history.svg) | `edit-clear-history-symbolic` |
| [`edit-clear-locationbar-ltr`](pixora/scalable/actions/edit-clear-locationbar-ltr.svg) | `edit-clear-locationbar-ltr-symbolic` |
| [`edit-clear-locationbar-rtl`](pixora/scalable/actions/edit-clear-locationbar-rtl.svg) | `edit-clear-locationbar-rtl-symbolic` |
| [`edit-copy-path`](pixora/scalable/actions/edit-copy-path.svg) | `edit-copy-path-symbolic` |
| [`edit-copy`](pixora/scalable/actions/edit-copy.svg) | `edit-copy-symbolic` |
| [`edit-cut`](pixora/scalable/actions/edit-cut.svg) | `edit-cut-symbolic` |
| [`edit-image`](pixora/scalable/actions/edit-image.svg) | `edit-image-symbolic` |
| [`edit-redo`](pixora/scalable/actions/edit-redo.svg) | `edit-redo-symbolic` |
| [`edit-select-all`](pixora/scalable/actions/edit-select-all.svg) | `edit-select-all-symbolic`, `select-all-symbolic`, `select-all` |
| [`edit-select`](pixora/scalable/actions/edit-select.svg) | `edit-select-symbolic` |
| [`edit-undo`](pixora/scalable/actions/edit-undo.svg) | `edit-undo-symbolic` |
| [`emblem-favorite`](pixora/scalable/actions/emblem-favorite.svg) | `emblem-favorite-symbolic` |
| [`go-up`](pixora/scalable/actions/go-up.svg) | `go-up-symbolic` |
| [`help-hint`](pixora/scalable/actions/help-hint.svg) | `help-contextual`, `help-hint-symbolic` |
| [`link-copy`](pixora/scalable/actions/link-copy.svg) | `edit-link`, `link-copy-symbolic`, `link` |
| [`list-add`](pixora/scalable/actions/list-add.svg) | `list-add-symbolic` |
| [`list-remove`](pixora/scalable/actions/list-remove.svg) | `list-remove-symbolic` |
| [`media-playback-stop`](pixora/scalable/actions/media-playback-stop.svg) | `media-playback-stop-symbolic` |
| [`media-playlist-repeat-song`](pixora/scalable/actions/media-playlist-repeat-song.svg) | `media-playlist-repeat-song-symbolic` |
| [`media-playlist-repeat`](pixora/scalable/actions/media-playlist-repeat.svg) | `media-playlist-repeat-symbolic` |
| [`media-playlist-shuffle`](pixora/scalable/actions/media-playlist-shuffle.svg) | `media-playlist-shuffle-symbolic` |
| [`media-record`](pixora/scalable/actions/media-record.svg) | `media-record-symbolic` |
| [`media-skip-backward`](pixora/scalable/actions/media-skip-backward.svg) | `media-skip-backward-symbolic` |
| [`media-skip-forward`](pixora/scalable/actions/media-skip-forward.svg) | `media-skip-forward-symbolic` |
| [`network-disconnect`](pixora/scalable/actions/network-disconnect.svg) | `network-disconnect-symbolic` |
| [`pixelate`](pixora/scalable/actions/pixelate.svg) | `pixelate-symbolic` |
| [`question`](pixora/scalable/actions/question.svg) | `question-symbolic` |
| [`transform-browse`](pixora/scalable/actions/transform-browse.svg) | `transform-browse-symbolic` |
| [`transform-crop`](pixora/scalable/actions/transform-crop.svg) | `transform-crop-symbolic` |
| [`view-barcode-qr`](pixora/scalable/actions/view-barcode-qr.svg) | `view-barcode-qr-symbolic` |
| [`view-choose`](pixora/scalable/actions/view-choose.svg) | `view-choose-symbolic` |
| [`view-file-columns`](pixora/scalable/actions/view-file-columns.svg) | `view-file-columns-symbolic` |
| [`view-group`](pixora/scalable/actions/view-group.svg) | `view-group-symbolic` |
| [`view-hidden`](pixora/scalable/actions/view-hidden.svg) | `view-hidden-symbolic` |
| [`view-left-close`](pixora/scalable/actions/view-left-close.svg) | `view-left-close-symbolic` |
| [`view-list-details`](pixora/scalable/actions/view-list-details.svg) | `view-list-details-symbolic` |
| [`view-list-icons`](pixora/scalable/actions/view-list-icons.svg) | `view-list-icons-symbolic` |
| [`view-list-tree`](pixora/scalable/actions/view-list-tree.svg) | `view-list-tree-symbolic`, `view-sidetree` |
| [`view-preview`](pixora/scalable/actions/view-preview.svg) | `view-preview-symbolic` |
| [`view-restore`](pixora/scalable/actions/view-restore.svg) | `view-restore-symbolic` |
| [`view-right-close`](pixora/scalable/actions/view-right-close.svg) | `view-right-close-symbolic` |
| [`view-sort`](pixora/scalable/actions/view-sort.svg) | `view-sort-symbolic` |
| [`view-split-left-right`](pixora/scalable/actions/view-split-left-right.svg) | `view-split-left-right-symbolic` |
| [`view-visible`](pixora/scalable/actions/view-visible.svg) | `view-visible-symbolic` |
| [`window-close`](pixora/scalable/actions/window-close.svg) | `dialog-close` |
| [`window-pin`](pixora/scalable/actions/window-pin.svg) | `window-pin-symbolic` |
| [`zoom-in`](pixora/scalable/actions/zoom-in.svg) | `zoom-in-symbolic` |
| [`zoom-original`](pixora/scalable/actions/zoom-original.svg) | `zoom-original-symbolic` |
| [`zoom-out`](pixora/scalable/actions/zoom-out.svg) | `zoom-out-symbolic` |
| [`zoom`](pixora/scalable/actions/zoom.svg) | `zoom-symbolic` |
| [`anydesk`](pixora/scalable/apps/anydesk.svg) | `AnyDesk` |
| [`comfyui`](pixora/scalable/apps/comfyui.svg) | `ComfyUI` |
| [`filezilla`](pixora/scalable/apps/filezilla.svg) | `FileZilla` |
| [`korganizer`](pixora/scalable/apps/korganizer.svg) | `office-calendar` |
| [`lichii`](pixora/scalable/apps/lichii.svg) | `io.github.zortos293.lichii` |
| [`org.kde.plasma.pager`](pixora/scalable/apps/org.kde.plasma.pager.svg) | `activities` |
| [`plasma`](pixora/scalable/apps/plasma.svg) | `plasmashell` |
| [`preferences-system-search`](pixora/scalable/apps/preferences-system-search.svg) | `search-symbolic`, `search`, `baloo` |
| [`rustdesk`](pixora/scalable/apps/rustdesk.svg) | `com.rustdesk.RustDesk` |
| [`sillytavern`](pixora/scalable/apps/sillytavern.svg) | `SillyTavern` |
| [`software-store`](pixora/scalable/apps/software-store.svg) | `plasma-discover` |
| [`syncthing`](pixora/scalable/apps/syncthing.svg) | `syncthingtray` |
| [`t3code-nightly`](pixora/scalable/apps/t3code-nightly.svg) | `com.t3tools.T3Code`, `t3-code-nightly-desktop`, `t3-code-nightly` |
| [`t3code`](pixora/scalable/apps/t3code.svg) | `com.t3tools.t3code`, `t3-code-desktop`, `t3-code`, `t3code-beta`, `t3code-preview`, `t3code-stable` |
| [`utilities-system-monitor`](pixora/scalable/apps/utilities-system-monitor.svg) | `ksysguardd` |
| [`utilities-tweak-tool`](pixora/scalable/apps/utilities-tweak-tool.svg) | `preferences-other`, `systemsettings` |
| [`youtube-music`](pixora/scalable/apps/youtube-music.svg) | `com.github.th-ch.youtube-music`, `pear-desktop` |
| [`zone.lykos.stabilitymatrix`](pixora/scalable/apps/zone.lykos.stabilitymatrix.svg) | `StabilityMatrix.Avalonia` |
| [`input-keyboard`](pixora/scalable/devices/input-keyboard.svg) | `configure-shortcuts` |
| [`network-wireless-hotspot`](pixora/scalable/devices/network-wireless-hotspot.svg) | `network-wireless-hotspot-symbolic` |
| [`network-wireless`](pixora/scalable/devices/network-wireless.svg) | `network-wireless-symbolic`, `network-wireless-on-symbolic`, `network-wireless-on` |
| [`printer`](pixora/scalable/devices/printer.svg) | `document-print` |
| [`application-vnd.rar`](pixora/scalable/mimetypes/application-vnd.rar.svg) | `application-x-rar-compressed`, `archive-rar` |
| [`application-x-npy`](pixora/scalable/mimetypes/application-x-npy.svg) | `application-x-npz` |
| [`application-x-subrip`](pixora/scalable/mimetypes/application-x-subrip.svg) | `text-x-ssa` |
| [`image-x-generic`](pixora/scalable/mimetypes/image-x-generic.svg) | `image-png` |
| [`model-gltf-binary`](pixora/scalable/mimetypes/model-gltf-binary.svg) | `model-gltf+json` |
| [`text-x-python`](pixora/scalable/mimetypes/text-x-python.svg) | `text-x-python2` |
| [`text-x-systemd-unit`](pixora/scalable/mimetypes/text-x-systemd-unit.svg) | `text-x-dbus-service` |
| [`folder-home`](pixora/scalable/places/folder-home.svg) | `go-home` |
| [`folder-remote`](pixora/scalable/places/folder-remote.svg) | `knetattach` |
| [`folder`](pixora/scalable/places/folder.svg) | `org.kde.plasma.folder` |
| [`start-here-kde`](pixora/scalable/places/start-here-kde.svg) | `plasma-symbolic`, `kde` |
| [`user-trash`](pixora/scalable/places/user-trash.svg) | `edit-delete-symbolic`, `edit-delete` |
| [`audio-volume-high`](pixora/scalable/status/audio-volume-high.svg) | `player-volume` |
| [`audio-volume-muted`](pixora/scalable/status/audio-volume-muted.svg) | `player-volume-muted` |
| [`dialog-information`](pixora/scalable/status/dialog-information.svg) | `documentinfo-symbolic`, `documentinfo` |
| [`dialog-password`](pixora/scalable/status/dialog-password.svg) | `system-user-prompt` |
| [`media-playback-paused`](pixora/scalable/status/media-playback-paused.svg) | `media-playback-paused-symbolic` |
| [`media-playback-playing`](pixora/scalable/status/media-playback-playing.svg) | `media-playback-playing-symbolic` |
| [`media-playback-stopped`](pixora/scalable/status/media-playback-stopped.svg) | `media-playback-stopped-symbolic` |
| [`network-flightmode-off`](pixora/scalable/status/network-flightmode-off.svg) | `network-flightmode-off-symbolic` |
| [`network-flightmode-on`](pixora/scalable/status/network-flightmode-on.svg) | `network-flightmode-on-symbolic` |
| [`network-wireless-0`](pixora/scalable/status/network-wireless-0.svg) | `network-wireless-connected-00-symbolic`, `network-wireless-connected-00` |
| [`network-wireless-100`](pixora/scalable/status/network-wireless-100.svg) | `network-wireless-connected-100-symbolic`, `network-wireless-connected-100` |
| [`network-wireless-20`](pixora/scalable/status/network-wireless-20.svg) | `network-wireless-connected-20-symbolic`, `network-wireless-connected-20` |
| [`network-wireless-40`](pixora/scalable/status/network-wireless-40.svg) | `network-wireless-connected-40-symbolic`, `network-wireless-connected-40` |
| [`network-wireless-60`](pixora/scalable/status/network-wireless-60.svg) | `network-wireless-connected-60-symbolic`, `network-wireless-connected-60` |
| [`network-wireless-80`](pixora/scalable/status/network-wireless-80.svg) | `network-wireless-connected-80-symbolic`, `network-wireless-connected-80` |
| [`network-wireless-disconnected`](pixora/scalable/status/network-wireless-disconnected.svg) | `network-wireless-disconnected-symbolic` |
| [`network-wireless-off`](pixora/scalable/status/network-wireless-off.svg) | `network-wireless-off-symbolic` |
| [`notification-inactive`](pixora/scalable/status/notification-inactive.svg) | `preferences-desktop-notification` |
| [`system-cancel`](pixora/scalable/status/system-cancel.svg) | `process-stop` |
| [`weather-clear-night`](pixora/scalable/status/weather-clear-night.svg) | `lighttable` |

</details>

<!-- gallery:end -->

## Update the gallery

Run `python3 scripts/update-readme.py` after adding, editing, renaming or removing icons. The script compares `pixora/scalable/` with the common ancestor of this branch and `origin/main`, including untracked SVGs in the working tree. Use `--base upstream/main` for a different reference. The SVGs supply the previews directly, so design edits appear without regenerating screenshots.

The same command builds the Pixora Dusk feature above and the
[Plasma screenshot gallery](kde/GALLERY.md) from [the KDE guide](kde/README.md).
Use `--kde-only` to update the screenshots section without Git history.
See [refreshing the previews](kde/README.md#refreshing-the-previews) for the optional renderer.

GitHub Actions checks both galleries, generated folder aliases and the Python and QML tests on pushes and pull requests to `custom`. Run the same checks locally with Node.js, Python 3 and Plasma's Qt 6 modules installed. The Qt binary path below is for Arch Linux.

```sh
python3 scripts/generate-accent.py --check
python3 scripts/update-readme.py --check
python3 -B -m unittest discover -s tests
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software /usr/lib/qt6/bin/qmltestrunner -input tests/qml
```

## Credits and license

Based on [Pixora by tsora1603](https://github.com/tsora1603/pixora-icons), inspired by [DeltaPixel](https://github.com/MrDeltaMan/DeltaPixel-Theme) and [Tux on Pixels](https://github.com/maxtron95/tuxonpixels-icon-theme). The custom artwork and tooling were developed with AI assistance.

[Artwork · CC BY 4.0](LICENSE.md) · [Code licenses and attribution](ATTRIBUTION.md) · [Design guidelines](CONTRIBUTING.md)
