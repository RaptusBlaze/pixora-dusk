# Contributing Guidelines

Thank you for your interest in contributing to this project!
Pixora Dusk welcomes bug reports, pull and feature requests, and suggestions!

## Repository layout

| Area | Source | Entry point |
| --- | --- | --- |
| Guided setup | `scripts/pixora_setup.py`, `scripts/pixora_runtime.py` and `scripts/pixora_actions.py` | `./Pixora-Setup.sh` |
| Icons | `pixora/`, `pixora-dark/`, `pixora-accent/` | [Icon guide](docs/install-icons.md) · `scripts/install.sh` |
| Plasma desktop | [kde/](kde/README.md) | `scripts/install-global-theme.sh --kde-only` |
| App themes and MIME rules | [extras/](extras/README.md) | Individual setup guides |
| Packaging | [aur/](aur/README.md) and `scripts/icon_archive.py` | Arch packages and the portable icon archive |
| Theme Manager AppImage | [packaging/appimage/](packaging/appimage/) | [Build and test the single-file app](docs/appimage.md#build-and-test) |
| Website | `site/` | `python3 scripts/build-site.py` |

Keep the icon directories side by side at the repository root. Dark links
to Pixora, Accent inherits from it and the upstream comparison uses these
paths. Run `python3 scripts/icon_archive.py` to build the icon download and
its SHA-256 checksum under `dist/`. The Pages build uses the same builder.
The [icon guide](docs/install-icons.md) doubles as the archive's README.

Keep KDE assets in `scripts/dusk-packages.txt`, one component name and
relative path per line. Shared assets can appear in more than one group.
Map application files in `scripts/pixora_packages.py`. Keep the component
keys stable for saved selections and the installed paths stable for the
Theme Manager's installation records. Test new components with a temporary
home and XDG directories. A preview must leave packages and settings untouched.
Keep the runtime check in the manager so the menu and file manager share
one environment. Imports, tests and preview exports must never download Qt.

## Bug Reports

Before opening an issue: 
- Search existing issues, your problem may have already been mentioned.
- Make sure you're using the latest version.

Please include in your report: 
- Your distro (Ubuntu, Arch, Fedora... Or  any of their derivatives);
- Your DE (GNOME, KDE, XFce...)
- Theme version;
- Steps to reproduce the bug (if applicable);
- Screenshots (if applicable).

## Icon Requests

Please refrain from adding multiple icon requests into the same issue, as this makes the workflow quite chaotic.

## Pull Requests

Pull Requests must follow the **Design Guidelines** described below. <br>
Please keep PRs small and focused:
- One feature per PR;
- One fix per PR;
- No unrelated changes.

---

# Pixora Dusk Icon Design Guidelines

***These Guidelines are still work-in-progress and are subject to change!***

If you want to make icons for Pixora Dusk, these guidelines should point you to the right direction. Although they are not that strict, you should still keep them in mind for consistency reasons. <br>
These guidelines apply to every app, be it Discord, Firefox, Steam (branded apps); or Settings, Accessibility, File Manager (non-branded apps).

This fork welcomes fully AI-generated icons. The same design guidelines apply to all submissions. No AI disclosure is required.

## Taking References

You're free to use any version you want from any app icon for reference, besides the really old ones if the app has been through many rebrandings. Also try to keep the designs consistent with existing ones!

## Color Palette
Pixora Dusk uses a specific color palette. You can check it out by clicking [here](https://lospec.com/palette-list/resurrect-32)!
This, together with the vectorizing rule, should be the only rule that is very strict. Please refrain from using any color outside of the 32 ones that Resurrect offers, as this would ruin the general aesthetic of your icon when comparing it with the rest.

Be creative with your designs! If you're not that deep into art, many times you'll think that it's impossible to draw an icon without a specific color, but it is very much possible if you try hard enough. 
You're free to tweak the original icon aesthetic as much as you want, as long as it does not make it unrecognizable. Have fun!

Visual representation of the color palette:

![Color Palette](.github/resurrect-32-32x.png)

## Borders

Every app icon has a border. Its purpose is to keep the icons 'away' from any background color and define their own space on the screen. Since they are all drawn on a 16x16 grid, every color matters, and avoiding background fading is super important. 

A border has three simple criteria:
- It should be colored `#3E3546`;
- It should go around the **entire** icon (so avoid coloring the edges of the grid as much as possible);
- If the icon has any "hollow" (transparent) section, or an internal border (think of a donut shape) it should go there as well.

Here you can see examples of GOOD borders and BAD borders:

![Borders Examples](.github/borders-examples.png)

Why are those borders considered 'bad':

1. The first one has the wrong color (`#625565` instead of `#3E3546`);
2. The second one does not go all the way around, since there's a part of the icon on the edge of the grid. It is actually possible to make this border good — the icon width is 14px;
3. The third one only goes around the external part of the icon, leaving the inside region incomplete.

## Shading

Every icon should have some sort of shading, except monochromatic ones (eg.: GitHub, Monochrome, Hydra Launcher), and rare exceptions, like Nvidia's, where it kind of has some shading originally already, and that is enough. This is to keep visual consistency between the icons.

Shading is (most of the time) done assuming the light source is above the object, so a lighter tone on the top part and a darker one on the bottom part should suffice. It is also quite simplistic, so a single-pixel line should be enough.
This is when the limitations of the 32-color palette shine the most!

Example of shaded vs non-shaded versions of the same icon:

![Shade vs No Shade](.github/shading-example.png)

## Glyphs and General Advice

Keep in mind that pixel art is not about taking the full resolution version of an image and resizing it down; it's actually redrawing it from scratch, where every single pixel matters and actually represents a significant portion of the whole image. You can see this clearly on this project, since we're limited to mere 256 pixels IN TOTAL for every single image. 

When drawing the glyph of any app, try to think which portion of the whole image the last pixel(s) you've drawn actually represents. You'll be surprised of how often you notice that the final result is getting distorted, and you'll know exactly why by applying this thought process.

## Vectorizing

Every app icon should be vectorized so it scales to different sizes without needing separate files.

[Aseprite](https://www.aseprite.org/) can export your artwork directly as a vector `.svg`, making it a great choice for drawing icons for the theme! If you have it, you can skip the scripts.

If you don't have Aseprite, follow the tutorial below to convert your PNGs to SVG using the provided scripts.

### Tutorial:

>[!Note] 
> Claude AI was used to build the entirety of both `vectorizing.sh` and `svgfit.py` scripts, since I don't know how to code myself. They were tested on my own machine before being pushed to the repo, and are of course available for further inspection. They should work without any issues, since it's just a `.png > .svg` process inside a localized group of directories. Each major step of `vectorizing.sh` can be done manually, and `svgfit.py` only exists to replace Inkscape CLI tools, since they're not compatible with GNU Parallel for multi-processing.

1. **[⚠️ IMPORTANT]** After finishing your design on your favorite 16x16 canvas, export the file to any directory named `16x16/`;
2. Make sure to have [imagemagick](https://imagemagick.org/script/download.php#gsc.tab=0), [vtracer](https://github.com/visioncortex/vtracer), [scour](https://deepwiki.com/scour-project/scour/2.1-installation), [python-lxml](https://github.com/lxml/lxml?tab=readme-ov-file), and [parallel](https://www.gnu.org/software/parallel/) installed;
3. Have the provided [vectorizing.sh](scripts/vectorizing.sh) and [svgfit.py](scripts/svgfit.py) scripts available ***outside***  the `16x16/` directory with your design(s);
4. Execute `vectorizing.sh` via any way you like, e.g. by doing `./vectorizing.sh`;
5. You should now have a directory named `svg/` containing all the traced files;
6. Read this tutorial again and make sure you understand each step;
7. Done! :)

## Folder Icons

Most folder icons also need a **Pixora Accent** version to follow the user's KDE accent color. `generate-accent.py` creates this version from the original icon. The script links `folder-nixos` and Dolphin's nine explicit folder colors to their original artwork so they keep their colors. Include the matching `pixora-dusk-folder-*` drawing for the Theme Manager's second folder shape.

Start from an existing folder on the **16x16 grid** and keep its shape. Use `#E3C896` for the body, `#AB947A` for the glyph and `#3E3546` for its outline. Keep the white paper and the lines between the smaller folders as they are. The original drawing still follows the Resurrect 32 palette; Accent uses matching colors automatically.

### Tutorial:

>[!Note]
> You'll need Python 3.9 or newer. If the script cannot adapt a new folder, its conversion rules need to be updated in `scripts/generate-accent.py`. Make changes there and in the original artwork, then regenerate the Accent files.

1. Draw and vectorize the icon following the instructions above;
2. Save the PNG as `pixora/16/places/folder-<name>.png` and the SVG as `pixora/scalable/places/folder-<name>.svg`;
3. Add alternate icon names as relative symlinks in `pixora/scalable/`. The script will create their Accent versions too;
4. From the repository root, run `python3 scripts/generate-accent.py`, then `python3 scripts/generate-accent.py --check`;
5. Test Pixora Accent in KDE Plasma 6 with different accent colors, light/dark backgrounds and selected icons. Check for leftover beige/brown pixels, and make sure the glyph is darker than the folder;
6. Include the original PNG/SVG, symlinks, generated `pixora-accent/` files and screenshots in your PR. Regenerate whenever the original artwork or its aliases change;
7. Done! :)

---

# License Reminder
By contributing, you agree that your contributions will be licensed under the same license as the project.



## Update the gallery

Run `python3 scripts/update-readme.py` after adding, editing, renaming or removing icons. The script compares `pixora/scalable/` with the common ancestor of this branch and `origin/upstream-icons`, including untracked SVGs in the working tree. Use `--base upstream/main` for a different reference. The SVGs supply the previews directly, so design edits appear without regenerating screenshots.

The same command builds the Pixora Dusk README feature and the
[Plasma screenshot gallery](kde/GALLERY.md) from [the KDE guide](kde/README.md).
Use `--kde-only` to update the screenshots section without Git history.
See [refreshing the previews](kde/README.md#refreshing-the-previews) for the optional renderer.

GitHub Actions checks both galleries, generated folder aliases and the Python and QML tests on pushes and pull requests to `main`. Run the same checks locally with Node.js, Python 3 and Plasma's Qt 6 modules installed. The Qt binary path below is for Arch Linux.

```sh
python3 scripts/generate-accent.py --check
python3 scripts/update-readme.py --check
python3 -B -m unittest discover -s tests
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software /usr/lib/qt6/bin/qmltestrunner -input tests/qml
```

## Branches and site

Use `main` or short-lived `feature/*` and `fix/*` branches. Keep `upstream-icons`
as a fast-forward mirror of [Pixora Icons](https://github.com/tsora1603/pixora-icons).
The gallery compares against the common ancestor. If the mirror is missing
in a fork, use `--base upstream/main` with the original repository as `upstream`.

### Reviewing upstream icons

[Review upstream icons](https://github.com/RaptusBlaze/pixora-dusk/actions/workflows/upstream-icons.yml)
runs Mondays at 08:17 Berlin time and can also be started manually on `main`.
It advances the mirror without merging it into the desktop branch. A history
rewrite stops the check. If a review is open, the next batch waits for it.

The workflow compares the revision in [the review marker](.github/upstream-icons-base)
with the source. It proposes changes to SVG and PNG icons under `pixora/`
as pairs. Customizations, removals and unsupported aliases stay out of the
import and appear in the comparison. Review the images, generated Accent
files and gallery before merging. A marker-only PR can record a batch of
held changes. Closing a PR suppresses that upstream revision. The next
revision is compared with the last merged marker, so unmerged changes can
appear again. Delete the temporary sync branch after review.

For a read-only comparison run `git fetch origin upstream-icons` and then
`python3 scripts/upstream-icons.py`. The workflow never runs upstream scripts
or approves or merges a PR. GitHub may ask a maintainer to start PR checks.

### Project site

Run `python3 scripts/build-site.py` from the repository root and open
`_site/index.html` to preview the site. The icon search index includes aliases.
The Pages workflow publishes the site on pushes to `main`.
Run `python3 scripts/generate-daycycle.py` with Pillow and librsvg to regenerate
the artwork, README banner and social card. Upload the card in the repository's
Social preview settings when the artwork changes.

### Pre-push and release checks

After the gallery and test commands above, check the committed downloads
from a full checkout with tags. Both builders verify their update archives
with the same reader as the Theme Manager.

```sh
git diff --check origin/main...HEAD
python3 -B scripts/build-site.py
python3 -B packaging/appimage/build.py
python3 -B tests/check_appimage.py
python3 -B scripts/build-site.py --appimage dist/Pixora-Dusk-x86_64.AppImage
python3 -B scripts/build-stable.py
(cd _site && sha256sum --check *.sha256)
```

For x86-64 releases attach `Pixora-Dusk-x86_64.AppImage` and the independent
`pixora-dusk-icons.tar.gz` with their checksums. Use the verified artifacts
from the tagged commit. Keep the desktop and extras archives available
under additional downloads. See [AppImage testing](docs/appimage.md#build-and-test)
for the X11 and Wayland checks.

`downloads.json` identifies the development commit. `stable.json` follows
the highest numbered release tag merged into that commit. Push the release
commit to `main` first. Once the checks pass, push its `vX.Y.Z` tag.
[Refresh stable downloads](.github/workflows/refresh-stable.yml) starts a
new [Pages build](.github/workflows/pages.yml) on `main`, the only branch
allowed to deploy to `github-pages`. The two runs have separate statuses.
Check the Pages deployment and verify the version and revision in
[stable.json](https://raptusblaze.github.io/pixora-dusk/stable.json).
You can rerun **Refresh stable downloads** from Actions without moving a tag.

Before a numbered release, move the release notes from `Unreleased`
to a dated heading such as
`## 0.2.0 · 2026-12-20`, update the README release links and package filename,
and refresh [both Arch recipes and their metadata](aur/README.md#build-from-the-release-tag).
Check that the two Arch artifacts carry the intended version. A package
with a `.r…` suffix is a development snapshot.
