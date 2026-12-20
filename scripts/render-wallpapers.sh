#!/usr/bin/env bash
# Render the SVG masters at integer scale before splitting the panorama.
set -euo pipefail
cd "$(dirname "$0")/../kde"
out=wallpapers/PixoraDusk
rsvg-convert artwork/dawn.svg -o wallpapers/PixoraDawn/contents/images/3840x2160.png
rsvg-convert artwork/dawn-portrait.svg -o wallpapers/PixoraDawn/contents/images/1080x1920.png
scene=$(mktemp --suffix=.png)
trap 'rm -f "$scene"' EXIT
rsvg-convert artwork/portrait.svg -o "${out}Portrait/contents/images/1080x1920.png"
rsvg-convert artwork/panorama.svg -o "$scene"
magick "$scene" -crop 2560x1440+0+247 +repage -strip "${out}PanoramaLeft/contents/images/2560x1440.png"
magick "$scene" -crop 1080x1920+2560+0 +repage -strip "${out}PanoramaRight/contents/images/1080x1920.png"
magick "$scene" -fill '#101019' -draw 'rectangle 0,0 2559,246 rectangle 0,1687 2559,1919' -sample 910x480 -strip panorama.png
