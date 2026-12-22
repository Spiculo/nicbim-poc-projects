"""Bahía Capurro: the drawings, sheets, IFC and areas of a release.

    tools/nbkit/run projects/bahia-capurro/scripts/outputs.py exports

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
SHEETS = ["A-100", "A-101", "A-102", "A-103", "A-201", "A-401", "A-501", "A-601"]
DRAWINGS = ["Beach Floor Plan", "Float Floor Plan", "Bath house plan", "Section A-A", "Section B-B", "Section C-C", "Pool edge"]

if __name__ == "__main__":
    release.run(b, "bahia-capurro", "Bahía Capurro", OUT, "CAP", SHEETS, DRAWINGS)
