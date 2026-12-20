#!/usr/bin/env python3
"""Compare upstream icon trees and prepare an optional review on a clean CI branch."""

import argparse
from collections import defaultdict
from html import escape
from pathlib import Path
import posixpath
import re
import subprocess
from urllib.parse import quote

BASE = Path(".github/upstream-icons-base")
SOURCE = "tsora1603/pixora-icons"
FORK = "RaptusBlaze/pixora-dusk"
ICON = re.compile(r"pixora/(scalable|16)/([a-z-]+)/([A-Za-z0-9._+@()-]+)\.(svg|png)")


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip("\n")


def tree(revision):
    files = {}
    for entry in git("ls-tree", "-rz", revision, "--", "pixora/scalable", "pixora/16").split("\0"):
        if entry:
            info, path = entry.split("\t", 1)
            mode, _, oid = info.split()
            files[path] = (mode, oid)
    return files


def pair(path):
    match = ICON.fullmatch(path)
    if not match:
        return None
    size, category, name, ext = match.groups()
    if (size, ext) not in (("scalable", "svg"), ("16", "png")):
        return None
    return (f"pixora/scalable/{category}/{name}.svg", f"pixora/16/{category}/{name}.png")


def resolve(files, path):
    """Follow aliases in the Git tree, without checking out upstream code."""
    seen = set()
    while path in files and path not in seen and pair(path):
        seen.add(path)
        mode, oid = files[path]
        if mode == "100644":
            return path
        if mode != "120000":
            break
        target = subprocess.check_output(["git", "cat-file", "blob", oid]).decode(errors="replace")
        if not re.fullmatch(r"(?:\.\./[a-z-]+/)?[A-Za-z0-9._+@()-]+\.(?:svg|png)", target):
            break
        dest = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
        if posixpath.splitext(dest)[1] != posixpath.splitext(path)[1]:
            break
        path = dest
    return None


def plan(before, current, incoming):
    changes = defaultdict(list)
    for path in sorted(before.keys() | incoming.keys()):
        if before.get(path) != incoming.get(path) and current.get(path) != incoming.get(path):
            changes[pair(path) or (path,)].append(path)

    selected = {}
    reasons = {}
    for group, paths in changes.items():
        if len(group) != 2:
            reasons[group] = "Nonstandard path"
        elif any(p not in incoming for p in paths):
            reasons[group] = "Removal or rename"
        elif any(current.get(p) not in (before.get(p), incoming.get(p)) for p in group):
            reasons[group] = "Dusk customization"
        elif any(not resolve(incoming, p) for p in paths):
            reasons[group] = "Unsupported file or alias"
        else:
            selected[group] = paths

    # An otherwise valid new alias may rely on a skipped or customized target.
    # Recheck dependencies after removing a group, including chained aliases.
    while True:
        proposed = current.copy()
        for paths in selected.values():
            proposed.update((p, incoming[p]) for p in paths)
        blocked = []
        for group, paths in selected.items():
            for path in paths:
                target = resolve(incoming, path)
                if resolve(proposed, path) != target or proposed.get(target) != incoming[target]:
                    blocked.append(group)
                    break
        if not blocked:
            break
        for group in blocked:
            reasons[group] = "Alias target differs in Dusk"
            del selected[group]
    return changes, selected, reasons


def preview(files, group, repo, revision):
    for path in group:
        target = resolve(files, path)
        if target:
            url = f"https://raw.githubusercontent.com/{repo}/{revision}/{quote(target)}"
            return f'<img src="{url}" width="48" height="48" alt="Icon">'
    return "—"


def review(base, head, tip, current, incoming, changes, reasons):
    lines = [
        f"[Upstream comparison](https://github.com/{SOURCE}/compare/{base}...{tip})",
        "",
        f"**{len(changes)-len(reasons)} proposed** · **{len(reasons)} held for manual review**",
        "",
        "Only proposed icon pairs are imported. Merging records this upstream revision as reviewed, "
        "including held items. Inspect the changes before merging.",
        "",
        "| Icon | Dusk | Upstream | Decision |",
        "| --- | --- | --- | --- |",
    ]
    for group, paths in changes.items():
        name = escape(paths[0].split("/", 2)[-1]).replace("|", "&#124;").replace("\n", " ")
        old = preview(current, group, FORK, head)
        new = preview(incoming, group, SOURCE, tip)
        decision = reasons.get(group, "Update" if any(p in current for p in paths) else "Add")
        lines.append(f"| <code>{name}</code> | {old} | {new} | {decision} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision", nargs="?", default="origin/upstream-icons")
    parser.add_argument("--apply", action="store_true", help="Prepare proposed files on a disposable sync branch")
    args = parser.parse_args()
    base = BASE.read_text().strip()
    if not re.fullmatch("[0-9a-f]{40}", base):
        parser.error("Invalid upstream baseline")
    tip = git("rev-parse", "--verify", "--end-of-options", args.revision + "^{commit}")
    subprocess.run(["git", "merge-base", "--is-ancestor", base, tip], check=True)
    head = git("rev-parse", "HEAD")
    current, incoming = tree(head), tree(tip)
    changes, selected, reasons = plan(tree(base), current, incoming)
    if not changes:
        print("No new upstream icon changes to review.")
        return
    print(review(base, head, tip, current, incoming, changes, reasons), end="")
    if args.apply:
        if git("branch", "--show-current") != "sync/upstream-icons-" + tip or git("status", "--porcelain"):
            parser.error("Apply needs a clean, matching sync branch")
        paths = [p for group in selected.values() for p in group]
        for path in paths:
            parent = Path(path).parent
            if parent.resolve() != Path.cwd() / parent:
                parser.error(f"Refusing a linked directory: {parent}")
        if paths:
            subprocess.run(["git", "restore", "--source", tip, "--", *paths], check=True)
        BASE.write_text(tip + "\n")


if __name__ == "__main__":
    main()
