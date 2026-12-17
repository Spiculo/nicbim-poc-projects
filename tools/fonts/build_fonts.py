"""Cut clean static fonts for the project identities (decision P20).

google/fonts ships most families as variable fonts. NicBim registers font files with Qt, and Qt uses
the default instance of a variable font, so we cut static Regular and Bold instances and give them clean
names: family "<Family>", style "Regular" or "Bold". Static families (Barlow, Barlow Condensed) are
copied as they are.

Usage: python3 tools/fonts/build_fonts.py DOWNLOAD_DIR standards/fonts
Needs fontTools (the NicBim pixi environment has it). Run with `python -I`: the input is downloaded data.
"""
import pathlib
import shutil
import sys

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

# family name -> (source folder, source file, fixed axes, {style: weight})
FAMILIES = {
    "Cormorant Garamond": ("cormorantgaramond", "CormorantGaramond[wght].ttf", {}, {"Regular": 500, "Bold": 700}),
    "Source Sans 3": ("sourcesans3", "SourceSans3[wght].ttf", {}, {"Regular": 400, "Bold": 700}),
    "Bricolage Grotesque": ("bricolagegrotesque", "BricolageGrotesque[opsz,wdth,wght].ttf",
                            {"opsz": 48, "wdth": 100}, {"Regular": 400, "Bold": 800}),
    "Work Sans": ("worksans", "WorkSans[wght].ttf", {}, {"Regular": 400, "Bold": 600}),
    "Space Grotesk": ("spacegrotesk", "SpaceGrotesk[wght].ttf", {}, {"Regular": 400, "Bold": 700}),
    "Inter": ("inter", "Inter[opsz,wght].ttf", {"opsz": 14}, {"Regular": 400, "Bold": 600}),
    "Playfair Display": ("playfairdisplay", "PlayfairDisplay[wght].ttf", {}, {"Regular": 400, "Bold": 700}),
    "IBM Plex Sans": ("ibmplexsans", "IBMPlexSans[wdth,wght].ttf", {"wdth": 100}, {"Regular": 400, "Bold": 600}),
    "Archivo": ("archivo", "Archivo[wdth,wght].ttf", {"wdth": 100}, {"Regular": 400, "Bold": 700}),
    "Archivo Expanded": ("archivo", "Archivo[wdth,wght].ttf", {"wdth": 125}, {"Regular": 500, "Bold": 800}),
}
STATIC = {
    "Barlow": ("barlow", {"Regular": "Barlow-Regular.ttf", "Bold": "Barlow-Bold.ttf"}),
    "Barlow Condensed": ("barlowcondensed", {"Regular": "BarlowCondensed-Regular.ttf",
                                             "Bold": "BarlowCondensed-Bold.ttf"}),
}


def rename(font: TTFont, family: str, style: str) -> None:
    """Family / style names as a plain Regular-Bold pair, so every app sees one family."""
    name = font["name"]
    postscript = f"{family.replace(' ', '')}-{style}"
    for record in list(name.names):
        if record.nameID in (1, 2, 3, 4, 6, 16, 17, 21, 22, 25):
            name.removeNames(nameID=record.nameID)
    for name_id, value in ((1, family), (2, style), (3, f"{postscript};poc"), (4, f"{family} {style}"),
                           (6, postscript)):
        name.setName(value, name_id, 3, 1, 0x409)
        name.setName(value, name_id, 1, 0, 0)
    os2 = font["OS/2"]
    bold = style == "Bold"
    os2.fsSelection = (os2.fsSelection & ~0b1100001) | (0b100000 if bold else 0b1000000)
    font["head"].macStyle = 1 if bold else 0
    if "STAT" in font:
        del font["STAT"]


def main(source: pathlib.Path, target: pathlib.Path) -> None:
    for family, (folder, file, fixed, weights) in FAMILIES.items():
        out = target / family
        out.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / folder / "OFL.txt", out / "OFL.txt")
        for style, weight in weights.items():
            font = TTFont(source / folder / file)
            axes = {tag: value for tag, value in fixed.items()}
            axes["wght"] = weight
            static = instancer.instantiateVariableFont(font, axes)
            rename(static, family, style)
            path = out / f"{family.replace(' ', '')}-{style}.ttf"
            static.save(path)
            print(path)
    for family, (folder, files) in STATIC.items():
        out = target / family
        out.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / folder / "OFL.txt", out / "OFL.txt")
        for style, file in files.items():
            shutil.copyfile(source / folder / file, out / f"{family.replace(' ', '')}-{style}.ttf")
            print(out / file)


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
