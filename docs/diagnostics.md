# Diagnostics and repair

Open **Packages → More actions → Diagnostics and repair** in Pixora Theme
Manager. The system check reads local files and environment variables. You can
filter by section or search by component, application or path. Select a row
to see the evidence.

**Issues** include missing or altered managed packages, broken symbolic links,
conflicts and missing tools required by installed components. **Notes** include
intentional overrides, application launchers that bypass the theme and optional
tools. A note can be left alone if the current behavior is what you want.

## Repair an installation

1. Select the affected package. The details show its destination, recorded and
   current fingerprints for changed files, and examples of broken links.
2. Click **Review repair**. Inspect the complete list for that component.
   Missing resources can be installed from the manager's local copy. Existing
   files that will be replaced are backed up first. An intact installation of a
   different release does not need a repair.
3. Confirm **Repair**. The manager rechecks the plan before writing and runs
   diagnostics again afterwards. You can also click **Check again** after a
   manual fix.

The normal package protections apply. A conflicting local override, an
unrecognized installation or a damaged receipt can prevent automatic repair.
Keep any intentional changes. Open **Packages → More actions → Backup history**
to see [available snapshots](maintenance.md#backups-and-recovery).

## Check icons and launchers

- Incomplete local Pixora icon directories can overlay the system installation.
  For a modified managed icon theme, the check identifies changed artwork when
  the manager has the matching original version.
- Open an application in the [icon browser](icon-browser.md) to choose a
  replacement or restore a launcher assignment. A fixed path bypasses theme
  lookup. A missing match means the launcher requests a name outside the
  manager's catalog.
- A cache older than the newest icon or application file is a hint. Multiple
  KDE application databases may exist for different languages and search
  paths. The check compares the newest database it finds.
- To rebuild the KDE application database, select **Cache → Applications** and
  confirm **Refresh KDE cache**. This runs `kbuildsycoca6 --noincremental` for
  your account. The check leaves theme caches and the running session intact.
  If icons still look stale, reopen the application or sign out and back in.

Missing tools and unsupported sessions are reported for manual attention.
The manager does not install distribution packages or restart Plasma.
