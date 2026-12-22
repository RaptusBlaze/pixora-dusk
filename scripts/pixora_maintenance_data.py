"""Scoped package transactions and history at fixed Pixora destinations."""
from dataclasses import dataclass, replace
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil

import pixora_actions as actions
import pixora_theme as theme
from pixora_packages import (COMPONENTS, CURSOR, LAUNCHER, LAUNCHER_ICON, LAZYVIM, MIME_FILES, NVIM, LUALINE, P10K, ROOT, Item,
                             component_selection, digest)
from pixora_version import display

KNOWN = {LAUNCHER, LAUNCHER_ICON, *(n for group in COMPONENTS.values() for n in group)}
STALE = "Die Auswahl hat sich geändert. Vorschau erneut öffnen."


@dataclass
class Maintenance(actions.Plan):
    receipt: dict | None = None
    source: Path = ROOT
    build: dict | None = None
    snapshot: Path | None = None
    batch: bool = False


def managed_groups(packages):
    """Derive installed components independently from the update selection."""
    return tuple(c for c, assets in COMPONENTS.items()
                 if any(n in packages.entries and packages.managed(n, packages.destination(n))
                        for n in assets if n != "wallpapers/PixoraDusk"))


def installed(packages):
    saved = packages.selection()
    return managed_groups(packages) if saved is None else saved


def installed_builds(packages, key):
    """Compare installed payloads, excluding the locally generated cursor link."""
    for name in COMPONENTS[key]:
        if name == CURSOR or name not in packages.entries:
            continue
        path = packages.destination(name)
        if packages.managed(name, path) and os.path.lexists(path):
            yield packages.entries[name].get("build")


def protection(keys, remaining, packages):
    keep = {n for c in remaining for n in COMPONENTS[c]}
    if "plasma" in keys:
        from pixora_personal_data import preferences
        prefs = preferences()
        if prefs["automatic"]:
            keep.add(f'color-schemes/{prefs["schedule"]["palette"]}.colors')
    if os.path.lexists(packages.destination(LAZYVIM)):
        keep.update((NVIM, LUALINE))
    if "p10k" in keys and os.path.lexists(theme.zshrc_path()):
        text = theme.read("p10k")
        if text == theme.MISSING or ".p10k-dusk.zsh" in theme.zshrc_path().read_text():
            keep.add(P10K)
    if set(keys) - {"mime", "lazyvim", "nvim", "p10k"}:
        values = {k: theme.read(k) if "kitty" not in keys else theme.MISSING for k in theme.KEYS}
        values["kitty"] = theme.read("kitty") if "kitty" in keys else None
        screens = theme.desktops() if set(keys) & {"plasma", "wallpapers"} else []
        keep.update(actions.protected_files(values, screens))
    return keep


def can_replace_rules(packages, files):
    """Only offer an explicit takeover of ordinary, previously untracked local MIME files."""
    blocked = [i for i in files if i.action == "blocked"]
    return (packages.source == ROOT and bool(blocked) and {i.name for i in files} == set(MIME_FILES)
            and all(i.reason == "external" and i.name not in packages.entries and i.path.is_file()
                    and not i.path.is_symlink() and packages.safe_parent(i.name, i.path) for i in blocked))


def scope(keys, mode, source=ROOT, build=None, *, batch=False):
    packages = theme.packages()
    packages.source, packages.build = source, build or packages.build
    plan = Maintenance(mode, {}, tuple(keys), saved_components=packages.selection(), receipt=packages.entries,
                       source=source, build=packages.build)
    chosen = installed(packages)
    if mode == "uninstall":
        if len(keys) != 1 or keys[0] not in COMPONENTS:
            raise ValueError(str(keys))
        remaining = tuple(c for c in chosen if c != keys[0])
        retained = set(remaining).union(managed_groups(packages)).difference(keys)
        keep = protection(keys, retained, packages)
        assets = COMPONENTS[keys[0]]
        plan.files = [item for item in packages.removal_plan(protected=keep) if item.name in assets]
        # Never leave half of an active theme or a dependency in use.
        shared = {n for c in retained for n in COMPONENTS[c]}
        plan.errors.extend(str(item.path) for item in plan.files if item.action == "blocked"
                           or (item.action == "used" and item.name not in shared))
        if keys[0] == "nvim" and "lazyvim" in retained:
            plan.errors.append("LazyVim")
        plan.components = remaining
        if packages.mime_changes(plan.files) and not shutil.which("update-mime-database"):
            plan.errors.append("update-mime-database")
    else:
        groups = component_selection(keys)
        plan.components = component_selection((*chosen, *groups))
        if mode == "replace_rules":
            if groups != ("mime",) or source != ROOT or (build and build.get("channel")):
                raise RuntimeError(STALE)
            rules = [packages.inspect(name) for name in MIME_FILES]
            if not can_replace_rules(packages, rules):
                raise RuntimeError(STALE)
            plan.files = [replace(i, action="replace", reason="") if i.action == "blocked" else i
                          for i in rules if not packages.online_copy(i)]
        else:
            plan.files = packages.install_plan(components=groups, mode=mode)
        if mode == "update":
            if batch:
                plan.batch = True
                plan.components = plan.saved_components
                if tuple(keys) != chosen:
                    plan.errors.append(STALE)
                actions.skip_unavailable(plan, packages, groups)
            plan.versions = packages.version_changes(plan.files)
            if plan.version_only:
                # Recording an existing installation must not opt it into future updates.
                plan.components = plan.saved_components
        plan.errors.extend(packages.problems(plan.files))
        actions.check_space(plan, packages)
    return plan


