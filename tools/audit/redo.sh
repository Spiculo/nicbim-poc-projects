#!/bin/sh
# Put a project back to its concept-v1 copy and run its review stage again: tools/audit/redo.sh <slug> <backup> <stage...>
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd); slug=$1; from=$2; shift 2
rsync -a --delete "$HOME/nicbim-projects-backup/$from/" "$HOME/nicbim-projects/$slug/"
cd "$root"; exec caffeinate -i tools/nbkit/run "projects/$slug/scripts/build.py" "$@"
