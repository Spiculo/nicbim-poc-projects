#!/bin/sh
# Export a project's model as IFC and audit it: tools/audit/run.sh <slug> [out_folder]
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd); slug=$1; out=${2:-$root/projects/$slug/outputs/_audit}
mkdir -p "$out"; cd "$root"
tools/nbkit/run - "$slug" "$out/$slug.ifc" <<'P'
import sys
from nbkit import Studio
with Studio(sys.argv[1], sys.argv[1]) as s:
    s.export_ifc(sys.argv[2])
P
pixi run python tools/audit/audit.py "$out/$slug.ifc" "$out" --maps 2>&1 | grep -v lark
