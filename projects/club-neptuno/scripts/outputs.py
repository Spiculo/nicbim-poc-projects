"""Club Neptuno: the drawings, sheets, IFC and areas of a release.

    tools/nbkit/run projects/club-neptuno/scripts/outputs.py exports

RELEASE sets the release folder (default concept-v4). The renders and the booklet come from book.py. Nothing here changes
the model."""
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "tools" / "nbkit"), str(HERE.parents[2] / "tools" / "geo")]
import build as b  # noqa: E402
import release  # noqa: E402

OUT = b.PROJECT / "outputs" / os.environ.get("RELEASE", "concept-v4")
SHEETS = ["A-100", "A-101", "A-102", "A-103", "A-201", "A-301", "A-401", "A-501", "A-601"]
DRAWINGS = ["Ground Floor Plan", "Level 1 Floor Plan", "Level 2 Floor Plan", "Level 3 Floor Plan", "Level 4 Floor Plan", "Section A-A", "Section B-B",
            "Cuestas elevation", "Piedras elevation", "Facade section", "Basin Floor Plan"]

if __name__ == "__main__":
    release.run(b, "club-neptuno", "Club Neptuno", OUT, "NEP", SHEETS, DRAWINGS, levels=[lv for lv, _ in b.PLANS])
