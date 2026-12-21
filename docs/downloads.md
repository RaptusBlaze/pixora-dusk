# Download Pixora Dusk

The [download page](https://raptusblaze.github.io/pixora-dusk/#downloads)
shows the compressed size of each archive, the base version, source commit
and date. Choose **DE** or **EN** to change languages. The site remembers
that choice in your browser when local storage is available.

All three downloads come from the same development build of `main`.
For a numbered release, use [GitHub Releases](https://github.com/RaptusBlaze/pixora-dusk/releases).
Older releases may offer a different selection of files and features.

| Download | Included | First step after extraction |
| --- | --- | --- |
| [Icons](https://raptusblaze.github.io/pixora-dusk/pixora-dusk-icons.tar.gz) | Pixora, Pixora Dark and Pixora Accent | Run `Pixora-Icons.sh` with KDialog or Zenity, or run `./scripts/install.sh` in a terminal. [Icon guide](install-icons.md) |
| [Full desktop](https://raptusblaze.github.io/pixora-dusk/pixora-dusk.tar.gz) | Icons, KDE Plasma 6 theme, Theme Manager, optional extras | Save the folder somewhere permanent and run `Pixora-Setup.sh`. [Guided setup](../README.md#guided-setup) |
| [Extras](https://raptusblaze.github.io/pixora-dusk/pixora-dusk-extras.tar.gz) | Kitty, Neovim, LazyVim, Powerlevel10k and file type rules | Follow the [manual instructions](../extras/README.md) for your application from the extracted root. |

## Check before extracting

Download the corresponding **SHA-256** file from the same build. Keep both
files together and run the matching command from that folder.

```sh
sha256sum -c pixora-dusk-icons.tar.gz.sha256
sha256sum -c pixora-dusk.tar.gz.sha256
sha256sum -c pixora-dusk-extras.tar.gz.sha256
```

If the check fails, discard that download and fetch both files again.
Use an archive tool that preserves Linux symlinks and executable permissions.
For example, extract the desktop with `tar -xzf pixora-dusk.tar.gz`.
Run the launchers as your regular user.

## First launch

The full setup needs Bash and Python 3.10+ on Plasma 6. With your consent,
it can install PySide6 into a private Python virtual environment. For
distribution packages or a missing `venv` module, see the Arch Linux,
Debian, Ubuntu and Fedora instructions under [Downloads](https://raptusblaze.github.io/pixora-dusk/#install).
The standalone icons and manual extras need no Python or Theme Manager.

See the [AppImage feasibility test](appimage.md) for the current offline
runtime experiment and the remaining work before a portable build.

[Compare Pixora Dusk, Pixora Mint and Pixora Ember](https://raptusblaze.github.io/pixora-dusk/#colors)
to see how each color scheme highlights the selected window. The time
of day at the top of the page controls the wallpaper independently.
In the Theme Manager, open **Colors → Color scheme** to apply your choice.

## Local build

From a Git checkout, run `python3 -B scripts/build-site.py` and open
`_site/index.html`. The template, styles and script come from `site/`.
Downloads and gallery artwork come from the committed revision. Archive
entries keep relative links and executable flags. The manager reads
[`downloads.json`](https://raptusblaze.github.io/pixora-dusk/downloads.json)
for development updates. Its archive entries include exact byte sizes and
SHA-256 checksums. The full desktop and extras also carry a `BUILD.json`
with their version, commit and date.
