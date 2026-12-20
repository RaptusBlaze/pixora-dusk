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


def profile(points):
    """Integer skyline from hand-placed landmarks."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        for x in range(x0, x1):
            yield x, round(y0 + (y1-y0) * (x-x0) / (x1-x0))


def wide_scene(phase, center):
    """Continue the panorama in its original grid, with y=155 at the lake."""
    width, height = 1535, 720
    left, top = 540, 240
    lake = 155
    sky, ridges, water, glints = PALETTES.get(phase, (
        "141426", "87537e 554674 39365a 1b1a30 141426",
        "f39a91 ad6b86 674f7e 39365c 28253f", "fff3b2 ffbd65 f4948b"))
    far, middle, near, pine, ground = ["#" + c for c in ridges.split()]
    light, gold, _ = ["#" + c for c in glints.split()]
    shadow = "#"+water.split()[-1]
    image = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(image)

    def line(x, y, end, color):
        draw.line((x, top+y, end, top+y), color)

    def fir(x, base, size, color):
        # Same branch tiers and crown proportions as generate-wallpapers.mjs.
        tip = base-size
        draw.line((x, top+tip, x, top+base-1), color)
        for i in range(3, round(size*.94)):
            radius = int(i*.175*(.64+.36*(i % 8)/7))
            line(x-radius, tip+i, x+radius, color)

    # Reuse the sky and lake bands beneath the original SVG's silhouettes.
    zenith = dict(day="104b90", dawn="191936", dusk="080c21", night="050817")[phase]
    gradient(image, 0, top, zenith + " " + sky.split()[0])
    if phase == "dusk":
        svg = ET.parse(KDE / "artwork/panorama.svg").getroot()
        for group in list(svg):
            if group.get("id") != "twilight":
                svg.remove(group)
        bands = render(svg, 455, 240).convert("RGB")
        image.paste(bands.crop((0, 0, 1, lake)).resize((width, lake)), (0, top))
        for start, end, a, b in zip([155, 173, 195, 223], [173, 195, 223, 240],
                                     water.split(), water.split()[1:]):
            gradient(image, top+start, top+end, a+" "+b)
    else:
        gradient(image, top, top+lake-24, sky)
        image.paste("#"+sky.split()[-1], (0, top+lake-24, width, top+lake))
        gradient(image, top+lake, top+240, water)

    rng = random.Random(361)
    if phase in ("night", "dusk"):
        stars = (["#b7aae0", "#fff8db", "#636fbe"] if phase == "night" else
                 ["#746597", "#a490c6", "#ffedb8", "#736494", "#b28df9"])
        for _ in range(4500 if phase == "night" else 2020):
            x, y = rng.randrange(width), rng.randrange(-top, 108)
            line(x, y, x, rng.choice(stars))
        for _ in range(47):
            x, y = rng.randrange(width), rng.randrange(-top, 77)
            line(x-2, y, x+2, "#b18af4")
            draw.line((x, top+y-2, x, top+y+2), "#b18af4")
            line(x, y, x, "#fff5ea")
    if phase in ("day", "dawn"):
        tint, edge = ("#dbf8ff", "#fffdf3") if phase == "day" else ("#d78c9f", "#ffdbaf")
        for _ in range(92):
            x, y = rng.randrange(width), rng.randrange(-210, 101)
            size = rng.randrange(8, 36)
            if -3 <= y <= 2 and left-40 <= x <= left+center.width:
                continue
            draw.rectangle((x, top+y, x+size, top+y+2), tint)
            draw.rectangle((x+4, top+y-2, x+size-2, top+y), tint)
            line(x-5, y+3, x+size+4, edge)
    if phase == "dusk":
        for _ in range(34):
            x, y = rng.randrange(width), rng.randrange(81, 118)
            c = "#a36287" if y < 100 else "#e67e8b"
            line(x-14, y, x+12+rng.randrange(15), c)
            line(x-5, y-1, x+6, c)
    for _ in range(width):
        y, x = rng.randrange(85), rng.randrange(width)
        c = image.getpixel((x, top+lake+max(0, y-8)))
        if phase == "dusk":
            c = "#9a5777" if y < 18 else "#794e76" if y < 38 else "#484065"
        line(x, lake+y, x+rng.randrange(2, 15), c)

    # The pass to the west and the long eastern bay have different profiles.
    # Landmarks stay fixed across all four phases.
    rng = random.Random(127)
    def ridge(points, color, trees=0):
        for x, y in profile(points):
            y += rng.randrange(-1, 2)
            draw.line((x, top+y, x, top+lake-1), color)
            if trees and not rng.randrange(3):
                fir(x, y+2, 3+rng.randrange(trees), color)

    ridge([(0,80),(63,112),(99,96),(120,101),(169,73),(189,82),(211,67),
           (241,88),(274,99),(311,122),(345,108),(365,112),(432,77),(453,90),
           (478,84),(540,104),(995,124),(1047,97),(1073,103),(1110,81),
           (1168,114),(1211,100),(1257,126),(1286,115),(1320,122),(1378,91),
           (1399,95),(1452,70),(1471,86),(1490,81),(1535,104)], far)
    ridge([(0,102),(58,116),(94,113),(155,133),(199,105),(243,117),
           (270,114),(312,134),(392,104),(414,106),(453,96),(540,117),
           (995,117),(1038,124),(1119,103),(1160,111),(1224,135),(1278,122),
           (1321,132),(1356,116),(1418,109),(1470,97),(1535,114)], middle, 3)
    ridge([(0,103),(81,127),(142,141),(228,128),(298,147),(346,140),
           (394,123),(462,112),(540,121),(995,116),(1038,110),(1130,136),
           (1180,132),(1234,149),(1279,142),(1318,145),(1355,124),
           (1440,129),(1535,89)], near, 8)

    # Wooded spits taper to the water. A broken dark reflection follows each.
    def spit(points, base, trees):
        for x, y in profile(points):
            draw.line((x, top+y+rng.randrange(2), x, top+base), pine)
            draw.line((x, top+base+1, x, top+base+1+(base-y)//3+rng.randrange(2)),
                      shadow)
        for x, size in trees:
            fir(x, base-2, size, pine)
            for i in range(0, size//3, 2):
                r = (size-i*3)//7
                dx = rng.randrange(-2, 3)
                line(x+dx-r, base+2+i, x+dx+r, shadow)

    # The western valley falls away in overlapping folds. Leave a winding
    # ribbon of water between the two wooded banks.
    west = [(155,222),(158,250),(160,255),(162,246),(165,207),
            (168,183),(171,179),(174,190),(178,235),(181,289),
            (185,310),(187,303),(190,267),(195,212),(205,153)]
    for y, x in profile(west):
        radius = 4+(y-155)//2
        line(0, y, x-radius+rng.randrange(5), pine)
        line(x+radius+rng.randrange(5), y, left, pine)
        if not rng.randrange(3):
            line(x-radius//2, y, x+rng.randrange(radius), gold)
    for x, y in profile([(0,87),(69,113),(103,116),(166,142),(199,147),
                         (228,155),(275,154),(321,146),(389,122),(457,134),
                         (502,147),(540,158)]):
        draw.line((x, top+y, x, top+max(y, 155)), pine)
        if not rng.randrange(3):
            fir(x, y+3, rng.randrange(4, 17), pine)
    for x, size in [(10,77),(46,61),(77,51),(84,65),(128,34),(146,29),
                    (344,38),(375,51),(391,42),(404,54),(425,35),
                    (449,56),(465,47),(481,70),(492,52),(502,88),(524,76)]:
        fir(x, 158, size, pine)

    # Timber fire lookout on the high ridge, silhouetted against the pass.
    for i in range(28):
        x = i//6
        line(360-x, 105+i, 361-x, pine)
        line(370+x, 105+i, 371+x, pine)
        line(360+(i%13), 105+i, 361+(i%13), pine)
        line(371-(i%13), 105+i, 372-(i%13), pine)
    draw.rectangle((357, top+95, 374, top+105), pine)
    for x in (359, 363, 367, 371):
        draw.rectangle((x, top+97, x+1, top+100), gold)
    line(354, 104, 377, pine)
    for i in range(6):
        line(364-2*i, 90+i, 367+2*i, pine)
    draw.line((365, top+85, 365, top+90), pine)

    spit([(995,165),(1034,148),(1102,158),(1151,162),(1187,171)], 172,
         [(994,68),(1009,86),(1028,61),(1042,74),(1055,55),(1063,40),
          (1085,49),(1093,36),(1110,22),(1117,30),(1141,19),(1158,14)])
    spit([(1252,163),(1287,158),(1305,156),(1328,159),(1358,163)], 164,
         [(1273,8),(1287,15),(1295,11),(1303,28),(1311,20),(1327,10)])
    spit([(1431,159),(1478,153),(1502,146),(1535,135)], 161,
         [(1461,18),(1483,22),(1501,37),(1529,58)])
    # Continue the cut trees exactly across both borders of the old canvas.
    for x, base, size in [(540,181,88),(980,174,83),(992,174,78),(994,171,68)]:
        fir(x, base, size, pine)

    bank = [(0,106),(47,130),(90,146),(119,151),(172,181),(213,187),
            (257,193),(315,197),(341,193),(386,179),(425,164),(489,162),(540,183),
            (994,184),(1028,172),(1066,175),(1118,192),(1193,211),(1254,220),
            (1330,225),(1372,223),(1414,211),(1478,204),(1535,178)]
    for x, y in profile(bank):
        y += rng.randrange(3)
        draw.line((x, top+y, x, height), ground)
        if not rng.randrange(4):
            fir(x, y+2, rng.randrange(3, 9), ground)
    for x, base, size in [(0,139,112),(18,152,88),(33,158,121),(51,161,75),
                          (79,173,86),(96,183,53),(120,192,42),(134,197,58),
                          (162,202,25),(432,190,40),(451,184,64),(467,181,51),
                          (482,181,93),(507,181,39),(1417,215,19),(1431,213,28),
                          (1476,212,48),(1493,210,35),(1519,195,94),(1535,194,71)]:
        fir(x, base, size, ground)

    # A quiet foreground of overlapping slopes for vertically stacked screens.
    shade = tuple(int(c*.78) for c in bytes.fromhex(ground[1:]))
    deep = tuple(int(c*.60) for c in bytes.fromhex(ground[1:]))
    for points, color in [
        ([(0,190),(90,224),(164,247),(264,276),(373,302),(454,303),
          (580,281),(699,303),(827,322),(980,288),(1105,254),(1289,314),
          (1422,278),(1535,223)], shade),
        ([(0,305),(129,358),(291,379),(464,412),(700,378),(887,406),
          (1021,411),(1220,367),(1356,345),(1535,312)], deep)
    ]:
        for x, y in profile(points):
            y += rng.randrange(3)
            draw.line((x, top+y, x, height), color)
            if not rng.randrange(9):
                fir(x, y+4, rng.randrange(5, 18), color)
    for x, base, size in [(22,310,174),(59,336,147),(98,353,121),(122,368,156),
                          (196,378,84),(231,387,109),(256,388,73),(320,403,51),
                          (1092,408,95),(1124,405,63),(1159,389,118),(1192,387,77),
                          (1354,359,82),(1408,349,145),(1453,362,113),(1493,342,185)]:
        fir(x, base, size, deep)
    if phase == "dawn":
        mist = ImageDraw.Draw(image, "RGBA")
        for _ in range(75):
            x, y = rng.randrange(width), top+lake+rng.randrange(-7, 11)
            mist.rectangle((x, y, x+rng.randrange(12, 70), y+1), (255, 221, 199, 34))
    for _ in range(310):
        x, y = rng.randrange(width), rng.randrange(184, 480)
        if image.getpixel((x, top+y)) in (shade, deep, tuple(bytes.fromhex(ground[1:]))):
            line(x, y, x, rng.choice([gold, "#ba7581", light]))
    image.paste(center, (left, top))
    return image


def social_card(panorama):
    """Render a two-to-one link preview from the same scene as the banner."""
    card = panorama.crop((448, 138, 1088, 458))
    draw = ImageDraw.Draw(card)
    letters = {
        "P": (30,17,17,30,16,16,16), "I": (31,4,4,4,4,4,31),
        "X": (17,17,10,4,10,17,17), "O": (14,17,17,17,17,17,14),
        "R": (30,17,17,30,20,18,17), "A": (14,17,17,31,17,17,17),
        "D": (30,17,17,17,17,17,30), "U": (17,17,17,17,17,17,14),
        "S": (15,16,16,14,1,1,30), "K": (17,18,20,24,20,18,17),
        "E": (31,16,16,30,16,16,31), "L": (16,16,16,16,16,16,31),
        "M": (17,27,21,21,17,17,17), "6": (14,16,16,30,17,17,14)
    }

    def title(text, y, size, colors):
        start = (card.width - (len(text)*6-1)*size)//2
        for offset in (3, 0):
            for i, char in enumerate(text):
                for row, bits in enumerate(letters.get(char, ())):
                    for col in range(5):
                        if bits & (16 >> col):
                            x = start + (i*6+col)*size
                            dy = y + row*size + (offset if size > 1 else 0)
                            color = "#50324d" if offset else colors[int(i>6)]
                            draw.rectangle((x,dy,x+size-1,dy+size-1), color)

    title("PIXORA DUSK", 48, 6, ("#fff3d4", "#ffba76"))
    title("KDE PLASMA 6", 109, 2, ("#f2dfff", "#f2dfff"))
    return card.resize((1280,640), Image.Resampling.NEAREST)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for master in ("panorama", "portrait"):
        for phase in ("dawn", "day", "dusk", "night"):
            scene = paint(master, phase)
            if master == "panorama":
                panorama = wide_scene(phase, scene)
                panorama.save(OUT / f"wide-{phase}.png")
                if phase == "dusk":
                    social_card(panorama).save(KDE.parent / ".github/social-preview.png")
                    # Frame the lookout, cabin and island in the README header.
                    panorama.crop((96, 192, 1440, 512)).save(KDE / "artwork/pixora-dusk-banner.png")
            scene.save(OUT / f"{master}-{phase}.png")
