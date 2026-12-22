"""How much of each page of a PDF is empty.

    pixi run python tools/audit/white.py booklet.pdf [...]

For each file: the pages, the mean share of the paper that is white or the page's plain light ground with nothing on it,
and the emptiest page. A pixel is empty when it is lighter than 235 in every channel and so is everything within 4 mm."""
import subprocess
import sys
import tempfile
import pathlib

import numpy as np
from PIL import Image
from scipy import ndimage as nd


def pages(pdf):
    try:
        import pypdfium2 as p
        for page in p.PdfDocument(pdf):
            yield page.render(scale=.6).to_pil().convert("RGB")
    except ImportError:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["pdftoppm", "-r", "43", "-png", pdf, d + "/p"], check=True)
            for f in sorted(pathlib.Path(d).glob("*.png")):
                yield Image.open(f).convert("RGB")


if __name__ == "__main__":
    for pdf in sys.argv[1:]:
        share = []
        for im in pages(pdf):
            a = np.asarray(im).min(axis=2)
            r = max(1, round(4 * im.width / 420))
            share.append(float(nd.binary_erosion(a >= 235, iterations=r, border_value=1).mean()))
        k = int(np.argmax(share))
        print(f"{pathlib.Path(pdf).name}: {len(share)} pages, empty {np.mean(share):.0%} on average, most on page {k + 1} ({share[k]:.0%})")
