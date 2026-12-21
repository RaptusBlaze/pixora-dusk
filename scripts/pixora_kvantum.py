"""Build the three local Kvantum styles from the shared Pixora artwork."""
import configparser
from pathlib import Path

KDE = Path(__file__).resolve().parents[1] / "kde"
ACCENTS = ("PixoraDusk", "PixoraEmber", "PixoraMint")
STYLES = tuple("Kvantum/" + accent for accent in ACCENTS)


def files(accent, kde=KDE):
    if accent not in ACCENTS:
        raise ValueError(accent)
    scheme = configparser.ConfigParser(interpolation=None)
    scheme.read(kde / "color-schemes" / (accent + ".colors"))
    selection = scheme["Colors:Selection"]

    def rgb(key):
        return "#" + bytes(map(int, selection[key].split(","))).hex()

    result = {}
    for suffix in (".kvconfig", ".svg"):
        text = (kde / STYLES[0] / ("PixoraDusk" + suffix)).read_text()
        if accent != "PixoraDusk":
            text = (text.replace("Pixora Dusk", "Pixora " + accent[6:])
                    .replace("#365982", rgb("BackgroundNormal"))
                    .replace("#8fd3ff", rgb("DecorationFocus"))
                    .replace("#4875a5", rgb("BackgroundAlternate")))
        result[accent + suffix] = text.encode()
    return result


def write(directory, accent, kde=KDE):
    directory.mkdir(parents=True)
    for name, content in files(accent, kde).items():
        (directory / name).write_bytes(content)
