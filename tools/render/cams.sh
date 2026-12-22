#!/bin/sh
# New cameras and room names after a change to the model: tools/render/cams.sh <slug> <model.ifc>
# Writes site/rooms.json and the room cameras of site/cameras.json. The "view / ..." cameras there were set by hand and stay.
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd); slug=$1; ifc=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); cd "$root"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
tools/nbkit/run tools/render/roomcam.py "$ifc" "$tmp/cams.json" 15 | tail -1
cp "$tmp/cams-rooms.json" "projects/$slug/site/rooms.json"
python3 -I - "$tmp/cams.json" "projects/$slug/site/cameras.json" <<'P'
import json, pathlib, sys
new, old = json.loads(pathlib.Path(sys.argv[1]).read_text()), pathlib.Path(sys.argv[2])
if old.exists():
    new.update({k: v for k, v in json.loads(old.read_text()).items() if k.startswith("view / ")})
old.write_text(json.dumps(new, indent=1))
P
