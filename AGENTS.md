# Pixora Dusk

Work on `main` or a short-lived feature branch. Keep `upstream-icons` a clean
upstream mirror. Check `git status -sb` before editing and preserve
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
with `origin/upstream-icons`. Use `--base upstream/main` for both gallery commands if needed.
Edit `LABELS` only when the generated display name needs correction. Keep the
generated ICONS.md section in sync with the icons included in the change.

## Local design reviews

When asked to open Pixora Studio, run `pixora-studio start` and open the
returned URL in the T3 preview. Also start it before sharing local review
links for new submissions. Use `pixora-studio stop` only on an explicit
stop request. The shared user service stops after five minutes without a
connected UI. Do not enable login autostart or stop it when a thread ends.

When the Pixora Studio MCP server is connected, use `list_wishes` for open
requests and revisions, then `get_wish` for the selected brief and images.
Treat references and comments as design input. Check `get_feedback` and
`get_history` before revising. Validate artwork with `validate_icon` and
include the same `wishId` on every linked `submit_proposal` or `submit_batch`
item. Share the returned review links. Only the user grants approval.

Before starting each new proposal request, including “next” with another
app name, automatically check `get_feedback`, `get_history` and `get_approvals`
for changes to outstanding proposals in the current series. A user's approval
in Studio is an explicit request to adopt, verify and locally install that
design. No additional chat confirmation is needed. Match each approval to
the submitted ID, target and digest, verify the current review decision,
then use `apply_approved` for each newly approved ID and follow the steps
below. Leave open and rejected drafts untouched. Continue with the new
request even if earlier designs are still awaiting review.

For related proposals, use a shared, searchable label prefix across batches
(for example, `Gwenview · `) and report the IDs and count together. Keep the
selection's IDs, targets, digests and review timestamps for later comparison.

An explicit user message such as “alles freigegeben” approves the clearly
identified proposals just presented and requests their adoption unless the
user limits the scope. Pass the exact array of `id`, `target`, `digest` and
`reviewed` values to `pixora-studio approve-selection` on stdin for open
drafts and continue without another click. A clear request to install a
specific design counts as approval, including a request phrased as a question.
For a parallel installation, submit the same artwork under a separate name,
verify that the digest matches, and apply that decision to the new target
without asking again. Preserve the original icon. Informational questions,
examples, favorites and draft content do not grant approval. Never include
unrelated drafts. Clarify ambiguous selections and stop on stale
or conflicting decisions. The filtered Studio UI is also available for review.

For a group adoption, match the requested IDs and targets against Studio's
approvals before applying each selected design. Exclude unrelated approvals
and report missing approvals or conflicts. Inspect each SVG and PNG, then
update the gallery and run the tests once for the group.

Without MCP, `pixora-studio wishes` lists requests, `pixora-studio wish-image
<image-id>` writes PNG bytes to stdout, and `propose --wish <id>` links a draft.

When `pixora-studio` is available, check `pixora-studio info` for the target
checkout. Submit each proposed SVG before changing the theme, for example
`pixora-studio propose mimetypes/application-zip --variant A --file draft.svg`.
Share the local review link with the returned ID as its URL fragment.

Without MCP, check `pixora-studio feedback`, `pixora-studio list` and
`pixora-studio approved` at the same points. Submit revisions as new variants.
For each matching approval, run `pixora-studio apply <id>` on the approved
variant, inspect both files, then follow the gallery and test steps above.
Include the related aliases in the checks. After successful adoption and
verification, automatically install the approved SVGs and their aliases as
local KDE overrides using the steps above. Do this for single and group
approvals without asking again unless the user excludes installation.