@dataclass(frozen=True)
class Snapshot:
    path: Path
    created: datetime
    size: int
    records: dict
    protected: bool
    valid: bool

    def versions(self):
        return ", ".join(sorted({display(r.get("build")) for r in self.records.values()}))


def snapshot(packages, directory):
    if (directory.parent != packages.data or not re.fullmatch("pixora-backup-[a-zA-Z0-9_-]+", directory.name)
            or directory.is_symlink() or not directory.is_dir()):
        raise ValueError(str(directory))
    manifest = directory / "manifest.json"
    if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size > 256 * 1024:
        raise ValueError(str(directory))
    data = json.loads(manifest.read_bytes())
    records = data["files"]
    if not isinstance(records, dict) or not records or not records.keys() <= KNOWN:
        raise ValueError(str(manifest))
    protected = any(directory.name in (entry.get("backup"), entry.get("recent", {}).get("backup"))
                    for entry in packages.entries.values())
    valid = True
    for name, record in records.items():
        dest = packages.destination(name)
        if (not isinstance(record, dict) or record.get("backup") != directory.name
                or record.get("path") != str(dest) or record.get("real") != str(dest.parent.resolve())
                or record.get("managed") not in (True, False)):
            raise ValueError(name)
        if not packages.verified_backup(name, record):
            valid = False
        if record.get("build"):
            display(record["build"])
    return Snapshot(directory, datetime.fromisoformat(data["created"]).astimezone(),
                    actions.file_size(directory), records, protected, valid)


def history():
    packages = theme.packages()
    snapshots = []
    for path in packages.data.glob("pixora-backup-*"):
        try:
            snapshots.append(snapshot(packages, path))
        except (ValueError, KeyError, TypeError, AttributeError, OSError, RuntimeError, RecursionError):
            # Legacy, relocated, or unreadable directories cannot authorize a restore or deletion.
            continue
    return sorted(snapshots, key=lambda snap: snap.created, reverse=True)


def rollback(directory):
    packages = theme.packages()
    snap = snapshot(packages, directory)
    if not snap.valid:
        raise ValueError(str(directory))
    plan = Maintenance("rollback", {}, (), snapshot=directory, receipt=packages.entries,
                       saved_components=packages.selection())
    for name, record in snap.records.items():
        dest = packages.destination(name)
        old = digest(dest)
        ok = (record["managed"] and packages.safe_parent(name, dest) and packages.managed(name, dest)
              and old and not dest.is_symlink() and old == packages.entries[name].get("digest"))
        if not record["managed"]:
            # Original user files are handled only by recovery or uninstall.
            plan.files.append(Item(name, dest, "foreign", old))
        elif ok and old == record["previous"]:
            plan.files.append(Item(name, dest, "same", old))
        else:
            plan.files.append(Item(name, dest, "rollback" if ok else "blocked", old,
                                   record["previous"], directory / name, record.get("build")))
            if not ok:
                plan.errors.append(str(dest))
    if packages.mime_changes(plan.files) and not shutil.which("update-mime-database"):
        plan.errors.append("update-mime-database")
    actions.check_space(plan, packages)
    return plan


def apply(plan, progress=None):
    fresh = rollback(plan.snapshot) if plan.snapshot else scope(
        plan.keys, plan.action, plan.source, plan.build, batch=plan.batch)
    packages = theme.packages()
    if (plan.errors or plan != fresh or packages.entries != plan.receipt
            or packages.selection() != plan.saved_components):
        raise RuntimeError(STALE)
    packages.source, packages.build = plan.source, plan.build or packages.build
    files = [i for i in plan.files if i.action in ("add", "replace", "same", "restore", "remove", "rollback")]
    packages._commit(files, None if plan.version_only or plan.batch else plan.components, progress)
    return packages.backup
