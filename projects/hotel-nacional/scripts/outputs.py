"""Hotel Nacional: the drawings, sheets, IFC and areas of a release.

    tools/nbkit/run projects/hotel-nacional/scripts/outputs.py exports

RELEASE sets the release folder (default concept-v2). The renders and the booklet come from book.py. Nothing here changes
the model."""
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "tools" / "nbkit"), str(HERE.parents[2] / "tools" / "geo")]
import build as b  # noqa: E402
import release  # noqa: E402

OUT = b.PROJECT / "outputs" / os.environ.get("RELEASE", "concept-v2")
SHEETS = ["A-100", "A-101", "A-102", "A-103", "A-201", "A-202", "A-301", "A-401", "A-402", "A-501", "A-601"]
DRAWINGS = [f"{lv} Floor Plan" for lv, _ in b.PLANS] + list(b.SURVEY.values()) + list(b.SECTIONS) + list(b.ELEVATIONS) + list(b.DETAILS)


def without_rooms(svg: pathlib.Path) -> None:
    """The survey sheet shows the building as it stands, so the new rooms go: their colour fills and stamps.
    NicBim draws them on every plan whatever the purpose, the renovation status or hidden elements (root F35)."""
    import re

    text = svg.read_text()
    text = re.sub(r'<polygon [^>]*stroke="none" fill-opacity="0\.45"/>\n?', "", text)
    text = re.sub(r'<g data-kind="room">.*?</g>\n?', "", text, flags=re.S)
    svg.write_text(text)

if __name__ == "__main__":
    release.run(b, "hotel-nacional", "Hotel Nacional", OUT, "HNA", SHEETS, DRAWINGS, levels=[lv for lv, _ in b.PLANS if lv != "Roof"], change={"A-401": without_rooms})
