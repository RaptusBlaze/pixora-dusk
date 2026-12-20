#!/usr/bin/env python3
"""Rebuild native-resolution pixel art for the Pixora day cycle (Pillow + librsvg)."""

from io import BytesIO
from pathlib import Path
import random
import subprocess
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw


KDE = Path(__file__).resolve().parents[1] / "kde"
OUT = KDE / "plasma/wallpapers/org.pixora.daycycle/contents/images"
# Keep the same silhouette and horizon while changing the light through the day.
# Sky, distant ridges to foreground pines, water and reflections.
PALETTES = {
    "dawn": ("433763 99669c f89396 ffd897", "bc7991 935f87 5d4d77 3a345b 231f3a",
             "ffa783 c47891 604d80 302c4c", "fff6c1 ffd178 f89779"),
    "day": ("266cb0 449de1 89daec fff4ce", "79adbc 518da3 357288 214c61 172c45",
            "76cbdd 388ab5 2c6194 203f64", "fffdd7 aef2fa 78ccea"),
    "night": ("080c21 171937 373563 72629c", "524477 3a345d 292547 191932 0b1023",
              "625a99 383c76 212751 11152c", "d1fcff 8cbde4 7784c0"),
}


def render(svg, w, h):
    result = subprocess.run(["rsvg-convert", "-w", str(w), "-h", str(h)],
                            input=ET.tostring(svg), capture_output=True, check=True)
    return Image.open(BytesIO(result.stdout)).convert("RGBA")


def gradient(image, top, end, colors):
    stops = colors.split()
    for y in range(top, end, 2):
        pos = (len(stops) - 1) * (y - top) / (end - top)
        i = int(pos)
        rgb = tuple(round(a + (b - a) * (pos - i)) for a, b in
                    zip(bytes.fromhex(stops[i]), bytes.fromhex(stops[i+1])))
        image.paste(rgb, (0, y, image.width, min(end, y+2)))


def paint(master, phase):
    svg = ET.parse(KDE / f"artwork/{master}.svg").getroot()
    w, h = map(int, svg.get("viewBox").split()[2:])
    if phase == "dusk":
        return render(svg, w, h).convert("RGB")
    sky, ridges, water, glints = PALETTES[phase]
    portrait = master == "portrait"
    lake = 264 if portrait else 155
    x = 112 if portrait else 203
    y = {"dawn": lake-28, "day": lake-101, "night": lake-80}[phase]
    radius = {"dawn": 29, "day": 17, "night": 18}[phase]
    rng = random.Random(44)
    image = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(image)
    gradient(image, 0, lake-24, sky)
    image.paste("#" + sky.split()[-1], (0, lake-24, w, lake))
    if phase == "night":
        for _ in range(w):
            draw.point((rng.randrange(w), rng.randrange(lake-49)),
                       rng.choice(["#b7aae0", "#fff8db", "#636fbe"]))
        for ax, ay in [(38, 45), (135, 67), (257, 33), (355, 78), (393, 44)]:
            draw.line((ax-2, ay, ax+2, ay), "#bdb0fe")
            draw.line((ax, ay-2, ax, ay+2), "#bdb0fe")
            draw.point((ax, ay), "#fff4dc")
    # The moon has a shaded limb and stepped, blue-grey craters.
    draw.ellipse((x-radius, y-radius, x+radius, y+radius), "#" + glints.split()[0])
    if phase == "night":
        draw.ellipse((x-18, y-18, x+15, y+15), "#fffbce")
        for dx, dy, size in [(-11, -4, 3), (-8, -9, 1), (5, 7, 3), (9, 2, 1), (-4, 11, 2)]:
            draw.ellipse((x+dx-size, y+dy-size, x+dx+size, y+dy+size), "#dddec8")
    else:
        for _ in range(25):
            cx, cy = rng.randrange(w), rng.randrange(8, lake-44)
            if abs(cx-x) < radius+50 and abs(cy-y) < radius+7:
                continue
            tint = "#d78c9f" if phase == "dawn" else "#dbf8ff"
            size = rng.randrange(8, 36)
            draw.rectangle((cx, cy, cx+size, cy+2), tint)
            draw.rectangle((cx+4, cy-2, cx+size-2, cy), tint)
            draw.line((cx-5, cy+3, cx+size+4, cy+3), "#ffdbaf" if phase == "dawn" else "#fffdf3")
    gradient(image, lake, h, water)
    for _ in range(w):
        cy = rng.randrange(lake, h)
        cx = rng.randrange(w)
        draw.line((cx, cy, cx+rng.randrange(2, 14), cy), image.getpixel((cx, max(cy-8, lake))))
    for _ in range(108):
        dy = rng.randrange(68)
        cx = x + rng.randint(-7-dy//3, 7+dy//3) - 5
        draw.line((cx, lake+dy, cx+rng.randrange(2, 13), lake+dy), "#" + glints.split()[min(dy//15, 2)])

    colors = dict(zip("87537e 554674 39365a 1b1a30 141426".split(), ridges.split()))
    colors["28253f"] = water.split()[-1]
    if phase == "day":
        colors.update(fff3b2="b1e8ea", ffbd65="7ab9cf", **{"61435d": "944c46", "513449": "86544a"})
    for group in list(svg):
        if group.get("id") not in ("ridges", "headland", "cabin", "shore"):
            svg.remove(group)
            continue
        for path in group:
            color = path.get("fill")[1:]
            path.set("fill", "#" + colors.get(color, color))
    terrain = render(svg, w, h)
    image.paste(terrain, mask=terrain)
    if phase == "dawn":
        mist = ImageDraw.Draw(image, "RGBA")
        for _ in range(40):
            cx, cy = rng.randrange(w), lake + rng.randrange(-7, 11)
            mist.rectangle((cx, cy, cx+rng.randrange(12, 70), cy+1), (255, 221, 199, 34))
    return image


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for master in ("panorama", "portrait"):
        for phase in ("dawn", "day", "dusk", "night"):
            paint(master, phase).save(OUT / f"{master}-{phase}.png")
