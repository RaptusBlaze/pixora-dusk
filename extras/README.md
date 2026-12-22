# Pixora Dusk extras

[Project](../README.md) · [Pear Desktop](#pear-desktop) · [Kitty](#kitty) · [Powerlevel10k](#powerlevel10k) · [Neovim](#neovim) · [File types](#file-type-icons)

With the **extras download**, run the manual steps below from the extracted
`pixora-dusk-extras` directory. The commands also work from the repository
root. Each integration works independently of the Plasma theme.

The **full desktop download** includes the [Theme Manager](../kde/README.md#first-launch)
and [guided setup](../README.md#guided-setup). Extras start unchecked.
From the full download or a checkout, run
`./scripts/install-global-theme.sh --components kitty,nvim` to install just
the Kitty palettes and Neovim colors. This saves both components for updates
and leaves the active terminal and editor settings alone.

## Pear Desktop

The [Pixora Dusk stylesheet](pear-desktop/pixora-dusk.css) pairs a plum
background with a gold playback bar and mint volume controls. It also
styles the Compact Sidebar, Synced Lyrics, Precise Volume and Video Toggle
plugins when enabled. The pixel moon and stars are embedded in the CSS.

In Pear Desktop 3.12.1, choose **Options → Visual Tweaks → Theme → Import
custom CSS file** and select `pixora-dusk.css`. Keep the file in place.
Pear stores its path and replaces the list of selected stylesheets on
import. Select any other CSS files you want to keep in the same dialog.
Restart Pear if the colors do not update immediately.

To disable the theme, click its path in the same menu and choose **Remove**.

## Kitty

The Kitty page previews the terminal and the Neovim status line together.
Choose **A · Plum** for gold and mint, **B · Graphite** for a subtle blue
mode label, or **C · Espresso** for apricot and sage. **Classic** keeps the
original palette shared with Konsole. The selection applies to Pixora Dusk
in Neovim as well. Restart both applications after applying it.

In the Theme Manager, select **Kitty → Apply**. The manager
installs the selected [palette](kitty/themes/) and switches the
theme include in `kitty.conf`. Restart Kitty to see the new colors.
**Restore previous** restores the previous include. The manager
leaves `current-theme.conf` untouched.

With no saved selection, the command-line desktop installer registers the palette if Kitty is installed.
Use `--kde-only` to skip it. To install just the palette from the
checkout, copy it into Kitty’s themes directory and use the
[Kitty theme picker](https://sw.kovidgoyal.net/kitty/kittens/themes/).

```sh
dir=${KITTY_CONFIG_DIRECTORY:-${XDG_CONFIG_HOME:-$HOME/.config}/kitty}
install -Dm644 'extras/kitty/themes/Pixora Dusk.conf' "$dir/themes/Pixora Dusk.conf"
kitten themes 'Pixora Dusk'
```

For automatic light and dark themes, use `kitten themes` interactively
and save Pixora Dusk as the dark theme.

### Kitty extras

Select **Extras → Kitty · Neovim opacity → Apply** in the Theme Manager.
Restart Kitty completely. The manager adds `dynamic_background_opacity yes`
and a [watcher](kitty/pixora-nvim.py) to your existing Kitty configuration.
The [dynamic opacity setting](https://sw.kovidgoyal.net/kitty/conf/#opt-kitty.dynamic_background_opacity)
must be enabled at startup. Remote control can stay disabled.

With [shell integration](https://sw.kovidgoyal.net/kitty/shell-integration/)
enabled, starting a local `nvim` makes the whole OS window opaque. The
active tab or split determines opacity. Leaving the editor restores the
previous value, including any manual adjustment. The watcher checks the
foreground process at command launch and on focus changes. Programs inside
SSH or tmux may be invisible to it.

**Extras → Kitty · Appearance** enables Powerline tabs, a cursor trail
and background blur where supported.

**Extras → Kitty · Tab bar** installs [tab_bar.py](kitty/tab_bar.py) and
selects the custom tab bar. Try the sample tabs in the preview. The active
tab has a gold underline. A Nerd Font supplies colored icons for the shell,
Neovim, SSH and Git. A mint book marks pagers including moor, less, more,
bat and delta, even when launched by Git or man in the same foreground
process group. The tab bar only sees local processes.

Orange gears mark Just, Make and Task. For example, `just build` shows
the first recipe name and omits its arguments. A foreground pager or editor
takes priority over the runner. Package managers such as Cargo, npm and pnpm
use a peach package icon. Docker and Podman use a light blue whale.
If multiple tabs show the same runner target, the tab bar adds the directory
name, for example `api · just build` and `web · just build`. Other titles show
the current directory or SSH host. Manual titles take precedence.

A mint dot marks running commands. With Kitty shell integration, a runner
or package manager seen running in a tab leaves a mint ✓ on success or a
coral ✗ on failure if it finishes in an inactive tab. Selecting the tab
clears the result. Commands that finish between redraws may go unseen.
The manager leaves existing unmanaged scripts alone and reports a conflict
if another custom bar is configured.

The tab bar takes precedence over Powerline in either installation order.
Select an extra and choose **Restore previous** to undo just that change.
Restart Kitty or reload its configuration after changing the tab bar.

## Powerlevel10k

For manual installation, copy [p10k-dusk.zsh](zsh/p10k-dusk.zsh) to
`~/.p10k-dusk.zsh`. In `.zshrc`, replace the line that sources your
current Powerlevel10k profile with `source ~/.p10k-dusk.zsh`. Keep the
old line as a comment so you can switch back. Open a new Zsh shell.

Select **Extras → Powerlevel10k · Dusk → Apply** and open a new Zsh shell.
This extra assumes you already load Powerlevel10k and use a Nerd Font.
The [Dusk profile](zsh/p10k-dusk.zsh) uses the terminal palette for the
two-line frame, Git changes, SSH context, background jobs and VPN indicators.
It works independently of Kitty. NetworkManager supplies the Proton VPN
server name when available. Each shell caches the result for five seconds
and refreshes it on the next VPN prompt. Tailscale alone needs no query.

The manager installs `~/.p10k-dusk.zsh` and switches one recognizable
profile line such as `source ~/.p10k.zsh` in `${ZDOTDIR:-$HOME}/.zshrc`.
It leaves your previous profile intact. **Restore previous** restores
that line and removes the unchanged Dusk copy. The manager reports a
conflict for symlinked startup files, ambiguous profile lines and
unmanaged Dusk files. It does not update your dotfile repository.

## Neovim

![Lua in Neovim with Tree-sitter and the Plum status line](lazyvim/neovim-plum.png)

The [Pixora Dusk color scheme](nvim/site/colors/pixora-dusk.lua) uses ivory
text on plum, mint types, green strings and violet keywords. It covers
Tree-sitter, LSP diagnostics, diffs and all 16 terminal colors. The editor
and Kitty share the same background (`#211e29`). The optional
[Kitty watcher](#kitty-extras) keeps Neovim opaque in a translucent terminal.
It needs no plugins. Run this from the checkout root for a read-only preview in a
true-color terminal.

```sh
nvim --clean -n -R --cmd 'set runtimepath^=extras/nvim/site' \
  +'set termguicolors' +'colorscheme pixora-dusk' extras/nvim/site/colors/pixora-dusk.lua
```

### LazyVim

To install manually, follow [Standalone Neovim](#standalone-neovim) first.
Copy [zz-pixora-dusk.lua](lazyvim/zz-pixora-dusk.lua) into
`${XDG_CONFIG_HOME:-$HOME/.config}/nvim/lua/plugins/`, keeping any existing
file of the same name backed up. Restart Neovim to load the plugin.

Choose **Extras → Neovim · LazyVim → Apply** in the Theme Manager, review
the paths and restart Neovim. This works with the standard LazyVim
layout where `lua/config/lazy.lua` imports `plugins`. The manager installs
the scheme and adds [a separate plugin file](lazyvim/zz-pixora-dusk.lua)
under `~/.config/nvim/lua/plugins/`. **Restore previous** removes only
that file. Your previous choice takes effect on the next start. The
manager keeps edited files and skips symlinked plugin directories.

Lualine automatically loads the [matching status line](nvim/site/lua/lualine/themes/pixora-dusk.lua).
The manager stores the variant in `$XDG_DATA_HOME/nvim/pixora/terminal-variant`
(default `~/.local/share/nvim/pixora/terminal-variant`). To override it in Neovim,
set `vim.g.pixora_dusk_variant` to `"plum"`, `"graphite"`, `"espresso"` or
`"classic"` before loading the scheme.

### Standalone Neovim

With no saved selection, the command-line installer copies the scheme without enabling it.
Use `--kde-only` to skip it.
To install the editor theme and its matching Lualine colors manually, run

```sh
dir=${XDG_DATA_HOME:-$HOME/.local/share}/nvim/site
install -Dm644 extras/nvim/site/colors/pixora-dusk.lua "$dir/colors/pixora-dusk.lua"
install -Dm644 extras/nvim/site/lua/lualine/themes/pixora-dusk.lua "$dir/lua/lualine/themes/pixora-dusk.lua"
```

Use `:colorscheme pixora-dusk` for one session. To keep it, add these lines
to `init.lua`.

```lua
vim.opt.termguicolors = true
vim.cmd.colorscheme("pixora-dusk")
```

## File type icons

Dolphin uses the detected MIME type to select an icon. File previews and launchers with custom icons can take precedence. To register additional file types for your account, run either or both commands from the repository root.

```sh
xdg-mime install --mode user --novendor extras/mime/application-x-safetensors.xml
xdg-mime install --mode user extras/mime/pixora-filetypes.xml
```

The second package adds rules for GGUF, CKPT, ONNX, PyTorch (`.pt`), NumPy (`.npy` and `.npz`), JSON Lines, `.env` and `.sqlite`. Pacman packages (`.pacman`, `.pkg.tar.zst` and `.pkg.tar.xz`) get their own icon. Standard TAR archives show their compression format on the icon. It also gives the Opus MIME type priority for `.opus` files. Python GUI scripts (`.pyw`) use the Python source icon. Python wheels (`.whl`) and ZIP applications (`.pyz` and `.pyzw`) have distinct icons and inherit ZIP archive associations. Python path files (`.pth`) keep their existing associations.

Dolphin recognizes `justfile`, `.justfile` and `*.just` as `text/x-just` regardless of capitalization. The package also identifies Ninja build files (`*.ninja`) and gives Task and Docker Compose files distinct types that inherit YAML associations. Both `.yml` and `.yaml` work with `Taskfile`, `Taskfile.dist`, `compose`, `docker-compose` and the two Compose names with `.override` before the extension.

The package also recognizes `Jenkinsfile`, `Rakefile`, `*.rake`, `Vagrantfile`, `Earthfile`, `Procfile`, `Procfile.dev` and `Procfile.local`. Maven and SCons use the system MIME types `text/x-maven+xml` and `text/x-scons`.

Project files get distinct icons by filename. For example, Dolphin recognizes `go.mod` as a Go module definition while other `.mod` files keep their existing associations.

| Project | Recognized filenames |
|---|---|
| Rust | `Cargo.toml`, `Cargo.lock` |
| JavaScript and TypeScript | `package.json`, `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `.npmrc`, `jsconfig.json`, `tsconfig.json` |
| Python | `pyproject.toml`, `requirements.txt`, `Pipfile`, `uv.lock`, `tox.ini` |
| Go | `go.mod`, `go.sum` |
| Git | `.gitignore`, `.gitattributes`, `.gitmodules`, `.gitconfig` |
| Editors, formatters and linters | `.editorconfig`, `.prettierrc`, `.eslintrc.json`, `.clang-format` |
| GitLab, Docker and Ansible | `.gitlab-ci.yml`, `.dockerignore`, `ansible.cfg` |
| Nix | `flake.nix`, `flake.lock` |
| Project documentation | `README`, `LICENSE`, `COPYING`, `CHANGELOG`, `INSTALL`, `AUTHORS`, `CREDITS`, `TODO` |
| Collaboration | `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CODEOWNERS`, `ROADMAP.md` |

The project documentation names also work with `.txt` and `.md` extensions. `LICENSE` and `COPYING` share an icon. All listed Markdown files inherit the `text/markdown` file associations.

VS Code workspaces (`*.code-workspace`) use the system MIME type `application/x-code-workspace`.

To remove these rules, repeat the corresponding command with `uninstall` in place of `install`.
