# Manage Pixora packages

Open **Packages** in the Theme Manager. The table shows each component, its
status, its installed version and the version in the AppImage or local folder. A short
Git revision distinguishes two builds with the same base version. A dash
means there is no version record for that installation. A component can
contain files from multiple versions when other components share resources.

## Local actions

From setup, **Deactivate or uninstall** opens **Packages** without saving
pending selections. Select a row to see the available actions.

- **Deactivate** reviews the previous settings saved by Pixora. If you
  activated a theme manually, switch back in KDE System Settings or the
  relevant application first.
- **Uninstall** previews removal of the selected component. Active,
  shared and edited files are protected.
- **More actions → Uninstall local packages** reviews all managed changes.
  The AppImage itself stays in its folder.

Select a row and open **Details and actions** or double-click the row.
The preview lists destinations and any required tools. Review the proposed
changes before confirming.

| Action | Effect |
| --- | --- |
| Install / update | Adds this component to the saved selection, installs missing files and updates eligible files from the local build. |
| Repair | Replaces damaged managed files from the local build and fills gaps. Intact files from another build are kept. |
| Reinstall | Copies the local version again, including unchanged managed files. Use this to switch back from an online version. |
| Remove component | Removes eligible managed files and restores saved originals. Files needed by another installed component stay in place. |

Switch away from active components before removing them. The manager
protects edited files during removal and may block an operation if an
active theme or an unknown path would be affected. Open **More actions**
for [Diagnostics and repair](diagnostics.md) or
[Uninstall local packages](../kde/README.md#uninstall-local-packages).

**Choose components** changes which groups are included in future updates.
Unchecking a group leaves its files in place. **Update locally** uses
the local build and your selection. Intact, differing assets installed
from an online build remain on that build. The manager rechecks the plan
just before it installs files. If the selection or files changed, open
a fresh preview.

## Online updates

1. Open **Online updates**. Choose **Stable** for the most recent numbered
   release merged into `main` or **Development** for the latest Pages build
   of `main`. Select an individual component or the installed selection.
2. Click **Check now**. This requests version information, release notes
   and a short commit history from `raptusblaze.github.io/pixora-dusk/`.
   The manager uses the installed revision to show changes since the
   previous build. If the revision is outside the last 65 commits on this
   line of development, it shows the build notes. A stable release can be
   older than the local folder or an installed development build.
3. Choose **Download and review** to fetch the package archive, verify
   its size and SHA-256 against the metadata and prepare the selected
   components in a temporary directory. Review the destinations before
   confirming. A changed or incomplete download stops the update. If a
   release changed during download, check again.

**Check for updates at startup** is off by default. When enabled it fetches
only the metadata for the chosen channel. A dot beside **Packages** marks
an available update when the revision history confirms it. Your application
list, package selection and local settings stay on your machine. You choose
when to download and install anything.

The two feeds are built by `scripts/build-site.py` and `scripts/build-stable.py`
and become available when the site is deployed. The stable build requires
Git history and a merged `vX.Y.Z` tag. Offline operation and updates from
the local build remain available if a feed is missing.

Online updates change user packages. They can include executable desktop
resources such as QML and editor plugins. The checksum comes from the same
site as the archive. Install only builds you trust. To update the manager,
its setup and its bundled icon gallery, close the manager and replace
the [AppImage](appimage.md#updates-and-moving-the-file) or the
[desktop archive contents](downloads.md) at the same path, or update your checkout.

## Backups and recovery

Open **Packages → More actions** to find both recovery options.
**Restore backup** undoes the last batch of replaced files. Use it to
undo a repair and recover the original local contents.

**Backup history** shows the date, size and recorded versions of snapshots
created by the current manager. Select one to inspect the folder or review
restoring the previous managed files. Returning to an earlier version makes
a fresh backup of the current files. Recovery leaves newly added files,
desktop settings and the saved selection in place.

The manager checks file fingerprints and destinations before restoring.
Changed installations and damaged backups can block recovery. Personal
originals are reserved for quick recovery or uninstallation. They are
excluded from version rollback. Older backups without a manifest can
still be used by the existing recovery action when referenced in the
installation record. They stay outside the history list.

Backups live under `$XDG_DATA_HOME/pixora-backup-*`, normally
`~/.local/share/pixora-backup-*`. Keep copies needed for recovery.
The history offers to move unreferenced snapshots to the trash after
confirmation. Your desktop may reclaim that space only after emptying
the trash. The [standalone icon installer](install-icons.md) has its own
backup and restore commands.
