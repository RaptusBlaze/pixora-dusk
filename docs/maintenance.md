# Manage Pixora packages

Open **Packages** in the Theme Manager. Select a row to work on that component.
The status and the main button both use the **Source** shown above the list.
**Local files** uses the AppImage or folder you started the manager from.
After an online check, you can switch between that source and the checked build.
LazyVim also requires Neovim. The review shows both components.

The last column shows the recorded version. Hover over a version to
see the short Git revision that distinguishes builds of the same release. A dash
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

Select a row to see the recommended action. Double-click for local files
and required tools. In the review, expand a component to see individual
files and hover over a filename to see its destination.

| Action | Effect |
| --- | --- |
| Review local changes | Adds this component to the saved selection, installs missing files and updates eligible files from the local build. |
| Repair locally | Replaces damaged managed files from the local build and fills gaps. Intact files from another build are kept. |
| Reinstall locally | Copies the local version again, including unchanged managed files. Use this to switch back from an online version. |

**Files up to date** means the local files match, but the recorded version
is missing or different. **Record version** shows the old and new records.
Confirming updates only those records. The files and saved selection stay
unchanged.

Switch away from active components before removing them. The manager
protects edited files during removal and may block an operation if an
active theme or an unknown path would be affected. Open **More actions**
for [Diagnostics and repair](diagnostics.md) or
[Uninstall local packages](../kde/README.md#uninstall-local-packages).

**Choose components** changes which groups are included in future updates.
Unchecking a group leaves its files in place. **More actions → Update saved
selection locally** reviews all selected components. Without a saved
selection, **Install default packages locally** reviews the default set.
Intact, differing assets installed
from an online build remain on that build. The manager rechecks the plan
just before it installs files. If the selection or files changed, open
a fresh preview.

## Keep your changes

When you update the saved selection, Pixora lists any components it
skips. You can update the remaining components without changing your
selection for next time. This works for local and online updates.

- **Local changes** are kept during batch updates. To replace them,
  select the component on its own and review the files. **Keep my files**
  cancels the change. **Back up and replace** saves the previous files
  before installing the new ones.
- A system-wide icon theme can coexist with your custom icons. **Open
  icon folder** takes you to the local overrides. Pixora leaves them in place.
- Matching file type rules installed independently stay under your control.
  For different rules, choose **Local files → File types → Review rules**.
  You can keep them or back them up and install Pixora's rules. Uninstalling
  restores the original rules if the installed copies are still intact.
- Pixora protects links and redirected destinations. **What can I do?**
  shows the affected location. After resolving a path conflict, use
  **Check again** to refresh the list.

## Online updates

1. Open **Online updates**. Choose **Stable** for the most recent numbered
   release merged into `main` or **Development** for the latest Pages build
   of `main`. The current row is preselected. Choose **Saved selection**
   to update multiple components together.
2. Click **Check now**. This requests version information, release notes
   and a short commit history from `raptusblaze.github.io/pixora-dusk/`.
   **Newer release** means the project has a newer build. The individual
   component may still have the same files. **Individual changes** shows
   the changes since your installed version when it appears in the last
   65 commits on this line of development. A stable release can be
   older than the local folder or an installed development build.
3. Choose **Download and review** to fetch the package archive, verify
   its size and SHA-256 against the metadata and prepare the selected
   components in a temporary directory. Review the destinations before
   confirming. If all files match, you may only need to **Record version**.
   After confirmation the manager returns to the list and shows the result.
   A changed or incomplete download stops the update. If a release changed
   during download, check again.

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
