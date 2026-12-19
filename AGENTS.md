# Pixora Icons · Custom

Work on `custom` for this fork. Check `git status -sb` before editing and preserve
unrelated changes. Read [CONTRIBUTING.md](CONTRIBUTING.md) for the design rules.

## Adding or updating icons

- Check existing artwork and aliases before drawing. For apps, look up the
  installed launcher's `Icon=` and `StartupWMClass=`. For Plasma widgets, check
  the icon names used by the widget, including state changes and symbolic variants.
- Draw on a 16×16 grid using the Resurrect 32 palette, a `#3E3546` outline and
  simple shading. Inspect at native size and enlarged on light and dark backgrounds.
  Keep related states aligned and distinguish them by shape as well as color.
- Save matching artwork in `pixora/16/<category>/<name>.png` and
  `pixora/scalable/<category>/<name>.svg`. Use a `0 0 16 16` SVG viewBox and
  integer coordinates. Pixora Dark shares these directories through symlinks.
- Use relative symlinks for alternate names. Check that each link resolves
  within the theme. Add a PNG alias only when its PNG target exists.
- For folder artwork or aliases, run `python3 scripts/generate-accent.py`
  followed by `python3 scripts/generate-accent.py --check`.

## Local KDE Plasma overrides

When installing individual icons, preserve the system theme. Link each SVG and
its aliases from the checkout into the corresponding category under
`${XDG_DATA_HOME:-$HOME/.local/share}/icons/pixora-dark/scalable/`. Use absolute
paths for these local links. Check existing destinations first. The full
installer can replace the entire local override directory.

Run `kbuildsycoca6 --noincremental` and verify each name with
`kiconfinder6 <name>`. This checks theme lookup. Verify the running widget
separately before claiming its appearance changed. Absolute launcher icon paths
and tray apps that supply their own images can bypass theme lookup.

## Gallery and tests

Run these commands from the repository root after changing icons.

```sh
python3 scripts/update-readme.py
python3 scripts/update-readme.py --check
python3 -B -m unittest discover -s tests
git diff --check
```

The gallery includes untracked SVGs and compares against the common ancestor
with `origin/main`. Use `--base upstream/main` for both gallery commands if needed.
Edit `LABELS` only when the generated display name needs correction. Keep the
generated README section in sync with the icons included in the change.
