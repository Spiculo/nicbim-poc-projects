"""Torre Aguada: the drawings, sheets, IFC and areas of a release.

    tools/nbkit/run projects/torre-aguada/scripts/outputs.py exports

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
SHEETS = ["A-100", "A-101", "A-102", "A-103", "A-104", "A-105", "A-201", "A-301", "A-302", "A-501", "A-601"]
DRAWINGS = [f"{lv} Floor Plan" for lv in b.PLANS] + list(b.SECTIONS) + list(b.ELEVATIONS) + list(b.DETAILS)

if __name__ == "__main__":
    release.run(b, "torre-aguada", "Torre Aguada", OUT, "TAG", SHEETS, DRAWINGS, levels=[lv for lv, _ in b.LEVELS if lv != "Roof"])
