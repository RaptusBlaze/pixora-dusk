# Icon browser

Open **Icons → Browse icons** in Pixora Theme Manager. Browsing and searching work
offline. The gallery reads the artwork bundled with the manager.

- Search for a name, alias, application or MIME type such as `application/pdf`.
  Each drawing appears once. Pick a name from the list beside **Copy** to
  copy the original name or one of its aliases.
- Compare the drawing on light and dark backgrounds. **Save SVG** keeps the
  source artwork. **Save PNG** writes a transparent square at the preview size.
- In **Applications**, filter by coverage or search by application name, desktop
  file ID, icon or window class. The list includes launchers visible to KDE in
  the XDG applications directories, honoring local overrides and hidden entries.

**Covered** means Pixora contains the requested icon name. **Fixed path** means
the launcher specifies its own file. **Missing** indicates that no Pixora
drawing matches. The active desktop theme, running applications and tray icons
may show a different image.

## Give one application a different icon

1. Select the launcher under **Applications**. Choose **Choose another icon**,
   select a drawing and click **Assign icon**. Alternatively, start with a
   drawing and click **Choose application**.
2. Check the launcher name, destination and new artwork in the confirmation.
   The change affects that desktop file alone, even if other applications use
   the same icon name.
3. To undo, select the launcher again and click **Restore original**.

The manager copies the SVG into `$XDG_DATA_HOME/pixora/launcher-icons` and
writes its absolute path into the main and translated icon fields. Launcher
commands, translations and action icons are preserved. The manager asks KDE
to refresh its application cache after a change. Reopen a pinned application
if its old icon is still visible.

A system launcher gets a local copy under `$XDG_DATA_HOME/applications`.
This copy takes precedence over future system launcher updates. Restore the
original to remove the override, then reassign if needed. If a local file
already existed, Pixora saves its original contents in a private record under
`$XDG_STATE_HOME/pixora/launcher-icons` and restores those bytes on undo.
The default XDG roots are `~/.local/share` and `~/.local/state`.

A launcher marked **Edited elsewhere** has diverged from its record. Inspect
the files before making more changes. Pixora refuses to replace a conflicting
file or write through a redirected destination.

## Transfer icon assignments

Choose **Configuration → Export configuration** to save your assignments.
On the other machine, open **Configuration → Load configuration** and review
the proposed changes. Each assignment pairs a desktop file ID with an artwork
ID. If a launcher or drawing is missing, uncheck **Import application icons**
to load the other settings. **Export design only** omits icon assignments.

## Request a missing design

Select the launcher and choose **Request icon**. Review the draft, which
includes the application name, icon basename and window class. Confirming
opens the draft on GitHub in your browser. You can edit it and attach a
reference before submitting the issue yourself.
