# Download Pixora Dusk

Choose one of two main downloads on the [download page](https://raptusblaze.github.io/pixora-dusk/#downloads).
The site shows the actual file sizes, source commit, base version and build
date. Choose **DE** or **EN** to change languages.

- **[Pixora Theme Manager](https://raptusblaze.github.io/pixora-dusk/Pixora-Dusk-x86_64.AppImage)**
  for KDE Plasma 6 on Linux x86-64. Allow execution and open it. First
  launch opens setup. For the optional menu entry, setup offers to move
  the file to `~/Applications/` or a folder of your choice. Use the same
  application for later adjustments. Python and Qt are included.
  [AppImage guide and FUSE help](appimage.md)
- **[Icons only](https://raptusblaze.github.io/pixora-dusk/pixora-dusk-icons.tar.gz)**
  for Linux desktops. Extract the archive and run `Pixora-Icons.sh` with
  KDialog or Zenity, or run `./scripts/install.sh` in a terminal.
  [Icon installation and recovery](install-icons.md)

The site follows `main`. For a numbered release, use
[GitHub Releases](https://github.com/RaptusBlaze/pixora-dusk/releases).
Older releases may offer a different selection of files and features.

## Install without scripts

Use your file manager to [copy just the icons](install-icons.md#manual-installation)
from the icon archive or [install the Plasma desktop](manual-desktop.md)
from `pixora-dusk.tar.gz`. Both guides cover backups and removal.

## Other downloads

- The [desktop archive](https://raptusblaze.github.io/pixora-dusk/pixora-dusk.tar.gz)
  is a runnable copy of the same manager, desktop assets and extras.
  It omits the bundled runtime and repository development files.
  Extract it to a permanent folder and run `Pixora-Setup.sh` with Bash and
  Python 3.10+. If needed, the manager offers to install PySide6 in a
  private virtual environment. See [first launch](../kde/README.md#first-launch).
- The [extras archive](https://raptusblaze.github.io/pixora-dusk/pixora-dusk-extras.tar.gz)
  has [manual instructions](../extras/README.md) for Kitty, Neovim, LazyVim,
  Powerlevel10k and file type rules.
- See [Arch packages](../aur/README.md) or get the full
  [Git repository](https://github.com/RaptusBlaze/pixora-dusk) for development.

## Check before opening

Download the matching **SHA-256** file from the same build. Keep both
files together and run the command for your download from that folder.

```sh
sha256sum -c Pixora-Dusk-x86_64.AppImage.sha256
sha256sum -c pixora-dusk-icons.tar.gz.sha256
sha256sum -c pixora-dusk.tar.gz.sha256
sha256sum -c pixora-dusk-extras.tar.gz.sha256
```

If the check fails, discard that download and fetch both files again.
For archives use a tool that preserves Linux symlinks and executable
permissions, for example `tar -xzf pixora-dusk-icons.tar.gz`.
Run the launchers as your regular user.

## Local build

From a Git checkout, run `python3 -B scripts/build-site.py` and open
`_site/index.html`. Follow the [AppImage build steps](appimage.md#build-and-test)
to include the executable. Downloads and gallery artwork come from the
committed revision. The manager reads
[`downloads.json`](https://raptusblaze.github.io/pixora-dusk/downloads.json)
for development updates. Its archive entries include exact byte sizes and
SHA-256 checksums. The desktop and extras also carry a `BUILD.json` with
their version, commit and date.
